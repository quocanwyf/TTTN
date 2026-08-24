"""Giai đoạn 4 — trái tim nghiệp vụ: SM-01 (AccessLog) + SM-03 (Unknown/BR-12).

3 lớp bảo vệ chống nhiễu (docs/05-StateMachine.md):
1. n-frame (FrameAccumulator) — chống nhận nhầm tức thời, sống trong scope 1 kết nối
   WebSocket camera (ephemeral, không global).
2. Presence tracking (PresenceTracker.is_new_track_session) — chống ghi trùng khi
   user đứng yên liên tục trong khung hình (đã vắng mặt >= T_absence mới tính là
   "track mới"). Cũng global in-memory (ephemeral, reset khi restart server).
3. Cooldown — so với sự kiện ĐÃ PERSIST gần nhất trong DB (AccessLog.event_time /
   UnknownLog.captured_at), không phải in-memory, khớp đúng sequence diagram SEQ04/SEQ05.

direction đảo chiều + AccessLog immutable-INSERT-only theo BR-4.
"""

import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Hashable

import cv2
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.access_log import AccessLog
from app.models.system_config import SystemConfig
from app.models.unknown_log import UnknownLog
from app.services.matching import fuse_embeddings, quality_weights

DEFAULT_T_ABSENCE_SECONDS = 4.0
DEFAULT_COOLDOWN_MINUTES = 5.0
DEFAULT_UNKNOWN_COOLDOWN_SECONDS = 60.0


def _config_float(db: Session, key: str, default: float) -> float:
    row = db.get(SystemConfig, key)
    return float(row.config_value) if row is not None else default


def _cooldown_ok(now: datetime, last_event_time: datetime | None, cooldown_seconds: float) -> bool:
    if last_event_time is None:
        return True
    return (now - last_event_time).total_seconds() >= cooldown_seconds


class PresenceTracker:
    """Theo dõi 'track session' cho 1 key bất kỳ (user_id cho AccessLog, camera_id cho
    Unknown). Guard 2 (presence): 1 lần xuất hiện chỉ được coi là 'track mới' nếu đã
    vắng mặt liên tục >= T_absence kể từ lần thấy gần nhất — nếu chưa từng ghi log
    trong track hiện tại thì is_new_track_session vẫn True cho tới khi mark_logged().
    """

    def __init__(self) -> None:
        self._last_seen: dict[Hashable, datetime] = {}
        self._logged_this_session: dict[Hashable, bool] = {}

    def is_new_track_session(self, key: Hashable, now: datetime, t_absence_seconds: float) -> bool:
        last = self._last_seen.get(key)
        gap_exceeded = last is None or (now - last).total_seconds() >= t_absence_seconds
        self._last_seen[key] = now
        if gap_exceeded:
            self._logged_this_session[key] = False
        return not self._logged_this_session.get(key, False)

    def mark_logged(self, key: Hashable) -> None:
        self._logged_this_session[key] = True


presence_tracker = PresenceTracker()


@dataclass
class FrameAccumulator:
    """Guard 1 (n-frame, SM-02 T4a/T4b) — sống trong scope 1 kết nối WebSocket/camera.

    Quy ước đã sửa off-by-one theo mentor review: tăng counter TRƯỚC khi so sánh,
    nên frame match thứ 3 liên tiếp CONFIRMED ngay tại frame đó (không phải frame 4).

    CẢI TIẾN B1 (Giai đoạn 6B, docs/09-DinhHuongGVHD.md §3.B): ngoài việc ĐẾM, bộ tích luỹ
    còn GIỮ LẠI embedding + tín hiệu chất lượng của từng frame trong chuỗi. Trước đây 2
    frame đầu chỉ dùng để bỏ phiếu rồi vector bị vứt đi, quyết định cuối chỉ dựa vào frame
    thứ 3 — tức là bỏ phí 2/3 lượng thông tin đã tính toán xong. Nay khi CONFIRMED, gọi
    `fused_embedding()` để lấy vector hợp nhất có trọng số chất lượng của cả chuỗi.
    """

    required: int = 3
    last_subject: str | None = field(default=None)
    count: int = field(default=0)
    # Bộ đệm B1 — song song với `count`, reset cùng lúc với count để luôn chỉ chứa đúng
    # các frame LIÊN TIẾP của chuỗi hiện tại.
    embeddings: list[np.ndarray] = field(default_factory=list)
    qualities: list[float] = field(default_factory=list)

    def observe(
        self,
        subject_type: str | None,
        subject_id: int | None,
        embedding: np.ndarray | None = None,
        quality: float | None = None,
    ) -> bool:
        """Trả về True nếu frame này vừa đạt CONFIRMED (n-frame liên tiếp cùng danh tính).

        `embedding`/`quality` là tuỳ chọn để các test guard thuần logic (Giai đoạn 4) và
        các luồng không cần B1 vẫn gọi được với đúng chữ ký cũ.
        """
        if subject_type is None or subject_id is None:
            self.last_subject = None
            self.count = 0
            self._clear_buffer()
            return False
        
        current_subject = f"{subject_type}_{subject_id}"
        if current_subject == self.last_subject:
            self.count += 1
        else:
            self.last_subject = current_subject
            self.count = 1
            self._clear_buffer()

        if embedding is not None:
            self.embeddings.append(np.asarray(embedding, dtype=np.float32))
            self.qualities.append(float(quality) if quality is not None else 1.0)

        if self.count >= self.required:
            self.count = 0
            return True
        return False

    def _clear_buffer(self) -> None:
        self.embeddings = []
        self.qualities = []

    def fused_embedding(self) -> np.ndarray | None:
        """B1 — vector đại diện cho cả chuỗi frame vừa CONFIRMED (None nếu không có
        embedding nào được nạp, tức luồng gọi theo chữ ký cũ)."""
        if not self.embeddings:
            return None
        return fuse_embeddings(self.embeddings, quality_weights(self.qualities))

    def consume_fused(self) -> np.ndarray | None:
        """Lấy vector hợp nhất RỒI dọn bộ đệm — dùng ngay sau khi observe() trả True để
        chuỗi frame tiếp theo bắt đầu đếm lại từ đầu, đúng ngữ nghĩa cũ của `count = 0`."""
        fused = self.fused_embedding()
        self._clear_buffer()
        return fused


