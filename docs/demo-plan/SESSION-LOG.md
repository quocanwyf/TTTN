# SESSION LOG

## Session hiện tại

- **Phase:** 0 — Khôi phục baseline
- **Session:** 0.2 — Sửa test, build và runtime lỗi chắc chắn
- **Status:** `READY`
- **Branch dự kiến:** `codex/demo-pipeline`
- **Cập nhật gần nhất:** 2026-08-21

## Bằng chứng baseline đã biết

- Backend test: `8 failed, 21 passed`.
- Frontend `npm run build`: thất bại do TypeScript và unused imports.
- Frontend `npm run lint`: pass, có 3 warning.
- Python `compileall`: pass.
- Docker Desktop chưa chạy nên chưa kiểm chứng DB/API end-to-end.
- Working tree có nhiều file modified và untracked; không được reset/xóa.

## Blocker hiện tại

- Chưa có snapshot source an toàn.
- Test/build chưa xanh.
- `db/init` có schema và migration trùng nhau.

## Việc tiếp theo

1. Thực hiện Session 0.1 trong `PHASE-0-BASELINE.md`.
2. Sau đó làm Session 0.2 sửa test/build/runtime.
3. Không làm ESP32, Telegram hoặc deploy trong Phase 0.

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
