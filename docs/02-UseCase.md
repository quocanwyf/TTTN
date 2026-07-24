# USE CASE ANALYSIS
## Hệ Thống Điểm Danh & Kiểm Soát Ra Vào Bằng Nhận Dạng Khuôn Mặt

**Phiên bản:** 1.2 (mentor review 13/07/2026: thêm UC-23 hiệu chỉnh thủ công (FR-16); sửa điều kiện enrollment tối thiểu 5 ảnh hợp lệ; sửa quan hệ UC-18→UC-17 từ «include» thành precondition)
**Ngày tạo:** 04/07/2026
**Vai trò thực hiện:** Software Architect
**Phạm vi:** Dựa trên tài liệu đề tài đã chốt + System Analysis (Requirement) đã phân tích trước đó. Không bổ sung chức năng ngoài phạm vi.

---

## 1. DANH SÁCH ACTOR

| Actor | Loại | Mô tả |
|---|---|---|
| **Super Admin** | Primary (Human) | Quản trị toàn quyền: quản lý user, cấu hình threshold, quản lý tài khoản Admin |
| **Staff** | Primary (Human) | Vận hành hàng ngày: CRUD user giới hạn, xem lịch sử/thống kê |
| **Camera System** | Primary (System/Device) | Webcam — nguồn cấp video stream đầu vào |
| **Recognition Engine** | Secondary (System nội bộ) | Pipeline AI (detection + alignment + embedding + matching) — actor hệ thống tự động kích hoạt các use case nhận diện |
| **Scheduler/System Clock** | Secondary (System) | Kích hoạt các tác vụ tự động theo thời gian (retention cleanup ảnh Unknown) |

> **Ghi chú:** "End-user" (người được điểm danh) **không phải actor** theo đúng nghĩa UML use case vì họ không chủ động khởi tạo tương tác với hệ thống (không thao tác UI/API) — họ chỉ là đối tượng bị camera ghi nhận thụ động. Vai trò của họ được mô hình hóa gián tiếp qua actor **Camera System** kích hoạt luồng nhận diện. Đây là quyết định mô hình hóa chuẩn UML, không phải thiếu sót.

---

## 2. DANH SÁCH USE CASE

| Nhóm | Mã | Use Case |
|---|---|---|
| Authentication | UC-01 | Đăng nhập |
| | UC-02 | Đăng xuất |
| | UC-03 | Đổi mật khẩu |
| | UC-04 | Quên mật khẩu (reset) |
| Quản lý người dùng | UC-05 | Đăng ký người dùng (Enrollment) |
| | UC-06 | Cập nhật thông tin người dùng |
| | UC-07 | Vô hiệu hóa người dùng (soft-delete) |
| | UC-08 | Khôi phục người dùng |
| | UC-09 | Xem danh sách người dùng |
| Nhận diện & Điểm danh | UC-10 | Phát hiện khuôn mặt real-time |
| | UC-11 | Trích xuất & So khớp danh tính |
| | UC-12 | Ghi nhận sự kiện ra/vào (Access Event) |
| | UC-13 | Ghi log Unknown |
| Tra cứu & Báo cáo | UC-14 | Xem lịch sử ra/vào |
| | UC-15 | Xem thống kê theo ngày/người |
| | UC-16 | Xem log Unknown |
| Đánh giá & Thực nghiệm | UC-17 | Chạy đánh giá hiệu năng mô hình |
| | UC-18 | So sánh mô hình (Benchmarking) |
| | UC-19 | Xem báo cáo so sánh mô hình |
| Vận hành/Bảo trì | UC-20 | Cấu hình threshold matching |
| | UC-21 | Dọn dẹp ảnh Unknown quá hạn (retention) |
| | UC-22 | Giám sát trạng thái kết nối Camera |
| | UC-23 | Hiệu chỉnh sự kiện ra/vào thủ công (FR-16) |

---

## 3. ĐẶC TẢ CHI TIẾT TỪNG USE CASE

### UC-01: Đăng nhập
- **Mục tiêu:** Xác thực Admin/Staff để cấp quyền truy cập Dashboard
- **Actor:** Super Admin, Staff
- **Precondition:** Tài khoản tồn tại, `is_active = true`
- **Postcondition:** JWT access token (+ refresh token) được cấp; phiên đăng nhập bắt đầu
- **Main Flow:**
  1. Actor nhập username/password
  2. Hệ thống kiểm tra thông tin đăng nhập
  3. Hệ thống xác thực đúng → cấp JWT token
  4. Actor được chuyển vào Dashboard theo đúng role
