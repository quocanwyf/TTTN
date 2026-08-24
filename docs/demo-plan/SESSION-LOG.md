# SESSION LOG

## Session hiện tại

- **Phase:** 6 — Deferred
- **Session:** 6.17 — Non-hardware regression closeout
- **Status:** `DONE — NON_HARDWARE_LOCAL_COMPLETE`
- **Branch dự kiến:** `codex/demo-pipeline`
- **Cập nhật gần nhất:** 2026-08-23

## Bằng chứng baseline đã biết

- Backend test: `54 passed`, có 1 warning dependency.
- Frontend `npm run build`: pass, có cảnh báo bundle lớn.
- Frontend `npm run lint`: pass, không warning.
- Python `compileall`: pass.
- Fresh PostgreSQL volume, backend startup, health DB và seed admin login: pass.
- Working tree được kiểm kê mỗi session; không reset/xóa dữ liệu demo ignored.

## Blocker hiện tại

- Không còn blocker trên đường găng demo; Phase 5 vẫn `DEMO_READY`.
- Anti-spoof đã có ensemble chính thức và field set sáng/màn hình; thiếu ảnh giấy
  và thiếu sáng thật nên chưa được bật `enforce`.
- Domain production cố định chưa có; HTTPS/tunnel tạm và Telegram thật đã đạt.
- Multi-RTSP local đã đạt; chưa có hai IP camera vật lý, ESP32-CAM, OLED,
  relay/khóa thật; máy hiện không có lệnh `pio`.

## Việc tiếp theo

1. Giữ anti-spoof mặc định tắt; khi demo thử chỉ bật `monitor`.
2. Khi có dependency ngoài: domain production, hai IP camera vật lý, field
   anti-spoof còn thiếu; ESP32-CAM vẫn cuối.

## Mẫu ghi khi kết thúc session

```md
### YYYY-MM-DD — Session X.Y — Tên session

- Status: DONE | PARTIAL | BLOCKED
- Mục tiêu:
- File đã đổi:
- Kiểm chứng đã chạy:
  - `command` -> PASS/FAIL + kết quả ngắn
- Quyết định nghiệp vụ/kỹ thuật:
- Lỗi còn lại:
- Session tiếp theo:
```

## Lịch sử

### 2026-08-23 — Phase 6, Session 6.17 — Non-hardware regression closeout

- Status: `DONE — NON_HARDWARE_LOCAL_COMPLETE`.
- Backend -> `56 passed`, còn 1 warning dependency; `compileall` app/tests/tools PASS.
- Frontend lint -> PASS; build -> PASS, còn bundle warning 1.619,68 kB không
  chặn demo. Một lần build đầu gặp Windows `EBUSY` khi copy asset MediaPipe đang
  bị khóa; retry không đổi source đạt trong 812 ms, xác nhận lỗi transient môi trường.
- `docker compose --profile https config --quiet` -> PASS.
- PostgreSQL `tttn_db` tiếp tục healthy; backend, RTSP workers và container test
  đã dừng, camera demo duy nhất ID 1 ở `OFFLINE` đúng trạng thái nhàn rỗi.
- Kết luận: không còn task local không-phần-cứng nào bắt buộc cho demo. Phần còn
  lại đều cần domain hoặc thiết bị/điều kiện hiện trường; ESP32-CAM giữ cuối.

### 2026-08-23 — Phase 6, Session 6.16 — Multi-camera/RTSP local validation

- Status: `DONE (LOCAL_RTSP) — PHYSICAL_CAMERAS_DEFERRED`.
- Dựng MediaMTX và hai publisher FFmpeg H.264 thật tại `cam1`/`cam2`; hai worker
  độc lập nối vào camera tạm ID 2/3 và cùng nhận đúng user 2, similarity khoảng
  0,93–0,94, nhiều chuỗi đạt `confirmed=true`.
- Hai camera đồng thời `ONLINE`; cùng một subject xuất hiện đồng thời nhưng DB chỉ
  ghi đúng 1 AccessLog trong cooldown toàn cục, không tạo duplicate giữa camera.
- Fault test cam1 -> PASS: dừng publisher làm worker báo `RTSP frame unavailable`,
  retry trong lúc MediaMTX trả 404; restart publisher làm worker tự nối lại và
  tiếp tục nhận dạng, không restart backend.
- Lỗi setup đầu được giữ làm bằng chứng: GOP mặc định 250 frame khiến client nối
  muộn chờ keyframe quá timeout 30 giây. Publisher validation được sửa GOP 3
  (`-g 3 -keyint_min 3 -sc_threshold 0`), sau đó hai stream ổn định.
- Phát hiện và sửa credential leak: Uvicorn từng log nguyên JWT trong WebSocket
  query URL. Filter mới redact thành `token=<redacted>`; unit test và Uvicorn
  runtime camera 999 đều PASS, token thật không còn xuất hiện trong access log.
- Regression: backend `56 passed`, 1 warning dependency; `compileall`
  app/tests/tools PASS.
- Cleanup: dừng backend/workers, xóa đúng ba container `tttn_phase6_*`, 1
  AccessLog thử và 2 camera marker; DB còn camera webcam ID 1 `OFFLINE`, PostgreSQL
  tiếp tục healthy.
- Session tiếp theo: 6.17 — regression và chốt các task không cần phần cứng.

