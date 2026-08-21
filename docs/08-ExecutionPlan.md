# EXECUTION PLAN — TRACK LIST TỪ ĐẦU ĐẾN DONE

**Phiên bản:** 1.9 (31/07/2026 — **Giai đoạn 6B XONG toàn bộ**: enroll LFW, quét ngưỡng (0.35), cải tiến B1+B2 đã vào code production, ablation 3 mức điều kiện, phân tích hành vi, so sánh model. Kết quả đầy đủ ở `docs/12-KetQuaThucNghiem.md`) · 1.8 (30/07/2026 — bỏ phương án chụp ảnh tình nguyện viên, chuyển sang dataset công khai (LFW) + 1 khuôn mặt của SV cho demo live) · 1.7 (25/07/2026 — lên plan lại Giai đoạn 6/7 theo định hướng học thuật mới của GVHD, xem `docs/09-DinhHuongGVHD.md`) · 1.6 (24/07/2026 — Giai đoạn 5 xong)
**Mục đích:** Checklist theo dõi tiến độ thực hiện. Tick `[x]` khi xong. Mục có nhãn **[BẠN LÀM]** là việc cần thu thập/thực hiện ngoài đời — làm xong thì report lại để tiếp tục.
**⚠️ Trước khi làm Giai đoạn 6/7 phải đọc `docs/09-DinhHuongGVHD.md`** — accuracy/F1/FPS đã bị hạ cấp từ "kết quả" xuống "công cụ đo"; trọng tâm mới là kiến trúc + cải tiến + phân tích hành vi.
**Mốc thời gian:** BCĐK2 nộp **27–28/07** · Kết thúc thực tập **08/08** · Nộp quyển **10–11/08**

---

## ĐIỀU KIỆN & YÊU CẦU BÊN NGOÀI (việc của bạn — làm song song, càng sớm càng tốt)

### A. Dữ liệu — ĐỔI PHƯƠNG ÁN 30/07/2026: dataset công khai thay cho tình nguyện viên

**Quyết định:** BỎ phương án chụp ảnh 10–15 tình nguyện viên. Lý do: (1) chi phí tổ chức/xin consent cao mà **không đóng góp gì cho trọng tâm học thuật mới** (kiến trúc + cải tiến + phân tích hành vi — xem `docs/09-DinhHuongGVHD.md`), vốn cần *nhiều danh tính có ground truth sạch* chứ không cần *người thật quen biết*; (2) cỡ mẫu 10–15 người vẫn quá nhỏ để threshold có ý nghĩa thống kê, tức là tốn công mà kết luận vẫn phải kèm cảnh báo "khoảng tin cậy rộng"; (3) dataset chuẩn cho phép **so sánh được với số liệu công bố** của SCRFD/ArcFace/AdaFace — điều mà tập tự chụp không làm được.

**Phương án mới — 2 nhánh tách bạch:**

**A1. Dataset công khai (dùng cho TOÀN BỘ đo đạc Giai đoạn 6B)**

- [x] **Tải LFW (30/07/2026)** — bản `lfw-funneled.tgz` (~200MB), 5749 danh tính gốc, giải nén tại `data/raw/lfw/lfw_home/lfw_funneled/`. **Lưu ý nguồn:** domain gốc `vis-www.cs.umass.edu` **không truy cập được từ mạng máy này** (NXDOMAIN cả DNS mạng lẫn 8.8.8.8, kết nối thẳng qua IP cũng timeout) → tải qua mirror figshare mà chính sklearn dùng làm nguồn chính thức (`ndownloader.figshare.com/files/5976015`, có kiểm SHA256). Trường `source` trong manifest ghi ĐÚNG mirror thật đã dùng — khi trích nguồn vào quyển phải ghi cả hai (bộ dữ liệu gốc của UMass Amherst + mirror thực tế), không được ghi mỗi trang chủ LFW.
- [x] **Script `notebooks/04_build_dataset.py` (30/07/2026)** — cắt LFW thành 3 tập theo đúng cấu trúc hệ thống đang dùng:
  - `data/enrollment/<user_code>/` — lấy **20 danh tính có ≥ 15 ảnh**, mỗi người **5 ảnh đầu** làm enrollment
  - `data/test/<user_code>/` — **các ảnh còn lại** của đúng 20 danh tính đó (không trùng ảnh enrollment)
  - `data/strangers/` — **50 danh tính khác** KHÔNG enroll, 1–3 ảnh/người (đo FAR/Unknown)
  - Ghi `data/dataset_manifest.json`: seed random, danh sách ảnh từng tập → **tái lập được**, đây là yêu cầu bắt buộc để bảng ablation có giá trị
  - **Kết quả thật (seed 42, có `--verify-faces`):** enrollment 20 danh tính × 5 ảnh = **100 ảnh**; test **804 ảnh** (đã kiểm chứng giao với enrollment = rỗng); strangers 50 danh tính × 1–3 ảnh = **64 ảnh** (giao với 20 danh tính enroll = rỗng). Lọc bằng pipeline detect thật đã loại **233 ảnh** (NO_FACE / MULTIPLE_FACES / UNREADABLE — chi tiết trong manifest) và bỏ **26 danh tính ứng viên** vì sau lọc còn < 15 ảnh, script tự lấy ứng viên kế tiếp theo thứ tự shuffle nên **không phá tính tái lập**.
  - **⚠️ Tập test LỆCH NẶNG — ràng buộc bắt buộc lên cách tính chỉ số:** 10–190 ảnh/người (trung bình 40.2). Colin Powell chiếm 23.6%, 3 người đông nhất chiếm 50.6% tập test. → **mọi chỉ số phải macro-average**, xem mục bắt buộc ở Giai đoạn 6B-B1.
