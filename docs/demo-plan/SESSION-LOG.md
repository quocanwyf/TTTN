# SESSION LOG

## Session hiện tại

- **Phase:** 1 — Domain và Enrollment
- **Session:** 1.1 — Chuẩn hóa domain
- **Status:** `READY`
- **Branch dự kiến:** `codex/demo-pipeline`
- **Cập nhật gần nhất:** 2026-08-21

## Bằng chứng baseline đã biết

- Backend test: `30 passed`, có 1 warning dependency.
- Frontend `npm run build`: pass, có cảnh báo bundle lớn.
- Frontend `npm run lint`: pass, không warning.
- Python `compileall`: pass.
- Fresh PostgreSQL volume, backend startup, health DB và seed admin login: pass.
- Working tree có nhiều file modified và untracked; không được reset/xóa.

## Blocker hiện tại

- Không còn blocker Phase 0.

## Việc tiếp theo

1. Thực hiện Session 1.1 chuẩn hóa domain trong `PHASE-1-DOMAIN-ENROLLMENT.md`.
2. Không chuyển Session 1.2 trước khi domain SQL/API/SQLAlchemy thống nhất.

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