def get_last_access_log(db: Session, user_id: int | None = None, visitor_id: int | None = None) -> AccessLog | None:
    query = select(AccessLog)
    if user_id is not None:
        query = query.where(AccessLog.user_id == user_id)
    elif visitor_id is not None:
        query = query.where(AccessLog.visitor_id == visitor_id)
    else:
        return None
    return db.scalars(query.order_by(AccessLog.event_time.desc()).limit(1)).first()


def next_access_direction(last: AccessLog | None) -> str:
    """Manual correction là một event thật, nên event AUTO kế tiếp tiếp tục từ nó."""
    return "OUT" if (last is not None and last.direction == "IN") else "IN"


def is_access_loggable(
    db: Session, user_id: int | None, visitor_id: int | None, camera_id: int | None, now: datetime
) -> bool:
    """Guard 2 + Guard 3 cho AccessLog (Guard 1 đã được kiểm ở FrameAccumulator trước khi gọi hàm này)."""
    t_absence = _config_float(db, "t_absence_seconds", DEFAULT_T_ABSENCE_SECONDS)
    subject_key = f"user_{user_id}" if user_id else f"visitor_{visitor_id}"
    track_key = ("access", camera_id, subject_key)
    if not presence_tracker.is_new_track_session(track_key, now, t_absence):
        return False
    cooldown_seconds = _config_float(db, "cooldown_minutes", DEFAULT_COOLDOWN_MINUTES) * 60
    last = get_last_access_log(db, user_id, visitor_id)
    return _cooldown_ok(now, last.event_time if last else None, cooldown_seconds)


def log_access_event(db: Session, user_id: int | None, visitor_id: int | None, camera_id: int | None, now: datetime) -> AccessLog:
    """INSERT trực tiếp — gọi sau khi is_access_loggable() đã trả True. direction đảo
    chiều so với sự kiện gần nhất của subject (mặc định IN nếu chưa có sự kiện nào)."""
    last = get_last_access_log(db, user_id, visitor_id)
    next_direction = next_access_direction(last)

    log = AccessLog(user_id=user_id, visitor_id=visitor_id, event_time=now, direction=next_direction, camera_id=camera_id, source="AUTO")
    db.add(log)
    db.commit()
    db.refresh(log)
    subject_key = f"user_{user_id}" if user_id else f"visitor_{visitor_id}"
    track_key = ("access", camera_id, subject_key)
    presence_tracker.mark_logged(track_key)
    return log


def try_record_access_event(db: Session, user_id: int | None, visitor_id: int | None, camera_id: int | None, now: datetime | None = None) -> AccessLog | None:
    """Tiện ích gộp check+insert cho luồng camera tự động (source=AUTO)."""
    now = now or datetime.now(timezone.utc)
    if not is_access_loggable(db, user_id, visitor_id, camera_id, now):
        return None
    return log_access_event(db, user_id, visitor_id, camera_id, now)


def is_unknown_loggable(db: Session, camera_id: int, now: datetime) -> bool:
    """BR-12: 1 log/track (Guard 2 kiểu presence, key theo camera vì Unknown không có
    danh tính để track riêng) + cooldown 60s/camera (Guard 3, so với UnknownLog persist)."""
    t_absence = _config_float(db, "t_absence_seconds", DEFAULT_T_ABSENCE_SECONDS)
    if not presence_tracker.is_new_track_session(("unknown", camera_id), now, t_absence):
        return False
    cooldown_seconds = _config_float(db, "unknown_cooldown_seconds", DEFAULT_UNKNOWN_COOLDOWN_SECONDS)
    last = db.scalars(
        select(UnknownLog).where(UnknownLog.camera_id == camera_id).order_by(UnknownLog.captured_at.desc()).limit(1)
    ).first()
    return _cooldown_ok(now, last.captured_at if last else None, cooldown_seconds)


def log_unknown(
    db: Session, camera_id: int, image_path: str, max_similarity_score: float | None, now: datetime
) -> UnknownLog:
    """INSERT trực tiếp — gọi sau khi is_unknown_loggable() đã trả True."""
    log = UnknownLog(
        image_path=image_path, captured_at=now, camera_id=camera_id, max_similarity_score=max_similarity_score
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    presence_tracker.mark_logged(("unknown", camera_id))
    return log


def save_unknown_crop(media_root: str, frame: np.ndarray, bbox: tuple[float, float, float, float]) -> str:
    """Crop khuôn mặt từ frame gốc + lưu vào storage (docs/05-StateMachine.md SM-03:
    `/unknown_logs/YYYYMMDD/`). Trả về đường dẫn tương đối (image_path)."""
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = (int(v) for v in bbox)
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w, x2), min(h, y2)
    crop = frame[y1:y2, x1:x2]

    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    rel_dir = os.path.join("unknown_logs", today)
    abs_dir = os.path.join(media_root, rel_dir)
    os.makedirs(abs_dir, exist_ok=True)

    filename = f"{uuid.uuid4().hex}.jpg"
    cv2.imwrite(os.path.join(abs_dir, filename), crop)
    return f"unknown_logs/{today}/{filename}"