- **Alternative Flow:** Không có
- **Exception Flow:**
  - E1: Sai username/password → hiển thị lỗi, không cấp token
  - E2: Tài khoản bị vô hiệu hóa (`is_active = false`) → từ chối đăng nhập
- **Business Rule liên quan:** BR-10 (Authentication), password hash bcrypt, JWT có thời hạn
- **Include/Extend:** Không

### UC-02: Đăng xuất
- **Mục tiêu:** Kết thúc phiên làm việc, vô hiệu hóa token hiện tại
- **Actor:** Super Admin, Staff
- **Precondition:** Đã đăng nhập (có token hợp lệ)
- **Postcondition:** Token bị vô hiệu hóa/xóa khỏi client
- **Main Flow:**
  1. Actor chọn "Đăng xuất"
  2. Hệ thống hủy token phía client (và/hoặc blacklist token phía server nếu có refresh token)
- **Alternative/Exception Flow:** Không đáng kể
- **Business Rule liên quan:** BR-10
- **Include/Extend:** Không

### UC-03: Đổi mật khẩu
- **Mục tiêu:** Cho phép actor tự thay đổi mật khẩu khi đang đăng nhập
- **Actor:** Super Admin, Staff
- **Precondition:** Đã đăng nhập
- **Postcondition:** Mật khẩu mới được hash và lưu
- **Main Flow:**
  1. Actor nhập mật khẩu cũ + mật khẩu mới
  2. Hệ thống xác minh mật khẩu cũ đúng
  3. Hash mật khẩu mới (bcrypt), cập nhật DB
- **Alternative Flow:** Không có
- **Exception Flow:** E1: Mật khẩu cũ sai → từ chối cập nhật
- **Business Rule liên quan:** BR-10
- **Include/Extend:** Không (precondition yêu cầu đã đăng nhập, không phải include trực tiếp trong luồng)

### UC-04: Quên mật khẩu (reset)
- **Mục tiêu:** Khôi phục quyền truy cập khi quên mật khẩu
- **Actor:** Super Admin, Staff
- **Precondition:** Tài khoản tồn tại với email hợp lệ
- **Postcondition:** Mật khẩu được đặt lại
- **Main Flow:**
  1. Actor yêu cầu reset qua email/username
  2. Hệ thống sinh reset token/OTP, gửi tới email
  3. Actor nhập mật khẩu mới kèm token
  4. Hệ thống xác thực token, cập nhật mật khẩu mới (hash)
- **Alternative Flow:** Không có
- **Exception Flow:**
  - E1: Email không tồn tại → thông báo chung chung (không tiết lộ tài khoản tồn tại hay không — best practice bảo mật)
  - E2: Token hết hạn/không hợp lệ → từ chối reset
- **Business Rule liên quan:** BR-10
- **Include/Extend:** Không

### UC-05: Đăng ký người dùng (Enrollment)
- **Mục tiêu:** Thêm người dùng mới vào hệ thống kèm dữ liệu khuôn mặt
- **Actor:** Super Admin, Staff
- **Precondition:** Đã đăng nhập; có 5–8 ảnh khuôn mặt hợp lệ
- **Postcondition:** Bản ghi `User` + N bản ghi `FaceEmbedding` được tạo, `is_active = true`
- **Main Flow:**
  1. Actor nhập thông tin cá nhân (họ tên, mã số, email)
  2. Actor chụp/upload 5–8 ảnh
  3. Hệ thống chạy detection + alignment trên từng ảnh
  4. Hệ thống trích embedding (ArcFace) cho từng ảnh hợp lệ
  5. Hệ thống lưu User + các FaceEmbedding
- **Alternative Flow:** A1: Một số ảnh không đạt yêu cầu (không phát hiện được mặt) → hệ thống báo lỗi cho từng ảnh, cho phép actor chụp/upload lại ảnh thay thế
- **Exception Flow:** E1: Số ảnh hợp lệ sau bước detect **< 5** → từ chối tạo User, yêu cầu bổ sung/thay ảnh (đồng bộ FR-01: mỗi user cần 5–8 embedding; và khớp API `INSUFFICIENT_VALID_IMAGES`)
- **Business Rule liên quan:** BR-5 (multi-embedding, max similarity), quy mô 5–8 ảnh/người
- **Include:** «include» **UC-10** (Phát hiện khuôn mặt, dùng lại pipeline detection cho từng ảnh enrollment)

