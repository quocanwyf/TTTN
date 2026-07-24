# SYSTEM ANALYSIS
## Hệ Thống Điểm Danh & Kiểm Soát Ra Vào Bằng Nhận Dạng Khuôn Mặt

**Phiên bản:** 2.2 (mentor review: bổ sung FR-09→13 dạng nice-to-have để lấp khoảng trống đánh số; thêm FR-16 Hiệu chỉnh thủ công; BR-12 Unknown anti-spam; BR-13 nguồn sự kiện; rủi ro direction desync)
**Ngày cập nhật:** 13/07/2026

---

## 1. MỤC TIÊU HỆ THỐNG

**Business Goal**
- Tự động hóa điểm danh/chấm công và kiểm soát ra-vào, giảm sai sót và gian lận (chấm công hộ).
- Cung cấp dữ liệu lịch sử ra/vào có thể tra cứu, thống kê phục vụ quản lý.
- Chứng minh năng lực nghiên cứu, ứng dụng AI thị giác máy tính vào bài toán thực tế, có chiều sâu học thuật (so sánh mô hình định lượng).

**Technical Goal**
- Pipeline real-time: Detection (SCRFD) → Alignment → Embedding (ArcFace) → Matching (Cosine similarity) → State machine điểm danh.
- Kiến trúc client-server tách rời (FastAPI + React), tách luồng WebSocket (streaming) và REST (CRUD/thống kê).
- Module thực nghiệm khoa học: đo lường và so sánh mô hình theo nhiều điều kiện môi trường.
- Cơ chế chống nhiễu/chống ghi trùng đáng tin cậy (n-frame + cooldown + presence-tracking + state machine).
- **Quy trình huấn luyện/thử nghiệm tách biệt khỏi môi trường vận hành:** train/fine-tune trên Google Colab (có GPU), sau đó đóng gói model (checkpoint/ONNX) đem về chạy trên môi trường local (conda env + VS Code) cho phần inference production.

---

## 2. STAKEHOLDERS

| Stakeholder | Vai trò | Mục tiêu | Quyền hạn | Tương tác với hệ thống |
|---|---|---|---|---|
| **Admin (Super Admin)** | Quản trị toàn hệ thống | Quản lý user, cấu hình, xem toàn bộ dữ liệu | Full CRUD User/Admin, cấu hình threshold, xem UnknownLog, quản lý role | Đăng nhập Dashboard, thao tác REST API |
| **Staff (Admin thường)** | Vận hành hàng ngày | Theo dõi điểm danh, xem báo cáo | CRUD User (giới hạn), xem lịch sử/thống kê, không sửa cấu hình hệ thống | Đăng nhập Dashboard với quyền hạn chế |
| **End-user (Người được điểm danh)** | Đối tượng được nhận diện | Được ghi nhận check-in/out chính xác, nhanh | Không truy cập hệ thống trực tiếp | Đứng trước camera |
| **Giảng viên hướng dẫn/Hội đồng** | Đánh giá học thuật | Đánh giá tính đúng đắn kỹ thuật, chiều sâu nghiên cứu | Yêu cầu demo, chất vấn số liệu | Xem báo cáo, xem demo |
| **Sinh viên thực hiện** | Nhà phát triển/nghiên cứu | Hoàn thành đúng tiến độ, đạt tiêu chí | Toàn quyền phát triển/train/deploy | Train trên Colab, code/chạy sản phẩm trên local (VS Code + conda) |

> **Chốt:** Bổ sung 2 role cụ thể cho bảng `Admin`: `super_admin` và `staff`, có phân quyền rõ ràng (xem FR-14).

---

## 3. FUNCTIONAL REQUIREMENTS

### 3.1 Nhóm Core (bắt buộc)

#### FR-01: Đăng ký người dùng (Enrollment)
- **Mô tả:** Admin chụp/upload 5–8 ảnh khuôn mặt người dùng mới, hệ thống trích embedding cho từng ảnh và lưu vào DB.
- **Độ ưu tiên:** Cao
- **Actor:** Admin/Staff
- **Input:** 5–8 ảnh khuôn mặt (đa góc, đa điều kiện sáng), thông tin cá nhân
- **Output:** 1 bản ghi `User` + N bản ghi `FaceEmbedding` (mỗi ảnh 1 embedding, N = 5–8)
- **Điều kiện trước:** Đã đăng nhập; mỗi ảnh chứa đúng 1 khuôn mặt rõ nét, qua được bước detect + align
- **Điều kiện sau:** User `is_active = true`, embeddings sẵn sàng cho matching

