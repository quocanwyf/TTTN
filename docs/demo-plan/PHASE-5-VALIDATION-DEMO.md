# PHASE 5 — VALIDATION VÀ DEMO

## Mục tiêu phase

Pipeline chịu được vận hành thật, có rehearsal và video dự phòng.

## Session 5.1 — Test lỗi và độ bền

- [x] Start/stop monitoring nhiều lần.
- [x] Mất webcam và reconnect.
- [x] WebSocket mất rồi kết nối lại.
- [x] DB tắt/bật lại.
- [x] JWT hết hạn và refresh.
- [x] Restart backend.
- [x] User bị deactivate khi đang monitor.
- [x] Visitor hết hạn khi backend đang chạy.
- [x] Hai khuôn mặt trong cùng frame.
- [x] Unknown đứng lâu và hai unknown liên tiếp.
- [x] Ảnh tối, xa, nghiêng.
- [x] Chạy liên tục ít nhất 30 phút.

## Session 5.2 — Chuẩn bị dữ liệu demo

- [x] Enroll người trình diễn.
- [x] Enroll thêm 1-2 người đối chứng.
- [x] Tạo visitor còn hạn và visitor hết hạn.
- [x] Tạo invitation chưa dùng.
- [x] Chuẩn bị một người Unknown.
- [x] Dọn dữ liệu/log để màn hình dễ theo dõi.

## Session 5.3 — Rehearsal và phản biện

- [x] Chạy health -> login -> enrollment -> invitation -> visitor.
- [x] Demo user IN/OUT và không spam khi đứng yên.
- [x] Demo visitor hợp lệ/hết hạn.
- [x] Demo Unknown.
- [x] Demo manual correction, stats và Excel.
- [x] Quay video dự phòng.
- [x] Ghi lệnh khởi động theo từng terminal.
- [x] Chuẩn bị trả lời spoofing, FAR=0, direction desync, privacy, pretrained và ESP32.
- [x] Chỉ sau rehearsal mới cập nhật trạng thái trong báo cáo.

### Gate Phase 5 — `DEMO_READY`

- Toàn bộ tiêu chí trong `README.md` đạt.
- Không crash trong soak test.
- Có video và dữ liệu dự phòng.

## Kết quả

- **Trạng thái:** `DONE` — `DEMO_READY` ngày 2026-08-21.
- Soak ổn định: 1.801,58 giây, 341 frame, 57 health check, 6 kết nối
  WebSocket, 0 lỗi; report local `data/logs/phase5-soak-30m-stable.json`.
- Fault test DB: health chuyển `degraded/database=down`, sau `docker compose up
  -d --wait db` trở lại `ok`; recognition recovery 3/3 frame, 0 lỗi.
- Rehearsal API/WebSocket và dữ liệu thật: `data/logs/phase5-rehearsal.json`.
- Runbook: [`DEMO-RUNBOOK.md`](./DEMO-RUNBOOK.md).
- Video dự phòng: [`../../demo-artifacts/TTTN-demo-backup.mp4`](../../demo-artifacts/TTTN-demo-backup.mp4).