### 2026-08-23 — Phase 6 — Telegram management group validation

- Status: `DONE — MANAGEMENT_GROUP_FIELD_VALIDATED`.
- Bot `@tttn_access_notification_bot` đã được thêm vào nhóm
  `TTTN - Ban quản lý`; `TELEGRAM_CHAT_ID` local được chuyển từ private chat sang
  group chat, token tiếp tục chỉ nằm trong `.env` ignored.
- Validation worker -> `enqueued=true`, `queue_drained=true`; người dùng xác nhận
  nhóm nhận thông báo kiểm thử.
- Privacy -> PASS: thông báo chỉ có nhãn `media`/`biometric-data`, không gửi ảnh,
  đường dẫn ảnh hoặc embedding sinh trắc học.
- Lưu ý deploy: backend production phải cấu hình cùng group chat ID và restart;
  frontend deploy riêng không vận hành Telegram worker.

### 2026-08-23 — Phase 6, Session 6.15 — Anti-spoof model và validation

- Status: `PARTIAL — MONITOR_VALIDATED / PAPER_AND_LOW_LIGHT_FIELD_BLOCKED`.
- Tích hợp đúng ensemble chính thức Silent-Face-Anti-Spoofing gồm
  `2.7_80x80_MiniFASNetV2` và `4_0_0_80x80_MiniFASNetV1SE`; class 1 là live.
- Sửa contract preprocessing theo implementation upstream: BGR uint8 chuyển
  float32 nhưng không chia 255; model 2,7x dùng crop và model còn lại dùng toàn
  frame. Hai checkpoint được tự export ONNX và kiểm parity dưới `1.5e-6`.
- Field validation ngưỡng 0,5:
  - người thật đủ sáng: 15/15 pass; score 0,9624–0,9995, mean 0,9921;
  - màn hình điện thoại: 0/15 pass; score 0,00037–0,04194, mean 0,01304;
  - latency ensemble trung bình khoảng 5 ms sau lần warm-up.
- Stress test thiếu sáng mô phỏng từ 15 frame thật bằng ba mức
  exposure/gamma: 15/15 pass; score 0,9744–0,9990, mean 0,9920. Đây là
  `SIMULATED_NOT_FIELD`, không thay cho quay thiếu sáng/ngược sáng thật.
- Lượt `live_low` ban đầu bị loại khỏi bằng chứng vì người dùng xác nhận chưa
  setup thiếu sáng. Ảnh giấy chưa đo do không có máy in; không mô phỏng thành
  field evidence.
- Kiểm chứng source: backend `54 passed`, 1 warning dependency; `compileall`
  app/tests/tools PASS. Anti-spoof vẫn mặc định tắt và chỉ đủ điều kiện `monitor`,
  chưa đủ điều kiện `enforce`.
- Session tiếp theo: 6.16 — validation multi-camera/RTSP không cần ESP32-CAM.

### 2026-08-23 — Phase 6, Session 6.14 — Password-reset email delivery

- Status: `DONE — EMAIL_FIELD_VALIDATED`.
- Đã triển khai SMTP TLS adapter, cấu hình Compose, màn hình quên mật khẩu và đặt
  lại mật khẩu; response không tiết lộ email có tồn tại hay không.
- Token reset chỉ lưu SHA-256 trong DB; email chứa link một lần, token hết hạn và
  reset thành công tiếp tục revoke refresh session cũ.
- Kiểm chứng:
  - Backend -> `52 passed`, còn 1 warning dependency.
  - Frontend lint/build -> PASS, còn bundle warning.
  - Compose HTTPS config -> PASS.
  - Gmail SMTP TLS thật -> `smtp_configured=true`, `email_sent=true`; người dùng
    xác nhận email tới Inbox.
  - End-to-end -> response chống dò email, tạo token, gửi email, đổi mật khẩu,
    token dùng lại trả 410 và phục hồi toàn bộ trạng thái demo -> PASS.
- Secret chỉ lưu trong `.env` local, không nằm trong Git.
- Session tiếp theo: anti-spoof field validation; ESP32-CAM vẫn cuối.

### 2026-08-21 — Phase 6, Session 6.13 — HTTPS and tunnel validation

- Status: `DONE (validation) / production domain deferred`.
- Mục tiêu: xác nhận HTTPS/reverse proxy và public ingress thật mà không gửi ảnh
  hoặc để hệ thống public sau kiểm chứng.
- Kiểm chứng:
  - Compose profile `https` với Caddy -> toàn bộ DB/backend/frontend/Caddy healthy.
  - `http://localhost` -> `308` sang HTTPS.
  - `https://localhost/health` -> `200`, DB/model `ok`; có HSTS,
    `X-Content-Type-Options` và `Referrer-Policy`.
  - Cloudflare Quick Tunnel tạm -> public `/health` và frontend đều `200`.
  - Không đăng nhập, không bật webcam và không truyền ảnh qua tunnel.
- Cleanup: tunnel container đã xóa; Caddy/frontend/backend đã dừng gọn;
  PostgreSQL tiếp tục healthy. URL quick tunnel không còn hiệu lực.
- Lỗi còn lại: chưa có domain cố định để xác nhận certificate/renewal production;
  không ảnh hưởng gate validation hoặc demo local.