#### FR-02: Phát hiện khuôn mặt real-time
- **Mô tả:** Phát hiện khuôn mặt liên tục từ webcam, hỗ trợ nhiều khuôn mặt/frame.
- **Độ ưu tiên:** Cao — **Actor:** Hệ thống
- **Input:** Frame video từ webcam
- **Output:** Bounding box + 5 landmark/khuôn mặt
- **Điều kiện trước:** Webcam đang stream, model SCRFD đã load
- **Điều kiện sau:** Face crop chuyển sang align/embedding

#### FR-03: Nhận dạng & so khớp danh tính (đã chốt chiến lược multi-embedding)
- **Mô tả:** So khớp embedding vừa trích với **toàn bộ embedding còn hiệu lực** của từng user trong DB, lấy **similarity cao nhất (max similarity)** làm điểm quyết định.
- **Quyết định kỹ thuật (best practice):**
  - Dùng chiến lược **max similarity per user**, không dùng average.
  - *Lý do:* Average làm "loãng" embedding tốt bởi các embedding chụp góc xấu/thiếu sáng lúc enrollment → giảm recall. Max similarity tận dụng đúng bản chất: chỉ cần 1 trong 5–8 ảnh enrollment "gần" với ảnh nhận diện hiện tại là đủ để khẳng định danh tính — đây cũng là best practice phổ biến trong các hệ thống face verification (1:N search) thực tế.
  - Ràng buộc hiệu năng: với 30–50 user × 5–8 embedding ≈ 150–400 vector, so khớp toàn bộ bằng cosine similarity vẫn rất nhanh (không cần ANN/HNSW), `pgvector` chỉ cần index cơ bản hoặc thậm chí brute-force cũng đạt real-time.
  - Nếu về sau mở rộng lên hàng nghìn user, có thể chuyển sang lưu **centroid embedding** (trung bình) làm bước lọc sơ bộ (coarse search), rồi mới so max trong top-k — nhưng đây là hướng phát triển, ngoài phạm vi hiện tại.
- **Độ ưu tiên:** Cao — **Actor:** Hệ thống
- **Input:** Embedding 512-d vừa phát hiện
- **Output:** `user_id` + max similarity score, hoặc "Unknown" nếu max < threshold
- **Điều kiện trước:** User có ≥1 embedding còn hiệu lực (is_active); threshold đã cấu hình
- **Điều kiện sau:** Kết quả chuyển cho state machine điểm danh hoặc UnknownLog

#### FR-04: Ghi nhận sự kiện ra/vào (Access Event) theo số lần — Presence Tracking
> **[ĐÃ CẬP NHẬT theo góp ý GVHD — chuyển hướng từ "check-in/check-out 1 cặp/ngày" sang "Access Control theo số lần"]**
> Người dùng có thể ra/vào **nhiều lần trong ngày** (đúng bản chất bài toán kiểm soát ra vào bằng camera tại 1 cửa/cổng), không giới hạn ở đúng 1 lần check-in và 1 lần check-out mỗi ngày như thiết kế trước.

- **Mô tả:** Mỗi lượt một danh tính đi qua camera và thỏa đủ điều kiện chống nhiễu sẽ được ghi thành **1 bản ghi sự kiện (Access Event) độc lập**, mang một **hướng (direction)**: `IN` (vào) hoặc `OUT` (ra). Hướng của sự kiện mới được xác định bằng cách **đảo chiều so với sự kiện gần nhất của chính người đó** (không ràng buộc theo ngày): nếu sự kiện gần nhất là `OUT` hoặc chưa có sự kiện nào → sự kiện mới là `IN`; nếu sự kiện gần nhất là `IN` → sự kiện mới là `OUT`. Kết hợp 3 cơ chế chống nhiễu: **n-frame liên tiếp**, **cooldown**, và **presence tracking (rời khung hình → quay lại)**.
- **Quyết định nghiệp vụ (chốt logic — best practice cho bài toán access control bằng camera đơn):**

  **Cơ chế Presence Tracking (giải quyết case "đứng nói chuyện >5 phút"):**
  - Mỗi danh tính được theo dõi bởi một **Track Session**: bắt đầu khi khuôn mặt xuất hiện liên tục trong khung hình, kết thúc khi khuôn mặt **biến mất khỏi khung hình liên tục ≥ T_absence giây** (đề xuất T_absence = 3–5 giây, để loại trừ mất frame tạm thời do che khuất/quay đầu thoáng qua).
  - **Quy tắc:** Chỉ phát sinh **1 sự kiện Access cho mỗi Track Session**, tại thời điểm frame thứ 3 liên tiếp match cùng danh tính với similarity > threshold (điều kiện n-frame vẫn giữ nguyên để chống nhận nhầm tức thời).
  - Một Track Session mới (sau khi đã vắng mặt ≥ T_absence) mới được phép sinh sự kiện Access tiếp theo → **hướng sự kiện luôn đảo ngược so với sự kiện gần nhất**, và có thể lặp lại nhiều vòng `IN`→`OUT`→`IN`→`OUT`... trong cùng 1 ngày, không có khái niệm "kết thúc chu kỳ điểm danh trong ngày".
  - **Cooldown (giữ lại như lớp bảo vệ thứ 2):** áp dụng cooldown tối thiểu 5 phút giữa 2 sự kiện liên tiếp của cùng người, đề phòng trường hợp presence-tracking bị nhiễu (ví dụ camera giật, mất frame dài bất thường khiến hệ thống hiểu nhầm là 1 track mới).
  - **Kết quả:** người đứng nói chuyện trước camera 10 phút liên tục (không rời khung hình) → chỉ tính là **1 track session duy nhất**, không phát sinh sự kiện, vì không có sự kiện "biến mất rồi quay lại". Ngược lại, người ra vào cổng 5 lần trong ngày (VD: đi ăn trưa, ra ngoài mua đồ...) → hệ thống ghi nhận đủ **5 sự kiện Access** (`IN, OUT, IN, OUT, IN`), đúng với bản chất Access Control.
  - Đây là kết hợp giữa 2 lớp phòng vệ (event-based qua presence + time-based qua cooldown), là best practice trong các hệ thống access control để tránh single-point-of-failure của một cơ chế duy nhất.

