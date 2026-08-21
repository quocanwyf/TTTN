"""Unit test cho 3 guard chống nhiễu (docs/05-StateMachine.md SM-01/SM-02/SM-03) —
chỉ test phần logic thuần (không đụng DB thật, khớp AC#4 "test case minh chứng cho
cả 3 guard"). Phần ghi AccessLog/UnknownLog thật (có DB) verify thủ công qua script
chạy trên Postgres đang sống, theo đúng quy ước Giai đoạn 3 (xem docs/08-ExecutionPlan.md)."""

from datetime import datetime, timedelta, timezone

from app.routers.access_logs import _to_utc
from app.services.access_control import FrameAccumulator, PresenceTracker, _cooldown_ok, next_access_direction


# ---------------------------------------------------------------------------
# Guard 1 — n-frame (FrameAccumulator, SM-02 T4a/T4b/T5)
# ---------------------------------------------------------------------------

def test_frame_accumulator_confirms_exactly_on_third_consecutive_frame():
    """Sửa off-by-one theo mentor review: frame thứ 3 liên tiếp phải CONFIRMED ngay,
    không phải đợi tới frame thứ 4."""
    acc = FrameAccumulator()
    assert acc.observe(subject_type="user", subject_id=10) is False  # frame 1
    assert acc.observe(subject_type="user", subject_id=10) is False  # frame 2
    assert acc.observe(subject_type="user", subject_id=10) is True  # frame 3 -> CONFIRMED


def test_frame_accumulator_resets_counter_on_identity_change():
    """T5: danh tính thay đổi giữa chừng -> reset bộ đếm về 1, không cộng dồn."""
    acc = FrameAccumulator()
    assert acc.observe(subject_type="user", subject_id=10) is False
    assert acc.observe(subject_type="user", subject_id=11) is False  # đổi danh tính -> count reset = 1
    assert acc.observe(subject_type="user", subject_id=11) is False  # count = 2
    assert acc.observe(subject_type="user", subject_id=11) is True  # count = 3 -> CONFIRMED


def test_frame_accumulator_resets_on_unknown():
    """Unknown reset bộ đếm — không tích lũy qua khoảng Unknown xen giữa."""
    acc = FrameAccumulator()
    assert acc.observe(subject_type="user", subject_id=10) is False
    assert acc.observe(subject_type=None, subject_id=None) is False
    assert acc.observe(subject_type="user", subject_id=10) is False  # phải đếm lại từ đầu, chưa CONFIRMED
    assert acc.observe(subject_type="user", subject_id=10) is False
    assert acc.observe(subject_type="user", subject_id=10) is True


def test_frame_accumulator_confirms_visitor_independently_from_user():
    acc = FrameAccumulator()
    assert acc.observe(subject_type="user", subject_id=10) is False
    assert acc.observe(subject_type="visitor", subject_id=10) is False
    assert acc.observe(subject_type="visitor", subject_id=10) is False
    assert acc.observe(subject_type="visitor", subject_id=10) is True


def test_frame_accumulator_requires_fresh_3_frames_after_each_confirm():
    """Sau khi CONFIRMED (Action: reset frame_count=0), phải đủ 3 frame MỚI mới
    CONFIRMED lần tiếp theo — không tự động re-fire ở các frame giữ nguyên danh tính."""
    acc = FrameAccumulator()
    assert acc.observe(subject_type="user", subject_id=10) is False
    assert acc.observe(subject_type="user", subject_id=10) is False
    assert acc.observe(subject_type="user", subject_id=10) is True  # confirm #1
    assert acc.observe(subject_type="user", subject_id=10) is False
    assert acc.observe(subject_type="user", subject_id=10) is False
    assert acc.observe(subject_type="user", subject_id=10) is True  # confirm #2


# ---------------------------------------------------------------------------
# Guard 2 — presence tracking / T_absence (PresenceTracker, SM-01)
# ---------------------------------------------------------------------------

def test_presence_tracker_new_key_is_new_session():
    tracker = PresenceTracker()
    now = datetime(2026, 7, 24, 8, 0, 0)
    assert tracker.is_new_track_session(("access", 1), now, t_absence_seconds=4.0) is True


