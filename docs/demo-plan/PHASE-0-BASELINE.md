# PHASE 0 — KHÔI PHỤC BASELINE

## Mục tiêu phase

Test xanh, frontend build xanh, runtime lỗi chắc chắn được sửa và fresh DB khởi tạo sạch.

## Session 0.1 — Bảo toàn source

- [x] Kiểm tra toàn bộ `git status`.
- [x] Phân loại source, model, dataset, ảnh sinh trắc học, secret và build artifact.
- [x] Tạo branch `codex/demo-pipeline` hoặc branch tương đương.
- [x] Tạo snapshot source an toàn; không commit ảnh cá nhân, model nặng hoặc secret.
- [x] Không reset/xóa thay đổi chưa rõ chủ sở hữu.

### Gate 0.1

- Có điểm khôi phục source.
- Biết chính xác file nào không được commit.

## Session 0.2 — Sửa test, build và runtime lỗi chắc chắn

- [x] Sửa `HourlyBarChart` nullable.
- [x] Xóa unused imports ở `SelfServicePage`.
- [x] Cập nhật test `FrameAccumulator` sang `subject_type + subject_id`.
- [x] Thêm test user, visitor và unknown accumulator.
- [x] Import `Visitor` trong `access_logs.py`.
- [x] Sửa `recognition.py` còn dùng `match.user_id`.
- [x] Rà mọi call site của `FrameAccumulator.observe()` và `MatchResult`.
- [x] Chạy `pytest`, `npm run lint`, `npm run build`, `compileall`.

### Gate 0.2

- Backend test 100% pass.
- Frontend lint/build pass.
- Python compile pass.

## Session 0.3 — Fresh database

- [x] Chọn một schema nguồn duy nhất.
- [x] Loại việc `001` tạo bảng rồi `002-004` tạo/alter lại.
- [x] Dựng database từ volume mới.
- [x] Xác nhận seed admin, camera và SystemConfig.
- [x] Kiểm tra model SQLAlchemy khớp schema thật.

### Gate Phase 0

- Fresh DB không lỗi SQL.
- Health endpoint truy cập DB được.
- Không còn lỗi build/test đã biết.