- **Độ ưu tiên:** Cao — **Actor:** Hệ thống
- **Input:** Danh tính đã match, timestamp, trạng thái xuất hiện/biến mất trong khung hình
- **Output:** 1 bản ghi `AccessLog` mới được **tạo (INSERT)** — không bao giờ UPDATE bản ghi cũ
- **Điều kiện trước:** Track session mới (đã qua T_absence kể từ lần match trước) + 3-frame liên tiếp match + similarity > threshold + không vi phạm cooldown
- **Điều kiện sau:** 1 bản ghi `AccessLog` được ghi nhận với `direction` xác định theo quy tắc đảo chiều ở trên; không giới hạn số lượng sự kiện/ngày/người

#### FR-05: Ghi log trường hợp Unknown
- **Mô tả:** Khi similarity max < threshold với mọi user, lưu ảnh cắt khuôn mặt + thời điểm.
- **Độ ưu tiên:** Cao — **Actor:** Hệ thống
- **Input:** Face crop, timestamp, camera_id
- **Output:** Bản ghi `UnknownLog`
- **Điều kiện trước:** Không có match hợp lệ
- **Điều kiện sau:** Ảnh + metadata lưu trữ theo chính sách retention (xem mục Business Rules – Data Privacy)

#### FR-06: Giao diện quản lý (CRUD User, lịch sử, thống kê)
- **Mô tả:** Dashboard quản lý user (bao gồm soft-delete), xem lịch sử, thống kê.
- **Độ ưu tiên:** Cao — **Actor:** Admin/Staff
- **Input:** Thao tác CRUD, bộ lọc
- **Output:** Danh sách user, bảng lịch sử, biểu đồ thống kê
- **Điều kiện trước:** Đã đăng nhập, đủ quyền theo role
- **Điều kiện sau:** Dữ liệu hiển thị chính xác

#### FR-07: Module đánh giá hiệu năng
- **Mô tả:** Đo và xuất báo cáo Accuracy/Precision/Recall/F1/FPS/Inference time theo điều kiện thử nghiệm, dựa trên **bộ test set có ground truth**.
- **Quyết định bổ sung — Quy trình gán nhãn/test set (best practice khoa học):**
  - Tách riêng: **Enrollment set** (5–8 ảnh/người dùng để đăng ký vào hệ thống) và **Test set** (ảnh/video riêng biệt, KHÔNG trùng với enrollment set, có gán nhãn danh tính thật — ground truth) để tránh data leakage khi tính Accuracy.
  - Test set nên bao gồm: ảnh dương (đúng người trong DB, chụp ở các điều kiện sáng/khoảng cách/góc khác nhau) và ảnh âm (người không có trong DB, để đánh giá khả năng nhận "Unknown" đúng — tức đo cả False Acceptance Rate).
  - Với 30–50 người, đề xuất tối thiểu 10–15 ảnh test/người (không trùng ảnh enrollment) + 1 tập ảnh "người lạ" riêng.
- **Độ ưu tiên:** Cao — **Actor:** Sinh viên
- **Input:** Test set có ground truth, điều kiện thử nghiệm
- **Output:** Bản ghi `EvaluationResult`
- **Điều kiện trước:** Test set đã tách biệt khỏi enrollment set
- **Điều kiện sau:** Kết quả lưu DB, sẵn sàng so sánh

