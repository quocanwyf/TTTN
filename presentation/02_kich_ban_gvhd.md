# KỊCH BẢN BÁO CÁO TIẾN ĐỘ VỚI GVHD (Thầy Nguyễn Minh Tuấn)
**Hình thức:** Trình bày miệng + demo trực tiếp (không nộp file riêng — nội dung số liệu sẽ đưa vào BCĐK2 nộp 27-28/07)
**Thời lượng:** ~30-45 phút (trình bày + demo + Q&A)
**Mục tiêu buổi báo cáo:** chứng minh đã bám đúng các quyết định chốt tại buổi mentor-review 13/07, báo cáo tiến độ thực tế (5/7 giai đoạn), xin xác nhận/góp ý cho Giai đoạn 6-7 còn lại.

> Khác với script buổi nhóm — ở đây **không cần giải thích khái niệm cơ bản** (thầy đã biết face recognition là gì), tập trung vào: đã làm gì, đo được gì, khó khăn nào đã xử lý, và cần thầy quyết định/góp ý gì.

---

## CẤU TRÚC BUỔI BÁO CÁO

### 1. Mở đầu — nhắc lại bối cảnh (2 phút)
- Nhắc nhanh: sau buổi mentor-review 13/07, đã chốt các quyết định lớn (Access Control theo số lần, 3 lớp chống nhiễu, FR-16 hiệu chỉnh thủ công, BR-12 anti-spam Unknown, naming chuẩn tiếng Anh).
- Từ 13/07 đến nay: đã code xong **5/7 giai đoạn** theo roadmap đã thống nhất, đúng tiến độ so với mốc BCĐK2 (27-28/07).

### 2. Báo cáo tiến độ theo từng giai đoạn (12-15 phút — trọng tâm)

**Giai đoạn 1 — Setup (xong):**
- Conda env pin version, PostgreSQL + pgvector qua Docker, skeleton FastAPI/React, tải model pretrained (SCRFD, ArcFace/buffalo_l, YOLOv11n-face, FaceNet) chạy thử thành công.

**Giai đoạn 2 — Pipeline core (xong) — số liệu quan trọng nhất:**
- Pipeline detect → align → embed → match chạy trên webcam thật.
- **FPS đo thực tế: 18.2 FPS** (trung bình 213 frame / 20.5s, 54.9ms/frame) trên máy cá nhân RTX 3050 — **vượt mục tiêu ≥15 FPS** đề ra trong AC#2, không cần Colab lúc serve.
- → Đây là rủi ro kỹ thuật lớn nhất đã được xác nhận giải quyết sớm (đúng nguyên tắc đã thống nhất: đo FPS sớm nhất có thể).

**Giai đoạn 3 — Auth + CRUD + Enrollment (xong):**
- JWT + RBAC 2 role (super_admin/staff), bcrypt hash password.
- Enrollment 5-8 ảnh/user, tối thiểu 5 ảnh hợp lệ qua detect mới tạo user — đúng FR-01.
- Soft-delete/restore giữ toàn vẹn lịch sử (FR-15).