- [ ] *(tuỳ chọn, nếu cần đa dạng điều kiện)* Bổ sung **AgeDB-30** hoặc **CFP-FP** cho phân tích B3 "model sập ở đâu" — 2 bộ này có sẵn nhãn pose/tuổi, đúng thứ B3 cần mà LFW (đa số chính diện) không có.
- [ ] Ghi rõ trong quyển: **nguồn + license + cách chia tập**, không được để hội đồng hiểu nhầm là dữ liệu tự thu.

**A2. Dữ liệu demo live (chỉ phục vụ trình diễn, KHÔNG dùng để đo)**

- [ ] **[BẠN LÀM]** Enroll **chính bạn** qua UI (5–8 ảnh chụp webcam ngay tại chỗ, đủ để thoả ràng buộc tối thiểu 5 ảnh của `services/enrollment.py`). Đủ để demo end-to-end: enroll → nhận diện → AccessLog IN/OUT → dashboard realtime.
- [ ] *(nên có, rẻ)* Rủ thêm **1–2 người trong nhóm** enroll để buổi demo cho thấy hệ thống **phân biệt được nhiều người**, không phải "ai cũng thành 1 người". 1 mình bạn vẫn demo được nhưng không chứng minh được điều đó.
- [ ] Nhánh Unknown demo bằng bất kỳ ai chưa enroll đi qua khung hình — không cần chuẩn bị trước.

### B. Máy & môi trường demo

- [x] Máy dev/demo: laptop này (Ryzen 5 5600H, RTX 3050, 15GB RAM, webcam tích hợp) — ĐỦ, chạy local hoàn toàn, không cần Colab/Kaggle.
- [ ] **[BẠN LÀM]** Xác nhận buổi bảo vệ dùng máy này demo trực tiếp (nếu phải dùng máy khác/máy chiếu → báo sớm để tính phương án).
- [x] Đã quyết định (24/07/2026, không cần hỏi GVHD): chuẩn bị **cả 2** — demo live webcam làm chính, quay video dự phòng làm nền. Cách làm gộp 1 công: `notebooks/01_webcam_pipeline_demo.py` (Giai đoạn 2) chính là kịch bản demo — chạy trực tiếp trước hội đồng (live), đồng thời quay màn hình lại 1 lần lúc test là có ngay video dự phòng, không cần dựng riêng. Video dự phòng "chính thức" (dài hơn, mượt hơn) sẽ quay lại ở Giai đoạn 7 lúc chạy thử end-to-end ≥ 30 phút.

### C. Hành chính / báo cáo

- [x] **BCĐK2 (28/07/2026)** — đã tạo `bao-cao/NguyenMinhTuan_E23_BCDK2.doc(x)` (33 trang, dựng bằng Word COM như BCĐK1). Bố cục: Chương 1 bổ sung phần kiến trúc SCRFD/ArcFace (đáp định hướng mới), Chương 2 tóm tắt + bảng "điều chỉnh thiết kế phát sinh khi cài đặt", **Chương 3 trọng tâm** (toàn bộ Giai đoạn 1–5 + bảng 4 lỗi kỹ thuật đã khắc phục), Chương 4 (FPS + kiểm thử + tình trạng dữ liệu), **Chương 5 mới: điều chỉnh định hướng theo góp ý GVHD 25/07** (3 khối A/B/C, mẫu bảng ablation, ma trận so sánh có AdaFace). Dùng lại 5 hình từ BCĐK1 + Hình 4.1 histogram thời gian/frame tự render + **3 ảnh chụp màn hình hệ thống chạy thật** (Hình 3.1 form enrollment, Hình 3.2 dashboard realtime — chụp lúc webcam đang chạy, có sự kiện Unknown thật, **vùng video đã làm mờ vì riêng tư**, Hình 3.3 lịch sử ra/vào). Mục 4.3 ghi rõ **chưa thu thập được ảnh nào** (0 user trong DB), tách bạch "phần chưa làm được là dữ liệu, không phải hệ thống".
- [x] Điền các mục còn trống từ BCĐK1: cột "Vai trò" phân công 3 SV (bảng Kế hoạch thực hiện công việc nhóm, 12 dòng) + mục Kiến nghị viết theo định hướng học thuật (§6 docs 09). **Cần user rà lại tên/phân công cho khớp thực tế trước khi nộp.**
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