### UC-06: Cập nhật thông tin người dùng
- **Mục tiêu:** Sửa thông tin cá nhân hoặc bổ sung/thay ảnh enrollment
- **Actor:** Super Admin, Staff
- **Precondition:** User tồn tại, `is_active = true`
- **Postcondition:** Thông tin User/FaceEmbedding được cập nhật
- **Main Flow:**
  1. Actor chọn User
  2. Sửa thông tin và/hoặc thêm ảnh mới
  3. Hệ thống lưu thay đổi
- **Alternative Flow:** A1: Thêm ảnh mới → «include» UC-10 để detect/align ảnh mới trước khi lưu embedding
- **Exception Flow:** E1: Ảnh mới không hợp lệ → từ chối, giữ nguyên dữ liệu cũ
- **Business Rule liên quan:** BR-5
- **Include:** «include» UC-10 (khi có ảnh mới)

### UC-07: Vô hiệu hóa người dùng (Soft-delete)
- **Mục tiêu:** Ngừng nhận diện một người dùng mà không mất lịch sử
- **Actor:** Super Admin, Staff
- **Precondition:** User tồn tại, đang `is_active = true`
- **Postcondition:** `User.is_active = false`, các `FaceEmbedding` liên quan cũng `is_active = false`; User bị loại khỏi vòng lặp matching (UC-11) nhưng lịch sử AccessLog vẫn nguyên vẹn
- **Main Flow:**
  1. Actor chọn "Vô hiệu hóa" trên 1 User
  2. Hệ thống xác nhận
  3. Cập nhật cờ is_active
- **Alternative Flow:** Không có
- **Exception Flow:** E1: User không tồn tại/đã bị vô hiệu hóa trước đó → thông báo lỗi
- **Business Rule liên quan:** BR-9 (Soft-delete)
- **Include/Extend:** Không

### UC-08: Khôi phục người dùng
- **Mục tiêu:** Kích hoạt lại User đã bị soft-delete
- **Actor:** Super Admin
- **Precondition:** User đang `is_active = false`
- **Postcondition:** `User.is_active = true`, FaceEmbedding liên quan được kích hoạt lại, User quay lại vòng lặp matching
- **Main Flow:**
  1. Super Admin chọn User đã vô hiệu hóa
  2. Chọn "Khôi phục"
  3. Hệ thống cập nhật is_active = true
- **Alternative/Exception Flow:** E1: User không ở trạng thái bị vô hiệu hóa → không cho thực hiện
- **Business Rule liên quan:** BR-9
- **Include/Extend:** Không
- **Ghi chú quyền hạn:** Chỉ Super Admin có quyền khôi phục (Staff không có quyền này) — theo phân quyền RBAC đã chốt.

### UC-09: Xem danh sách người dùng
- **Mục tiêu:** Tra cứu/lọc danh sách User (active/inactive)
- **Actor:** Super Admin, Staff
- **Precondition:** Đã đăng nhập
- **Postcondition:** Danh sách hiển thị theo bộ lọc
- **Main Flow:**
  1. Actor chọn bộ lọc (tên/mã số/trạng thái)
  2. Hệ thống truy vấn
  3. Hiển thị kết quả
- **Business Rule liên quan:** Không
- **Include/Extend:** Không

### UC-10: Phát hiện khuôn mặt real-time
- **Mục tiêu:** Phát hiện vị trí khuôn mặt trong frame video
- **Actor:** Camera System (kích hoạt), Recognition Engine (thực thi)
- **Precondition:** Webcam đang stream, model SCRFD đã load
- **Postcondition:** Danh sách bounding box + landmark cho mỗi khuôn mặt trong frame
- **Main Flow:**
  1. Camera cấp frame
  2. SCRFD detect khuôn mặt
  3. Trả về bounding box + 5 landmark cho từng mặt
- **Alternative Flow:** A1: Frame có nhiều khuôn mặt → lặp xử lý cho từng khuôn mặt
- **Exception Flow:** E1: Không phát hiện khuôn mặt nào trong frame → bỏ qua frame, chờ frame kế tiếp
- **Business Rule liên quan:** Không (thuộc pipeline kỹ thuật)
- **Include/Extend:** Được «include» bởi UC-05, UC-06, UC-11, UC-17

