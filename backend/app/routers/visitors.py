from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_roles
from app.models.admin import Admin
from app.models.face_embedding import FaceEmbedding
from app.models.user import User
from app.models.visitor import Visitor
from app.schemas.visitor import EnrollVisitorResult, VisitorResponse
from app.services.enrollment import evaluate_images, remove_saved_images, save_image
from app.services.matching import embedding_cache

router = APIRouter(prefix="/visitors", tags=["Visitors"])


@router.get("", response_model=dict[str, Any])
def list_visitors(
    search: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    limit: int = 10,
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin", "staff")),
):
    query = select(Visitor)
    if search:
        query = query.where(
            or_(
                Visitor.full_name.ilike(f"%{search}%"),
                Visitor.phone.ilike(f"%{search}%"),
            )
        )
    
    if is_active is not None:
        now = datetime.now(timezone.utc)
        if is_active:
            query = query.where(Visitor.is_active.is_(True), (Visitor.valid_from <= now) & (Visitor.valid_until >= now))
        else:
            query = query.where(
                Visitor.is_active.is_(False) | (Visitor.valid_from > now) | (Visitor.valid_until < now)
            )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(Visitor.created_at.desc()).offset((page - 1) * limit).limit(limit)).all()

    # Preload hosts and counts
    host_ids = {r.host_user_id for r in rows if r.host_user_id}
    hosts = {u.user_id: u.full_name for u in db.scalars(select(User).where(User.user_id.in_(host_ids))).all()} if host_ids else {}

    visitor_ids = {r.visitor_id for r in rows}
    counts = {}
    if visitor_ids:
        count_rows = db.execute(
            select(FaceEmbedding.visitor_id, func.count(FaceEmbedding.embedding_id))
            .where(FaceEmbedding.visitor_id.in_(visitor_ids), FaceEmbedding.is_active.is_(True))
            .group_by(FaceEmbedding.visitor_id)
        ).all()
        counts = {r[0]: r[1] for r in count_rows}

    data = []
    for r in rows:
        d = VisitorResponse.model_validate(r)
        d.host_name = hosts.get(r.host_user_id)
        d.embeddings_count = counts.get(r.visitor_id, 0)
        data.append(d)

    return {"data": data, "meta": {"page": page, "limit": limit, "total": total}}


@router.post("", response_model=EnrollVisitorResult)
def enroll_visitor(
    full_name: str = Form(...),
    phone: str | None = Form(None),
    host_user_id: int = Form(...),
    valid_from: str | None = Form(None),
    valid_until: str = Form(...),
    images: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin", "staff")),
):
    # Parse dates
    try:
        until_dt = datetime.fromisoformat(valid_until.replace("Z", "+00:00"))
        from_dt = datetime.fromisoformat(valid_from.replace("Z", "+00:00")) if valid_from else datetime.now(timezone.utc)
        if until_dt.tzinfo is None or (valid_from and from_dt.tzinfo is None):
            raise ValueError
        until_dt = until_dt.astimezone(timezone.utc)
        from_dt = from_dt.astimezone(timezone.utc)
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Định dạng ngày giờ không hợp lệ (ISO 8601).")

    if until_dt <= from_dt:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Thời gian hết hạn phải sau thời gian bắt đầu.")

    host = db.get(User, host_user_id)
    if host is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy người bảo lãnh.")
    if not host.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, "Người bảo lãnh đã bị vô hiệu hóa.")
    if host.role not in {"resident", "staff"}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Chỉ cư dân hoặc nhân viên được bảo lãnh khách.")

    if not images:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cần ít nhất 1 ảnh khuôn mặt.")
    filenames = [image.filename or "unnamed" for image in images]
    evaluations = evaluate_images(
        filenames, [image.file.read() for image in images], [image.content_type for image in images]
    )
    valid = [item for item in evaluations if item.ok]
    rejected = [{"filename": item.filename, "reason": item.reason} for item in evaluations if not item.ok]
    if not valid:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không có ảnh nào hợp lệ để đăng ký.")

    saved_paths: list[str] = []
    try:
        visitor = Visitor(
            full_name=full_name, phone=phone, host_user_id=host_user_id,
            valid_from=from_dt, valid_until=until_dt, created_by=admin.admin_id,
        )
        db.add(visitor)
        db.flush()
        for item in valid:
            path = save_image(settings.media_root, visitor.visitor_id, item.ext, item.raw_bytes, "visitor")
            saved_paths.append(path)
            db.add(FaceEmbedding(visitor_id=visitor.visitor_id, embedding_vector=item.embedding.tolist(), source_image_path=path))
        db.commit()
    except Exception:
        db.rollback()
        remove_saved_images(settings.media_root, saved_paths)
        raise
    db.refresh(visitor)
    embedding_cache.reload(db)

    return EnrollVisitorResult(
        visitor_id=visitor.visitor_id,
        full_name=visitor.full_name,
        valid_until=visitor.valid_until,
        embeddings_created=len(valid),
        rejected_images=rejected,
    )


@router.delete("/{visitor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_visitor(
    visitor_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin", "staff")),
):
    visitor = db.get(Visitor, visitor_id)
    if not visitor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy khách.")
    
    visitor.is_active = False
    db.commit()
    embedding_cache.reload(db)
    return None