**Giai đoạn 4 — Access logic, "trái tim nghiệp vụ" (xong):**
- Đã cài đặt đủ 3 lớp chống nhiễu: n-frame (3 frame) → presence tracking (T_absence 3-5s) → cooldown (5 phút).
- AccessLog immutable (chỉ INSERT), direction đảo chiều theo sự kiện gần nhất, state derive runtime — đúng quyết định FR-04.
- **FR-16 hiệu chỉnh thủ công đã có** — giải quyết trực tiếp rủi ro "direction desync" mà buổi review đã lường trước.
- BR-12 Unknown anti-spam (1 log/track session + cooldown 60s) đã cài đặt.
- WebSocket realtime push sự kiện lên dashboard.
- **13 test case pytest** cho logic 3 lớp chống nhiễu (AC#4) — giữ lại làm regression test lâu dài.

**Giai đoạn 5 — Dashboard (xong):**
- Quyết định kiến trúc: camera capture chạy ngay ở trình duyệt (`getUserMedia`) thay vì dựng camera-worker riêng — phù hợp vì demo chỉ trên đúng máy chạy backend.
- Lịch sử AccessLog (lọc/phân trang), current-status IN/OUT, UnknownLog viewer, thống kê biểu đồ.
- Retention job tự xóa UnknownLog > 30 ngày (đúng chính sách Data Privacy đã chốt ở BR-11).
- **Error handling đủ 3 tình huống hạ tầng (AC#8)** — đã test thật bằng cách chủ động ngắt DB/webcam: mất webcam tự phát hiện + retry, DB down trả 503 có kiểm soát (không crash), model load fail thì fail-fast khi khởi động.

→ *(Tổng kết ngắn):* "Toàn bộ AC#3 (FR Core + FR-14/15/16), AC#4 (3 lớp chống nhiễu có test), AC#8 (error handling) coi như đã đạt. Còn lại AC#1 (Accuracy ≥90%), AC#5 (threshold qua ROC/F1), AC#6 (so sánh model) phụ thuộc Giai đoạn 6 — cần dữ liệu thật."

### 3. Demo trực tiếp (5-8 phút)
- Mở dashboard, cho 1 người đứng trước webcam → hệ thống nhận diện realtime, bbox + tên hiện trên overlay, sự kiện IN/OUT xuất hiện tức thời trên dashboard.
- Nếu có sẵn: demo thêm 1 người chưa đăng ký → hệ thống gắn Unknown, log lại ảnh.
- Nếu thầy hỏi về hiệu chỉnh thủ công (FR-16): demo nhanh form sửa AccessLog.

### 4. Khó khăn kỹ thuật đã gặp và cách xử lý (3-5 phút — thể hiện chiều sâu, không phải chỉ "chạy được")
Nói ngắn gọn 2-3 bug đáng chú ý nhất (không cần liệt kê hết):
- **CUDA không nhận (WinError 1114):** do cài song song `onnxruntime` (CPU) và `onnxruntime-gpu` đè file lẫn nhau — fix bằng cách chỉ giữ 1 gói GPU. Kết quả: FPS từ 1.5 (CPU) lên 10+ rồi 18.2 (GPU, webcam thật).
- **DB down xử lý chậm (~chục giây mới báo lỗi):** do timeout TCP mặc định của mạng ảo Docker Desktop trên Windows — fix bằng `connect_timeout=3` để trả lỗi nhanh, đúng yêu cầu NFR Reliability.
- **passlib/bcrypt không tương thích:** thư viện `passlib` cũ đọc thuộc tính đã bị gỡ khỏi `bcrypt` mới — ghim đúng version tương thích.

→ Thông điệp: các bug đều thuộc lớp "môi trường/hạ tầng", không phải sai logic nghiệp vụ; đã xử lý và có ghi chú để tái lập nếu cần.

### 5. Kế hoạch Giai đoạn 6 — Thực nghiệm (3-4 phút, cần nhất sự góp ý của thầy)
- Đang thu thập dữ liệu: 10-15 người (3 SV + bạn bè), mỗi người 5-8 ảnh enrollment + 10-15 ảnh test (điều kiện khác enrollment) + tập người lạ riêng để đo FAR.
- Sẽ đo Accuracy/Precision/Recall/F1/FAR + inference time trên test set tách biệt enrollment (chống data leakage).
- Chọn threshold qua ROC/F1-score.
- So sánh model: bắt buộc 1 cặp SCRFD vs YOLOv11n-face; thêm ArcFace vs FaceNet nếu còn thời gian.

### 6. Kế hoạch Giai đoạn 7 — Hoàn thiện (1-2 phút)
- Chạy thử liên tục ≥30 phút không crash, tinh chỉnh T_absence theo thực nghiệm.
- Quay video demo dự phòng (đã có sẵn kịch bản từ script demo Giai đoạn 2).
- Viết quyển 30-45 trang, chuẩn bị Q&A hội đồng.

### 7. Mốc thời gian còn lại
| Việc | Hạn |
|---|---|
| BCĐK2 (kèm số liệu FPS + demo GĐ1-2, giờ có thể cập nhật thêm GĐ3-5) | 27-28/07 |
| Kết thúc thực tập | 08/08 |
| Nộp quyển TTTN | 10-11/08 |

### 8. Đề xuất / câu hỏi CẦN xin ý kiến thầy (chuẩn bị sẵn, đừng để bị động)
- Xác nhận máy demo dùng đúng laptop cá nhân (Ryzen 5 5600H + RTX 3050) lúc bảo vệ — có cần phương án dự phòng nếu phòng bảo vệ bắt dùng máy khác/máy chiếu không?
- Với quy mô dữ liệu 10-15 người (thay vì 30-50 như đề xuất ban đầu, do giới hạn thời gian thu thập) — thầy có đồng ý số liệu Giai đoạn 6 lấy mẫu này làm minh chứng chính, và nêu rõ trong báo cáo đây là giới hạn thời gian chứ không phải giới hạn phương pháp?
- Nếu thiếu thời gian ở Giai đoạn 6-7, nhóm dự kiến cắt theo thứ tự đã thống nhất trước (bỏ quên-mật-khẩu-qua-email → chỉ so 1 cặp model → thống kê đơn giản) — thầy có ý kiến gì khác về thứ tự ưu tiên này không?
- Còn mục "Vai trò từng SV" và "Đề xuất với GVHD" trong BCĐK1 đang để trống — thầy có yêu cầu cụ thể gì cho phần này không?

---

## PHẦN Q&A READINESS — CÂU HỎI HỘI ĐỒNG/GVHD CÓ THỂ HỎI (đã chốt luận điểm từ trước, ôn lại trước buổi)

| Câu hỏi | Luận điểm trả lời |
|---|---|
| Tại sao không bắt buộc liveness detection? | Giới hạn phạm vi có chủ đích, đã nêu hướng phát triển cụ thể (eye-blink detection), tập trung nguồn lực vào pipeline chính + thực nghiệm so sánh model. |
| Cỡ mẫu 10-15 người có đủ ý nghĩa thống kê? | Có 10-15 ảnh test/người tách biệt enrollment + tập người lạ riêng đo FAR; đây là giới hạn thời gian thu thập, không phải giới hạn kỹ thuật của phương pháp. |
| So sánh YOLOv11n-face vs SCRFD có công bằng? | Nêu rõ chủ động hạn chế thiếu landmark của YOLO, tách riêng ảnh hưởng bước align khi phân tích kết quả recognition phía sau. |
| Threshold cố định hay adaptive? | Threshold xác định trên tập test đa điều kiện (sáng/tối, gần/xa, góc) để tìm 1 giá trị "robust" chung — trade-off đơn giản hóa có chủ đích, hướng phát triển là threshold thích nghi. |
| Tính "real-time" khi cần 3 frame mới ghi nhận có mâu thuẫn không? | Độ trễ thực tế ở FPS≥15 chỉ ~200ms — chấp nhận được, không phải ứng dụng an ninh cần phản ứng mili-giây. |
| Camera bỏ sót 1 lượt thì direction lệch ngược, xử lý sao? | Thừa nhận chủ động là điểm yếu cố hữu của mô hình 1 camera; đã có FR-16 (hiệu chỉnh thủ công, có audit) + current-status giúp phát hiện sớm; hướng phát triển là 2 camera tách luồng IN/OUT. |
| Người lạ đứng lâu có spam UnknownLog không? | Không — BR-12: 1 log/track session + cooldown 60s/camera. |
| Vì sao đổi từ "check-in/out 1 cặp/ngày" sang "access theo số lần"? | Bám đúng bản chất kiểm soát ra-vào tại 1 cổng — người dùng có thể ra vào nhiều lần/ngày, đã áp dụng theo đúng góp ý của thầy tại buổi review 13/07. |

---

## CHECKLIST CHUẨN BỊ MÁY TRƯỚC BUỔI DEMO

- [ ] `docker compose up -d` — xác nhận container `tttn_db` chạy (cổng 5433).
- [ ] Backend FastAPI chạy (`uvicorn`), kiểm tra `/health` trả `status: ok`.
- [ ] Frontend chạy (`npm run dev`), mở dashboard, đăng nhập bằng tài khoản **đã đổi mật khẩu** (không dùng `ChangeMe123` mặc định trước mặt thầy).
- [ ] Webcam test trước — cấp quyền trình duyệt, ánh sáng phòng đủ.
- [ ] Có ít nhất 1-2 người đã enroll sẵn trong hệ thống để demo nhận diện đúng (không chỉ demo Unknown).
- [ ] Chuẩn bị sẵn video dự phòng (`notebooks/01_webcam_pipeline_demo.py` bản quay màn hình) phòng khi demo live lỗi do mạng/máy chiếu.
- [ ] Đóng các app/tab không liên quan trên máy trước khi trình chiếu (tránh lộ thông tin cá nhân/thông báo).
