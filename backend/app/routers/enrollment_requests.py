import os
import shutil
import uuid
from typing import Any

import cv2
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_roles
from app.models.admin import Admin
from app.models.enrollment_request import EnrollmentRequest, EnrollmentRequestImage
from app.models.face_embedding import FaceEmbedding
from app.models.user import User
from app.schemas.enrollment_request import EnrollmentRequestCreate, EnrollmentRequestResponse, EnrollmentRequestReview
from app.services.face_pipeline import detect_and_embed
from app.services.matching import embedding_cache

router = APIRouter(prefix="/enrollment-requests", tags=["Enrollment Requests"])


@router.post("", response_model=dict[str, Any])
def submit_enrollment_request(
    request: Request,
    full_name: str = Form(...),
    user_code: str = Form(...),
    email: str | None = Form(None),
    phone: str | None = Form(None),
    role: str = Form("resident"),
    images: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """API Public dành cho Mobile Web (Không cần Admin Token). Tạo yêu cầu PENDING."""
    if role not in ("resident", "staff", "contractor"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Role không hợp lệ.")
    
    if len(images) < 1 or len(images) > 5:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Vui lòng tải lên từ 1-5 ảnh.")

    # Check duplicated user code just in case
    existing_user = db.scalar(select(User).where(User.user_code == user_code).limit(1))
    if existing_user:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mã người dùng đã tồn tại trong hệ thống.")

    enroll_req = EnrollmentRequest(
        full_name=full_name,
        user_code=user_code,
        email=email,
        phone=phone,
        role=role,
        status="PENDING",
    )
    db.add(enroll_req)
    db.commit()
    db.refresh(enroll_req)

    req_dir = os.path.join(settings.media_root, "enroll_requests", str(enroll_req.request_id))
    os.makedirs(req_dir, exist_ok=True)

    for idx, file in enumerate(images):
        ext = os.path.splitext(file.filename or "")[1] or ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        filepath = os.path.join(req_dir, filename)
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        db.add(EnrollmentRequestImage(request_id=enroll_req.request_id, image_path=f"enroll_requests/{enroll_req.request_id}/{filename}"))

    db.commit()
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

    enroll_req.status = payload.action
    enroll_req.notes = payload.notes
    
    if payload.action == "REJECT":
        db.commit()
        return {"message": "Đã từ chối yêu cầu."}

    # APPROVE: Create User and Embeddings
    existing_user = db.scalar(select(User).where(User.user_code == enroll_req.user_code).limit(1))
    if existing_user:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mã người dùng đã tồn tại trong hệ thống. Hãy từ chối.")

    user = User(
        user_code=enroll_req.user_code,
        full_name=enroll_req.full_name,
        email=enroll_req.email,
        phone=enroll_req.phone,
        role=enroll_req.role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    user_dir = os.path.join(settings.media_root, "faces", f"user_{user.user_id}")
    os.makedirs(user_dir, exist_ok=True)

    created_count = 0
    rejected = []

    for img in enroll_req.images:
        src_path = os.path.join(settings.media_root, img.image_path)
        if not os.path.exists(src_path):
            continue
        
        # Copy to user folder
        filename = os.path.basename(img.image_path)
        dst_path = os.path.join(user_dir, filename)
        shutil.copy2(src_path, dst_path)

        frame = cv2.imread(dst_path)
        faces = detect_and_embed(frame) if frame is not None else []
        if not faces or len(faces) > 1:
            os.remove(dst_path)
            rejected.append({"filename": filename, "reason": "Không có khuôn mặt hoặc nhiều hơn 1 khuôn mặt"})
            continue

        face = faces[0]
        db.add(
            FaceEmbedding(
                user_id=user.user_id,
                embedding_vector=face.embedding.tolist(),
                source_image_path=f"faces/user_{user.user_id}/{filename}",
            )
        )
        created_count += 1
    
    db.commit()
    embedding_cache.reload(db)

    return {
        "message": "Đã duyệt và tạo người dùng thành công.",
        "user_id": user.user_id,
        "embeddings_created": created_count,
        "rejected_images": rejected
    }
