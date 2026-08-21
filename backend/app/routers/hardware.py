import logging
import os
from datetime import datetime

import cv2
import numpy as np
from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.services.access_control import log_unknown, save_unknown_crop, try_record_access_event
from app.services.face_pipeline import detect_and_embed
from app.services.matching import embedding_cache
from app.models.user import User
from app.models.visitor import Visitor

router = APIRouter(tags=["Hardware Integration"])
logger = logging.getLogger(__name__)

def enhance_esp32_image(frame: np.ndarray) -> np.ndarray:
    """Áp dụng chuỗi thuật toán xử lý ảnh thiếu sáng và mờ của ESP32-CAM."""
    # 1. Khử nhiễu (Denoise) giữ cạnh
    denoised = cv2.bilateralFilter(frame, d=5, sigmaColor=25, sigmaSpace=25)
    
    # 2. Gamma Correction (Kéo sáng vùng tối)
    gamma = 0.5
    invGamma = 1.0 / gamma
    table = np.array([((i / 255.0) ** invGamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
    gamma_corrected = cv2.LUT(denoised, table)
    
    # 3. CLAHE (Tăng tương phản cục bộ)
    lab = cv2.cvtColor(gamma_corrected, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l_channel)
    clahe_img = cv2.cvtColor(cv2.merge((cl, a_channel, b_channel)), cv2.COLOR_LAB2BGR)
    
    # 4. Sharpening (Làm nét viền khuôn mặt)
    gaussian = cv2.GaussianBlur(clahe_img, (0, 0), 2.0)
    sharpened = cv2.addWeighted(clahe_img, 1.5, gaussian, -0.5, 0)
    
    return sharpened

@router.post("/upload")
async def hardware_upload(request: Request, db: Session = Depends(get_db)):
    """
    Endpoint chuẩn giao tiếp JSON cho firmware mới của ESP32-CAM.
    ESP32 gửi RAW body chứa ảnh JPEG (Content-Type: image/jpeg).
    """
    try:
        raw = await request.body()
        if not raw:
            logger.error("Body trống, ESP32 không gửi kèm ảnh.")
            return JSONResponse(status_code=400, content={"match": False, "reason": "empty_body"})

        frame = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            logger.error("Không decode được ảnh từ ESP32-CAM.")
            return JSONResponse(status_code=400, content={"match": False, "reason": "invalid_image"})

        # [NEW] Xử lý tăng cường ảnh thiếu sáng
        enhanced_frame = enhance_esp32_image(frame)

        # Lưu lại ảnh gốc và ảnh đã qua xử lý để test
        os.makedirs(settings.media_root, exist_ok=True)
        cv2.imwrite(os.path.join(settings.media_root, "latest_esp32_raw.jpg"), frame)
        cv2.imwrite(os.path.join(settings.media_root, "latest_esp32_enhanced.jpg"), enhanced_frame)

        # Chắc chắn cache embedding đã được tải
        if embedding_cache.is_empty():
            try:
                embedding_cache.reload(db)
            except Exception as e:
                logger.error(f"Lỗi khi nạp embedding cache: {e}")
                return JSONResponse(status_code=500, content={"match": False, "reason": "server_error"})

        faces = detect_and_embed(enhanced_frame)
        if not faces:
            logger.info("Không phát hiện khuôn mặt trong ảnh.")
            return JSONResponse(status_code=200, content={"match": False, "reason": "no_face_detected"})

        # Ưu tiên khuôn mặt có diện tích lớn nhất
        faces.sort(key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]), reverse=True)
        main_face = faces[0]

        match = embedding_cache.match(main_face.embedding)
        now = datetime.utcnow()
        camera_id = 1

        if match:
            is_authorized = False
            user_id = None
            visitor_id = None
            if match.subject_type == "user":
                user_id = match.subject_id
                user = db.get(User, user_id)
                if user is not None and user.is_active:
                    is_authorized = True
                else:
                    logger.warning(f"Từ chối truy cập: user_id={user_id} bị vô hiệu hóa.")
            elif match.subject_type == "visitor":
                visitor_id = match.subject_id
                visitor = db.get(Visitor, visitor_id)
                if visitor is not None and visitor.valid_from <= now <= visitor.valid_until:
                    is_authorized = True
                else:
                    logger.warning(f"Từ chối truy cập: visitor_id={visitor_id} hết hạn hoặc không hợp lệ.")

            if not is_authorized:
                return JSONResponse(
                    status_code=200,
                    content={
                        "match": False,
                        "reason": "suspended" if match.subject_type == "user" else "expired"
                    }
                )

            logger.info(f"Cấp quyền mở cửa cho {match.subject_type}_id={match.subject_id}")
            try_record_access_event(db, user_id, visitor_id, camera_id, now)
            return JSONResponse(
                status_code=200,
                content={
                    "match": True,
                    "subject_type": match.subject_type,
                    "subject_id": match.subject_id,
                    "action": "open"
                }
            )
        else:
            logger.warning("Người lạ - Từ chối truy cập.")
            image_path = save_unknown_crop(settings.media_root, frame, main_face.bbox)
            log_unknown(db, camera_id, image_path, None, now)
            return JSONResponse(
                status_code=200, 
                content={
                    "match": False,
                    "reason": "unknown_person"
                }
            )

    except Exception as e:
        logger.exception(f"Lỗi không xác định: {e}")
        return JSONResponse(status_code=500, content={"match": False, "reason": "internal_error"})