#### FR-08: So sánh mô hình (Model Benchmarking)
- **Mô tả:** So sánh SCRFD vs YOLOv11n-face (detection), ArcFace vs FaceNet (recognition) trên cùng test set.
- **Độ ưu tiên:** Cao — **Actor:** Sinh viên
- **Input:** Test set, các model
- **Output:** Bảng/biểu đồ so sánh
- **Ghi chú:** Phải nêu rõ hạn chế nếu YOLOv11n-face thiếu landmark (cần bước align riêng, ảnh hưởng gián tiếp kết quả recognition phía sau).

### 3.2 Nhóm Nice-to-have: FR-09 → FR-13 (NGOÀI phạm vi Core)

> Giữ nguyên dải mã số FR-09 → FR-13 cho các hạng mục nice-to-have đã loại khỏi phạm vi bắt buộc — tránh khoảng trống đánh số giữa FR-08 và FR-14 gây hiểu nhầm "thiếu tài liệu". Chỉ triển khai nếu còn thời gian sau khi hoàn thành toàn bộ Core; không tính vào Acceptance Criteria.

- **FR-09 — Liveness Detection (chống giả mạo ảnh/video):** hướng đề xuất eye-blink detection — đã nêu trong Risks và Q&A Readiness.
- **FR-10 — Xuất báo cáo Excel/PDF:** sequence đã thiết kế sẵn (tài liệu Sequence, mục 9) nhưng không bắt buộc triển khai.
- **FR-11 — Cảnh báo real-time người lạ (notification nâng cao):** phạm vi hiện tại chỉ hiển thị UnknownLog trên Dashboard.
- **FR-12 — Hỗ trợ IP Camera (RTSP)/đa camera:** schema đã chuẩn bị sẵn (bảng `Camera`) nhưng phạm vi chỉ 1 webcam.
- **FR-13 — Tích hợp khóa cửa vật lý (relay/turnstile):** ngoài phạm vi phần cứng (xem Constraints).

### 3.3 Nhóm bổ sung mới (đã chốt)

#### FR-14: Authentication & Authorization cho Admin
- **Mô tả:** Đăng nhập, đăng xuất, đổi mật khẩu, quên mật khẩu (reset qua email hoặc cơ chế đơn giản do đây là đồ án — có thể dùng OTP giả lập/reset link).
- **Độ ưu tiên:** Cao — **Actor:** Admin/Staff
- **Input:** username/password (login), mật khẩu cũ/mới (đổi mật khẩu), email (quên mật khẩu)
- **Output:** JWT access token (+ refresh token nếu triển khai), trạng thái đổi mật khẩu thành công
- **Điều kiện trước:** Tài khoản tồn tại, `is_active = true`
- **Điều kiện sau:** Token hợp lệ được cấp; mật khẩu được hash lại (bcrypt) nếu đổi
- **Business rule kèm theo:**
  - JWT access token hết hạn sau khoảng thời gian ngắn (đề xuất 30–60 phút), có thể dùng refresh token hết hạn dài hơn (7 ngày) — best practice chuẩn JWT.
  - Password bắt buộc hash bằng **bcrypt** (hoặc argon2), không lưu plaintext dưới bất kỳ hình thức nào.
  - Phân quyền theo role: `super_admin` (full quyền) và `staff` (giới hạn — không được sửa cấu hình threshold, không quản lý tài khoản Admin khác).

#### FR-15: Soft-delete / Vô hiệu hóa User
- **Mô tả:** Khi Admin "xóa" User, hệ thống thực hiện **soft-delete**: đặt cờ `is_active = false`, không xóa vật lý bản ghi.
- **Độ ưu tiên:** Cao — **Actor:** Admin
- **Lý do chốt soft-delete (best practice):**
  - Bảo toàn tính toàn vẹn tham chiếu (referential integrity) với `AccessLog`, `FaceEmbedding`, `EvaluationResult` — tránh lỗi khóa ngoại hoặc mất lịch sử khi truy vấn báo cáo cũ.
  - User bị `is_active = false` sẽ **bị loại khỏi vòng lặp matching** (FR-03) — không còn được nhận diện, nhưng lịch sử AccessLog trước đó vẫn nguyên vẹn để tra cứu/thống kê.
  - Cho phép "khôi phục" user nếu xóa nhầm — nghiệp vụ thực tế thường cần tính năng này.
- **Input:** user_id cần vô hiệu hóa
- **Output:** User có `is_active = false`; các `FaceEmbedding` liên quan cũng được đánh dấu `is_active = false` để loại khỏi matching
- **Điều kiện trước:** User tồn tại, đang active
- **Điều kiện sau:** User không còn xuất hiện trong danh sách active, không còn được nhận diện, nhưng dữ liệu lịch sử vẫn truy vấn được