### UC-11: Trích xuất & So khớp danh tính
- **Mục tiêu:** Xác định danh tính từ khuôn mặt phát hiện được
- **Actor:** Recognition Engine
- **Precondition:** Có kết quả từ UC-10 (bounding box + landmark); có ≥1 User active trong DB
- **Postcondition:** Trả về `user_id` + max similarity, hoặc nhãn "Unknown"
- **Main Flow:**
  1. Align khuôn mặt theo landmark
  2. Trích embedding 512-d (ArcFace)
  3. So khớp cosine similarity với toàn bộ FaceEmbedding active trong DB
  4. Lấy **max similarity** theo từng User
  5. Nếu max similarity > threshold → trả về user_id tương ứng; ngược lại → "Unknown"
- **Alternative Flow:** Không có
- **Exception Flow:** E1: DB rỗng (chưa có User nào active) → luôn trả về "Unknown"
- **Business Rule liên quan:** BR-5 (max similarity), BR-7 (threshold qua thực nghiệm)
- **Include:** «include» UC-10
- **Extend bởi:** UC-12 «extend» (nếu match), UC-13 «extend» (nếu Unknown)

### UC-12: Ghi nhận sự kiện ra/vào (Access Event)
> **[ĐÃ CẬP NHẬT theo góp ý GVHD — Access Control theo số lần, thay cho "Ghi nhận Check-in/Check-out"]**

- **Mục tiêu:** Ghi nhận 1 sự kiện ra/vào (Access Event) mỗi khi người dùng đã nhận diện đi qua camera hợp lệ — không giới hạn số lần/ngày
- **Actor:** Recognition Engine
- **Precondition:** UC-11 trả về danh tính hợp lệ (match); 3-frame liên tiếp thỏa điều kiện; đủ điều kiện Presence Tracking (track session mới) và không vi phạm cooldown
- **Postcondition:** 1 bản ghi `AccessLog` mới được **tạo (INSERT)**, mang `direction` (IN/OUT) đảo ngược so với sự kiện gần nhất của cùng user — không có thao tác UPDATE
- **Main Flow:**
  1. Nhận danh tính match từ UC-11 trong 3 frame liên tiếp
  2. Kiểm tra điều kiện Track Session mới (đã vắng mặt ≥ T_absence)
  3. Kiểm tra cooldown chưa vi phạm
  4. Truy vấn `direction` của sự kiện gần nhất của user (nếu chưa có sự kiện nào → mặc định coi như đang `OUTSIDE`)
  5. Xác định `direction` của sự kiện mới = đảo ngược so với sự kiện gần nhất (`OUT`/chưa có → `IN`; `IN` → `OUT`)
  6. Ghi nhận 1 bản ghi `AccessLog` mới với `direction` đã xác định
- **Alternative Flow:** A1: Người vẫn trong cùng track session (không rời khung hình) → không sinh sự kiện mới, chỉ tiếp tục theo dõi
- **Exception Flow:**
  - E1: Vi phạm cooldown (dù đã có track session mới) → không ghi nhận, log cảnh báo
  - ~~E2 (thiết kế cũ, đã loại bỏ): "State hiện tại không hợp lệ cho transition"~~ — **không còn áp dụng**, vì với logic đảo chiều, sự kiện luôn hợp lệ về mặt state miễn thỏa Guard 1 (n-frame) và Guard 2 (cooldown)
- **Business Rule liên quan:** BR-1 (n-frame), BR-2 (presence tracking), BR-3 (cooldown), BR-4 (đảo chiều direction — đã cập nhật, không còn state machine 3 trạng thái/ngày)
- **Extend từ:** UC-11 «extend» (chỉ khi match thành công)

### UC-13: Ghi log Unknown
- **Mục tiêu:** Lưu vết trường hợp không nhận diện được danh tính
- **Actor:** Recognition Engine
- **Precondition:** UC-11 trả về "Unknown"
- **Postcondition:** Bản ghi `UnknownLog` được tạo (ảnh crop + timestamp + camera_id)
- **Main Flow:**
  1. Nhận kết quả Unknown từ UC-11
  2. Cắt ảnh khuôn mặt
  3. Lưu UnknownLog
- **Alternative/Exception Flow:** Không đáng kể
- **Business Rule liên quan:** BR-6 (Unknown handling), BR-11 (retention 30 ngày), BR-12 (anti-spam: 1 bản ghi/track session Unknown + cooldown 60s/camera)
- **Extend từ:** UC-11 «extend» (chỉ khi Unknown)