---

# ⚠️ ĐỔI ĐỊNH HƯỚNG TỪ 25/07/2026 — ĐỌC `docs/09-DinhHuongGVHD.md` TRƯỚC KHI LÀM GIAI ĐOẠN 6/7

GVHD (buổi 25/07) bác bỏ cách hiểu cũ rằng *"hệ thống chạy được + accuracy/F1/FPS cao"* là đích đến: ghép model pretrained rồi báo số là **engineering, không phải học thuật**. Yêu cầu **(1) cải tiến mô hình** hoặc **(2) hiểu rõ cấu trúc mô hình** — nhóm chốt làm **cả hai** vì (2) là đường dẫn tới (1).

**Hệ quả lên plan này:** Accuracy / F1 / FAR / threshold / FPS **KHÔNG bỏ** (vẫn là FR-07, FR-08, AC#5) nhưng **hạ cấp từ "kết quả cuối cùng" xuống "công cụ đo"** phục vụ 3 khối việc mới: **A** hiểu kiến trúc · **B** cải tiến của riêng nhóm · **C** phân tích hành vi/giới hạn. Giai đoạn 6 vì vậy được tách thành **6A (không cần dataset — làm ngay)** và **6B (cần dataset)**.

Mọi mục dưới đây phải qua **checklist 5 câu ở §7 của `docs/09-DinhHuongGVHD.md`** trước khi bắt tay. Ký hiệu tham chiếu: `[09§3.A]` = mục 3.A của docs 09.

---

## GIAI ĐOẠN 6A — KIẾN TRÚC + ĐỀ XUẤT (2–3 ngày) ← KHÔNG phụ thuộc dataset, LÀM TRƯỚC

> Toàn bộ khối này chạy được ngay hôm nay vì chỉ cần file weight đã có + code đã chạy. Đây cũng là nội dung mang đi gặp GVHD.

- [x] **Mổ file ONNX (30/07/2026)** — `notebooks/03_model_anatomy.py`, log đầy đủ tại `data/logs/model_anatomy.txt`. Kết quả **tự xác minh** (không chép paper):
  - **SCRFD `det_10g.onnx`**: input `(1,3,?,?)` (H,W động). Giả thuyết **3 stride × 3 nhánh ĐÚNG** — 9 output: stride 8/16/32 × {cls 1 kênh, bbox 4 kênh, kps 10 kênh}. **Phát hiện thêm ngoài giả thuyết: mỗi vị trí có 2 anchor**, nên số dòng mỗi tensor = H×W×**2** (stride 8 → 80×80×2 = 12800, stride 16 → 3200, stride 32 → 800). Phát biểu trong quyển phải kèm chú thích này. Nhánh kps 10 kênh = 5 điểm × 2 toạ độ → **bằng chứng SCRFD dự đoán landmark ngay trong detector**, dùng để giải thích vì sao align tốt hơn YOLO-face (1 thí nghiệm 2 kết luận, xem B3). Tham số **4.23 triệu**, file 16.1 MB.
  - **Giải xong nghịch lý tên "det_10g"**: công thức `2·k²·Cin·Cout·Hout·Wout` cho **26.68 GFLOPs @640×640**, lệch 2.6× so với tên model. Nguyên nhân là **khác quy ước đo**, không phải sai: paper SCRFD báo ở độ phân giải **VGA 640×480** và tính **1 nhân-cộng = 1 FLOP** (tức GMACs). Quy đổi lại: **10.006 GMACs @640×480** — khớp chính xác "10GF". Bài học đưa vào quyển: *so sánh FLOPs giữa các paper phải thống nhất cả độ phân giải lẫn quy ước MAC/FLOP, nếu không lệch 2–3 lần là bình thường.*
  - **ArcFace `w600k_r50.onnx` (IResNet-50)**: input `(None,3,112,112)` → output `(1,512)`. 53 Conv / 26 BN / 25 PReLU / 24 Add / 1 Gemm. **Stem là Conv 3×3 stride 1** (ĐÚNG giả thuyết, khác ResNet gốc 7×7 stride 2 — sửa để không mất chi tiết trên ảnh 112×112 vốn đã nhỏ). Tham số **43.59 triệu**, file 166.3 MB, ~12.62 GFLOPs @112×112.
  - **Output ArcFace KHÔNG L2-normalize sẵn trong graph** (norm đo được **9.58** ≠ 1) → việc normalize do insightface làm ở postprocess. Đây là cơ sở trực tiếp cho cải tiến B1.
- [x] **Giữ lại norm embedding thô (30/07/2026)** — `backend/app/services/face_pipeline.py` thêm field `FaceResult.embedding_norm` (trước đây chỉ trả `normed_embedding` nên **vứt bỏ đúng tín hiệu chất lượng** mà B1 cần). Đo thật trên ảnh 6 mặt: norm dao động **21.0–25.9** và đi cùng chiều `det_score` (det 0.920 → norm 25.92; det 0.879 → norm 21.02), đúng insight MagFace/AdaFace. Tiền đề bắt buộc của B1-improve.
- [x] Vẽ sơ đồ kiến trúc SCRFD + ArcFace (30/07/2026) — `docs/diagrams/SCRFD_Architecture.puml` + `docs/diagrams/ArcFace_Architecture.puml`, dùng số thật vừa trích (stride/anchor/kích thước feature map; L2-normalize vẽ TÁCH khỏi hộp model để phản ánh đúng phát hiện graph không normalize sẵn). **Đã render PNG** (`docs/diagrams/*.png`) bằng `tools/plantuml.jar` (v1.2024.7, tải về repo — Java 17 có sẵn). **Bắt buộc dùng `-charset UTF-8` + `-Dfile.encoding=UTF-8`**, nếu không PlantUML lấy charset hệ thống (cp1258) và toàn bộ tiếng Việt thành mojibake. Layout Smetana (máy không có Graphviz). Lưu ý quy ước: các docs 00–04 nhúng PlantUML trong code fence ```plantuml chứ không dùng file `.puml` rời — cần thống nhất lại khi ghép vào quyển.
- [x] Viết phần lý thuyết (30/07/2026) — **`docs/10-KienTrucMoHinh.md`** (chương học thuật trọng tâm): SCRFD (Sample Redistribution + Computation Redistribution, cấu trúc 3 stride × 3 nhánh × 2 anchor, vai trò nhánh 5 landmark), ArcFace (`s·cos(θ_y+m)`, vì sao margin đặt trên GÓC chứ không trên cosine — so sánh SphereFace/CosFace/ArcFace, L2-normalize → siêu cầu → cosine là metric duy nhất có nghĩa), IResNet-50 vs ResNet gốc (stem 3×3 s1, PReLU, thứ tự BN trong residual block), insight norm embedding → nối sang B1, bảng số liệu tự đo, mục "bài học quy đổi FLOPs↔GMACs", tài liệu tham khảo [1]–[7]. Không còn mục `[cần kiểm chứng]` nào. `[09§3.A]`
- [x] **Kiểm chứng lại FPS (28/07/2026)** — đã bổ sung `--warmup` và `--log` vào `notebooks/01_webcam_pipeline_demo.py`, chạy lại `--duration 25 --headless --warmup 5 --log data/logs/fps_bcdk2.txt` (218 frame/25.6s). **Nguyên nhân chênh lệch 18.2 vs 35–36 đã rõ**: con số 18.2 của lần đo 24/07 tính trung bình gồm CẢ khung hình đầu tiên (gánh chi phí nạp model — lần này đo được **8.9 giây**), đủ để kéo trung bình xuống gần nửa trong phép đo 20s. Số liệu steady-state (bỏ 5 frame warm-up, 213 frame): **trung bình 22.4 FPS** (44.7 ms), **trung vị 25.6 FPS** (39.1 ms), p90 15.2 FPS, **nhanh nhất 35.6 FPS** (28.1 ms) — con số 35–36 báo GVHD chính là giá trị tức thời tốt nhất, đúng nhưng không phải trung bình. 90.1% khung hình đạt ≥15 FPS. Log từng frame lưu tại `data/logs/fps_bcdk2.txt` (+ `fps_bcdk2_run2.txt` chạy đối chứng). Đây là bộ số đã đưa vào Bảng 4.1 + Hình 4.1 của BCĐK2. `[09§5]`
- [x] **Tải lại weight YOLO đúng bản (30/07/2026)** — đã **tự xác minh** `models/detection/yolo11n.pt` cũ có **80 class COCO** (bằng chứng đưa vào quyển: dòng ghi ở Giai đoạn 1 là ghi nhầm). Đã tải `models/detection/yolov11n-face.pt` (5.46 MB, fine-tune WIDER FACE), xác minh **1 class "face"**, detect được 6 mặt trên ảnh test. **Quan trọng: bản này KHÔNG trả landmark** → khi so Cặp 1 phải nêu rõ YOLO buộc align bằng bbox, nên chênh lệch đo được **bao gồm cả phần mất mát do align**, không phải thuần chất lượng detect. `[09§4]`
- [x] **Tải weight AdaFace (30/07/2026)** — `models/recognition/adaface_ir50_ms1mv2.ckpt` (674 MB, IR-50/MS1MV2, mirror HuggingFace vì Google Drive gốc chặn tải trực tiếp). Xác minh: backbone **43,623,694 tham số**, 24 block khớp IR-50 → **cùng bậc với ArcFace w600k_r50 (43,590,976)**, tức so sánh Cặp 2 là công bằng (cùng backbone, chỉ khác hàm loss). File nặng 674 MB vì là checkpoint train (kèm head classifier + optimizer state), không phải backbone nặng. Inventory đầy đủ tại **`models/README.md`**. `[09§4]`
- [x] **⚠️ BẪY TIỀN XỬ LÝ Cặp 2 — ĐÃ XỬ LÝ (31/07/2026) bằng chốt chặn tự động, không dựa vào trí nhớ người code:** `notebooks/eval_common.py::sanity_check_embedder()` chạy TRƯỚC mỗi lần trích embedding (`02_evaluate.py`), đo cách biệt intra/inter trên vài ảnh enrollment và **dừng hẳn script** nếu cách biệt < 0.30 kèm thông báo chỉ thẳng vào `models/README.md` §3. Mỗi embedder có hàm tiền xử lý RIÊNG trong class của nó (`ArcFaceEmbedder` để `insightface` tự `swapRB`; `AdaFaceEmbedder` giữ nguyên BGR + `(x/255-0.5)/0.5`) nên không có đường nào dùng nhầm chung. Kết quả chốt chặn thực tế: ArcFace gap **0.6659**, AdaFace **0.6538**, FaceNet **0.7159** — đều lành mạnh, xác nhận cả 3 model đều được nạp đúng thứ tự kênh. Cách biệt AdaFace xấp xỉ ArcFace cũng là bằng chứng gián tiếp rằng **template align 5 điểm của hai bên tương thích** (nếu lệch template thì điểm AdaFace đã tụt hẳn). Nội dung cảnh báo gốc giữ lại bên dưới để tra cứu: mạng **ArcFace ăn RGB** (`insightface` nhận BGR nhưng tự `swapRB=True` bên trong), **mạng AdaFace ăn BGR** — **NGƯỢC NHAU**, không được dùng chung hàm tiền xử lý. Đã đo thật tác động khi sai kênh: cách biệt intra/inter tụt **0.5311 → 0.4796**, similarity *khác người* **tăng gần gấp đôi** (0.0519 → 0.0956, tức FAR xấu hẳn) — nhưng cùng người vẫn 0.575 nên **lỗi không lộ ra**, rất dễ lọt. Chuẩn hoá pixel thì hai bên tương đương nhau về số học, không cần lo. Trước khi chạy bảng so sánh phải làm 1 phép thử nhanh intra/inter cho TỪNG model; model nào ra cách biệt thấp bất thường thì nghi lỗi tiền xử lý TRƯỚC, đừng vội kết luận model kém.
- [x] **Đề xuất 1–2 trang mang đi gặp GVHD (30/07/2026)** — `docs/11-DeXuatGapGVHD.md`, 5 mục: (1) số tự đo từ ONNX + 3 phát hiện (nghịch lý "det_10g" → quy ước GMACs, ba phép đếm độc lập xác định `[3,4,14,3]`, norm thô mang tín hiệu chất lượng), (2) B1+B2 kèm lý giải bằng kiến trúc, (3) ma trận so sánh có AdaFace 2022 + bẫy RGB/BGR đã đo, (4) danh mục phân tích hành vi + tình trạng dataset LFW, (5) câu hỏi chính *"hướng cải tiến nào đáng làm nhất"* + 2 câu phụ. Bản in kèm 2 PNG sơ đồ tự vẽ. `[09§6]` — **[BẠN LÀM]** còn lại: điền tên 3 thành viên ở đầu file, in ra (kèm 2 PNG), rà lại phần phân công trước khi gặp thầy.

## GIAI ĐOẠN 6B — THỰC NGHIỆM + CẢI TIẾN ✅ XONG 31/07/2026

> Kết quả đầy đủ (bảng số, hình, diễn giải, hạn chế): **`docs/12-KetQuaThucNghiem.md`**.
> Dữ liệu thô + file kết quả từng cấu hình: `data/eval/<tag>/` (11 cấu hình đã chạy).

**B1. Hạ tầng đo (làm một lần, dùng cho mọi thí nghiệm sau)**

- [x] Enroll **20 danh tính LFW** (31/07) — `notebooks/05_enroll_lfw.py` gọi thẳng `services/enrollment.py` (đúng đường mà `POST /users` đi, chỉ bỏ tầng HTTP/RBAC) → 20 user, **100 embedding**, không ảnh nào bị loại. Có `--force`/`--purge` để chạy lại sạch.
- [x] `notebooks/02_evaluate.py` (31/07) — detect+align+embed toàn tập, xuất `scores.csv` (điểm thô tới từng danh tính) + `embeddings.npz` + `meta.json`. Thời gian suy luận (FR-07): **detect 21.8 ms/ảnh · embed 4.5 ms/ảnh** (batch, RTX 3050). Kiến trúc 3 thành phần thay thế độc lập ở `notebooks/eval_common.py` (detector | aligner | embedder) → mọi thí nghiệm sau chỉ đổi ĐÚNG một thành phần.
- [x] Quét threshold offline (31/07) — `notebooks/06_threshold_metrics.py`. F1 macro cực đại trên **cả dải [0.23, 0.47]** → lấy **điểm giữa dải** (mép trái là điểm vận hành tệ nhất trong các điểm tối ưu) → **`matching_threshold = 0.35`** đã ghi `SystemConfig` (AC#5). Tại ngưỡng đó: **F1 macro 0.9975 ±0.0104 · P 1.0000 · R 0.9952 · FAR 0.0000 · FRR 0.0048**. Số độc lập ngưỡng: **AUC 0.999236**, EER 0.0024, intra 0.7383 vs inter 0.0416.
- [x] Tách riêng cột **"nhận sai danh tính A→B"** khỏi FN — có trong `EvalResult`/mọi bảng; giá trị đo được là **0.0000 ở mọi cấu hình**.
- [x] **MACRO-average** — cài trong `eval_common.evaluate_predictions()`, mọi bảng đều macro + độ lệch chuẩn giữa 20 danh tính; micro chỉ để ở cột phụ đối chiếu.
- [x] **Sửa lỗi phương pháp phát hiện khi làm (31/07):** bản đầu loại ảnh **detect trượt** ra khỏi mẫu số → detector càng kém càng có chỉ số ĐẸP (những ca khó nhất tự biến mất). Đã sửa: ảnh detect trượt nhận điểm −1 nên luôn tính là **bị từ chối**. Chính nhờ sửa cái này mà chênh lệch thật giữa SCRFD và YOLO mới lộ ra (xem B4).

**B2. Cải tiến của riêng nhóm — báo cáo dạng ABLATION cộng dồn** `[09§3.B]`

- [x] **B1-improve · Hợp nhất embedding đa frame theo chất lượng** (31/07) — `FrameAccumulator` nay giữ lại embedding + tín hiệu chất lượng cả chuỗi (`access_control.py`), hợp nhất qua `matching.py::fuse_embeddings` + `quality_weights`, nối vào luồng thật ở `realtime_ws.py`. Trọng số `det_score × norm`, chuẩn hoá theo max rồi nâng luỹ thừa **p = 4** (`QUALITY_POWER`). **Kết quả ở điều kiện suy giảm nặng: FRR 0.0484 → 0.0089, F1 macro +2.16 pp, ca tệ nhất 0.0932 → 0.2534.** Chi phí tính toán thêm: 0 (hai tín hiệu đã có sẵn).
- [x] **B2-improve · Chuẩn hoá điểm theo cohort (T-norm)** (31/07) — `matching.py::cohort_normalize`, bật/tắt qua `SystemConfig.cohort_norm_enabled` (mặc định **tắt**). **Kết quả trung thực: không cải thiện gì trên tập này** vì ngưỡng tuyệt đối đã đạt FAR = 0 → không còn ca nhận nhầm nào để loại. Giữ lại + ghi rõ điều kiện nó mới có tác dụng (gallery lớn hơn nhiều).
- [x] Bảng ablation `baseline → +B1 gộp đều → +B1 có trọng số → +B1+B2` ở **3 mức điều kiện** (`data/eval/*/ablation.csv`). Dòng **"gộp đều" là nhóm đối chứng bắt buộc** — không có nó thì không tách được phần lợi do *gộp nhiều frame* với phần lợi do *biết chọn frame tốt*.
- [x] **Phát sinh ngoài kế hoạch — bộ suy giảm có kiểm soát** (`notebooks/degradations.py`): đo trên LFW nguyên bản thì **mọi biến thể đều chạm trần F1 = 1.0000**, bảng ablation vô nghĩa. Không phải cải tiến vô dụng mà là **phép đo quá dễ so với bài toán thật**. Đã sinh bản suy giảm (mặt nhỏ / nhoè / thiếu sáng / nén JPEG, seed cố định theo tên ảnh) để có dư địa đo — kèm ghi rõ hạn chế của suy giảm tổng hợp.
- [ ] *(bỏ theo nguyên tắc cắt mục 2)* B3 test-time augmentation flip · B4 whitening/centering theo domain

**B3. Phân tích khả năng dự đoán — thay cho việc chỉ báo accuracy** `[09§3.C]`

- [x] Histogram **intra-class vs inter-class** + độ chồng lấn (31/07) — vùng chồng lấn [0.0630, 0.2351], chỉ **0.25%** cặp cùng người rơi vào đó. Hình: `data/eval/figures/*_distribution.png`.
- [x] Chỉ số **theo từng điều kiện** — kết luận: **mặt nhỏ mới là kẻ thù, không phải nhoè** (recall 0.5267 khi mặt 24 px so với 0.9943 khi nhoè mạnh), và **hai kiểu hỏng phải tách bạch** (thiếu sáng+nén hỏng ở khâu PHÁT HIỆN — 79/171 ảnh không tìm thấy mặt; mặt nhỏ hỏng ở khâu NHẬN DẠNG). Giải thích được bằng kiến trúc (resize 112×112 đã loại tần số cao sẵn).
- [x] **Gallery ca sai** — trên LFW nguyên bản chỉ còn **2 ca sai / 868 ảnh**, mổ ra thì **cả hai đều KHÔNG phải lỗi nhận dạng**: một ca do ảnh nhiều người và heuristic "lấy mặt lớn nhất" chọn nhầm chủ thể (bbox tràn mép trái, x1 = −47), một ca do **nhiễu nhãn của LFW** (người trong ảnh khác hẳn 5 ảnh enrollment). Toàn bộ: `error_gallery.csv`.
- [x] **Ablation align** — bỏ similarity transform 5 điểm làm cách biệt intra/inter tụt **10.47 pp** (0.6967 → 0.5919), trong khi đổi hẳn detector chỉ lệch 0.96 pp → **cách align quan trọng hơn chọn detector khoảng một bậc độ lớn**.
- [x] **Kiểm chứng tiền đề của B1** (phát sinh, quan trọng): r(norm embedding thô, similarity đúng người) = **+0.42** ở tập suy giảm nhưng chỉ **+0.12** ở tập sạch → tín hiệu chất lượng chỉ tồn tại khi chất lượng thật sự dao động, **giải thích trực tiếp** vì sao trọng số chỉ giúp ở điều kiện khó.
- [x] t-SNE không gian embedding 512-d — `data/eval/figures/*_tsne.png`.
- [x] Độ nhạy F1 theo threshold — **phẳng hoàn toàn** (lệch ±0.10 vẫn 0.0000 thay đổi) → kết quả không nhờ dò trúng ngưỡng may mắn. Hình: `*_threshold.png`.

**B4. So sánh model (FR-08)** `[09§4]`

- [x] **Cặp 1 (detect)** — ép SCRFD cũng align bằng bbox cho công bằng. **Trên ảnh sạch hai detector không phân biệt được** (cùng 100% detect, cùng F1 0.9930); khác biệt chỉ lộ ở điều kiện xấu: SCRFD tìm được **87.10%** khuôn mặt còn YOLOv11n-face chỉ **38.25%** — mà chất lượng embedding trên phần YOLO tìm được lại **ngang SCRFD** (cách biệt 0.4348 vs 0.4345), tức vấn đề của YOLO là **không tìm thấy mặt** chứ không phải định vị kém. Khớp đúng thiết kế *sample redistribution* của SCRFD ⇒ **lý thuyết kiến trúc dự đoán trước kết quả thực nghiệm**.
- [x] **Cặp 2 (embed)** — FaceNet 2015 / ArcFace 2019 / AdaFace 2022, mỗi model **ngưỡng riêng**. FaceNet thua rõ nhưng **thua ở chỗ dễ bỏ sót**: similarity cùng người cao nhất bảng (0.8341) mà similarity *khác người* cũng tới **0.7326** → phải đọc **cách biệt**, không đọc similarity tuyệt đối. **AdaFace 2022 KHÔNG tốt hơn ArcFace** ở phép đo này (ngang trên ảnh sạch, kém hơn ở ảnh suy giảm) — đã loại trừ lỗi tiền xử lý và lỗi align bằng chốt chặn, nguyên nhân còn lại hợp lý nhất là **chênh lệch tập train ~7 lần** (WebFace600K so với MS1MV2) ⇒ không kết luận được thuần về hàm loss.
- [x] Biến đối chứng — cùng tập, cùng máy, cùng script, mỗi lần đổi đúng một thành phần (bảo đảm bằng kiến trúc `eval_common.py`).
- [x] Xuất bảng + biểu đồ: `data/eval/model_comparison{,_mixed_hard}.csv|json` + `figures/model_comparison*.png`.

## GIAI ĐOẠN 7 — HOÀN THIỆN + QUYỂN (3–4 ngày, song song)

> ⚠️ **Đã được thay thế bởi `docs/13-KeHoachNghienCuu.md` (31/07/2026).** Sau góp ý GVHD rằng B1/B2 là cải tiến *cách dùng* model chứ không phải *cấu trúc* model, kế hoạch từ đây tới hết được lập lại: thêm **6C (chẩn đoán cơ chế)** + **6D (can thiệp kiến trúc: thêm/bớt lớp)** trước phần viết, và tách riêng **bài báo hội nghị** sang sau khi nộp quyển. Mục Giai đoạn 7 dưới đây tương ứng **Giai đoạn 8** trong `docs/13`; các đầu việc vẫn còn hiệu lực.

- [ ] Chạy thử end-to-end liên tục ≥ 30 phút không crash, chỉnh T_absence thực nghiệm
- [ ] Quay video demo dự phòng
- [ ] Viết quyển TTTN 30–45 trang (tận dụng docs 00–07 + số liệu Giai đoạn 6 + hình PlantUML đã render ở BCĐK1). **Bố cục theo định hướng mới**: chương lý thuyết kiến trúc (6A) và chương cải tiến + ablation + phân tích hành vi (6B) là **trọng tâm học thuật**; phần "hệ thống chạy được" là phần kỹ thuật, không phải luận điểm chính `[09§2]`
- [ ] Ghi rõ chương **Hạn chế** (cập nhật 30/07 theo phương án dataset mới):
  - Đo trên **LFW** — ảnh web, đa số chính diện, chất lượng khá đồng đều → **không đại diện cho camera ra/vào thực tế** (ngược sáng, mặt xa/nhỏ, chuyển động mờ). Threshold chọn được chỉ hợp lý trên phân bố này; triển khai thật phải hiệu chuẩn lại tại chỗ.
  - Gallery 20 danh tính là **nhỏ**: FAR đo được lạc quan hơn thực tế, vì số cặp so sánh sai tăng theo cỡ gallery.
  - **Không đo được độ trôi theo thời gian** (cùng người, chụp cách nhau nhiều tháng) — điểm mà dữ liệu tự thu cũng không giải quyết được trong 2 tuần.
  - Không có anti-spoofing (ảnh in / màn hình điện thoại vẫn qua được).
- [ ] Rà lại Q&A Readiness (mục 10, 01-Requirement) — chuẩn bị trả lời hội đồng
- [ ] Nộp quyển 10–11/08

---

## NGUYÊN TẮC CẮT KHI THIẾU THỜI GIAN (cập nhật 25/07/2026 theo `docs/09-DinhHuongGVHD.md`)

**KHÔNG ĐƯỢC CẮT (là trọng tâm học thuật GVHD yêu cầu):** Giai đoạn 6A toàn bộ · cải tiến B1-improve + bảng ablation · phân tích intra/inter-class + ablation align · AdaFace trong cặp 2.

Thứ tự cắt khi thiếu thời gian:

1. Quên mật khẩu qua email → bỏ, chỉ cần login/logout/đổi mật khẩu
2. Cải tiến B3 (TTA flip) + B4 (whitening) → chỉ giữ B1-improve + B2-improve
3. **Cặp 1 (SCRFD vs YOLOv11n-face)** → cắt trước cặp 2, vì cặp 2 mới trả lời được câu *"mô hình cũ rồi"* của GVHD *(đảo ngược so với plan cũ — trước đây cắt cặp 2 trước)*
4. FaceNet trong cặp 2 → giữ tối thiểu ArcFace vs AdaFace (baseline vs mới hơn)
5. t-SNE/UMAP → giữ histogram intra/inter-class (đủ để kết luận, rẻ hơn)
6. Thống kê/biểu đồ đẹp → bảng số đơn giản
7. FR-09→13 (nice-to-have) → vốn đã ngoài phạm vi, không đụng tới
