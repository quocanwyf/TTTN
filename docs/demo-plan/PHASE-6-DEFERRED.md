# PHASE 6 — CÁC HẠNG MỤC CHỦ ĐỘNG HOÃN

Chỉ bắt đầu sau khi Phase 5 đạt `DEMO_READY`.

## Trạng thái tổng

`PARTIAL — MONITOR_VALIDATED / HARDWARE_FIELD_BLOCKED` (2026-08-23). Phase 5 vẫn
`DEMO_READY`; không bật các integration chưa kiểm chứng làm guard chính.

## Session 6.1 — Anti-spoofing tại cổng

**PARTIAL — MONITOR VALIDATED:** ensemble hai model upstream đã tích hợp đúng
preprocessing và fail-open; người thật đủ sáng 15/15, màn hình điện thoại bị loại
15/15. Bộ thiếu sáng mô phỏng 15/15 nhưng không thay thế field capture; ảnh giấy
và thiếu sáng/ngược sáng thật chưa có nên tuyệt đối chưa bật `enforce`.

- Tích hợp model sau feature flag.
- Đo người thật đủ sáng, người thật thiếu sáng, ảnh giấy và màn hình điện thoại.
- Chưa bật làm guard chính nếu chưa kiểm soát false reject.

## Session 6.2 — Evaluation và Benchmark UI

**DONE:** import artifact whitelist, API list/detail, UI metric/model và benchmark
report đã được kiểm chứng runtime.

- Đọc kết quả notebook vào `EvaluationResult`.
- Danh sách metric và so sánh model.
- Không cần chạy training trong web.

## Session 6.3 — Authentication/Admin nâng cao

**DONE (field):** admin UI, audit log, forgot/reset UI + API, Gmail SMTP TLS,
forced first-password change và refresh rotation/revocation đã đạt. Email thật tới
Inbox; token dùng một lần, lần hai trả 410 và refresh session cũ bị revoke.

- Admin management UI.
- Forgot/reset password.
- Bắt đổi mật khẩu lần đầu.
- Refresh-token rotation/revocation và audit log.

## Session 6.4 — Đóng gói offline

**DONE (local):** self-host browser assets, hai Docker image, Compose runtime,
backup thật và restore cô lập đều đạt. Restore kiểm SHA-256, bắt buộc xác nhận
ghi đè và cho phép chọn container/media root để kiểm chứng không đụng dữ liệu demo.

- Self-host MediaPipe wasm/model và fonts.
- Dockerfile backend/frontend.
- Compose DB + backend + frontend.
- Backup/restore DB và media.

## Session 6.5 — Deploy/tunnel

**DONE (validation) / production domain deferred:** Caddy HTTPS local đã xác nhận
certificate, HTTP -> HTTPS, reverse proxy và security headers. Cloudflare Quick
Tunnel thật đã trả frontend và `/health` 200 rồi được đóng ngay; domain cố định và
certificate production chỉ cấu hình khi có tên miền bàn giao.

- HTTPS, reverse proxy và tunnel cấu hình được.
- Persistent media storage.
- Không đưa ảnh/model lên hạ tầng không kiểm soát.

## Session 6.6 — Telegram

**DONE (field):** queue/retry/privacy đã triển khai và mặc định tắt; bot thật đã
được chuyển sang nhóm `TTTN - Ban quản lý` và nhóm xác nhận nhận notification qua
worker ứng dụng. Nội dung `image_path`/`embedding` được thay bằng nhãn an toàn và
không gửi ảnh sinh trắc học.

- Gửi notification bất đồng bộ.
- Retry có giới hạn.
- Không gửi ảnh sinh trắc học trực tiếp.

## Session 6.7 — Multi-camera/IP Camera

**DONE (local RTSP) / physical cameras deferred:** hai H.264 RTSP stream qua
MediaMTX chạy đồng thời vào camera 2/3, cùng nhận đúng user; DB chỉ ghi một log
trong cooldown toàn cục. Dừng/restart publisher cam1 làm worker báo mất frame,
retry qua 404 rồi tự nối lại và tiếp tục `confirmed=true`. Hai IP camera vật lý
vẫn là field dependency.

- Connection manager theo camera.
- RTSP reconnect.
- Presence key theo camera + subject.
- Chống ghi trùng giữa camera.

## Session 6.8 — Mobile/multi-tenant/OLED/relay

**BLOCKED/DEFERRED:** web responsive là client hiện tại; mobile app, tenant isolation
và khóa/OLED/relay production cần scope riêng cùng thiết bị/consent/monitoring.

- Mobile app.
- Multi-tenant.
- OLED/relay/khóa cửa thật.
- Consent và monitoring production.

## Session 6.9 — ESP32-CAM, ưu tiên cuối cùng

**PARTIAL:** firmware và backend protocol đã chốt ở mức source; chưa build/flash/test
pin thật vì PlatformIO CLI và board không sẵn sàng.

- Chốt firmware và pin thật.
- Cấu hình Wi-Fi/server/device token, không hardcode.
- Không block vô hạn khi Wi-Fi mất.
- Device authentication.
- Sửa gamma, góc đặt, khoảng cách và ánh sáng.
- Chụp burst nếu muốn dùng n-frame.
- Thống nhất response protocol.
- Test raw -> enhanced -> detect -> match -> response.

Nếu ESP32 vẫn không ổn, demo chính tiếp tục dùng webcam; không để phần cứng kéo hỏng pipeline đã hoàn thành.

## Field validation còn thiếu

- Anti-spoof: còn thiếu sáng/ngược sáng thật và ảnh giấy; phải ghi false
  accept/reject trên các nhóm đó rồi mới cân nhắc `enforce`.
- External: Telegram bot/chat và HTTPS/tunnel tạm đã đạt; còn domain production cố định.
- Camera/hardware: hai RTSP stream local đã đạt; còn hai IP camera vật lý. ESP32
  raw -> enhanced -> detect -> match -> response và pin/góc/khoảng cách/OLED/relay/khóa vẫn cần thiết bị.
- Production expansion: mobile/multi-tenant phải có threat model, tenant migration, consent và monitoring riêng.