### UC-14: Xem lịch sử ra/vào
> **[ĐÃ CẬP NHẬT — thay cho "Xem lịch sử điểm danh"]**

- **Mục tiêu:** Tra cứu lịch sử các sự kiện ra/vào (Access Event) — mỗi user/ngày có thể có **nhiều dòng** kết quả, không còn giới hạn 1 cặp check-in/check-out/ngày
- **Actor:** Super Admin, Staff
- **Precondition:** Đã đăng nhập
- **Postcondition:** Danh sách các sự kiện Access hiển thị theo bộ lọc (người/khoảng thời gian), mỗi dòng gồm `event_time` + `direction` (IN/OUT)
- **Main Flow:**
  1. Actor chọn bộ lọc (người, khoảng thời gian)
  2. Hệ thống truy vấn bảng `AccessLog` theo bộ lọc, sắp xếp theo `event_time`
  3. Hiển thị kết quả dạng danh sách sự kiện (không còn dạng "1 dòng = 1 ngày với 2 cột giờ vào/giờ ra")
- **Business Rule liên quan:** Không
- **Include/Extend:** Không

### UC-15: Xem thống kê theo ngày/người
> **[ĐÃ CẬP NHẬT]** Chỉ số thống kê thay đổi để phù hợp mô hình Access theo số lần (không còn khái niệm "đi làm/vắng" đơn giản theo 1 cặp check-in/check-out).

- **Mục tiêu:** Xem báo cáo thống kê số lượt ra/vào (tổng hợp)
- **Actor:** Super Admin, Staff
- **Precondition:** Đã đăng nhập
- **Postcondition:** Biểu đồ/bảng thống kê hiển thị: tổng số lượt `IN`, tổng số lượt `OUT`, số lần ra/vào trong ngày theo từng user
- **Main Flow:**
  1. Actor chọn khoảng thời gian/người
  2. Hệ thống tính toán tổng hợp từ `AccessLog` (nhóm theo user và theo ngày, đếm số lượt `IN`/`OUT`)
  3. Hiển thị biểu đồ
- **Business Rule liên quan:** Không
- **Include/Extend:** Không

### UC-16: Xem log Unknown
- **Mục tiêu:** Rà soát các trường hợp không nhận diện được
- **Actor:** Super Admin, Staff
- **Precondition:** Đã đăng nhập
- **Postcondition:** Danh sách UnknownLog (kèm ảnh) hiển thị
- **Main Flow:**
  1. Actor mở màn hình Unknown Log
  2. Hệ thống truy vấn UnknownLog (chưa bị xóa theo retention)
  3. Hiển thị
- **Business Rule liên quan:** BR-11 (retention — ảnh đã bị xóa tự động sẽ không còn hiển thị)
- **Include/Extend:** Không

### UC-17: Chạy đánh giá hiệu năng mô hình
- **Mục tiêu:** Đo Accuracy/Precision/Recall/F1/FPS/Inference time trên test set
- **Actor:** Super Admin
- **Precondition:** Có test set với ground truth, tách biệt enrollment set
- **Postcondition:** Bản ghi `EvaluationResult` được tạo cho từng điều kiện thử nghiệm
- **Main Flow:**
  1. Actor chọn model + test set + điều kiện thử nghiệm (ánh sáng/khoảng cách/góc)
  2. Hệ thống chạy pipeline detect+recognize trên test set
  3. Tính toán các chỉ số so với ground truth
  4. Lưu kết quả vào EvaluationResult
- **Alternative Flow:** Không có
- **Exception Flow:** E1: Test set không có ground truth hợp lệ → từ chối chạy đánh giá
- **Business Rule liên quan:** BR-7 (threshold qua thực nghiệm)
- **Include:** «include» UC-10, UC-11 (chạy lại pipeline detection/recognition trên test set)

### UC-18: So sánh mô hình (Benchmarking)
- **Mục tiêu:** So sánh SCRFD vs YOLOv11n-face, ArcFace vs FaceNet trên cùng điều kiện
- **Actor:** Super Admin
- **Precondition:** Đã có ≥2 EvaluationResult (từ UC-17) cho các model cần so sánh, cùng test set/điều kiện
- **Postcondition:** Bảng/biểu đồ so sánh được sinh ra
- **Main Flow:**
  1. Actor chọn các model cần so sánh
  2. Hệ thống truy xuất EvaluationResult tương ứng
  3. Tổng hợp và hiển thị so sánh
