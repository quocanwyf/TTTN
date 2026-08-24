"""WebSocket routes — luồng camera realtime chính, KHÔNG phải REST (xem
docs/07-RestApi.md "ĐỀ XUẤT API NÊN DÙNG WEBSOCKET"):

- `/ws/recognition/{camera_id}`: client (camera worker) gửi frame (binary JPEG),
  server chạy detect+embed+match (Giai đoạn 2) + 3 guard chống nhiễu (Giai đoạn 4,
  app/services/access_control.py) rồi trả kết quả + tự ghi AccessLog/UnknownLog.
- `/ws/dashboard/events`: server push {access.created, unknown.detected} cho toàn bộ
  Dashboard client đang mở (SEQ04/SEQ05 bước cuối).

Xác thực: JWT access token qua query param `?token=` (WebSocket không có header Bearer
tiện dụng từ trình duyệt) — cùng cơ chế decode với REST, tái dùng `decode_token`.
"""

import asyncio
import logging
from datetime import datetime, timezone

import cv2
import numpy as np
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_token
from app.models.admin import Admin
from app.models.camera import Camera
from app.services.access_control import (
    FrameAccumulator,
    is_unknown_loggable,
    log_unknown,
    save_unknown_crop,
    try_record_access_event,
)
from app.services.face_pipeline import detect_and_embed
from app.services.authorization import recognize_and_authorize
from app.services.matching import embedding_cache
from app.services.ws_manager import dashboard_manager
from app.services.anti_spoof import anti_spoof_detector
from app.services.notifications import telegram_notifier

logger = logging.getLogger("uvicorn.error")

router = APIRouter(tags=["Realtime WebSocket"])

# AC#8 — nếu không nhận được frame nào trong khoảng này, coi camera là mất kết nối
# (client vẫn có thể gửi lại sau đó, kết nối WS không bị đóng, chỉ đổi trạng thái).
FRAME_IDLE_TIMEOUT_SECONDS = 10.0


def _authenticate(token: str | None, db: Session) -> Admin | None:
    if not token:
        return None
    payload = decode_token(token)
    if payload is None or payload.get("type") != "access":
        return None
    admin = db.get(Admin, int(payload["sub"]))
    if admin is None or not admin.is_active or int(payload.get("ver", 0)) != admin.token_version:
        return None
    return admin


async def _reject(websocket: WebSocket, code: int, error_code: str, message: str) -> None:
    """Starlette gửi HTTP 403 trần (không kèm lý do) nếu close() được gọi TRƯỚC accept() —
    browser WebSocket API cũng không cho JS đọc status/reason của handshake bị từ chối.
    Nên accept() trước, gửi 1 JSON lỗi để client (Frontend) phân biệt được nguyên nhân
    (token sai -> điều hướng lại login; camera không tồn tại -> báo lỗi khác), rồi mới close."""
    await websocket.accept()
    await websocket.send_json({"event": "error", "code": error_code, "message": message})
    await websocket.close(code=code)


