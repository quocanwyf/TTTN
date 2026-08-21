from datetime import datetime
import os
import shutil
import uuid
from typing import Any

import cv2
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_roles
from app.models.admin import Admin
from app.models.face_embedding import FaceEmbedding
from app.models.user import User
from app.models.visitor import Visitor
from app.schemas.visitor import EnrollVisitorResult, VisitorCreateRequest, VisitorResponse, VisitorUpdateRequest
from app.services.face_pipeline import detect_and_embed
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
        now = datetime.utcnow()
        if is_active:
            query = query.where((Visitor.valid_from <= now) & (Visitor.valid_until >= now))
        else:
            query = query.where((Visitor.valid_from > now) | (Visitor.valid_until < now))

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
    request: Request,
    full_name: str = Form(...),
    phone: str | None = Form(None),
    host_user_id: int | None = Form(None),
    valid_from: str | None = Form(None),
    valid_until: str = Form(...),
    images: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin", "staff")),
):
    # Parse dates
    try:
        until_dt = datetime.fromisoformat(valid_until.replace("Z", "+00:00")).replace(tzinfo=None)
        from_dt = datetime.fromisoformat(valid_from.replace("Z", "+00:00")).replace(tzinfo=None) if valid_from else datetime.utcnow()
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Định dạng ngày giờ không hợp lệ (ISO 8601).")

    if until_dt <= from_dt:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Thời gian hết hạn phải sau thời gian bắt đầu.")

    if not images:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cần ít nhất 1 ảnh khuôn mặt.")

    visitor = Visitor(
        full_name=full_name,
        phone=phone,
        host_user_id=host_user_id,
        valid_from=from_dt,
        valid_until=until_dt,
        created_by=admin.admin_id,
    )
    db.add(visitor)
    db.commit()
    db.refresh(visitor)

    user_dir = os.path.join(settings.media_root, "faces", f"visitor_{visitor.visitor_id}")
    os.makedirs(user_dir, exist_ok=True)

    created_count = 0
    rejected = []

    for idx, file in enumerate(images):
        ext = os.path.splitext(file.filename or "")[1] or ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        filepath = os.path.join(user_dir, filename)
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        frame = cv2.imread(filepath)
        faces = detect_and_embed(frame) if frame is not None else []
        if not faces:
            os.remove(filepath)
            rejected.append({"filename": file.filename or str(idx), "reason": "Không tìm thấy khuôn mặt"})
            continue
        if len(faces) > 1:
            os.remove(filepath)
            rejected.append({"filename": file.filename or str(idx), "reason": "Có nhiều hơn 1 khuôn mặt"})
            continue

        face = faces[0]
        db.add(
            FaceEmbedding(
                visitor_id=visitor.visitor_id,
                embedding_vector=face.embedding.tolist(),
                source_image_path=f"faces/visitor_{visitor.visitor_id}/{filename}",
            )
        )
        created_count += 1

    if created_count == 0:
        db.delete(visitor)
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không có ảnh nào hợp lệ để đăng ký.")

    db.commit()
    embedding_cache.reload(db)

    return EnrollVisitorResult(
        visitor_id=visitor.visitor_id,
        full_name=visitor.full_name,
        valid_until=visitor.valid_until,
        embeddings_created=created_count,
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
    
    # We can hard delete or just set valid_until to past. Let's just set valid_until to now.
    visitor.valid_until = datetime.utcnow()
    db.commit()
    return None