- Session tiếp theo: email delivery thật cho password reset; ESP32-CAM vẫn cuối.

### 2026-08-21 — Phase 6, Session 6.12 — Telegram field validation

- Status: `DONE`.
- Mục tiêu: xác nhận bot/chat thật, worker bất đồng bộ và privacy boundary.
- File đã đổi: `backend/tools/telegram_field_validation.py`,
  `PHASE-6-DEFERRED.md`, `SESSION-LOG.md`; `.env` local chứa token/chat ID không
  được đưa vào Git.
- Kiểm chứng:
  - Telegram `getUpdates` -> PASS: nhận `/start` và `hello` từ private chat thật.
  - `telegram_field_validation.py` -> PASS: `enqueued=true`,
    `queue_drained=true`.
  - Người dùng xác nhận bot nhận notification thật.
  - `image_path` và `embedding` được thay bằng `media` và `biometric-data`; không
    gửi ảnh sinh trắc học.
- Session tiếp theo: HTTPS/tunnel field validation; ESP32-CAM vẫn để cuối.

### 2026-08-21 — Phase 6, Session 6.11 — Isolated restore validation

- Status: `DONE`.
- Mục tiêu: chạy restore thật mà không ghi đè PostgreSQL hoặc media demo hiện tại.
- File đã đổi: `tools/Restore-Demo.ps1`, `tools/Validate-Restore.ps1`,
  `PHASE-6-DEFERRED.md`, `SESSION-LOG.md`.
- Chốt an toàn: restore kiểm SHA-256, bắt buộc `-ConfirmOverwrite`, từ chối
  filesystem root và kiểm container đang chạy; validator chỉ cleanup container
  và thư mục tạm có prefix riêng do chính nó tạo.
- Kiểm chứng:
  - PowerShell parser cho hai script -> PASS.
  - Không truyền `-ConfirmOverwrite` -> PASS: dừng trước mọi thao tác ghi đè.
  - Restore backup `20260821-130318` vào PostgreSQL và media root tạm -> PASS:
    16 bảng, 2 admin, 1 camera và 14.585 file media.
  - Container và thư mục validation tạm -> cleanup thành công; DB/media demo
    hiện tại không bị thay đổi.
- Session tiếp theo: field validation khi có dependency ngoài.

### 2026-08-21 — Phase 6, Session 6.10 — DEMO_READY release freeze

- Status: `DONE — RELEASE_FROZEN / FIELD_VALIDATION_BLOCKED`.
- Mục tiêu: tạo điểm khôi phục Git cho toàn bộ source đã đạt gate, không đưa
  database backup, ảnh/dữ liệu sinh trắc học, token invitation hoặc tài liệu cá
  nhân vào release.
- Ranh giới release:
  - Track source backend/frontend/firmware, Docker/Caddy, script vận hành,
    MediaPipe self-host, tài liệu demo và video dự phòng.
  - Ignore `backups/`, `data/logs/`, log `.txt` của evaluation, `bao-cao/`,
    `presentation/` và `scratchpad_*`; các file local vẫn được giữ nguyên trên máy.
- Kiểm chứng:
  - `conda run -n tttn --no-capture-output python -m pytest -q` -> PASS:
    `50 passed`, còn 1 warning dependency.
  - `python -m compileall -q app tests tools` -> PASS.
  - `npm run lint` và `npm run build` -> PASS; còn bundle warning không chặn demo.
  - `docker compose --profile https config --quiet` -> PASS.
- Lỗi môi trường đã ghi nhận: lần chạy song song hai lệnh `conda run` tranh file
  tạm của Conda; chạy tuần tự đạt đầy đủ, không phải lỗi source/test.
- Session tiếp theo: field validation khi có dependency ngoài; nếu chưa có thì
  chỉ chạy quick rehearsal theo `DEMO-RUNBOOK.md` trước ngày trình bày.

### 2026-08-21 — Phase 6, Session 6.1-6.9 — Deferred package

- Status: `PARTIAL — CODE_COMPLETE / FIELD_VALIDATION_BLOCKED`.
- Đã hoàn thành phần kiểm chứng được trên máy:
  - Evaluation import/list/detail và benchmark report; runtime import 2 artifact, 10 dòng model, tạo report thành công.
  - Admin UI, audit log, forgot/reset password, bắt đổi mật khẩu lần đầu, refresh rotation/revocation; runtime xác nhận token cũ/revoked trả 401.
  - MediaPipe WASM/model và font self-host; Docker backend/frontend, Compose, Nginx, persistent media, Caddy HTTPS profile, backup/restore script.
  - Anti-spoof adapter sau feature flag; thiếu model không bao giờ trở thành guard.
  - Telegram queue bất đồng bộ/retry giới hạn/không gửi ảnh; RTSP worker reconnect một process/camera.
  - Firmware ESP32 bỏ toàn bộ Wi-Fi/password khỏi source, dùng secret local, device token, Wi-Fi timeout/retry, burst 3 frame và JSON protocol; backend kiểm token constant-time; sửa gamma thật sự kéo sáng ảnh tối.