@router.websocket("/ws/dashboard/events")
async def ws_dashboard_events(
    websocket: WebSocket,
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _authenticate(token, db)
    if admin is None:
        await _reject(websocket, 4401, "UNAUTHORIZED", "Token không hợp lệ")
        return

    await dashboard_manager.connect(websocket)
    socket_id = id(websocket)
    logger.info("WS dashboard connected socket=%s active=%s", socket_id, dashboard_manager.connection_count)
    try:
        while True:
            await websocket.receive_text()  # giữ kết nối sống; không xử lý message từ client
    except WebSocketDisconnect:
        pass
    finally:
        dashboard_manager.disconnect(websocket)
        logger.info("WS dashboard disconnected socket=%s active=%s", socket_id, dashboard_manager.connection_count)


@router.websocket("/ws/recognition/{camera_id}")
async def ws_recognition(
    websocket: WebSocket,
    camera_id: int,
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _authenticate(token, db)
    if admin is None:
        await _reject(websocket, 4401, "UNAUTHORIZED", "Token không hợp lệ")
        return

    camera = db.get(Camera, camera_id)
    if camera is None:
        await _reject(websocket, 4404, "CAMERA_NOT_FOUND", "Không tìm thấy camera")
        return

    await websocket.accept()
    socket_id = id(websocket)
    logger.info("WS recognition connected socket=%s camera=%s", socket_id, camera_id)
    if embedding_cache.is_empty():
        embedding_cache.reload(db)

    camera.status = "ONLINE"
    camera.last_heartbeat = datetime.now(timezone.utc)
    db.commit()

    accumulator = FrameAccumulator()
    db_healthy = True

    async def mark_db_status(healthy: bool) -> None:
        """Chỉ broadcast khi trạng thái THAY ĐỔI (tránh spam mỗi frame lúc DB down kéo dài)."""
        nonlocal db_healthy
        if healthy == db_healthy:
            return
        db_healthy = healthy
        db.rollback()
        await dashboard_manager.broadcast(
            {"type": "db_status", "healthy": healthy, "camera_id": camera_id}
        )

    async def mark_camera_status(new_status: str) -> None:
        if camera.status == new_status:
            return
        camera.status = new_status
        try:
            db.commit()
        except OperationalError:
            db.rollback()
        await dashboard_manager.broadcast(
            {"type": "camera_status", "camera_id": camera_id, "status": new_status}
        )

    try:
        while True:
            try:
                raw = await asyncio.wait_for(websocket.receive_bytes(), timeout=FRAME_IDLE_TIMEOUT_SECONDS)
            except asyncio.TimeoutError:
                # AC#8 — mất kết nối webcam: không đóng WS (client có thể tự retry/backoff
                # phía trình duyệt), chỉ phản ánh trạng thái lỗi cho Dashboard biết.
                await mark_camera_status("ERROR")
                continue

            await mark_camera_status("ONLINE")

            frame = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                await websocket.send_json({"event": "invalid_frame"})
                continue

            faces = detect_and_embed(frame)
            now = datetime.now(timezone.utc)
            camera.last_heartbeat = now

            if not faces:
                accumulator.observe(None, None)
                await websocket.send_json({"event": "no_face"})
                try:
                    db.commit()
                    await mark_db_status(True)
                except OperationalError:
                    await mark_db_status(False)
                continue

            # Đơn giản hóa theo phạm vi đồ án: pipeline theo dõi 1 track/camera
            # (SM-02 mô tả 1 khuôn mặt/luồng) — chọn khuôn mặt có det_score cao nhất
            # nếu frame vô tình chứa nhiều mặt.
            face = max(faces, key=lambda f: f.det_score)
            liveness = anti_spoof_detector.assess(frame, face.bbox)
            scores = embedding_cache.score_all(face.embedding)
            max_similarity = max(scores.values(), default=None)
            decision = recognize_and_authorize(db, embedding_cache, face.embedding, now)
            bbox = [round(v, 1) for v in face.bbox]

            if decision.outcome == "UNKNOWN":
                accumulator.observe(None, None)
                await websocket.send_json(
                    {"event": "unknown", "det_score": face.det_score, "bbox": bbox, "max_similarity_score": max_similarity,
                     "liveness_score": liveness.score, "liveness_mode": liveness.mode if liveness.available else "disabled"}
                )

                try:
                    if is_unknown_loggable(db, camera_id, now):
                        image_path = save_unknown_crop(settings.media_root, frame, face.bbox)
                        unknown = log_unknown(db, camera_id, image_path, max_similarity, now)
                        await dashboard_manager.broadcast(
                            {
                                "type": "unknown",
                                "unknown_log_id": unknown.unknown_log_id,
                                "image_path": unknown.image_path,
                                "captured_at": unknown.captured_at.isoformat(),
                                "camera_id": camera_id,
                            }
                        )
                        telegram_notifier.enqueue(f"Unknown tại camera #{camera_id} lúc {unknown.captured_at.isoformat()}")
                    db.commit()
                    await mark_db_status(True)
                except OperationalError:
                    await mark_db_status(False)
                continue

            match = decision.match
            assert match is not None

            if liveness.available and liveness.mode == "enforce" and liveness.passed is False:
                accumulator.observe(None, None)
                await websocket.send_json({"event": "denied", "subject_type": match.subject_type,
                    "subject_id": match.subject_id, "full_name": decision.full_name,
                    "similarity": match.similarity, "reason": "SPOOF_SUSPECTED", "bbox": bbox,
                    "liveness_score": liveness.score, "liveness_mode": liveness.mode})
                continue

            if decision.outcome == "DENIED":
                accumulator.observe(None, None)
                await websocket.send_json(
                    {
                        "event": "denied",
                        "subject_type": match.subject_type,
                        "subject_id": match.subject_id,
                        "full_name": decision.full_name,
                        "similarity": match.similarity,
                        "cohort_z": match.cohort_z,
                        "reason": decision.reason,
                        "bbox": bbox,
                        "liveness_score": liveness.score,
                        "liveness_mode": liveness.mode if liveness.available else "disabled",
                    }
                )
                continue

            # B1 (Giai đoạn 6B): nạp cả embedding + tín hiệu chất lượng vào bộ tích luỹ.
            # Chất lượng = det_score × norm embedding thô — hai tín hiệu đã có sẵn, không
            # tốn thêm một phép tính suy luận nào (xem services/matching.py::fuse_embeddings).
            quality = face.det_score * face.embedding_norm
            confirmed = accumulator.observe(match.subject_type, match.subject_id, face.embedding, quality)

            if confirmed:
                # Quyết định cuối KHÔNG dùng riêng frame cuối nữa mà dùng vector hợp nhất
                # của cả chuỗi n-frame; nếu vector hợp nhất lại khớp sang người khác thì
                # tin theo nó, vì nó dựa trên nhiều bằng chứng hơn.
                fused = accumulator.consume_fused()
                if fused is not None:
                    fused_decision = recognize_and_authorize(db, embedding_cache, fused, now)
                    if fused_decision.outcome == "GRANTED" and fused_decision.match is not None:
                        decision = fused_decision
                        match = fused_decision.match
                    else:
                        # Hợp nhất xong lại rớt dưới ngưỡng -> chuỗi này thực chất mơ hồ,
                        # không ghi log (thà bỏ sót còn hơn ghi sai danh tính).
                        confirmed = False

            full_name = decision.full_name
            user_id = match.subject_id if match.subject_type == "user" else None
            visitor_id = match.subject_id if match.subject_type == "visitor" else None

            await websocket.send_json(
                {
                    "event": "match",
                    "subject_type": match.subject_type,
                    "subject_id": match.subject_id,
                    "full_name": full_name,
                    "similarity": match.similarity,
                    "cohort_z": match.cohort_z,
                    "confirmed": confirmed,
                    "bbox": bbox,
                    "liveness_score": liveness.score,
                    "liveness_mode": liveness.mode if liveness.available else "disabled",
                }
            )

            if confirmed:
                try:
                    log = try_record_access_event(db, user_id, visitor_id, camera_id, now)
                    await mark_db_status(True)
                    if log is not None:
                        await dashboard_manager.broadcast(
                            {
                                "type": "access",
                                "access_log_id": log.access_log_id,
                                "subject_type": match.subject_type,
                                "subject_id": match.subject_id,
                                "full_name": full_name,
                                "direction": log.direction,
                                "event_time": log.event_time.isoformat(),
                                "camera_id": camera_id,
                            }
                        )
                        telegram_notifier.enqueue(f"{full_name}: {log.direction} tại camera #{camera_id} lúc {log.event_time.isoformat()}")
                except OperationalError:
                    await mark_db_status(False)
    except WebSocketDisconnect:
        pass
    finally:
        try:
            camera.status = "OFFLINE"
            db.commit()
        except OperationalError:
            db.rollback()
        logger.info("WS recognition disconnected socket=%s camera=%s", socket_id, camera_id)
