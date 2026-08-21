"""Nhóm 3 — User Management / Enrollment (docs/07-RestApi.md mục 3). FR-01, FR-15."""

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin, require_roles
from app.core.errors import ApiError
from app.models.admin import Admin
from app.models.face_embedding import FaceEmbedding
from app.models.user import User
from app.schemas.user import UserUpdateRequest
from app.services.enrollment import evaluate_images, remove_saved_images, save_image
from app.services.matching import embedding_cache
from app.core.config import settings

router = APIRouter(prefix="/users", tags=["User Management"])

MIN_ENROLLMENT_IMAGES = 5
MAX_ENROLLMENT_IMAGES = 8


@router.get("")
def list_users(
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    query = select(User)
    if search:
        like = f"%{search}%"
        query = query.where(or_(User.full_name.ilike(like), User.user_code.ilike(like)))
    if is_active is not None:
        query = query.where(User.is_active == is_active)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(User.user_id).offset((page - 1) * limit).limit(limit)).all()

    return {
        "data": [
            {
                "user_id": u.user_id,
                "user_code": u.user_code,
                "full_name": u.full_name,
                "email": u.email,
                "role": u.role,
                "is_active": u.is_active,
            }
            for u in rows
        ],
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.get("/{user_id}")
def get_user(user_id: int, db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "Không tìm thấy người dùng")

    embeddings = db.scalars(select(FaceEmbedding).where(FaceEmbedding.user_id == user_id)).all()
    return {
        "user_id": user.user_id,
        "user_code": user.user_code,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "created_by": user.created_by,
        "created_at": user.created_at,
        "embeddings": [
            {
                "embedding_id": e.embedding_id,
                "source_image_path": e.source_image_path,
                "is_active": e.is_active,
                "created_at": e.created_at,
            }
            for e in embeddings
        ],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def enroll_user(
    user_code: str = Form(..., max_length=30),
    full_name: str = Form(..., max_length=100),
    email: str | None = Form(default=None, max_length=100),
    role: str = Form(default="resident", pattern="^(resident|staff|contractor)$"),
    images: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    if not (MIN_ENROLLMENT_IMAGES <= len(images) <= MAX_ENROLLMENT_IMAGES):
        raise ApiError(
            status.HTTP_400_BAD_REQUEST,
            "VALIDATION_ERROR",
            f"Cần {MIN_ENROLLMENT_IMAGES}-{MAX_ENROLLMENT_IMAGES} ảnh",
            [{"field": "images", "issue": f"received {len(images)} files"}],
        )
    if db.query(User).filter(User.user_code == user_code).first() is not None:
        raise ApiError(status.HTTP_409_CONFLICT, "DUPLICATE_USER_CODE", "Mã số đã tồn tại")
    if email and db.query(User).filter(User.email == email).first() is not None:
        raise ApiError(status.HTTP_409_CONFLICT, "DUPLICATE_EMAIL", "Email đã tồn tại")

    filenames = [img.filename or "unnamed" for img in images]
    contents = [img.file.read() for img in images]
    evaluations = evaluate_images(filenames, contents, [img.content_type for img in images])

    valid = [e for e in evaluations if e.ok]
    rejected = [{"filename": e.filename, "reason": e.reason} for e in evaluations if not e.ok]

    if len(valid) < MIN_ENROLLMENT_IMAGES:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "INSUFFICIENT_VALID_IMAGES",
            f"Không đủ ảnh hợp lệ để đăng ký (cần tối thiểu {MIN_ENROLLMENT_IMAGES} ảnh detect được khuôn mặt)",
            [{"field": "images", "issue": f"only {len(valid)}/{len(images)} images passed face detection"}],
        )

    saved_paths: list[str] = []
    try:
        user = User(user_code=user_code, full_name=full_name, email=email, role=role, created_by=admin.admin_id)
        db.add(user)
        db.flush()
        for item in valid:
            rel_path = save_image(settings.media_root, user.user_id, item.ext, item.raw_bytes)
            saved_paths.append(rel_path)
            db.add(FaceEmbedding(user_id=user.user_id, embedding_vector=item.embedding.tolist(), source_image_path=rel_path))
        db.commit()
    except Exception:
        db.rollback()
        remove_saved_images(settings.media_root, saved_paths)
        raise
    db.refresh(user)
    embedding_cache.reload(db)

    return {
        "user_id": user.user_id,
        "user_code": user.user_code,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "embeddings_created": len(valid),
        "rejected_images": rejected,
    }


@router.patch("/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "Không tìm thấy người dùng")
    if not user.is_active:
        raise ApiError(
            status.HTTP_409_CONFLICT, "USER_INACTIVE", "Không thể cập nhật người dùng đã bị vô hiệu hóa"
        )
    if payload.email and db.query(User).filter(User.email == payload.email, User.user_id != user_id).first():
        raise ApiError(status.HTTP_409_CONFLICT, "DUPLICATE_EMAIL", "Email đã tồn tại")

    # Chỉ super_admin được đổi role
    if payload.role is not None and admin.role != "super_admin":
        raise ApiError(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "Chỉ Super Admin được thay đổi vai trò người dùng")

    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.email is not None:
        user.email = payload.email
    if payload.role is not None:
        user.role = payload.role

    db.commit()
    db.refresh(user)

    return {
        "user_id": user.user_id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "updated_at": user.updated_at,
    }


@router.post("/{user_id}/embeddings", status_code=status.HTTP_201_CREATED)
def add_embeddings(
    user_id: int,
    images: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "Không tìm thấy người dùng")
    if not (1 <= len(images) <= MAX_ENROLLMENT_IMAGES):
        raise ApiError(
            status.HTTP_400_BAD_REQUEST,
            "VALIDATION_ERROR",
            f"Cần 1-{MAX_ENROLLMENT_IMAGES} ảnh",
            [{"field": "images", "issue": f"received {len(images)} files"}],
        )

    filenames = [img.filename or "unnamed" for img in images]
    contents = [img.file.read() for img in images]
    evaluations = evaluate_images(filenames, contents, [img.content_type for img in images])

    valid = [e for e in evaluations if e.ok]
    rejected = [{"filename": e.filename, "reason": e.reason} for e in evaluations if not e.ok]

    if len(valid) == 0:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_ENTITY, "NO_FACE_DETECTED", "Không phát hiện khuôn mặt trong ảnh tải lên"
        )

    saved_paths: list[str] = []
    try:
        for item in valid:
            rel_path = save_image(settings.media_root, user_id, item.ext, item.raw_bytes)
            saved_paths.append(rel_path)
            db.add(FaceEmbedding(user_id=user_id, embedding_vector=item.embedding.tolist(), source_image_path=rel_path))
        db.commit()
    except Exception:
        db.rollback()
        remove_saved_images(settings.media_root, saved_paths)
        raise
    embedding_cache.reload(db)

    return {"embeddings_created": len(valid), "rejected_images": rejected}


@router.delete("/{user_id}/embeddings/{embedding_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_embedding(
    user_id: int,
    embedding_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    embedding = db.get(FaceEmbedding, embedding_id)
    if embedding is None or embedding.user_id != user_id:
        raise ApiError(status.HTTP_404_NOT_FOUND, "EMBEDDING_NOT_FOUND", "Không tìm thấy embedding")

    active_count = db.scalar(
        select(func.count())
        .select_from(FaceEmbedding)
        .where(FaceEmbedding.user_id == user_id, FaceEmbedding.is_active.is_(True))
    )
    if embedding.is_active and active_count <= 1:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "LAST_EMBEDDING",
            "Không thể xóa embedding cuối cùng của người dùng",
        )

    db.delete(embedding)
    db.commit()
    embedding_cache.reload(db)
    return None


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def soft_delete_user(user_id: int, db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "Không tìm thấy người dùng")
    if not user.is_active:
        raise ApiError(status.HTTP_409_CONFLICT, "ALREADY_INACTIVE", "Người dùng đã ở trạng thái vô hiệu hóa")

    user.is_active = False
    db.commit()
    embedding_cache.reload(db)
    return None


@router.post("/{user_id}/restore")
def restore_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin")),
):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "Không tìm thấy người dùng")
    if user.is_active:
        raise ApiError(
            status.HTTP_409_CONFLICT, "NOT_INACTIVE", "Người dùng hiện không ở trạng thái bị vô hiệu hóa"
        )

    user.is_active = True
    db.commit()
    db.refresh(user)
    embedding_cache.reload(db)

    return {"user_id": user.user_id, "is_active": user.is_active, "updated_at": user.updated_at}