#### FR-16: Hiệu chỉnh thủ công sự kiện ra/vào (Manual Access Correction) — [MỚI, mentor review 13/07/2026]
- **Mô tả:** Super Admin có thể tạo thủ công 1 bản ghi `AccessLog` (chọn user, direction, thời điểm, ghi chú) để hiệu chỉnh khi hệ thống bỏ sót lượt ra/vào.
- **Lý do bắt buộc phải có:** Cơ chế xác định direction bằng **đảo chiều so với sự kiện gần nhất** (FR-04) có một điểm yếu cố hữu: nếu camera bỏ sót 1 lượt (VD: user đi ra nhưng cúi mặt/đi quá nhanh → không ghi nhận `OUT`), toàn bộ chuỗi direction sau đó bị **lệch ngược vĩnh viễn** (lần vào tiếp theo bị ghi thành `OUT`), và hệ thống **không có cơ chế tự phục hồi**. Đây là câu hỏi hội đồng gần như chắc chắn sẽ đặt ra — FR-16 là lời giải trực tiếp với chi phí triển khai rất thấp (1 API INSERT + 1 form đơn giản).
- **Độ ưu tiên:** Cao — **Actor:** Super Admin
- **Input:** user_id, direction (IN/OUT), event_time (mặc định now), ghi chú (tùy chọn)
- **Output:** 1 bản ghi `AccessLog` với `source = 'MANUAL'` và `created_by_admin` = admin thực hiện
- **Điều kiện trước:** Đăng nhập quyền super_admin; user tồn tại; `event_time` phải mới hơn sự kiện gần nhất của user (bảng AccessLog là immutable — không sửa lại quá khứ, chỉ "nắn" chuỗi từ thời điểm hiện tại trở đi)
- **Điều kiện sau:** Chuỗi direction của user được nắn lại; các sự kiện tự động tiếp theo đảo chiều dựa trên sự kiện manual này như bình thường (state luôn derive từ bản ghi mới nhất, không phân biệt nguồn)

---

## 4. NON-FUNCTIONAL REQUIREMENTS

**Performance**
- FPS ≥ 15 trên webcam thông thường.
- Matching max-similarity trên ~150–400 embedding vẫn đảm bảo real-time (không cần ANN ở quy mô này).

**Security**
- JWT + refresh token; password hash bằng bcrypt.
- Phân quyền `super_admin`/`staff` rõ ràng (RBAC đơn giản).
- Dữ liệu sinh trắc học (ảnh, embedding) cần hạn chế quyền truy cập file hệ thống (không public URL trực tiếp tới ảnh UnknownLog/enrollment).

**Reliability**
- Cơ chế 3-frame + cooldown + presence-tracking giảm tối đa false positive trong điểm danh.
- **Error handling hạ tầng (bổ sung mới — best practice bắt buộc cho sản phẩm demo):**
  - Mất kết nối webcam: hệ thống phải phát hiện (timeout đọc frame), hiển thị trạng thái lỗi trên Dashboard, tự động thử kết nối lại (retry với backoff), không crash toàn bộ backend.
  - DB down: API trả về lỗi có kiểm soát (503/500 kèm message), pipeline nhận diện tạm dừng ghi log thay vì crash, có cơ chế buffer tạm (ví dụ queue in-memory ngắn hạn) nếu khả thi.
  - Model load fail (thiếu checkpoint/sai đường dẫn): hệ thống phải fail-fast khi khởi động với log lỗi rõ ràng, không cho phép chạy pipeline ở trạng thái model rỗng.
  - Toàn bộ lỗi nghiêm trọng phải được ghi log (structured logging, ví dụ Python `logging` + file log hoặc console) để phục vụ debug khi demo.

**Scalability**
- Kiến trúc cho phép mở rộng sau này (nhiều camera, LAN/Cloud) — ngoài phạm vi hiện tại.

**Maintainability**
- Tách pipeline train (Colab) và pipeline serving (local) rõ ràng: model sau khi train/fine-tune trên Colab được export dưới dạng checkpoint chuẩn (`.pth`/`.onnx`) kèm versioning (tên file có version/ngày), tải về và load trong conda env local, không phụ thuộc runtime Colab.
- Version control bằng Git, tách nhánh rõ ràng cho phần train-experiment và phần product code.

**Availability**
- Không có SLA chính thức; tiêu chí thực tế là "chạy ổn định trong buổi demo/bảo vệ".

**Usability**
- Dashboard trực quan, dễ demo.

**Compatibility**
- Chuẩn hóa `VideoCapture`/RTSP để tương thích IP Camera tương lai.
- Trình duyệt hỗ trợ WebSocket hiện đại.