- Kiểm chứng:
  - `conda run -n tttn --no-capture-output python -m pytest -q` -> PASS: `50 passed`, còn 1 warning dependency.
  - `npm run lint` -> PASS; `npm run build` -> PASS; còn bundle warning.
  - `docker compose --profile https config --quiet` -> PASS.
  - `docker compose build frontend` và `docker compose build backend` -> PASS; backend image chứa local SCRFD + ArcFace ONNX, không cần tải model lúc chạy.
  - Compose runtime tại cổng tạm `18080`: `/health` qua Nginx -> `status=ok`, `database=ok`, `model_loaded=true`; backend/frontend đã dừng gọn, PostgreSQL vẫn healthy.
  - `tools/Backup-Demo.ps1` -> PASS: tạo DB dump, media archive và SHA-256 tại `backups/20260821-130318`; restore không chạy vì là thao tác ghi đè dữ liệu.
  - `pio --version` -> BLOCKED: PlatformIO CLI chưa cài trên máy.
- Blocker hiện trường: anti-spoof, Telegram, HTTPS domain/tunnel, RTSP, ESP32/OLED/relay và multi-tenant/mobile production chưa thể xác nhận nếu không có model, tài khoản, domain và thiết bị thật.
- Session tiếp theo: field validation khi các dependency bên ngoài sẵn sàng; không ảnh hưởng demo webcam Phase 5.

### 2026-08-21 — Phase 5, Session 5.1-5.3 — Validation & Demo

- Status: `DONE — DEMO_READY`.
- Mục tiêu: fault test, soak tối thiểu 30 phút, chuẩn bị dữ liệu, rehearsal,
  video dự phòng và bộ trả lời phản biện.
- File đã đổi:
  - `backend/app/routers/access_logs.py`, `backend/tests/test_access_control.py`
  - `backend/tools/phase5_soak.py`, `backend/tools/phase5_rehearsal.py`
  - `tools/create_demo_backup_video.py`
  - `demo-artifacts/TTTN-demo-backup.mp4`, `demo-artifacts/README.md`
  - `docs/demo-plan/README.md`, `PHASE-5-VALIDATION-DEMO.md`,
    `SESSION-LOG.md`, `DEMO-RUNBOOK.md`
- Kiểm chứng đã chạy:
  - Soak lần ổn định -> PASS: `1801.58s`, 341 frame ảnh enrollment thật,
    57 health check, 6 vòng WebSocket reconnect, 0 lỗi; report
    `data/logs/phase5-soak-30m-stable.json`.
  - Soak đầu -> FAIL có chủ đích ghi nhận trung thực: backend dev reloader dừng
    khi source thay đổi giữa phiên; client ghi nhận lỗi và tiếp tục reconnect. Đã
    chạy lại từ đầu bằng backend không-reload để đạt gate.
  - `phase5_rehearsal.py` -> PASS: user/visitor `GRANTED`; user deactivate trả
    `USER_INACTIVE`; visitor hết hạn tại runtime trả `VISITOR_EXPIRED`; ảnh ghép
    có 2 mặt; ảnh tối/xa/nghiêng vẫn detect; Unknown cùng track chỉ 1 log và track
    kế tiếp tạo log thứ hai; log thử và config tạm được khôi phục.
  - JWT access hết hạn -> 401; refresh token -> 200.
  - Webcam-idle mô phỏng -> camera `ERROR`; gửi frame lại -> `ONLINE` và `match`.
  - Backend phụ start/health/shutdown/start/health -> PASS hai chu kỳ.
  - `docker compose stop db` -> `/health` trả `degraded/database=down`; `docker
    compose up -d --wait db` -> health trở lại `ok`; short recovery soak -> 3/3
    frame `match`, 0 lỗi.
  - Manual correction runtime -> phát hiện lỗi naive/aware datetime, đã sửa; gọi
    lại trả 201. Statistics ngày Việt Nam -> 7 event; Dashboard summary -> 200;
    Excel -> mở bằng openpyxl, 9 cột.
  - `python -m pytest -q` -> PASS; `46 passed`, còn 1 warning dependency.
  - `python -m compileall -q backend/app backend/tests backend/tools tools` -> PASS.
  - `npm run lint` và `npm run build` -> PASS; còn cảnh báo bundle lớn.
  - Video MP4 -> PASS: 20 giây, 1280x720, 12 fps, 240 frame; đọc được các frame mẫu.
- Dữ liệu demo đã chuẩn bị: user có embedding, visitor hợp lệ được gia hạn 7 ngày,
  visitor hết hạn, Unknown đối chứng và invitation chưa dùng hết hạn sau 7 ngày.
  Token invitation chỉ lưu local tại `data/logs/phase5-unused-invitation.json`.
- Sửa lỗi Phase 5: manual correction dùng UTC aware xuyên suốt thay vì trộn
  `datetime.utcnow()`/naive với PostgreSQL `TIMESTAMPTZ`; có regression test.
- Lỗi còn lại: warning dependency Starlette/httpx và bundle lớn không chặn demo.
  Anti-spoof, deploy và ESP32-CAM vẫn thuộc Phase 6 deferred.
- Session tiếp theo: không còn session bắt buộc; chỉ chạy quick rehearsal theo
  `DEMO-RUNBOOK.md` trước buổi trình bày.

### 2026-08-21 — Phase 4, Session 4.1-4.3 — Invitation & Security