def test_presence_tracker_stays_new_until_marked_logged():
    """Guard chỉ 'đóng' lại sau khi caller thực sự ghi log (mark_logged) — gọi kiểm tra
    nhiều lần liên tiếp mà chưa ghi log không tự động chặn (tránh silent-drop nếu caller
    kiểm tra trước rồi mới quyết định ghi)."""
    tracker = PresenceTracker()
    now = datetime(2026, 7, 24, 8, 0, 0)
    key = ("access", 1)
    assert tracker.is_new_track_session(key, now, t_absence_seconds=4.0) is True
    assert tracker.is_new_track_session(key, now, t_absence_seconds=4.0) is True


def test_presence_tracker_blocks_same_track_after_logged():
    """Đứng yên liên tục (gap < T_absence) sau khi đã ghi log 1 lần trong track hiện tại
    -> guard phải chặn, không ghi trùng."""
    tracker = PresenceTracker()
    key = ("access", 1)
    t0 = datetime(2026, 7, 24, 8, 0, 0)
    assert tracker.is_new_track_session(key, t0, t_absence_seconds=4.0) is True
    tracker.mark_logged(key)

    t1 = t0 + timedelta(seconds=1)  # vẫn trong khung hình, gap < T_absence
    assert tracker.is_new_track_session(key, t1, t_absence_seconds=4.0) is False


def test_presence_tracker_allows_new_session_after_absence_gap():
    """Vắng mặt liên tục >= T_absence rồi quay lại -> track mới, guard mở lại."""
    tracker = PresenceTracker()
    key = ("access", 1)
    t0 = datetime(2026, 7, 24, 8, 0, 0)
    tracker.is_new_track_session(key, t0, t_absence_seconds=4.0)
    tracker.mark_logged(key)

    t1 = t0 + timedelta(seconds=5)  # gap >= T_absence (4s)
    assert tracker.is_new_track_session(key, t1, t_absence_seconds=4.0) is True


def test_presence_tracker_keys_are_independent():
    """2 user_id (hoặc camera_id) khác nhau không ảnh hưởng lẫn nhau."""
    tracker = PresenceTracker()
    t0 = datetime(2026, 7, 24, 8, 0, 0)
    tracker.is_new_track_session(("access", 1), t0, t_absence_seconds=4.0)
    tracker.mark_logged(("access", 1))

    assert tracker.is_new_track_session(("access", 2), t0, t_absence_seconds=4.0) is True


def test_presence_tracker_separates_same_subject_by_camera():
    tracker = PresenceTracker()
    t0 = datetime(2026, 7, 24, 8, 0, 0)
    tracker.is_new_track_session(("access", 1, "user_7"), t0, 4.0)
    tracker.mark_logged(("access", 1, "user_7"))
    assert tracker.is_new_track_session(("access", 2, "user_7"), t0, 4.0) is True


# ---------------------------------------------------------------------------
# Guard 3 — cooldown (so với sự kiện đã persist gần nhất)
# ---------------------------------------------------------------------------

def test_cooldown_ok_when_no_previous_event():
    now = datetime(2026, 7, 24, 8, 0, 0)
    assert _cooldown_ok(now, None, cooldown_seconds=300) is True


def test_cooldown_blocks_within_window():
    now = datetime(2026, 7, 24, 8, 4, 0)
    last = datetime(2026, 7, 24, 8, 0, 0)  # 4 phút trước, cooldown 5 phút
    assert _cooldown_ok(now, last, cooldown_seconds=300) is False


def test_cooldown_allows_after_window():
    now = datetime(2026, 7, 24, 8, 5, 0)
    last = datetime(2026, 7, 24, 8, 0, 0)  # đúng 5 phút
    assert _cooldown_ok(now, last, cooldown_seconds=300) is True


def test_manual_correction_controls_next_auto_direction():
    manual_in = type("Log", (), {"direction": "IN", "source": "MANUAL"})()
    manual_out = type("Log", (), {"direction": "OUT", "source": "MANUAL"})()
    assert next_access_direction(manual_in) == "OUT"
    assert next_access_direction(manual_out) == "IN"


def test_manual_correction_time_is_always_aware_utc():
    naive = datetime(2026, 8, 21, 8, 0, 0)
    vietnam = timezone(timedelta(hours=7))
    assert _to_utc(naive).tzinfo == timezone.utc
    assert _to_utc(datetime(2026, 8, 21, 15, 0, 0, tzinfo=vietnam)) == datetime(
        2026, 8, 21, 8, 0, 0, tzinfo=timezone.utc
    )
