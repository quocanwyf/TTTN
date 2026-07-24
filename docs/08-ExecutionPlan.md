# EXECUTION PLAN — TRACK LIST TỪ ĐẦU ĐẾN DONE

**Phiên bản:** 1.6 (24/07/2026 — Giai đoạn 5 xong: Dashboard realtime monitor (camera capture ở trình duyệt) + AccessLog/UnknownLog/Camera UI + thống kê biểu đồ + retention job + error handling 3 tình huống hạ tầng AC#8)
**Mục đích:** Checklist theo dõi tiến độ thực hiện. Tick `[x]` khi xong. Mục có nhãn **[BẠN LÀM]** là việc cần thu thập/thực hiện ngoài đời — làm xong thì report lại để tiếp tục.
**Mốc thời gian:** BCĐK2 nộp **27–28/07** · Kết thúc thực tập **08/08** · Nộp quyển **10–11/08**

---

## ĐIỀU KIỆN & YÊU CẦU BÊN NGOÀI (việc của bạn — làm song song, càng sớm càng tốt)

### A. Dữ liệu (quan trọng nhất, bắt đầu NGAY)
- [ ] **[BẠN LÀM]** Chốt danh sách **10–15 người** tham gia (3 thành viên nhóm + bạn bè). Không cần đủ 30–50.
- [ ] **[BẠN LÀM]** Xin phép miệng/tin nhắn từng người (consent — ảnh chỉ dùng cho đồ án, xóa sau khi bảo vệ).
- [ ] **[BẠN LÀM]** Chụp **ảnh enrollment**: 5–8 ảnh/người — chính diện, đủ sáng, hơi nghiêng trái/phải, mỗi ảnh 1 khuôn mặt rõ nét. Chụp điện thoại được.
- [ ] **[BẠN LÀM]** Chụp **ảnh test**: 10–15 ảnh/người ở điều kiện KHÁC enrollment (thiếu sáng, xa 2–3m, góc nghiêng nhiều, đeo kính...). KHÔNG dùng lại ảnh enrollment.
- [ ] **[BẠN LÀM]** Chụp **tập "người lạ"**: 5–10 người KHÔNG đăng ký vào hệ thống, vài ảnh/người (đo FAR/Unknown).
- [ ] **[BẠN LÀM]** Đặt tên file theo quy ước: `data/enrollment/<user_code>/anh1.jpg...`, `data/test/<user_code>/...`, `data/strangers/...` — copy vào máy này.

### B. Máy & môi trường demo
- [x] Máy dev/demo: laptop này (Ryzen 5 5600H, RTX 3050, 15GB RAM, webcam tích hợp) — ĐỦ, chạy local hoàn toàn, không cần Colab/Kaggle.
- [ ] **[BẠN LÀM]** Xác nhận buổi bảo vệ dùng máy này demo trực tiếp (nếu phải dùng máy khác/máy chiếu → báo sớm để tính phương án).
- [x] Đã quyết định (24/07/2026, không cần hỏi GVHD): chuẩn bị **cả 2** — demo live webcam làm chính, quay video dự phòng làm nền. Cách làm gộp 1 công: `notebooks/01_webcam_pipeline_demo.py` (Giai đoạn 2) chính là kịch bản demo — chạy trực tiếp trước hội đồng (live), đồng thời quay màn hình lại 1 lần lúc test là có ngay video dự phòng, không cần dựng riêng. Video dự phòng "chính thức" (dài hơn, mượt hơn) sẽ quay lại ở Giai đoạn 7 lúc chạy thử end-to-end ≥ 30 phút.

### C. Hành chính / báo cáo
- [ ] **[BẠN LÀM]** BCĐK2 (27–28/07): điền tiến độ thực tế — sẽ có số liệu FPS + demo pipeline từ Giai đoạn 1–2 để ghi vào.
- [ ] **[BẠN LÀM]** Điền các mục còn trống từ BCĐK1: cột "Vai trò" phân công 3 SV, đề xuất với GVHD.
- [ ] **[BẠN LÀM]** Phân công phần viết quyển giữa 3 thành viên (30–45 trang, format theo `huong-dan-nop-bao-cao-thuc-tap-tot-nghiep/`).

---

## GIAI ĐOẠN 1 — SETUP (0.5–1 ngày)
- [x] Cấu trúc repo: `backend/`, `frontend/`, `notebooks/`, `models/`, `docs/`, `data/` (gitignore ảnh + checkpoint)
- [x] Conda env `tttn` (Python 3.10): torch CUDA (2.6.0+cu124, xác nhận nhận RTX 3050), insightface, onnxruntime-gpu, opencv, fastapi, uvicorn, sqlalchemy, psycopg, passlib, python-jose → xuất `environment.yml` (pin version)
- [x] PostgreSQL + pgvector qua Docker (`pgvector/pgvector:pg16`) + script tạo schema theo docs 06-Database (10 bảng, đã seed SystemConfig)
- [x] Skeleton FastAPI (cấu trúc router theo 07-RestApi, endpoint thật cho GET /cameras + /system-configs làm smoke test) + Vite React + Ant Design (layout + routing 8 trang placeholder)
- [x] Tải model pretrained: SCRFD + ArcFace (insightface buffalo_l), YOLOv11n-face, FaceNet → `models/`, chạy thử 1 ảnh — thành công (onnxruntime tạm chạy CPU do thiếu cuDNN, cần xử lý ở Giai đoạn 2 nếu ảnh hưởng FPS)
- [x] Push commit đầu tiên lên GitHub

## GIAI ĐOẠN 2 — PIPELINE CORE (1–2 ngày) ⚠️ rủi ro số 1, làm sớm
- [x] Webcam capture → SCRFD detect → align (5 landmark) → ArcFace embed — `backend/app/services/face_pipeline.py` (dùng `insightface.FaceAnalysis`, giới hạn `allowed_modules=["detection","recognition"]` để bớt tải genderage/landmark 2D-3D không dùng tới) + script cầm tay `notebooks/01_webcam_pipeline_demo.py` (webcam realtime, vẽ bbox/FPS, cũng dùng làm demo/quay video)
- [x] Matching max-similarity per user trên embedding cache in-memory — `backend/app/services/matching.py` (`EmbeddingCache`, threshold đọc từ `SystemConfig.matching_threshold`) + `POST /recognition/test` để test ảnh tĩnh qua pipeline đầy đủ
- [x] **Sửa lỗi CUDA EP không load được** (đã ghi chú từ Giai đoạn 1: onnxruntime chạy CPU do "thiếu cuDNN"): nguyên nhân thật là cài **song song** `onnxruntime` (CPU) + `onnxruntime-gpu` — 2 gói ghi đè lẫn file trong cùng thư mục site-packages, khiến `CUDAExecutionProvider` load lỗi `WinError 1114` dù cudart/cuDNN (đi kèm sẵn trong `torch`) đều đủ. Fix: gỡ cả 2, cài lại **chỉ** `onnxruntime-gpu` (đã cập nhật `environment.yml`) + thêm `torch/lib` vào DLL search path (`os.add_dll_directory`, xem `face_pipeline.py`). Xác nhận lại bằng `nvidia-smi` (driver 596.08, RTX 3050 4GB nhận đủ).
- [x] **Đo FPS thực tế trên RTX 3050 (đo bằng script)** — test ảnh 1280x886 có 6 mặt: CPU 1.5 FPS → sau khi bật GPU thành công **10.1 FPS** (đã tính cả 6 mặt cùng lúc; demo thật chỉ 1 người trong khung nên detect (chi phí chính, gần như không đổi theo số mặt) sẽ cho FPS cao hơn nhiều).
- [x] **Đo FPS webcam thật (24/07/2026)** — `python notebooks/01_webcam_pipeline_demo.py --duration 20`, 213 frame / 20.5s: **trung bình 18.2 FPS** (54.9ms/frame), min/max 25.6ms/5462.4ms (đỉnh 5.4s là lúc load model, không phải steady-state). **Mục tiêu ≥ 15 FPS: ĐẠT** → số liệu chính thức đưa vào BCĐK2. Det_size 640×640 giữ nguyên, không cần giảm.
- [x] **Fix bug DB auth (24/07/2026):** lỗi `password authentication failed for user "tttn"` KHÔNG phải do lệch mật khẩu — nguyên nhân là máy có sẵn **PostgreSQL 17 cài native chạy dưới dạng Windows Service** (`postgresql-x64-17`) chiếm cổng 5432 song song với container Docker `tttn_db`, khiến kết nối `localhost:5432` từ host đôi khi rơi vào server native thay vì Docker. Fix: đổi cổng map Docker sang **5433** (`docker-compose.yml` `"5433:5432"`, cập nhật `DATABASE_URL` mặc định trong `backend/app/core/config.py` + `backend/.env.example`) — không đụng tới service Windows. Đã verify: `docker compose up -d` lại container, script load được `0 user` (không còn lỗi auth, 0 vì chưa enroll ai).

## GIAI ĐOẠN 3 — ENROLLMENT + CRUD (1–2 ngày)
- [x] API auth: login/logout/đổi mật khẩu, JWT + bcrypt, RBAC super_admin/staff (FR-14) — `backend/app/routers/auth.py` + `core/deps.py` (get_current_admin, require_roles). forgot/reset-password (qua email) BỎ theo nguyên tắc cắt mục 1, giữ 501.
- [x] API admins CRUD (chỉ super_admin) — `backend/app/routers/admins.py`: list/create/khóa-mở khóa, chặn tự khóa chính mình.
- [x] API users CRUD + soft-delete/restore (1 transaction user + embeddings) (FR-01, FR-15) — `backend/app/routers/users.py`. Restore kích hoạt lại cả User lẫn FaceEmbedding liên quan (UC-08), chỉ super_admin.
- [x] Enrollment: upload/chụp 5–8 ảnh → validate detect → tạo user + embeddings (tối thiểu 5 ảnh hợp lệ) — `backend/app/services/enrollment.py` (evaluate_images dùng chung cho enroll mới + bổ sung ảnh), format lỗi thống nhất `{"error":{code,message,details}}` qua `core/errors.py`.
- [x] Reload embedding cache khi enrollment/soft-delete/restore/xóa embedding — gọi `embedding_cache.reload(db)` sau mỗi mutation liên quan.
- [x] **Fix bug bcrypt/passlib (24/07/2026):** `passlib==1.7.4` (không update từ 2020) đọc `bcrypt.__about__.__version__` để dò backend — thuộc tính này bị gỡ khỏi `bcrypt>=4.1`, môi trường đang pin `bcrypt==5.0.0` nên MỌI lệnh hash/verify password đều crash (`AttributeError`). Fix: ghim `bcrypt==4.0.1` (bản cuối còn `__about__`) trong `environment.yml`, đã verify hash/verify chạy được.
- [x] Seed 1 tài khoản `super_admin` (`superadmin` / `ChangeMe123`, đổi trước khi bảo vệ) — thêm vào `db/init/001_schema.sql` (setup mới) + insert trực tiếp vào container `tttn_db` đang chạy (volume đã init từ trước, không tự áp dụng lại).
- [x] Test end-to-end qua curl: login (đúng/sai mật khẩu), RBAC 403 (staff gọi API super_admin), tạo admin, enroll user (6 ảnh crop từ ảnh mẫu insightface, verify từng ảnh detect đúng 1 mặt trước khi upload), get/update user, xóa embedding tới còn 1 → chặn LAST_EMBEDDING, soft-delete/restore, đổi mật khẩu, refresh/logout. Dữ liệu test đã dọn sạch khỏi DB + `data/enrollment/` sau khi xong.
- [x] UI: login, danh sách user, form enrollment — `frontend/src/pages/LoginPage.tsx`, `pages/UsersPage.tsx` + `pages/users/{EnrollmentModal,UserDetailDrawer}.tsx`. Auth qua zustand store (`store/authStore.ts`, persist localStorage) + axios interceptor tự refresh token khi 401 (`api/client.ts`). Route guard `components/RequireAuth.tsx`. Test qua Browser tool: login/redirect/logout, danh sách fetch dữ liệu thật, modal enrollment (validate 5-8 ảnh phía client), drawer chi tiết hiển thị đúng dữ liệu thật (embeddings, trạng thái, form sửa). Không test được thao tác chọn file thật (Browser tool không hỗ trợ) và click-through Popconfirm (lỗi map tọa độ sau khi resize) — các handler đã review lại code, gọi đúng API đã verify qua curl.

## GIAI ĐOẠN 4 — ACCESS LOGIC (2 ngày) — trái tim nghiệp vụ
- [x] Track session + 3 guard: n-frame (3, đếm-trước-kiểm-sau) → presence T_absence 3–5s → cooldown 5 phút — `backend/app/services/access_control.py` (`FrameAccumulator` cho n-frame, sống trong scope 1 kết nối WS/camera; `PresenceTracker` in-memory cho T_absence, key theo `(loại, id)` dùng chung cho cả user (access) lẫn camera (unknown); cooldown so với sự kiện đã PERSIST gần nhất trong DB, không phải in-memory — khớp đúng SEQ04/SEQ05)
- [x] Direction đảo chiều theo sự kiện gần nhất, AccessLog INSERT-only, state derive runtime (FR-04) — `log_access_event()` + `GET /access-logs/current-status/{user_id}` (`routers/access_logs.py`) derive từ `ORDER BY event_time DESC LIMIT 1`, không có cột state riêng
- [x] UnknownLog + BR-12 anti-spam (1 log/track, cooldown 60s/camera) (FR-05) — `is_unknown_loggable()`/`log_unknown()`, track theo `camera_id` (không có danh tính để track theo user); `save_unknown_crop()` lưu `/unknown_logs/YYYYMMDD/`
- [x] FR-16: API POST /access-logs manual (source=MANUAL, audit, validate event_time) — `routers/access_logs.py::create_manual_access_log` (chỉ super_admin, KHÔNG áp dụng 3 guard, validate không ở tương lai + phải mới hơn sự kiện gần nhất → 409 `EVENT_TIME_NOT_LATEST`)
- [x] WebSocket push sự kiện realtime lên Dashboard — `backend/app/routers/realtime_ws.py`: `/ws/recognition/{camera_id}` (nhận frame JPEG binary, chạy detect+embed+match Giai đoạn 2 + 3 guard, tự cập nhật `Camera.status` ONLINE/OFFLINE theo kết nối) + `/ws/dashboard/events` (broadcast qua `services/ws_manager.py`); auth qua JWT `?token=` query param (WS không tiện header Bearer từ browser); lỗi auth/camera-not-found: accept() trước rồi gửi 1 JSON `{event:"error",code,message}` trước khi close (Starlette trả HTTP 403 trần không kèm lý do nếu close() trước accept() — browser WebSocket API cũng không đọc được status đó)
- [x] Test case minh chứng cho cả 3 guard (AC#4) — `backend/tests/test_access_control.py` (13 test pytest thuần cho FrameAccumulator/PresenceTracker/cooldown, không cần DB) + script E2E thủ công trên Postgres + WS thật (toggling direction, guard 2/3 chặn đúng lúc, BR-12, RBAC 403, FR-16 409/201, camera status, dashboard broadcast) — dữ liệu test đã dọn sạch sau khi chạy
- [x] **Gap phát hiện khi test:** DB chưa từng seed bảng `camera` (0 row) — không API nào tạo camera (ngoài phạm vi CRUD theo docs/07-RestApi.md mục 6) nên phải seed. Thêm 1 row `Webcam Laptop` / `connection_string='0'` (khớp quy ước `cv2.VideoCapture(0)` đã dùng ở `notebooks/01_webcam_pipeline_demo.py`) vào `db/init/001_schema.sql` + áp dụng trực tiếp vào container đang chạy.

## GIAI ĐOẠN 5 — DASHBOARD (1–2 ngày)
- [x] **Quyết định kiến trúc:** camera capture chạy NGAY TẠI trình duyệt (`getUserMedia` + canvas → JPEG → gửi qua `/ws/recognition/{camera_id}`), không dựng script camera-worker riêng — hợp lý vì đồ án chỉ demo trên đúng laptop đang chạy backend, và endpoint WS Giai đoạn 4 vốn đã trung lập với danh tính client gửi frame. `frontend/src/pages/DashboardPage.tsx`: video hiển thị trực tiếp webcam cục bộ + canvas overlay vẽ bbox/tên từ response WS, đồng thời lắng nghe `/ws/dashboard/events` để có feed access/unknown/camera_status/db_status realtime.
- [x] Lịch sử AccessLog (lọc user/ngày/chiều, phân trang) + current-status IN/OUT (tra theo user) + UnknownLog viewer (gallery, duyệt/xóa) — `pages/AccessLogsPage.tsx`, `pages/UnknownLogsPage.tsx`, `pages/CamerasPage.tsx` + `api/{accessLogs,unknownLogs,cameras}.ts`. Kèm luôn UI cho FR-16 (hiệu chỉnh AccessLog thủ công, chỉ super_admin) vốn mới chỉ có API ở Giai đoạn 4.
- [x] Thống kê cơ bản + biểu đồ — `components/charts/AccessBarChart.tsx`: cột nhóm IN/OUT theo ngày, tự vẽ bằng SVG (không thêm dependency chart lib) theo skill dataviz nội bộ (màu categorical slot 1/2 đã validate CVD, legend, tooltip hover, gridline mờ).
- [x] Retention job xóa UnknownLog > 30 ngày — `backend/app/services/retention.py` (`purge_old_unknown_logs` + vòng lặp asyncio nền khởi động cùng lifespan FastAPI, check mỗi 6h, không cần thêm APScheduler chỉ cho 1 job/ngày).
- [x] Error handling 3 tình huống hạ tầng (AC#8):
  - **Mất webcam:** browser-side (`getUserMedia` lỗi NotFound/NotAllowed/NotReadable → thông báo rõ nguyên nhân; track `ended` → tự thử kết nối lại mỗi 2s); WS `/ws/recognition` cũng tự phát hiện im lặng > 10s (`FRAME_IDLE_TIMEOUT_SECONDS`) → đổi `Camera.status = ERROR` + broadcast Dashboard, không đóng kết nối.
  - **DB down:** `core/database.py` thêm `connect_args={"connect_timeout": 3}` (tránh treo hàng chục giây theo timeout TCP mặc định của mạng ảo Docker Desktop/Windows) + handler `OperationalError → 503 DATABASE_UNAVAILABLE` (`core/errors.py`) cho toàn bộ REST API; `/health` trả `{"status":"degraded","database":"down"}`; WS `/ws/recognition` khi DB lỗi giữa chừng vẫn tiếp tục nhận diện (không ghi log được thì bỏ qua, không crash kết nối) + broadcast `db_status` cho Dashboard. Đã test thật bằng cách `docker stop/start tttn_db` giữa phiên chạy.
  - **Model load fail:** chuyển từ lazy-load (`lru_cache` gọi lần đầu khi có request) sang eager-load trong FastAPI `lifespan` — lỗi load model log `critical` + re-raise để server dừng khởi động luôn (fail-fast), không chạy ở trạng thái model rỗng.

## GIAI ĐOẠN 6 — THỰC NGHIỆM (2–3 ngày) ← cần dữ liệu mục A xong
- [ ] Enroll toàn bộ 10–15 người từ `data/enrollment/`
- [ ] Script đánh giá trên test set: Accuracy/Precision/Recall/F1/FAR + inference time (FR-07)
- [ ] Chọn threshold qua ROC/F1 trên test set → lưu SystemConfig (AC#5)
- [ ] Benchmark so sánh model (FR-08): tối thiểu 1 cặp (SCRFD vs YOLOv11n-face); cặp 2 (ArcFace vs FaceNet) nếu còn thời gian
- [ ] Xuất bảng/biểu đồ so sánh cho báo cáo

## GIAI ĐOẠN 7 — HOÀN THIỆN + QUYỂN (3–4 ngày, song song)
- [ ] Chạy thử end-to-end liên tục ≥ 30 phút không crash, chỉnh T_absence thực nghiệm
- [ ] Quay video demo dự phòng
- [ ] Viết quyển TTTN 30–45 trang (tận dụng docs 00–07 + số liệu Giai đoạn 6 + hình PlantUML đã render ở BCĐK1)
- [ ] Rà lại Q&A Readiness (mục 10, 01-Requirement) — chuẩn bị trả lời hội đồng
- [ ] Nộp quyển 10–11/08

---

## NGUYÊN TẮC CẮT KHI THIẾU THỜI GIAN (theo thứ tự cắt trước)
1. Quên mật khẩu qua email → bỏ, chỉ cần login/logout/đổi mật khẩu
2. So sánh cặp model thứ 2 (ArcFace vs FaceNet) → giữ 1 cặp
3. Thống kê/biểu đồ đẹp → bảng số đơn giản
4. FR-09→13 (nice-to-have) → vốn đã ngoài phạm vi, không đụng tới