- Status: `DONE`.
- Mục tiêu: invitation một lần + QR, khóa self-service theo identity được mời, và bảo vệ dữ liệu sinh trắc học/RBAC cơ sở.
- File đã đổi: schema/model/router invitation; enrollment request; protected media; config/main/retention/camera/recognition; frontend self-service, invitation management, protected image và đổi mật khẩu; test Phase 4; `.env.example`.
- Kiểm chứng đã chạy:
  - `conda run -n tttn --no-capture-output python -m pytest -q` -> PASS; `45 passed`, còn 1 warning dependency.
  - `python -m compileall -q app tests` -> PASS.
  - `npm run lint` và `npm run build` -> PASS; còn cảnh báo bundle lớn.
  - DB demo được nâng không xóa volume; bảng/index invitation tạo thành công.
  - API thật -> PASS: create/verify/revoke; token revoked trả 410; camera/media/recognition anonymous đều trả 401.
  - Concurrent submit cùng invitation và ảnh thật -> PASS: đúng một request trả 200, request còn lại trả 410.
  - `DEMO_MODE=true` với JWT secret mặc định -> PASS (fail-fast, backend từ chối khởi động).
  - Browser local -> PASS: `/self-service` thiếu token hiện lỗi và khóa submit; token active prefill đúng họ tên/mã/role, toàn bộ identity là read-only. DB hiện tại đã đổi mật khẩu seed nên không reset để test modal quản trị.
- Quyết định kỹ thuật: token sinh bằng `secrets.token_urlsafe(32)` và chỉ lưu SHA-256; consume bằng row lock, `used_at` commit cùng request; identity client gửi không còn được chấp nhận; ảnh tải bằng Axios có Bearer token; media root resolve từ project root.
- Lỗi còn lại: modal quản trị tạo QR chưa kiểm chứng click-through do không dùng/reset mật khẩu hiện tại của người dùng; API, typecheck và render build đã đạt. Warning dependency và bundle size không chặn Phase 4.
- Session tiếp theo: Phase 5, Session 5.1 — soak test và rehearsal.

### 2026-08-21 — Phase 3 — Sửa vòng đời WebSocket stop/start

- Status: `DONE`.
- Mục tiêu: bảo đảm Stop đóng xong recognition/dashboard socket trước khi Start tạo phiên mới.
- File đã đổi: `frontend/src/pages/DashboardPage.tsx`, `backend/app/routers/realtime_ws.py`, `backend/app/services/ws_manager.py`.
- Kiểm chứng đã chạy:
  - `conda run -n tttn --no-capture-output python -m pytest -q` -> PASS; `41 passed`.
  - `python -m compileall -q app tests` -> PASS.
  - `npm run lint` và `npm run build` -> PASS; còn cảnh báo bundle lớn.
- Quyết định kỹ thuật: Stop vô hiệu generation/timer trước, tách refs, gửi close code 1000 và chờ sự kiện `close` trước khi mở lại; khóa Start/Stop trong lúc chuyển trạng thái. Backend log socket ID và dashboard active count khi connect/disconnect.
- Bằng chứng lỗi trước sửa: bốn cặp WebSocket được accept/open liên tiếp nhưng không có `connection closed`.
- Kiểm chứng người dùng sau bản sửa cleanup đầu: vẫn mở cặp socket thứ hai trước khi socket cũ disconnect. Chẩn đoán bổ sung: interval 350 ms tạo backlog frame khi inference chậm hơn nhịp gửi; close frame bị xếp sau backlog. Đã thêm backpressure tối đa một frame in-flight, kiểm tra `bufferedAmount`, và chặn callback `toBlob` cũ gửi sau Stop; logger chuyển sang `uvicorn.error` để hiện connect/disconnect trong console.
- Kiểm chứng người dùng sau bản sửa backpressure -> PASS: hai chu kỳ Start/Stop; mỗi chu kỳ mở đúng một recognition và một dashboard socket; dashboard `active=1` rồi `active=0`; cả hai socket disconnect trước khi chu kỳ kế tiếp connect. Không còn connection trùng.
- Kết luận: Phase 3 `DONE`; chuyển Phase 4, Session 4.1.
- Session tiếp theo: người dùng test Start → Stop → Start → Stop và gửi log backend.

### 2026-08-21 — Phase 3, Session 3.1-3.4 — Demo UI

- Status: `DONE`
- Mục tiêu: hoàn tất Dashboard realtime, AccessLog/manual correction, Unknown/visitor/settings, Excel và dọn menu demo.
- File đã đổi:
  - `backend/app/routers/access_logs.py`, `dashboard_stats.py`, `system_configs.py`
  - `backend/app/schemas/access_log.py`
  - `frontend/src/App.tsx`, `layouts/AppLayout.tsx`
  - `frontend/src/api/accessLogs.ts`, `systemConfigs.ts`, `types.ts`
  - `frontend/src/pages/DashboardPage.tsx`, `AccessLogsPage.tsx`, `SettingsPage.tsx`
  - `frontend/src/pages/visitors/VisitorManagementPage.tsx`
  - `environment.yml`
