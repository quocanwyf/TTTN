import os
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_roles
from app.models.admin import Admin
from app.models.enrollment_request import EnrollmentInvitation, EnrollmentRequest, EnrollmentRequestImage
from app.models.face_embedding import FaceEmbedding
from app.models.user import User
from app.schemas.enrollment_request import EnrollmentRequestResponse, EnrollmentRequestReview
from app.services.enrollment import evaluate_images, remove_saved_images, save_image
from app.services.matching import embedding_cache

router = APIRouter(prefix="/enrollment-requests", tags=["Enrollment Requests"])
_attempts: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(client: str) -> None:
    now = time.monotonic(); bucket = _attempts[client]
    while bucket and bucket[0] < now - 60: bucket.popleft()
    if len(bucket) >= settings.public_submit_rate_limit:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Quá nhiều yêu cầu, vui lòng thử lại sau.")
    bucket.append(now)


@router.post("", response_model=dict[str, Any])
def submit_enrollment_request(
    request: Request,
    token: str = Form(...),
    images: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """API public nhưng identity chỉ lấy từ invitation; consume token trong cùng transaction."""
    _check_rate_limit(request.client.host if request.client else "unknown")
    if len(images) < 1 or len(images) > 5:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng tải lên từ 1-5 ảnh.")

    from app.routers.invitations import token_hash
    invitation = db.scalar(select(EnrollmentInvitation).where(
        EnrollmentInvitation.token_hash == token_hash(token)).with_for_update())
    now = datetime.now(timezone.utc)
    if invitation is None or invitation.is_revoked or invitation.used_at is not None or invitation.expires_at <= now:
        raise HTTPException(status.HTTP_410_GONE, "Lời mời không hợp lệ, đã dùng hoặc đã hết hạn.")

    # Check duplicated user code just in case
    existing_user = db.scalar(select(User).where(User.user_code == invitation.user_code).limit(1))
    if existing_user:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mã người dùng đã tồn tại trong hệ thống.")

    filenames = [image.filename or "unnamed" for image in images]
    evaluations = evaluate_images(
        filenames, [image.file.read() for image in images], [image.content_type for image in images]
    )
    valid = [item for item in evaluations if item.ok]
    if not valid:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Không có ảnh khuôn mặt hợp lệ.")

    saved_paths: list[str] = []
    try:
        enroll_req = EnrollmentRequest(
            full_name=invitation.full_name, user_code=invitation.user_code,
            email=invitation.email, phone=invitation.phone,
            role=invitation.role, status="PENDING",
        )
        db.add(enroll_req)
        db.flush()
        for item in valid:
            path = save_image(settings.media_root, enroll_req.request_id, item.ext, item.raw_bytes, "request")
            db.add(EnrollmentRequestImage(request_id=enroll_req.request_id, image_path=path))
            saved_paths.append(path)
        invitation.used_at = now
        db.commit()
    except Exception:
        db.rollback()
        remove_saved_images(settings.media_root, saved_paths)
        raise
    db.refresh(enroll_req)
    return {"message": "Yêu cầu đã được gửi, vui lòng chờ duyệt", "request_id": enroll_req.request_id}


@router.get("", response_model=dict[str, Any])
def list_requests(
    status_filter: str | None = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin", "staff")),
):
    query = select(EnrollmentRequest)
    if status_filter:
        query = query.where(EnrollmentRequest.status == status_filter)

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(EnrollmentRequest.created_at.desc()).offset((page - 1) * limit).limit(limit)).all()

    return {
        "data": [EnrollmentRequestResponse.model_validate(r).model_dump() for r in rows],
        "meta": {"page": page, "limit": limit, "total": total}
    }


@router.post("/{request_id}/review")
def review_request(
    request_id: int,
    payload: EnrollmentRequestReview,
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin", "staff")),
):
    enroll_req = db.get(EnrollmentRequest, request_id)
    if not enroll_req:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy yêu cầu.")
    if enroll_req.status != "PENDING":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Yêu cầu đã được xử lý.")

    if payload.action == "REJECT":
        enroll_req.status = "REJECTED"
        enroll_req.notes = payload.notes
        db.commit()
        return {"message": "Đã từ chối yêu cầu."}

    # APPROVE: Create User and Embeddings
    existing_user = db.scalar(select(User).where(User.user_code == enroll_req.user_code).limit(1))
    if existing_user:
        raise HTTPException(status.HTTP_409_CONFLICT, "Mã người dùng đã được sử dụng; yêu cầu vẫn ở trạng thái chờ để có thể từ chối.")

    source_rows: list[tuple[str, bytes]] = []
    for image in enroll_req.images:
        absolute = os.path.abspath(os.path.join(settings.media_root, image.image_path))
        if os.path.commonpath([os.path.abspath(settings.media_root), absolute]) == os.path.abspath(settings.media_root) and os.path.isfile(absolute):
            with open(absolute, "rb") as handle:
                source_rows.append((os.path.basename(absolute), handle.read()))
    evaluations = evaluate_images(
        [row[0] for row in source_rows], [row[1] for row in source_rows],
        ["image/png" if row[0].lower().endswith(".png") else "image/jpeg" for row in source_rows],
    )
    valid = [item for item in evaluations if item.ok]
    rejected = [{"filename": item.filename, "reason": item.reason} for item in evaluations if not item.ok]
    if not valid:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Không thể duyệt vì không tạo được embedding nào.")

    saved_paths: list[str] = []
    try:
        user = User(
            user_code=enroll_req.user_code, full_name=enroll_req.full_name,
            email=enroll_req.email, role=enroll_req.role, is_active=True,
            created_by=admin.admin_id,
        )
        db.add(user)
        db.flush()
        for item in valid:
            path = save_image(settings.media_root, user.user_id, item.ext, item.raw_bytes, "user")
            saved_paths.append(path)
            db.add(FaceEmbedding(user_id=user.user_id, embedding_vector=item.embedding.tolist(), source_image_path=path))
        enroll_req.status = "APPROVED"
        enroll_req.notes = payload.notes
        db.commit()
    except Exception:
        db.rollback()
        remove_saved_images(settings.media_root, saved_paths)
        raise
    db.refresh(user)
    embedding_cache.reload(db)

    return {
        "message": "Đã duyệt và tạo người dùng thành công.",
        "user_id": user.user_id,
        "embeddings_created": len(valid),
        "rejected_images": rejected
    }
