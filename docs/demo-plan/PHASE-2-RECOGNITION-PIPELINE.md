# PHASE 2 — RECOGNITION PIPELINE

## Mục tiêu phase

Chạy hoàn chỉnh webcam: detect -> match -> authorization -> guards -> AccessLog/UnknownLog.

## Session 2.1 — Matching và authorization

- [x] Chuẩn hóa `MatchResult(subject_type, subject_id, similarity, cohort_z)`.
- [x] Tách similarity khỏi quyền truy cập hiện tại.
- [x] User active được phép; user inactive bị từ chối.
- [x] Visitor chỉ được phép khi còn hạn và host active.
- [x] Subject bị từ chối không được biến thành Unknown.
- [x] Visitor hết hạn điểm cao không được che mất user active hợp lệ.
- [x] Test candidate ranking và eligibility.

## Session 2.2 — WebSocket webcam

- [x] Backend fail-fast nếu model load lỗi.
- [x] Cache load khi startup và reload đúng lúc.
- [x] WebSocket yêu cầu JWT.
- [x] Decode frame và xử lý frame lỗi.
- [x] Frontend/backend thống nhất `subject_type/subject_id`.
- [x] Reconnect không sinh socket/timer trùng.

## Session 2.3 — Ba guard và AccessLog

- [x] 3 frame liên tiếp cùng subject.
- [x] Fused embedding được match lại trước khi xác nhận.
- [x] Presence key rõ theo camera + subject.
- [x] Cooldown đọc SystemConfig.
- [x] Direction đảo từ sự kiện gần nhất.
- [x] User và visitor đều ghi AccessLog đúng constraint.
- [x] Manual correction ảnh hưởng đúng sự kiện kế tiếp.

## Session 2.4 — Unknown

- [x] Chỉ ghi Unknown khi không có subject hợp lệ vượt threshold.
- [x] Reset accumulator khi unknown/no-face.
- [x] Presence + cooldown theo camera.
- [x] Lưu crop và `max_similarity_score`.
- [x] Broadcast realtime.
- [x] Retention xóa record và file.

### Cấu hình demo

- Required frames: `3`.
- T-absence: `3-4 giây`.
- Cooldown demo: `10-15 giây`.
- Cooldown nghiệp vụ mặc định: `5 phút`.

### Gate Phase 2

- User active -> IN rồi OUT.
- Đứng yên không spam log.
- Visitor còn hạn -> AccessLog visitor.
- Visitor hết hạn/host inactive -> DENIED.
- Người lạ -> đúng một UnknownLog mỗi track.