- Kiểm chứng đã chạy:
  - `conda run -n tttn --no-capture-output python -m pytest -q` -> PASS; `41 passed`, còn 1 warning dependency.
  - `python -m compileall -q app tests` -> PASS.
  - `npm run lint` và `npm run build` -> PASS; còn cảnh báo bundle lớn.
  - API runtime thật -> PASS: SystemConfig đọc 7 key, giá trị threshold ngoài miền bị chặn 422, giá trị hợp lệ lưu và đọc lại được.
  - AccessLog runtime thật -> PASS: trả subject visitor và source; filter ngày Việt Nam trả dữ liệu đúng.
  - Excel runtime thật -> PASS sau khi bổ sung `openpyxl==3.1.5`; workbook mở bằng openpyxl, sheet 9 cột có subject/code/timezone/camera/source/note.
  - Trình duyệt trong app mở được trang login qua LAN, không có console error; chưa đăng nhập/chấp nhận webcam vì cần xác nhận thao tác truyền mật khẩu demo và quyền camera.
- Quyết định nghiệp vụ/kỹ thuật: bộ lọc subject dùng cặp loại + ID để không đụng ID user/visitor; biên ngày và thống kê dùng timezone `Asia/Ho_Chi_Minh`; Settings chỉ Super Admin được sửa và service đọc DB ở frame tiếp theo.
- Lỗi còn lại: không còn blocker Phase 3; warning dependency và bundle size không chặn demo.
- Bổ sung kiểm chứng browser: đăng nhập thành công; Dashboard/stats/menu, AccessLog user+visitor/manual modal, Visitor/host/status, Settings và Unknown list đều render dữ liệu thật. Phát hiện UnknownLog lệch 7 giờ, đã đổi `captured_at` sang `TIMESTAMPTZ`, nâng DB demo và xác nhận lại `10:24:47` giờ Việt Nam. In-app Browser báo webcam không truy cập được vì trang test phải đi qua HTTP LAN; Chrome connector không khả dụng.
- Bổ sung kiểm chứng trực tiếp của người dùng trên Chrome localhost: webcam lên hình, trạng thái `Trực tiếp`, bbox/mirror đúng, Unknown hiển thị đúng; thao tác Dừng rồi Bắt đầu lại thành công. Kết hợp generation guard trong callback, gate stop/start/reconnect đạt.
- Kết luận Phase 3: `DONE`; chuyển Phase 4, Session 4.1.
- Session tiếp theo: tiếp tục Phase 3 — kiểm chứng browser gate sau khi người dùng xác nhận đăng nhập demo và quyền webcam.

### 2026-08-21 — Phase 2, Session 2.1-2.4 — Recognition Pipeline

- Status: `DONE`
- Mục tiêu: hoàn tất matching/authorization, WebSocket webcam có JWT, ba guard, AccessLog user/visitor, UnknownLog và retention.
- File đã đổi:
  - `backend/app/services/authorization.py`, `matching.py`, `access_control.py`, `retention.py`
  - `backend/app/routers/realtime_ws.py`, `recognition.py`, `hardware.py`, `users.py`, `visitors.py`
  - `backend/tests/test_recognition_authorization.py`, `test_access_control.py`, `test_retention.py`
  - `frontend/src/pages/DashboardPage.tsx`
  - `docs/demo-plan/README.md`, `SESSION-LOG.md`, `PHASE-2-RECOGNITION-PIPELINE.md`
- Kiểm chứng đã chạy:
  - `conda run -n tttn --no-capture-output python -m pytest -q` -> PASS; `41 passed`, còn 1 warning dependency Starlette/httpx.
  - `python -m compileall -q app tests` -> PASS.
  - `npm run lint` -> PASS; `npm run build` -> PASS, còn cảnh báo bundle lớn.
  - Khởi động Uvicorn thật -> PASS; InsightFace load đủ detection/recognition model, cache load và `/health` trả DB/model `ok`.
  - WebSocket không token -> PASS; nhận JSON `UNAUTHORIZED` rồi đóng code `4401`. Gửi bytes không phải ảnh -> PASS; nhận `invalid_frame`.
  - Ảnh enrollment thật qua REST recognition -> PASS: user active `GRANTED`; visitor hết hạn `DENIED/VISITOR_EXPIRED`; visitor có host inactive `DENIED/HOST_INACTIVE`.
  - Ảnh user active qua WebSocket -> PASS: frame 1-2 chưa confirmed, frame 3 confirmed; với cooldown demo tạm 12 giây ghi lần lượt `IN`, `OUT`, không spam khi đứng yên. Config DB đã được trả về mặc định 5 phút sau kiểm chứng.
  - Ảnh visitor còn hạn qua WebSocket -> PASS; ghi AccessLog với `visitor_id`, direction `IN` và source `AUTO`.
  - Ảnh visitor hết hạn qua WebSocket -> PASS; trả event `denied`, không tạo UnknownLog.
  - Gửi 3 frame người lạ liên tiếp -> PASS; trả `unknown` nhưng chỉ tạo 1 UnknownLog cho track, có crop và `max_similarity_score=0.009261...`.
  - Test retention -> PASS; xóa đồng thời file crop và record DB giả lập.