---

## 5. BUSINESS RULES (đã chốt đầy đủ)

1. **N-frame liên tiếp:** cần 3 frame liên tiếp cùng danh tính, similarity > threshold, mới ghi nhận sự kiện.
2. **Presence Tracking (mới):** một sự kiện điểm danh chỉ được sinh ra khi bắt đầu 1 Track Session mới — tức là khuôn mặt phải **biến mất khỏi khung hình liên tục ≥ T_absence (3–5 giây)** rồi xuất hiện lại, trước khi được phép tính sự kiện tiếp theo.
3. **Cooldown:** tối thiểu 5 phút giữa 2 sự kiện liên tiếp của cùng người, là lớp bảo vệ bổ sung song song với Presence Tracking.
4. **[ĐÃ CẬP NHẬT — Access Control theo số lần]** Không còn state machine 3 trạng thái/ngày (`chưa vào → đã vào → đã ra`). Thay vào đó: mỗi sự kiện Access mới có `direction` **đảo ngược** so với sự kiện gần nhất của cùng user (không ràng buộc theo ngày). Người dùng có thể ra/vào **nhiều lần trong ngày** — mỗi lần là 1 bản ghi `AccessLog` độc lập (INSERT, không UPDATE). Không có "terminal state" trong ngày.
5. **Multi-embedding matching:** dùng chiến lược **max similarity** trên toàn bộ embedding active của mỗi user (không dùng average).
6. **Unknown handling:** similarity max < threshold với mọi user active → gắn nhãn Unknown, lưu log ảnh + timestamp.
7. **Threshold không hardcode:** xác định qua ROC curve/tối ưu F1-score trên tập test riêng biệt (không trùng enrollment set).
8. **Không train from-scratch:** chỉ pretrained + fine-tune threshold; **train/fine-tune thực hiện trên Google Colab**, sau đó export checkpoint đem về local để inference.
9. **Soft-delete:** xóa user = đặt `is_active = false`, không xóa vật lý; loại khỏi vòng lặp matching nhưng giữ nguyên lịch sử AccessLog.
10. **Authentication:** đăng nhập/đăng xuất/đổi mật khẩu/quên mật khẩu là chức năng bắt buộc (FR-14); password hash bcrypt; JWT có thời hạn.
11. **Data Privacy (chính sách dữ liệu sinh trắc học — chốt để đưa vào báo cáo):**
    - Ảnh enrollment (FaceEmbedding gốc) được lưu trữ trong suốt vòng đời sử dụng của hệ thống (phục vụ matching), gắn với `is_active` của User — khi user bị soft-delete, ảnh vẫn giữ nhưng không dùng cho matching nữa.
    - Ảnh UnknownLog có chính sách retention riêng: **đề xuất tự động xóa sau 30 ngày** (cấu hình được), nhằm giảm rủi ro lưu trữ dữ liệu sinh trắc học không cần thiết của người không xác định.
    - Đây là **giả định/phạm vi đồ án** — trong môi trường thực tế production sẽ cần chính sách consent, tuân thủ quy định bảo vệ dữ liệu cá nhân (ví dụ Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân tại Việt Nam), nhưng nằm ngoài phạm vi triển khai của đồ án — chỉ nêu như hướng phát triển/nhận thức rủi ro.
12. **Unknown anti-spam (mới — mentor review):** mỗi track session Unknown (khuôn mặt lạ xuất hiện liên tục trong khung hình) chỉ ghi **1 bản ghi UnknownLog duy nhất**; áp dụng thêm cooldown 60 giây/camera giữa 2 lần ghi Unknown. Nếu không có rule này, một người lạ đứng 1 phút trước camera sẽ sinh ~900 bản ghi + ảnh (15 FPS × 60s) — spam cả DB lẫn storage.
13. **Nguồn sự kiện Access (mới — đi kèm FR-16):** mỗi bản ghi `AccessLog` có `source ∈ {AUTO, MANUAL}`. Sự kiện MANUAL (hiệu chỉnh thủ công) kèm `created_by_admin` để audit; về mặt logic đảo chiều, sự kiện MANUAL có giá trị ngang sự kiện AUTO.

---

## 6. CONSTRAINTS

- 1 webcam, không đồng bộ đa camera.
- Không nhận diện khi đeo khẩu trang.
- Không tích hợp khóa cửa vật lý.
- Không deploy cloud/production quy mô lớn; **chạy inference tại local (conda env + VS Code)**.
- Không train from-scratch; **train/fine-tune (nếu cần) trên Google Colab**, không train trực tiếp trên máy local.
- Quy mô dữ liệu: 30–50 người, 5–8 ảnh enrollment/người + test set riêng biệt (không trùng enrollment).
- Giới hạn thời gian đồ án.

