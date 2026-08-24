from pathlib import Path
from fastapi import APIRouter, Depends, status
from fastapi.responses import FileResponse

from app.core.config import settings
from app.core.deps import get_current_admin
from app.core.errors import ApiError
from app.models.admin import Admin

router = APIRouter(prefix="/media", tags=["Protected Media"])


@router.get("/{relative_path:path}")
def read_media(relative_path: str, admin: Admin = Depends(get_current_admin)):
    root = Path(settings.media_root).resolve()
    target = (root / relative_path).resolve()
    if root not in target.parents or not target.is_file():
        raise ApiError(status.HTTP_404_NOT_FOUND, "MEDIA_NOT_FOUND", "Không tìm thấy ảnh")
    return FileResponse(target)
