# EXECUTION PLAN — TRACK LIST TỪ ĐẦU ĐẾN DONE

**Phiên bản:** 1.1 (24/07/2026 — hoàn thành Giai đoạn 1 Setup: repo skeleton, conda env + CUDA verified, Docker Postgres+pgvector, FastAPI/React skeleton, model pretrained smoke test)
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
- [ ] **[BẠN LÀM]** Hỏi GVHD: demo live bằng webcam tại chỗ hay quay video demo dự phòng? (nên chuẩn bị cả 2)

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
- [ ] Push commit đầu tiên lên GitHub

## GIAI ĐOẠN 2 — PIPELINE CORE (1–2 ngày) ⚠️ rủi ro số 1, làm sớm
- [ ] Webcam capture → SCRFD detect → align (5 landmark) → ArcFace embed
- [ ] Matching max-similarity per user trên embedding cache in-memory
- [ ] **Đo FPS thực tế trên RTX 3050** — mục tiêu ≥ 15 (kết quả này đưa vào BCĐK2)
- [ ] Nếu FPS < 15: chuyển ONNX runtime GPU / giảm resolution / skip frame

## GIAI ĐOẠN 3 — ENROLLMENT + CRUD (1–2 ngày)
- [ ] API auth: login/logout/đổi mật khẩu, JWT + bcrypt, RBAC super_admin/staff (FR-14)
- [ ] API users CRUD + soft-delete/restore (1 transaction user + embeddings) (FR-01, FR-15)
- [ ] Enrollment: upload/chụp 5–8 ảnh → validate detect → tạo user + embeddings (tối thiểu 5 ảnh hợp lệ)
- [ ] Reload embedding cache khi enrollment/soft-delete
- [ ] UI: login, danh sách user, form enrollment

## GIAI ĐOẠN 4 — ACCESS LOGIC (2 ngày) — trái tim nghiệp vụ
- [ ] Track session + 3 guard: n-frame (3, đếm-trước-kiểm-sau) → presence T_absence 3–5s → cooldown 5 phút
- [ ] Direction đảo chiều theo sự kiện gần nhất, AccessLog INSERT-only, state derive runtime (FR-04)
- [ ] UnknownLog + BR-12 anti-spam (1 log/track, cooldown 60s/camera) (FR-05)
- [ ] FR-16: API POST /access-logs manual (source=MANUAL, audit, validate event_time)
- [ ] WebSocket push sự kiện realtime lên Dashboard
- [ ] Test case minh chứng cho cả 3 guard (AC#4)

## GIAI ĐOẠN 5 — DASHBOARD (1–2 ngày)
- [ ] Màn hình monitor realtime (video + sự kiện WebSocket)
- [ ] Lịch sử AccessLog (lọc theo user/ngày), current-status IN/OUT, UnknownLog viewer
- [ ] Thống kê cơ bản + biểu đồ
- [ ] Retention job xóa Unknown > 30 ngày (scheduler)
- [ ] Error handling 3 tình huống: mất webcam / DB down / model load fail (AC#8)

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