- **Exception Flow:** E1: Thiếu dữ liệu EvaluationResult của 1 trong các model → thông báo cần chạy UC-17 trước
- **Business Rule liên quan:** Không thêm
- **Include/Extend:** Không — **[SỬA theo mentor review]** quan hệ với UC-17 là **precondition (dependency)**, không phải «include»: UC-18 chỉ đọc các `EvaluationResult` có sẵn, không chạy lại đánh giá bên trong luồng của nó. Nếu vẽ «include», ngữ nghĩa UML sẽ là "mỗi lần so sánh phải chạy lại đánh giá" — mâu thuẫn với Main Flow đã đặc tả (chỉ truy xuất + tổng hợp).

### UC-19: Xem báo cáo so sánh mô hình
- **Mục tiêu:** Hiển thị/tra cứu lại kết quả so sánh đã thực hiện
- **Actor:** Super Admin, Staff
- **Precondition:** Đã có kết quả benchmarking (UC-18)
- **Postcondition:** Báo cáo hiển thị trên Dashboard
- **Main Flow:**
  1. Actor mở màn hình báo cáo
  2. Hệ thống hiển thị bảng/biểu đồ đã lưu
- **Business Rule liên quan:** Không
- **Include/Extend:** Không

### UC-20: Cấu hình threshold matching
- **Mục tiêu:** Điều chỉnh ngưỡng similarity dùng cho UC-11
- **Actor:** Super Admin (chỉ Super Admin — theo RBAC đã chốt, Staff không có quyền này)
- **Precondition:** Đã đăng nhập với quyền Super Admin
- **Postcondition:** Giá trị threshold mới được áp dụng cho pipeline matching
- **Main Flow:**
  1. Super Admin xem gợi ý threshold tối ưu (từ ROC/F1 — kết quả UC-17)
  2. Nhập/xác nhận giá trị threshold mới
  3. Hệ thống cập nhật cấu hình
- **Exception Flow:** E1: Giá trị nhập không hợp lệ (ngoài khoảng [0,1]) → từ chối cập nhật
- **Business Rule liên quan:** BR-7
- **Include/Extend:** Không

### UC-21: Dọn dẹp ảnh Unknown quá hạn (retention)
- **Mục tiêu:** Tự động xóa ảnh UnknownLog quá thời hạn lưu trữ (30 ngày)
- **Actor:** Scheduler/System Clock
- **Precondition:** Có UnknownLog với `captured_at` vượt quá X ngày cấu hình
- **Postcondition:** Ảnh + bản ghi UnknownLog liên quan bị xóa
- **Main Flow:**
  1. Scheduler kích hoạt định kỳ (ví dụ mỗi ngày)
  2. Truy vấn UnknownLog quá hạn
  3. Xóa file ảnh + bản ghi DB
- **Exception Flow:** E1: Xóa file thất bại (file không tồn tại) → ghi log cảnh báo, vẫn xóa bản ghi DB
- **Business Rule liên quan:** BR-11 (retention 30 ngày)
- **Include/Extend:** Không

### UC-22: Giám sát trạng thái kết nối Camera
- **Mục tiêu:** Phát hiện và xử lý khi mất kết nối webcam
- **Actor:** Recognition Engine (tự giám sát), Super Admin/Staff (nhận thông báo)
- **Precondition:** Webcam đã được cấu hình
- **Postcondition:** Trạng thái kết nối hiển thị trên Dashboard; hệ thống tự retry nếu mất kết nối
- **Main Flow:**
  1. Hệ thống đọc frame định kỳ
  2. Phát hiện timeout đọc frame
  3. Đánh dấu trạng thái "mất kết nối", hiển thị cảnh báo trên Dashboard
  4. Tự động thử kết nối lại (retry with backoff)
- **Exception Flow:** E1: Retry liên tục thất bại → giữ trạng thái lỗi, không crash hệ thống backend
- **Business Rule liên quan:** NFR Reliability (error handling hạ tầng)
- **Include/Extend:** Không

