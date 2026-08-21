# PHASE 2 — RECOGNITION PIPELINE

## Mục tiêu phase

Chạy hoàn chỉnh webcam: detect -> match -> authorization -> guards -> AccessLog/UnknownLog.

## Session 2.1 — Matching và authorization

- [ ] Chuẩn hóa `MatchResult(subject_type, subject_id, similarity, cohort_z)`.
- [ ] Tách similarity khỏi quyền truy cập hiện tại.
- [ ] User active được phép; user inactive bị từ chối.
- [ ] Visitor chỉ được phép khi còn hạn và host active.
- [ ] Subject bị từ chối không được biến thành Unknown.
- [ ] Visitor hết hạn điểm cao không được che mất user active hợp lệ.
- [ ] Test candidate ranking và eligibility.

## Session 2.2 — WebSocket webcam

- [ ] Backend fail-fast nếu model load lỗi.
- [ ] Cache load khi startup và reload đúng lúc.
- [ ] WebSocket yêu cầu JWT.
- [ ] Decode frame và xử lý frame lỗi.
- [ ] Frontend/backend thống nhất `subject_type/subject_id`.
- [ ] Reconnect không sinh socket/timer trùng.

## Session 2.3 — Ba guard và AccessLog

- [ ] 3 frame liên tiếp cùng subject.
- [ ] Fused embedding được match lại trước khi xác nhận.
- [ ] Presence key rõ theo camera + subject.
- [ ] Cooldown đọc SystemConfig.
- [ ] Direction đảo từ sự kiện gần nhất.
- [ ] User và visitor đều ghi AccessLog đúng constraint.
- [ ] Manual correction ảnh hưởng đúng sự kiện kế tiếp.

## Session 2.4 — Unknown

- [ ] Chỉ ghi Unknown khi không có subject hợp lệ vượt threshold.
- [ ] Reset accumulator khi unknown/no-face.
- [ ] Presence + cooldown theo camera.
- [ ] Lưu crop và `max_similarity_score`.
- [ ] Broadcast realtime.
- [ ] Retention xóa record và file.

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

