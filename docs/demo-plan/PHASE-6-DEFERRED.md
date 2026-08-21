# PHASE 6 — CÁC HẠNG MỤC CHỦ ĐỘNG HOÃN

Chỉ bắt đầu sau khi Phase 5 đạt `DEMO_READY`.

## Session 6.1 — Anti-spoofing tại cổng

- Tích hợp model sau feature flag.
- Đo người thật đủ sáng, người thật thiếu sáng, ảnh giấy và màn hình điện thoại.
- Chưa bật làm guard chính nếu chưa kiểm soát false reject.

## Session 6.2 — Evaluation và Benchmark UI

- Đọc kết quả notebook vào `EvaluationResult`.
- Danh sách metric và so sánh model.
- Không cần chạy training trong web.

## Session 6.3 — Authentication/Admin nâng cao

- Admin management UI.
- Forgot/reset password.
- Bắt đổi mật khẩu lần đầu.
- Refresh-token rotation/revocation và audit log.

## Session 6.4 — Đóng gói offline

- Self-host MediaPipe wasm/model và fonts.
- Dockerfile backend/frontend.
- Compose DB + backend + frontend.
- Backup/restore DB và media.

## Session 6.5 — Deploy/tunnel

- HTTPS, reverse proxy và tunnel cấu hình được.
- Persistent media storage.
- Không đưa ảnh/model lên hạ tầng không kiểm soát.

## Session 6.6 — Telegram

- Gửi notification bất đồng bộ.
- Retry có giới hạn.
- Không gửi ảnh sinh trắc học trực tiếp.

## Session 6.7 — Multi-camera/IP Camera

- Connection manager theo camera.
- RTSP reconnect.
- Presence key theo camera + subject.
- Chống ghi trùng giữa camera.

## Session 6.8 — Mobile/multi-tenant/OLED/relay

- Mobile app.
- Multi-tenant.
- OLED/relay/khóa cửa thật.
- Consent và monitoring production.

## Session 6.9 — ESP32-CAM, ưu tiên cuối cùng

- Chốt firmware và pin thật.
- Cấu hình Wi-Fi/server/device token, không hardcode.
- Không block vô hạn khi Wi-Fi mất.
- Device authentication.
- Sửa gamma, góc đặt, khoảng cách và ánh sáng.
- Chụp burst nếu muốn dùng n-frame.
- Thống nhất response protocol.
- Test raw -> enhanced -> detect -> match -> response.

Nếu ESP32 vẫn không ổn, demo chính tiếp tục dùng webcam; không để phần cứng kéo hỏng pipeline đã hoàn thành.