- Quyết định nghiệp vụ/kỹ thuật: matching xếp hạng mọi candidate vượt threshold; authorization chọn candidate hợp lệ đầu tiên hoặc trả DENIED cho subject đã nhận ra. Vô hiệu hóa subject không vô hiệu embedding, nhờ đó subject bị khóa vẫn nhận ra để từ chối thay vì biến thành Unknown; thao tác tắt riêng embedding vẫn giữ nguyên. Presence key là `camera + subject`; manual event là mốc để đảo direction cho AUTO kế tiếp. Frontend dùng generation id để callback socket cũ không sinh reconnect trùng.
- Lỗi còn lại: chưa xác nhận trực quan bbox/mirror và stop/start trên trình duyệt thật; thuộc gate Session 3.1. Warning dependency và bundle size không chặn Phase 2.
- Session tiếp theo: Phase 3, Session 3.1 — Dashboard realtime.

### 2026-08-21 — Phase 1, Session 1.1-1.4 — Domain và Enrollment

- Status: `DONE`
- Mục tiêu: thống nhất domain và hoàn tất admin enrollment, visitor có người bảo lãnh, submit/approve/reject request bằng transaction an toàn.
- File đã đổi:
  - `db/init/001_schema.sql`
  - `backend/app/models/access_log.py`, `enrollment_request.py`, `face_embedding.py`, `user.py`, `visitor.py`
  - `backend/app/services/enrollment.py`
  - `backend/app/routers/users.py`, `visitors.py`, `enrollment_requests.py`
  - `backend/app/schemas/visitor.py`
  - `backend/tests/test_enrollment_domain.py`
  - `frontend/src/api/visitors.ts`, `frontend/src/pages/visitors/VisitorEnrollModal.tsx`
  - `docs/demo-plan/README.md`, `SESSION-LOG.md`, `PHASE-1-DOMAIN-ENROLLMENT.md`
- Kiểm chứng đã chạy:
  - `docker compose down --volumes` rồi `docker compose up -d --wait` -> PASS; fresh PostgreSQL healthy và áp dụng schema mới.
  - Truy vấn `information_schema`/`pg_constraint` -> PASS; các timestamp domain là `timestamp with time zone`, `visitor.host_user_id` NOT NULL, có `visitor.is_active` và đủ CHECK subject/range/status.
  - `conda run -n tttn --no-capture-output python -m pytest -q` -> PASS; `34 passed`, còn 1 warning dependency Starlette/httpx.
  - `python -m compileall -q app tests` -> PASS.
  - `npm run lint` -> PASS; `npm run build` -> PASS, còn cảnh báo bundle lớn.
  - API thật với ảnh trong `data/enrollment` -> PASS: admin enroll 5/5 ảnh; visitor còn hạn có host tạo 1 embedding; visitor hết hạn xuất hiện ở filter inactive; host inactive bị chặn HTTP 409.
  - Submit hai request trùng `user_code` -> PASS; request đầu approve tạo User + 1 embedding, request hai approve bị chặn HTTP 409 nhưng vẫn PENDING và reject thành công.
  - `POST /recognition/test` ngay sau approve/enroll -> PASS; user mới match `subject_id=2`, visitor mới match `visitor_id=2`, similarity `1.0`, không restart backend.
  - Vô hiệu hóa visitor rồi gọi lại `/recognition/test` -> PASS; ảnh cũ trả `match=null`, chứng minh embedding cache đã cập nhật.
- Quyết định nghiệp vụ/kỹ thuật: `User` không lưu `phone`; số điện thoại chỉ ở `EnrollmentRequest`. Host visitor bắt buộc là user active có role `resident` hoặc `staff`. Thời gian domain lưu `TIMESTAMPTZ` UTC và API trả ISO có timezone. Request dùng đúng trạng thái `PENDING/APPROVED/REJECTED`.
- Lỗi còn lại: warning dependency và bundle size không chặn gate; authorization visitor hết hạn/host đổi trạng thái thuộc Phase 2. Dữ liệu API kiểm chứng hiện nằm trong fresh DB demo.
- Session tiếp theo: Phase 2, Session 2.1 — Tách matching và authorization.

### 2026-08-21 — Session 0.3 — Fresh database

- Status: `DONE`
- Mục tiêu: chọn một nguồn schema, dựng PostgreSQL từ volume mới và kiểm chứng backend/model/DB thật.
- File đã đổi:
  - `db/init/001_schema.sql`
  - Xóa `db/init/002_visitor.sql`, `003_visitor_access_log.sql`, `004_enrollment_request.sql`
  - `docs/demo-plan/README.md`, `SESSION-LOG.md`, `PHASE-0-BASELINE.md`
- Kiểm chứng đã chạy:
  - `docker compose down --volumes` rồi `docker compose up -d --wait` -> PASS; volume `tttn_tttn_pgdata` cũ bị xóa và fresh volume mới healthy.
  - `docker compose logs --no-color db` -> PASS; entrypoint chỉ chạy `001_schema.sql`, toàn bộ DDL và seed không lỗi.
  - Truy vấn `psql` seed -> PASS; 1 super admin, 1 camera và 7 SystemConfig đúng giá trị.
  - SQLAlchemy Inspector so với `Base.metadata` -> PASS; 13/13 bảng trùng và không có column mismatch.
  - Khởi động `uvicorn app.main:app` -> PASS; InsightFace detection/recognition model load xong và application startup complete.
  - `GET /health` -> PASS; HTTP 200, `status=ok`, `database=ok`, `model_loaded=true`.
  - `POST /api/v1/auth/login` bằng seed development -> PASS; trả superadmin/super_admin và access token.