---

## 7. ASSUMPTIONS

- Môi trường thử nghiệm được kiểm soát chủ động khi thu thập dữ liệu.
- Người dùng hợp tác khi enrollment.
- Webcam đủ chất lượng để đạt FPS ≥ 15, Accuracy ≥ 90%.
- Không có song sinh giống hệt nhau trong tập dữ liệu.
- Máy chạy inference local có cấu hình đủ (CPU hoặc GPU rời) để đạt FPS mục tiêu — **cần nêu rõ cấu hình máy demo thực tế trong báo cáo** vì ảnh hưởng trực tiếp đến khả năng đạt FPS ≥ 15 khi không có GPU.
- Google Colab chỉ dùng cho giai đoạn train/fine-tune/thử nghiệm ban đầu, sản phẩm cuối cùng chạy hoàn toàn offline tại local, không phụ thuộc runtime Colab lúc demo.
- Checkpoint model xuất ra từ Colab tương thích với phiên bản thư viện (`insightface`, `ultralytics`, `torch`...) cài trong conda env local — cần chốt version cụ thể để tránh lỗi tương thích.

---

## 8. RISKS

**Rủi ro kỹ thuật:**
- FPS ≥ 15 khó đạt trên máy không GPU khi chạy đồng thời detection + recognition + WebSocket.
- Threshold tối ưu trên tập nhỏ (30–50 người) có thể không tổng quát hóa tốt.
- YOLOv11n-face thiếu landmark → cần align riêng, ảnh hưởng công bằng khi so sánh.
- Lệch phiên bản thư viện giữa môi trường Colab (train) và local (serving) — rủi ro mới phát sinh từ quy trình train/serving tách biệt, cần pin chính xác version trong `requirements.txt`/`environment.yml`.
- pgvector — rủi ro triển khai môi trường nếu chưa quen cài extension Postgres.
- Presence-tracking (T_absence) có thể bị ảnh hưởng bởi việc camera mất frame tạm thời (lag) → có thể tạo track session giả, cần tinh chỉnh ngưỡng T_absence qua thực nghiệm.