### UC-23: Hiệu chỉnh sự kiện ra/vào thủ công — [MỚI, theo FR-16]
- **Mục tiêu:** Cho phép Super Admin tạo thủ công 1 sự kiện Access để nắn lại chuỗi direction khi hệ thống bỏ sót lượt ra/vào (direction desync — xem Risks trong tài liệu Requirement)
- **Actor:** Super Admin
- **Precondition:** Đã đăng nhập quyền super_admin; User tồn tại
- **Postcondition:** 1 bản ghi `AccessLog` mới với `source = MANUAL` + `created_by_admin` được ghi; trạng thái hiện tại (INSIDE/OUTSIDE) của user thay đổi theo
- **Main Flow:**
  1. Super Admin mở lịch sử ra/vào của user, phát hiện chuỗi direction bị lệch (VD: 2 sự kiện `IN` logic liền nhau ngoài đời nhưng hệ thống ghi `IN` rồi thiếu `OUT`)
  2. Chọn "Thêm sự kiện thủ công", nhập direction (IN/OUT), thời điểm, ghi chú
  3. Hệ thống validate: `event_time` phải mới hơn sự kiện gần nhất của user (bảng immutable, không chèn sửa quá khứ)
  4. Hệ thống INSERT bản ghi `AccessLog` với `source = MANUAL`
  5. Dashboard cập nhật trạng thái hiện tại của user
- **Exception Flow:**
  - E1: User không tồn tại → từ chối
  - E2: `event_time` cũ hơn sự kiện gần nhất → từ chối kèm giải thích
- **Business Rule liên quan:** BR-13 (source MANUAL/AUTO, audit người thao tác)
- **Include/Extend:** Không

---

## 4. TỔNG HỢP INCLUDE / EXTEND

| Quan hệ | Base Use Case | Included/Extending Use Case | Điều kiện (nếu Extend) |
|---|---|---|---|
| «include» | UC-05 Đăng ký người dùng | UC-10 Phát hiện khuôn mặt | Luôn thực hiện (bắt buộc trong luồng) |
| «include» | UC-06 Cập nhật thông tin người dùng | UC-10 Phát hiện khuôn mặt | Khi có ảnh mới được thêm |
| «include» | UC-11 So khớp danh tính | UC-10 Phát hiện khuôn mặt | Luôn thực hiện (bắt buộc) |
| «extend» | UC-11 So khớp danh tính | UC-12 Ghi nhận sự kiện ra/vào (Access Event) | Extension point: khi kết quả = Match |
| «extend» | UC-11 So khớp danh tính | UC-13 Ghi log Unknown | Extension point: khi kết quả = Unknown |
| «include» | UC-17 Chạy đánh giá hiệu năng | UC-10, UC-11 | Luôn thực hiện (chạy lại pipeline trên test set) |

> **[SỬA theo mentor review]** Đã **bỏ** quan hệ «include» UC-18 → UC-17 ở phiên bản trước: UC-18 chỉ **đọc** EvaluationResult có sẵn (precondition "đã có ≥2 kết quả"), không thực thi lại UC-17 trong luồng của nó — include ở đây là sai ngữ nghĩa UML. Dependency này được thể hiện qua Precondition của UC-18, không vẽ trên diagram.

---

## 5. KIỂM TRA THIẾU USE CASE

Sau khi rà soát lại toàn bộ FR đã phân tích trước đó, các Use Case đã bao phủ đầy đủ FR Core (FR-01 → FR-08) và FR bổ sung (FR-14, FR-15, FR-16 ↔ UC-23); nhóm FR-09 → FR-13 là nice-to-have ngoài phạm vi nên chủ đích không có UC tương ứng. Một số điểm cần lưu ý (không phải thêm chức năng mới, mà là **làm rõ use case đã ẩn trong NFR/Business Rule** để không bị hội đồng hỏi "thiếu"):

- **UC-22 (Giám sát Camera)** và **UC-21 (Retention cleanup)** được bổ sung vào danh sách vì chúng xuất phát trực tiếp từ NFR Reliability và Business Rule #11 đã chốt ở tài liệu Requirement trước đó — đây là use case hệ thống (system-initiated), không phải chức năng mới ngoài phạm vi.
- **Không bổ sung** các use case: Liveness detection, Xuất Excel/PDF, Cảnh báo real-time người lạ, IP Camera — vì đây là các hạng mục **Nice-to-have**, đúng theo yêu cầu "không tự ý thêm chức năng ngoài phạm vi đề tài" (phạm vi Core đã chốt). Nếu về sau các nice-to-have này được quyết định làm, sẽ bổ sung UC riêng tương ứng.
- **Không có use case "Xóa vĩnh viễn User"** — nhất quán với quyết định soft-delete đã chốt (không có hard-delete trong phạm vi).

