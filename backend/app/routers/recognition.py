"""Nhóm 9 — Recognition Pipeline hỗ trợ (docs/07-RestApi.md mục 9).

Luồng camera realtime chính dùng WebSocket (/ws/recognition/{camera_id}), không phải REST —
xem docs/07-RestApi.md phần "ĐỀ XUẤT API NÊN DÙNG WEBSOCKET" (triển khai ở Giai đoạn 4).
Endpoint dưới đây chỉ phục vụ test/debug ảnh tĩnh qua pipeline detect+align+embed+match,
triển khai ở Giai đoạn 2 (Pipeline core).
"""

import cv2
import numpy as np
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.admin import Admin
from app.services.face_pipeline import detect_and_embed
from app.services.authorization import recognize_and_authorize
from app.services.matching import embedding_cache

router = APIRouter(prefix="/recognition", tags=["Recognition Pipeline"])


@router.post("/test")
async def test_recognition(file: UploadFile = File(...), db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """Upload 1 ảnh tĩnh -> chạy detect + align + embed + match — phục vụ demo/debug,
    KHÔNG dùng cho luồng camera thời gian thực (luồng đó dùng WebSocket)."""
    raw = await file.read()
    frame = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không đọc được ảnh, kiểm tra định dạng file")

    if embedding_cache.is_empty():
        embedding_cache.reload(db)

    faces = detect_and_embed(frame)
    results = []
    for face in faces:
        decision = recognize_and_authorize(db, embedding_cache, face.embedding, datetime.now(timezone.utc))
        match = decision.match
        results.append(
            {
                "bbox": face.bbox,
                "det_score": face.det_score,
                "match": {
                    "subject_type": match.subject_type,
                    "subject_id": match.subject_id,
                    "similarity": match.similarity,
                    "cohort_z": match.cohort_z,
                } if match else None,
                "outcome": decision.outcome,
                "reason": decision.reason,
            }
        )
    return {"num_faces": len(faces), "faces": results}