**Rủi ro nghiệp vụ:**
- **Lệch chuỗi direction (direction desync):** cơ chế đảo chiều phụ thuộc 100% vào việc không bỏ sót sự kiện — camera bỏ sót 1 lượt ra/vào sẽ làm mọi sự kiện sau đó ngược hướng, không tự phục hồi. Giảm thiểu: FR-16 (hiệu chỉnh thủ công có audit) + API current-status trên Dashboard giúp Admin phát hiện lệch sớm.
- Không có liveness detection bắt buộc → dễ bị chất vấn về chống giả mạo ảnh/video.
- Dữ liệu sinh trắc học nhạy cảm — cần chính sách retention rõ ràng (đã chốt ở Business Rule #11) để tránh bị hội đồng đặt câu hỏi về đạo đức.
- Tiêu chí "demo không crash" phụ thuộc môi trường phòng bảo vệ thực tế (ánh sáng, số người) khác với môi trường test.
- 2 người đứng gần nhau, che khuất một phần khuôn mặt → rủi ro nhận nhầm/bỏ sót.

---

## 9. ACCEPTANCE CRITERIA

Hệ thống hoàn thành khi đáp ứng đồng thời:
1. Accuracy ≥ 90% trong điều kiện chuẩn (đủ sáng, chính diện), đo trên test set tách biệt khỏi enrollment set.
2. FPS ≥ 15 trên webcam thông thường khi chạy inference tại local.
3. Toàn bộ FR Core (FR-01 → FR-08) và FR bổ sung (FR-14, FR-15, FR-16) hoạt động đúng.
4. Logic chống nhận nhầm/ghi trùng hoạt động đúng: minh chứng được bằng test case cụ thể cho cả 3 lớp — n-frame, presence-tracking, cooldown.
5. Threshold matching được xác định qua ROC/F1-score trên test set độc lập.
6. Báo cáo so sánh định lượng ≥ 2 cặp model (detection & recognition) với đầy đủ chỉ số theo từng điều kiện.
7. Dashboard đầy đủ: CRUD (kèm soft-delete), Authentication (login/logout/đổi-quên mật khẩu), lịch sử, thống kê, xuất báo cáo so sánh model.
8. Hệ thống có error handling cơ bản cho 3 tình huống hạ tầng: mất webcam, DB down, model load fail — không crash toàn bộ ứng dụng.
9. Hệ thống chạy ổn định liên tục trong buổi demo/bảo vệ.
10. Quy trình train (Colab) → export checkpoint → load tại local được tài liệu hóa rõ ràng, tái lập được (reproducible).

---

## 10. CHUẨN BỊ CHO BUỔI BẢO VỆ (Q&A Readiness — đã chốt luận điểm)

| Câu hỏi dự kiến | Luận điểm trả lời đã chốt |
|---|---|
| Tại sao không bắt buộc liveness detection? | Giới hạn phạm vi có chủ đích (nêu rõ trong "không làm"), đã có hướng phát triển cụ thể (eye-blink), tập trung nguồn lực vào pipeline chính + thực nghiệm so sánh model — đúng trọng tâm học thuật của đồ án. |
| Cỡ mẫu 30–50 người có đủ ý nghĩa thống kê? | Trình bày rõ số lượng ảnh test/người (10–15, tách biệt enrollment), có tập ảnh người lạ để đo FAR, nêu rõ đây là giới hạn thời gian đồ án chứ không phải giới hạn kỹ thuật của phương pháp. |
| So sánh YOLOv11n-face vs SCRFD có công bằng? | Nêu rõ hạn chế landmark ngay trong báo cáo (minh bạch chủ động), tách riêng ảnh hưởng của bước align khi phân tích kết quả recognition phía sau. |
| Threshold cố định hay adaptive theo điều kiện? | Threshold được xác định trên tập test đa điều kiện (sáng/tối, gần/xa, góc) để tìm 1 threshold "robust" chung — nêu rõ đây là trade-off đơn giản hóa có chủ đích, hướng phát triển là threshold thích nghi theo điều kiện ánh sáng đo được. |
| Tính "real-time" khi cần 3 frame mới ghi nhận? | Độ trễ thực tế chỉ vài trăm ms (3 frame ở FPS ≥ 15 ≈ 200ms), hoàn toàn chấp nhận được trong ngữ cảnh điểm danh (không phải ứng dụng an ninh yêu cầu phản ứng tức thời mili-giây). |
| Camera bỏ sót 1 lượt ra/vào thì chuỗi direction bị lệch ngược, xử lý thế nào? | Thừa nhận chủ động: đây là điểm yếu cố hữu của mô hình 1 camera/1 cổng suy luận direction bằng đảo chiều (thay vì 2 camera vào/ra tách luồng). Giải pháp trong phạm vi: (1) 3 lớp chống nhiễu giảm thiểu bỏ sót/ghi trùng; (2) FR-16 — Super Admin hiệu chỉnh thủ công, sự kiện có `source=MANUAL` + audit người thao tác; (3) API current-status giúp phát hiện lệch sớm. Hướng phát triển: 2 camera tách luồng IN/OUT hoặc kết hợp cảm biến hướng di chuyển. |
| Người lạ đứng lâu trước camera có làm spam UnknownLog không? | Không — BR-12: mỗi track session Unknown chỉ ghi 1 bản ghi, kèm cooldown 60s/camera; tương tự triết lý presence-tracking của luồng match. |
| Tại sao chuyển từ "check-in/check-out 1 cặp/ngày" sang "Access Control theo số lần"? | Bám sát đúng bản chất bài toán **kiểm soát ra vào bằng camera tại 1 cửa/cổng** (theo góp ý GVHD) — thực tế người dùng có thể ra/vào nhiều lần trong ngày (đi ăn trưa, ra ngoài công tác...), không thể giả định cứng "1 lần vào buổi sáng, 1 lần ra buổi chiều" như mô hình chấm công văn phòng truyền thống. Thiết kế mới tổng quát hơn, đồng thời vẫn giữ nguyên toàn bộ 3 lớp chống nhiễu (n-frame, presence-tracking, cooldown) đã được đánh giá kỹ ở vòng trước. |

---

## GHI CHÚ QUY TRÌNH PHÁT TRIỂN (Train vs Serve)

- **Giai đoạn Train/Fine-tune:** thực hiện trên Google Colab (tận dụng GPU miễn phí) — áp dụng cho việc fine-tune threshold, thử nghiệm YOLOv11n-face trên WIDER FACE (nếu cần fine-tune thêm), và chạy các thực nghiệm so sánh cần nhiều compute.
- **Giai đoạn Serve/Product:** chạy hoàn toàn tại local trong conda environment, code chính bằng VS Code. Checkpoint/model weight được export từ Colab (ví dụ qua Google Drive hoặc download trực tiếp) và đặt vào thư mục model cố định trong dự án local.
- **Khuyến nghị:** cố định (pin) phiên bản các thư viện chính (`torch`, `insightface`, `ultralytics`, `onnxruntime`...) giống nhau giữa 2 môi trường bằng file `requirements.txt` hoặc `environment.yml`, để tránh lỗi tương thích khi load checkpoint train từ Colab vào local.