- Quyết định nghiệp vụ/kỹ thuật: `001_schema.sql` là nguồn duy nhất cho fresh DB; migration `002-004` đã được nhập vào `001` từ trước nên phải xóa để tránh tạo/alter trùng.
- Lỗi còn lại: không còn blocker Phase 0; cảnh báo Starlette/httpx và Vite bundle size không chặn demo baseline.
- Session tiếp theo: Phase 1, Session 1.1 — Chuẩn hóa domain.

### 2026-08-21 — Session 0.2 — Sửa test, build và runtime lỗi chắc chắn

- Status: `DONE`
- Mục tiêu: đưa backend test, frontend lint/build và Python compile về trạng thái xanh; thống nhất contract nhận dạng user/visitor.
- File đã đổi:
  - `backend/app/routers/access_logs.py`
  - `backend/app/routers/recognition.py`
  - `backend/tests/test_access_control.py`
  - `backend/tests/test_matching_improvements.py`
  - `frontend/src/components/charts/HourlyBarChart.tsx`
  - `frontend/src/pages/SelfServicePage.tsx`
  - `docs/demo-plan/README.md`, `SESSION-LOG.md`, `PHASE-0-BASELINE.md`
- Kiểm chứng đã chạy:
  - `conda run -n tttn --no-capture-output python -m pytest -q` -> PASS; `30 passed`, còn 1 cảnh báo deprecation từ dependency Starlette/httpx.
  - `npm run lint` -> PASS; không còn warning unused import.
  - `npm run build` -> PASS; TypeScript và Vite build thành công, còn cảnh báo bundle lớn hơn 500 kB.
  - `conda run -n tttn --no-capture-output python -m compileall -q app tests` -> PASS.
  - `rg` toàn backend cho `.observe(`, `match.user_id` và `MatchResult(` -> PASS; mọi call site dùng `subject_type + subject_id`, không còn `match.user_id`.
- Quyết định nghiệp vụ/kỹ thuật: khóa định danh accumulator bằng cả loại subject và ID, vì `user:10` và `visitor:10` là hai danh tính khác nhau; REST recognition trả `subject_type` và `subject_id` theo đúng `MatchResult`.
- Lỗi còn lại: chưa dựng fresh DB; `db/init/001_schema.sql` và `002-004` còn chồng chéo. Cảnh báo dependency/bundle không chặn gate 0.2.
- Session tiếp theo: 0.3 — Fresh database.

### 2026-08-21 — Session 0.1 — Bảo toàn source và chốt baseline

- Status: `DONE`
- Mục tiêu: tạo điểm khôi phục source trên branch riêng mà không xóa hoặc reset thay đổi có sẵn.
- File đã đổi: toàn bộ source/docs nhẹ đang làm dở được đưa vào snapshot; cập nhật `docs/demo-plan/README.md`, `SESSION-LOG.md` và `PHASE-0-BASELINE.md`.
- Kiểm chứng đã chạy:
  - `git status --short --branch` -> PASS; đã kiểm kê toàn bộ modified/untracked trước snapshot.
  - `rg` mẫu secret trên source -> PASS; không thấy credential thật, chỉ có giá trị development/example đã biết.
  - `git diff --cached --check` -> FAIL; phát hiện whitespace có sẵn trong source/dữ liệu, không chỉnh cơ học trong session bảo toàn source và lỗi này không cản commit.
  - `git status --short --branch` sau commit -> PASS; các file bị loại vẫn còn nguyên trong working tree.
- Phân loại không commit:
  - Ảnh/dataset sinh trắc học và runtime capture: `data/enrollment/`, `data/raw/`, `data/test/`, `data/strangers/`, `data/unknown_captures/`, `data/unknown_logs/`, `data/latest_esp32_*.jpg`.
  - Model/checkpoint nặng: `models/detection/`, `models/distilled/`, `models/recognition/`, `*.pth`, `*.onnx`, `*.pt`.
  - Secret/runtime local: `.env`, token/key thật; các giá trị trong `.env.example`, `docker-compose.yml` và config mặc định chỉ là development placeholder.
  - Build/cache: `node_modules/`, `dist/`, `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `tools/*.jar`.
  - Tài liệu/binary cá nhân ngoài source demo: `bao-cao/`, `presentation/*.pptx`, `scratchpad_*`; giữ nguyên tại máy, không đưa vào snapshot.
- Quyết định nghiệp vụ/kỹ thuật: giữ `data/dataset_manifest.json`, kết quả `data/eval` nhẹ và `models/README.md` theo whitelist hiện có trong `.gitignore` để bảo toàn khả năng tái lập; không đưa ảnh hoặc embedding `.npz` vào Git.
- Lỗi còn lại: baseline test/build vẫn đỏ như bằng chứng đã biết; DB/API end-to-end chưa kiểm chứng vì Docker Desktop chưa chạy.
- Session tiếp theo: 0.2 — Sửa test, build và runtime lỗi chắc chắn.

### 2026-08-21 — Lập kế hoạch demo

- Status: `DONE`
- Đã đối chiếu docs với code thực tế.
- Đã chốt webcam pipeline là đường găng.
- Đã chốt self-service phải dùng invitation token + QR riêng.
- Đã chốt visitor bắt buộc có host hợp lệ.
- Đã xếp ESP32-CAM ở mức ưu tiên cuối.