---

## 6. PLANTUML — USE CASE DIAGRAM

```plantuml
@startuml UseCase_DiemDanh_KhuonMat
left to right direction
skinparam packageStyle rectangle

actor "Super Admin" as SA
actor "Staff" as ST
actor "Camera System" as CAM
actor "Recognition Engine" as ENGINE
actor "Scheduler" as SCHED

SA -|> ST

rectangle "Hệ Thống Điểm Danh & Kiểm Soát Ra Vào" {

  package "Authentication" {
    usecase "Đăng nhập" as UC01
    usecase "Đăng xuất" as UC02
    usecase "Đổi mật khẩu" as UC03
    usecase "Quên mật khẩu" as UC04
  }

  package "Quản lý người dùng" {
    usecase "Đăng ký người dùng\n(Enrollment)" as UC05
    usecase "Cập nhật thông tin\nngười dùng" as UC06
    usecase "Vô hiệu hóa người dùng\n(Soft-delete)" as UC07
    usecase "Khôi phục người dùng" as UC08
    usecase "Xem danh sách\nngười dùng" as UC09
  }

  package "Nhận diện & Điểm danh" {
    usecase "Phát hiện khuôn mặt\nreal-time" as UC10
    usecase "Trích xuất & So khớp\ndanh tính" as UC11
    usecase "Ghi nhận sự kiện\nra/vào (Access Event)" as UC12
    usecase "Ghi log Unknown" as UC13
  }

  package "Tra cứu & Báo cáo" {
    usecase "Xem lịch sử\nra/vào" as UC14
    usecase "Xem thống kê\ntheo ngày/người" as UC15
    usecase "Xem log Unknown" as UC16
  }

  package "Đánh giá & Thực nghiệm" {
    usecase "Chạy đánh giá\nhiệu năng mô hình" as UC17
    usecase "So sánh mô hình\n(Benchmarking)" as UC18
    usecase "Xem báo cáo\nso sánh mô hình" as UC19
  }

  package "Vận hành/Bảo trì" {
    usecase "Cấu hình\nthreshold matching" as UC20
    usecase "Dọn dẹp ảnh Unknown\nquá hạn" as UC21
    usecase "Giám sát trạng thái\nkết nối Camera" as UC22
    usecase "Hiệu chỉnh sự kiện\nra/vào thủ công" as UC23
  }
}

' ==== Actor - Use case associations ====
ST --> UC01
ST --> UC02
ST --> UC03
ST --> UC04
ST --> UC05
ST --> UC06
ST --> UC09
ST --> UC14
ST --> UC15
ST --> UC16
ST --> UC19

SA --> UC07
SA --> UC08
SA --> UC17
SA --> UC18
SA --> UC20
SA --> UC23

CAM --> UC10
ENGINE --> UC10
ENGINE --> UC11
ENGINE --> UC12
ENGINE --> UC13
ENGINE --> UC22

SCHED --> UC21

ST ..> UC22 : xem cảnh báo

' ==== Include relationships ====
UC05 .> UC10 : <<include>>
UC06 .> UC10 : <<include>>
UC11 .> UC10 : <<include>>
UC17 .> UC10 : <<include>>
UC17 .> UC11 : <<include>>
' UC18 -> UC17: dependency qua precondition, KHÔNG phải <<include>> (đã sửa theo mentor review)

' ==== Extend relationships ====
UC12 .> UC11 : <<extend>>\n(khi Match)
UC13 .> UC11 : <<extend>>\n(khi Unknown)

@enduml
```

### Ghi chú khi trình bày PlantUML
- Quan hệ `SA -|> ST` thể hiện **Super Admin kế thừa toàn bộ quyền của Staff** (generalization giữa actor), cộng thêm các use case riêng (UC-07, UC-08, UC-17, UC-18, UC-20) — đúng với thiết kế RBAC 2 role đã chốt trước đó, tránh lặp lại association thừa.
- `UC12`/`UC13` dùng **extend** (không phải include) vì đây là 2 nhánh loại trừ lẫn nhau, chỉ xảy ra **có điều kiện** dựa trên kết quả của UC-11 — đúng ngữ nghĩa UML (extend = optional/conditional, include = luôn bắt buộc).
