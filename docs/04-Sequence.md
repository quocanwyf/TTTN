# SEQUENCE DIAGRAM ANALYSIS
## Hệ Thống Điểm Danh & Kiểm Soát Ra Vào Bằng Nhận Dạng Khuôn Mặt

**Phiên bản:** 1.2 (mentor review 13/07/2026: SEQ01 tách 403 cho tài khoản bị khóa — khớp API; SEQ02 đổi endpoint `POST /users` + điều kiện ≥5 ảnh + mã 422; SEQ03 khuyến nghị cache embedding in-memory; SEQ05 đổi `thoi_diem`→`captured_at` + guard BR-12)
**Ngày tạo:** 04/07/2026
**Phạm vi:** Toàn bộ luồng tương tác chi tiết giữa các service — Frontend, Backend, AI Engine, Database, Camera, Scheduler.

> **Lưu ý phạm vi:** Chức năng **Export báo cáo (Excel/PDF)** thuộc nhóm **Nice-to-have** trong tài liệu đề tài gốc (không phải Core bắt buộc). Theo yêu cầu, sequence diagram cho Export vẫn được phân tích đầy đủ dưới đây để phục vụ thiết kế, nhưng việc triển khai thực tế phụ thuộc vào thời gian còn lại của đồ án — không tính vào Acceptance Criteria bắt buộc.

---

## DANH SÁCH SERVICE/PARTICIPANT XUẤT HIỆN

| Participant | Vai trò |
|---|---|
| **Admin** | Người dùng thao tác (Super Admin/Staff) |
| **Frontend** | React Dashboard (SPA) |
| **Backend** | FastAPI (REST + WebSocket) |
| **AI Engine** | Pipeline Detection (SCRFD) + Alignment + Embedding (ArcFace) + Matching |
| **Database** | PostgreSQL + pgvector |
| **Camera** | Webcam nguồn video |
| **Scheduler** | Cron job nội bộ (dùng cho retention, không xuất hiện ở các flow do người dùng chủ động) |

---

## 1. SEQUENCE: ĐĂNG NHẬP

### Mô tả từng message
1. `Admin → Frontend`: Nhập username/password, nhấn "Đăng nhập"
2. `Frontend → Backend`: `POST /auth/login {username, password}`
3. `Backend → Database`: `SELECT * FROM Admin WHERE username = ?`
4. `Database → Backend`: Trả về bản ghi Admin (hoặc null)
5. `Backend → Backend`: Kiểm tra `is_active`, verify password bằng bcrypt
6. `Backend → Backend`: Sinh JWT access token + refresh token
7. `Backend → Frontend`: `200 OK {access_token, refresh_token, role}`
8. `Frontend → Frontend`: Lưu token, điều hướng vào Dashboard theo role
9. `Frontend → Admin`: Hiển thị Dashboard

**Nhánh lỗi:** Nếu bước 4 trả về null hoặc password sai → Backend trả `401 Unauthorized` (INVALID_CREDENTIALS); nếu tài khoản tồn tại nhưng `is_active = false` → trả `403 Forbidden` (ACCOUNT_DISABLED) — khớp với tài liệu REST API 1.1 và User Flow 1. Frontend hiển thị thông báo lỗi cho Admin, kết thúc sequence tại đó.

### PlantUML Sequence Diagram

```plantuml
@startuml SEQ01_Login
actor Admin
participant Frontend
participant Backend
database Database

Admin -> Frontend: Nhập username/password
Frontend -> Backend: POST /auth/login {username, password}
Backend -> Database: SELECT * FROM Admin WHERE username = ?
Database --> Backend: Bản ghi Admin (hoặc null)

alt Tài khoản không tồn tại
    Backend --> Frontend: 401 Unauthorized (INVALID_CREDENTIALS)
    Frontend --> Admin: Hiển thị lỗi đăng nhập
else Tài khoản tồn tại nhưng is_active = false
    Backend --> Frontend: 403 Forbidden (ACCOUNT_DISABLED)
    Frontend --> Admin: Hiển thị "Tài khoản bị khóa"
else Tài khoản hợp lệ
    Backend -> Backend: Verify password (bcrypt)
    alt Password sai
        Backend --> Frontend: 401 Unauthorized
        Frontend --> Admin: Hiển thị lỗi đăng nhập
    else Password đúng
        Backend -> Backend: Sinh JWT access token + refresh token
        Backend --> Frontend: 200 OK {access_token, refresh_token, role}
        Frontend -> Frontend: Lưu token, điều hướng Dashboard
        Frontend --> Admin: Hiển thị Dashboard
    end
end
@enduml
```

---

## 2. SEQUENCE: ĐĂNG KÝ KHUÔN MẶT (ENROLLMENT)

### Mô tả từng message
1. `Admin → Frontend`: Nhập thông tin cá nhân + chụp/upload 5–8 ảnh
2. `Frontend → Backend`: `POST /users` (multipart: info + images[]) — đồng bộ với REST API 3.3
3. `Backend → AI Engine`: Gửi từng ảnh để Detect + Align (`detect_and_align(image)`)
4. `AI Engine → AI Engine`: Chạy SCRFD detection, kiểm tra có khuôn mặt
5. `AI Engine --> Backend`: Trả bounding box + landmark (hoặc lỗi "không phát hiện khuôn mặt")
6. `Backend → AI Engine`: Với ảnh hợp lệ, gọi `extract_embedding(aligned_face)`
7. `AI Engine --> Backend`: Trả embedding 512-d
8. *(Lặp lại bước 3–7 cho từng ảnh trong batch)*
9. `Backend → Database`: `INSERT INTO User (...)`
10. `Database --> Backend`: Trả `user_id` mới tạo
11. `Backend → Database`: `INSERT INTO FaceEmbedding (user_id, embedding_vector, ...)` cho từng ảnh hợp lệ
12. `Database --> Backend`: Xác nhận lưu thành công
13. `Backend → Frontend`: `201 Created {user_id, số ảnh hợp lệ, danh sách ảnh lỗi (nếu có)}`
14. `Frontend → Admin`: Hiển thị kết quả đăng ký

**Nhánh lỗi:** Nếu số ảnh hợp lệ sau bước 5 **< 5** → Backend không thực hiện bước 9–12, trả `422 Unprocessable Entity` (INSUFFICIENT_VALID_IMAGES) kèm danh sách lỗi từng ảnh — đồng bộ FR-01 (5–8 embedding/user) và REST API 3.3.

### PlantUML Sequence Diagram

```plantuml
@startuml SEQ02_Enrollment
actor Admin
participant Frontend
participant Backend
participant "AI Engine" as AI
database Database

Admin -> Frontend: Nhập thông tin + chụp/upload 5-8 ảnh
Frontend -> Backend: POST /users (multipart: info + images[])

loop Với mỗi ảnh trong batch
    Backend -> AI: detect_and_align(image)
    AI -> AI: Chạy SCRFD detection
    alt Không phát hiện khuôn mặt
        AI --> Backend: Lỗi "không phát hiện khuôn mặt"
        Backend -> Backend: Đánh dấu ảnh lỗi
    else Phát hiện thành công
        AI --> Backend: bounding box + landmark
        Backend -> AI: extract_embedding(aligned_face)
        AI --> Backend: embedding 512-d
    end
end

alt Số ảnh hợp lệ < 5
    Backend --> Frontend: 422 Unprocessable Entity {INSUFFICIENT_VALID_IMAGES, danh sách lỗi}
    Frontend --> Admin: Hiển thị lỗi - yêu cầu bổ sung/thay ảnh
else Đủ >= 5 ảnh hợp lệ
    Backend -> Database: INSERT INTO User (...)
    Database --> Backend: user_id
    loop Với mỗi embedding hợp lệ
        Backend -> Database: INSERT INTO FaceEmbedding (user_id, embedding_vector, ...)
        Database --> Backend: Xác nhận lưu
    end
    Backend --> Frontend: 201 Created {user_id, số ảnh hợp lệ, ảnh lỗi (nếu có)}
    Frontend --> Admin: Hiển thị kết quả đăng ký
end
@enduml
```

---

## 3. SEQUENCE: GHI NHẬN ACCESS (PIPELINE NHẬN DIỆN TỔNG QUÁT)

> **[ĐÃ CẬP NHẬT theo góp ý GVHD — Access Control theo số lần]** Đây là sequence tổng quát cho pipeline nhận diện realtime — là nền tảng chung dẫn tới sequence chi tiết **Ghi nhận sự kiện Access** ở mục 4 bên dưới. Trước đây tách riêng 2 sequence **Check-in** và **Check-out**; nay đã **gộp thành 1 sequence duy nhất** vì bản chất là cùng 1 logic (đảo chiều `direction`), không còn phụ thuộc "state theo ngày" để rẽ nhánh.

### Mô tả từng message
1. `Camera → Backend`: Gửi frame liên tục qua WebSocket (`stream frame`)
2. `Backend → AI Engine`: `detect(frame)`
3. `AI Engine --> Backend`: Danh sách bounding box + landmark (hoặc rỗng)
4. *(Nếu rỗng, quay lại bước 1 với frame tiếp theo)*
5. `Backend → AI Engine`: `align_and_embed(face_crop)` cho từng khuôn mặt phát hiện
6. `AI Engine --> Backend`: Embedding 512-d
7. `Backend → Database`: `SELECT embedding_vector FROM FaceEmbedding WHERE is_active = true` — **khuyến nghị triển khai (mentor review):** không query DB mỗi frame; load toàn bộ embedding active vào **cache in-memory khi khởi động**, chỉ reload khi có enrollment/soft-delete/restore. Query mỗi frame ở 15 FPS là lãng phí và đe dọa mục tiêu FPS ≥ 15
8. `Database --> Backend`: Danh sách embedding của toàn bộ user active (hoặc lấy từ cache)
9. `Backend → AI Engine`: `match(embedding, danh_sach_embedding)` — tính cosine similarity, lấy max theo từng user
10. `AI Engine --> Backend`: `{user_id, max_similarity}` hoặc `Unknown`
11. `Backend → Backend`: Kiểm tra điều kiện 3-frame liên tiếp
12. **Rẽ nhánh theo kết quả:**
    - Nếu `Unknown` → chuyển sang **Sequence 5 (Unknown)**
    - Nếu match hợp lệ đủ điều kiện → chuyển sang **Sequence 4 (Ghi nhận sự kiện Access)** — direction (IN/OUT) sẽ được xác định trong sequence đó bằng cơ chế đảo chiều
13. `Backend → Frontend`: Gửi kết quả nhận diện qua WebSocket để hiển thị realtime

### PlantUML Sequence Diagram

```plantuml
@startuml SEQ03_AccessPipeline
participant Camera
participant Backend
participant "AI Engine" as AI
database Database
participant Frontend

loop Vòng lặp streaming liên tục
    Camera -> Backend: stream frame (WebSocket)
    Backend -> AI: detect(frame)
    AI --> Backend: bounding box + landmark[] (hoặc rỗng)

    alt Không phát hiện khuôn mặt nào
        Backend -> Frontend: (không có sự kiện mới)
    else Có khuôn mặt phát hiện
        loop Với mỗi khuôn mặt trong frame
            Backend -> AI: align_and_embed(face_crop)
            AI --> Backend: embedding 512-d
            Backend -> Database: SELECT embedding_vector FROM FaceEmbedding WHERE is_active = true
            note right of Database: Khuyến nghị: cache embedding\nin-memory khi khởi động,\nreload khi enrollment/soft-delete\n(không query mỗi frame)
            Database --> Backend: danh sách embedding active
            Backend -> AI: match(embedding, danh_sach_embedding)
            AI --> Backend: {user_id, max_similarity} hoặc Unknown

            Backend -> Backend: Kiểm tra điều kiện 3-frame liên tiếp

            alt Kết quả = Unknown
                note right of Backend: --> Chuyển sang Sequence 5 (Unknown)
            else Kết quả = Match hợp lệ đủ điều kiện
                note right of Backend: --> Chuyển sang Sequence 4\n(Ghi nhận sự kiện Access —\ndirection xác định bằng đảo chiều)
            end
        end
        Backend -> Frontend: Gửi kết quả nhận diện qua WebSocket
    end
end
@enduml
```

---

## 4. SEQUENCE: GHI NHẬN SỰ KIỆN ACCESS
> **[ĐÃ GỘP theo góp ý GVHD]** Thay thế cho 2 sequence riêng biệt **Check-in** (mục 4 cũ) và **Check-out** (mục 5 cũ) ở thiết kế trước. Vì logic mới chỉ là "đảo chiều direction so với sự kiện gần nhất" — không còn phân biệt 2 luồng xử lý khác nhau theo state — nên gộp thành **1 sequence duy nhất**, áp dụng chung cho cả lượt vào lẫn lượt ra, không giới hạn số lần/ngày.

### Mô tả từng message
1. *(Tiếp nối từ Sequence 3)* `Backend → Backend`: Đã xác định `user_id` match đủ 3-frame liên tiếp
2. `Backend → Database`: `SELECT direction FROM AccessLog WHERE user_id = ? ORDER BY event_time DESC LIMIT 1`
3. `Database --> Backend`: Direction của sự kiện gần nhất (`IN`/`OUT`/không có row nào)
4. `Backend → Backend`: Xác định `next_direction` = đảo ngược so với direction gần nhất (mặc định `IN` nếu chưa có sự kiện nào)
5. `Backend → Backend`: Kiểm tra Presence Tracking — đã vắng mặt liên tục ≥ T_absence trước lần match này chưa (Track Session mới)
6. `Backend → Database`: `SELECT event_time FROM AccessLog WHERE user_id = ? ORDER BY event_time DESC LIMIT 1` (kiểm tra cooldown — có thể gộp chung với bước 2 trong 1 query duy nhất khi triển khai thực tế)
7. `Database --> Backend`: Thời điểm sự kiện gần nhất
8. `Backend → Backend`: Kiểm tra cooldown (≥ 5 phút kể từ sự kiện trước)
9. **Rẽ nhánh:**
   - Nếu Track Session mới VÀ không vi phạm cooldown → tiếp tục ghi nhận với `direction = next_direction`
   - Ngược lại → bỏ qua, không ghi nhận (quay lại vòng lặp Sequence 3)
10. `Backend → Database`: `INSERT INTO AccessLog (user_id, event_time, direction, camera_id) VALUES (?, now(), ?, ?)`
11. `Database --> Backend`: Xác nhận ghi thành công
12. `Backend → Frontend`: Gửi sự kiện Access qua WebSocket `{user_id, direction, event_time}`
13. `Frontend → Admin`: Hiển thị thông báo ra/vào realtime trên Dashboard

### PlantUML Sequence Diagram

```plantuml
@startuml SEQ04_AccessEvent
participant Backend
database Database
participant Frontend
actor Admin

note over Backend: Tiếp nối từ Sequence 3\n(đã có user_id match đủ 3-frame)

Backend -> Database: SELECT direction FROM AccessLog WHERE user_id = ? ORDER BY event_time DESC LIMIT 1
Database --> Backend: direction gần nhất ("IN" / "OUT" / không có row)

Backend -> Backend: next_direction = đảo ngược direction gần nhất\n(mặc định "IN" nếu chưa có sự kiện nào)

Backend -> Backend: Kiểm tra Presence Tracking\n(đã vắng mặt >= T_absence?)

Backend -> Database: SELECT event_time FROM AccessLog WHERE user_id = ? ORDER BY event_time DESC LIMIT 1
Database --> Backend: event_time gần nhất

Backend -> Backend: Kiểm tra Cooldown (>= 5 phút)

alt Track Session mới AND không vi phạm cooldown
    Backend -> Database: INSERT INTO AccessLog (user_id, event_time, direction, camera_id)\nVALUES (?, now(), next_direction, ?)
    Database --> Backend: Xác nhận ghi thành công
    Backend -> Frontend: WebSocket: {event: "access", user_id, direction: next_direction, event_time}
    Frontend -> Admin: Hiển thị thông báo ra/vào (IN/OUT) realtime
else Không đủ điều kiện (same track session hoặc vi phạm cooldown)
    Backend -> Backend: Bỏ qua sự kiện, quay lại vòng lặp nhận diện
end
@enduml
```

> **Ghi chú thiết kế:** Không còn nhánh lỗi kiểu "state đã là đã ra, không thể check-out tiếp" như thiết kế cũ — vì với logic đảo chiều, sự kiện **luôn hợp lệ về mặt state** miễn thỏa 2 guard còn lại (presence + cooldown). Đây là điểm đơn giản hóa quan trọng so với thiết kế trước.

---

## 5. SEQUENCE: XỬ LÝ UNKNOWN

### Mô tả từng message
1. *(Tiếp nối từ Sequence 3)* `Backend → Backend`: Kết quả matching = `Unknown` (max similarity < threshold với mọi user active) **và đã qua guard BR-12** (track session Unknown mới + hết cooldown 60s/camera — nếu chưa qua guard, bỏ qua, không ghi log)
2. `Backend → Backend`: Cắt ảnh khuôn mặt từ frame gốc (`crop_face(frame, bounding_box)`)
3. `Backend → Backend`: Lưu file ảnh vào storage (`save_image(face_crop)`)
4. `Backend → Database`: `INSERT INTO UnknownLog (image_path, captured_at, camera_id)`
5. `Database --> Backend`: Xác nhận ghi thành công
6. `Backend → Frontend`: Gửi sự kiện Unknown qua WebSocket `{image_path, captured_at}`
7. `Frontend → Admin`: Hiển thị cảnh báo/log Unknown trên Dashboard (nếu màn hình đang mở)

### PlantUML Sequence Diagram

```plantuml
@startuml SEQ05_Unknown
participant Backend
database Database
participant Frontend
actor Admin

note over Backend: Tiếp nối từ Sequence 3\n(kết quả matching = Unknown,\nđã qua guard BR-12: track mới + cooldown 60s)

Backend -> Backend: crop_face(frame, bounding_box)
Backend -> Backend: save_image(face_crop) vào storage
Backend -> Database: INSERT INTO UnknownLog (image_path, captured_at, camera_id)
Database --> Backend: Xác nhận ghi thành công
Backend -> Frontend: WebSocket: {event: "unknown", image_path, captured_at}
Frontend -> Admin: Hiển thị cảnh báo/log Unknown (nếu đang mở màn hình)
@enduml
```

---

## 6. SEQUENCE: CRUD USER

### Mô tả từng message

**6.1 Xem danh sách (Read)**
1. `Admin → Frontend`: Chọn bộ lọc, mở màn hình Danh sách User
2. `Frontend → Backend`: `GET /users?filter=...`
3. `Backend → Database`: `SELECT * FROM User WHERE ... (theo filter)`
4. `Database --> Backend`: Danh sách User
5. `Backend --> Frontend`: `200 OK {users[]}`
6. `Frontend --> Admin`: Hiển thị bảng danh sách

**6.2 Cập nhật (Update)**
7. `Admin → Frontend`: Sửa thông tin User (+ thêm ảnh mới nếu có)
8. `Frontend → Backend`: `PUT /users/{id} {info, new_images?}`
9. *(Nếu có ảnh mới)* `Backend → AI Engine`: `detect_and_align + extract_embedding` (như Sequence 2)
10. `AI Engine --> Backend`: Embedding mới (nếu có)
11. `Backend → Database`: `UPDATE User SET ... WHERE id = ?` và `INSERT INTO FaceEmbedding` (nếu có ảnh mới)
12. `Database --> Backend`: Xác nhận cập nhật
13. `Backend --> Frontend`: `200 OK`
14. `Frontend --> Admin`: Hiển thị thông báo cập nhật thành công

**6.3 Vô hiệu hóa (Soft-delete)**
15. `Admin → Frontend`: Chọn "Vô hiệu hóa" trên 1 User
16. `Frontend → Backend`: `DELETE /users/{id}` (soft-delete)
17. `Backend → Database`: `UPDATE User SET is_active = false WHERE id = ?` + `UPDATE FaceEmbedding SET is_active = false WHERE user_id = ?`
18. `Database --> Backend`: Xác nhận cập nhật
19. `Backend --> Frontend`: `200 OK`
20. `Frontend --> Admin`: Hiển thị thông báo vô hiệu hóa thành công

**6.4 Khôi phục (Restore)**
21. `Admin (Super Admin) → Frontend`: Chọn "Khôi phục" trên User đã vô hiệu hóa
22. `Frontend → Backend`: `POST /users/{id}/restore`
23. `Backend → Database`: `UPDATE User SET is_active = true WHERE id = ?` + `UPDATE FaceEmbedding SET is_active = true WHERE user_id = ?`
24. `Database --> Backend`: Xác nhận cập nhật
25. `Backend --> Frontend`: `200 OK`
26. `Frontend --> Admin`: Hiển thị thông báo khôi phục thành công

### PlantUML Sequence Diagram

```plantuml
@startuml SEQ06_CRUD_User
actor Admin
participant Frontend
participant Backend
participant "AI Engine" as AI
database Database

== Xem danh sách (Read) ==
Admin -> Frontend: Chọn bộ lọc, mở màn hình Danh sách User
Frontend -> Backend: GET /users?filter=...
Backend -> Database: SELECT * FROM User WHERE ... (filter)
Database --> Backend: Danh sách User
Backend --> Frontend: 200 OK {users[]}
Frontend --> Admin: Hiển thị bảng danh sách

== Cập nhật (Update) ==
Admin -> Frontend: Sửa thông tin (+ thêm ảnh mới nếu có)
Frontend -> Backend: PUT /users/{id} {info, new_images?}
opt Có ảnh mới
    Backend -> AI: detect_and_align + extract_embedding
    AI --> Backend: Embedding mới
end
Backend -> Database: UPDATE User SET ...; INSERT INTO FaceEmbedding (nếu có)
Database --> Backend: Xác nhận cập nhật
Backend --> Frontend: 200 OK
Frontend --> Admin: Thông báo cập nhật thành công

== Vô hiệu hóa (Soft-delete) ==
Admin -> Frontend: Chọn "Vô hiệu hóa"
Frontend -> Backend: DELETE /users/{id}
Backend -> Database: UPDATE User SET is_active=false; UPDATE FaceEmbedding SET is_active=false
Database --> Backend: Xác nhận cập nhật
Backend --> Frontend: 200 OK
Frontend --> Admin: Thông báo vô hiệu hóa thành công

== Khôi phục (Restore) - chỉ Super Admin ==
Admin -> Frontend: Chọn "Khôi phục"
Frontend -> Backend: POST /users/{id}/restore
Backend -> Database: UPDATE User SET is_active=true; UPDATE FaceEmbedding SET is_active=true
Database --> Backend: Xác nhận cập nhật
Backend --> Frontend: 200 OK
Frontend --> Admin: Thông báo khôi phục thành công
@enduml
```

---

## 7. SEQUENCE: DASHBOARD (TỔNG QUAN REALTIME)

### Mô tả từng message
1. `Admin → Frontend`: Mở trang Dashboard chính
2. `Frontend → Backend`: `GET /dashboard/summary` (số liệu tổng quan: tổng user, số lượt IN/OUT hôm nay, số Unknown hôm nay...)
3. `Backend → Database`: Truy vấn tổng hợp từ `User`, `AccessLog`, `UnknownLog` (COUNT, aggregate theo ngày hiện tại)
4. `Database --> Backend`: Kết quả tổng hợp
5. `Backend --> Frontend`: `200 OK {summary data}`
6. `Frontend → Backend`: Mở kết nối WebSocket `ws://.../dashboard/live`
7. `Backend --> Frontend`: Xác nhận kết nối WebSocket thành công
8. `Frontend --> Admin`: Hiển thị dashboard tổng quan (số liệu + khung xem camera realtime)
9. *(Liên tục)* `Backend → Frontend`: Đẩy sự kiện realtime qua WebSocket mỗi khi có sự kiện Access (IN/OUT)/Unknown mới xảy ra (từ Sequence 3/4/5)
10. `Frontend → Frontend`: Cập nhật giao diện dashboard theo sự kiện nhận được (không cần reload)

### PlantUML Sequence Diagram

```plantuml
@startuml SEQ07_Dashboard
actor Admin
participant Frontend
participant Backend
database Database

Admin -> Frontend: Mở trang Dashboard
Frontend -> Backend: GET /dashboard/summary
Backend -> Database: Truy vấn tổng hợp (User, AccessLog, UnknownLog theo ngày)
Database --> Backend: Kết quả tổng hợp
Backend --> Frontend: 200 OK {summary data}

Frontend -> Backend: Mở kết nối WebSocket (ws://.../dashboard/live)
Backend --> Frontend: Xác nhận kết nối thành công
Frontend --> Admin: Hiển thị Dashboard (số liệu + khung camera realtime)

loop Khi có sự kiện mới (Access IN/OUT / Unknown)
    Backend -> Frontend: Đẩy sự kiện qua WebSocket
    Frontend -> Frontend: Cập nhật giao diện realtime
end
@enduml
```

---

## 8. SEQUENCE: THỐNG KÊ

### Mô tả từng message
1. `Admin → Frontend`: Chọn menu "Thống kê", chọn khoảng thời gian/người cần xem
2. `Frontend → Backend`: `GET /access-logs/statistics?from=...&to=...&user_id=...`
3. `Backend → Database`: `SELECT ... FROM AccessLog WHERE event_time BETWEEN ? AND ? GROUP BY user_id, DATE(event_time)`
4. `Database --> Backend`: Dữ liệu thô theo nhóm (mỗi user/ngày có thể có N sự kiện)
5. `Backend → Backend`: Tính toán chỉ số tổng hợp (tổng số lượt IN, tổng số lượt OUT, số lần ra/vào trong ngày, thời điểm đầu tiên/cuối cùng trong ngày...)
6. `Backend --> Frontend`: `200 OK {statistics data}`
7. `Frontend → Frontend`: Render biểu đồ (bar chart/line chart) và bảng số liệu
8. `Frontend --> Admin`: Hiển thị màn hình thống kê

**Nhánh không có dữ liệu:** Nếu bước 4 trả về rỗng → bước 6 trả `200 OK {statistics: []}`, Frontend hiển thị "Không có dữ liệu trong khoảng thời gian này".

### PlantUML Sequence Diagram

```plantuml
@startuml SEQ08_Statistics
actor Admin
participant Frontend
participant Backend
database Database

Admin -> Frontend: Chọn menu Thống kê + khoảng thời gian/người
Frontend -> Backend: GET /access-logs/statistics?from=...&to=...&user_id=...
Backend -> Database: SELECT ... FROM AccessLog WHERE event_time BETWEEN ? AND ? GROUP BY user_id, DATE(event_time)
Database --> Backend: Dữ liệu thô theo nhóm (N sự kiện/user/ngày)

alt Không có dữ liệu
    Backend --> Frontend: 200 OK {statistics: []}
    Frontend --> Admin: Hiển thị "Không có dữ liệu"
else Có dữ liệu
    Backend -> Backend: Tính toán chỉ số tổng hợp\n(tổng IN, tổng OUT, số lượt ra/vào/ngày)
    Backend --> Frontend: 200 OK {statistics data}
    Frontend -> Frontend: Render biểu đồ + bảng số liệu
    Frontend --> Admin: Hiển thị màn hình Thống kê
end
@enduml
```

---

## 9. SEQUENCE: EXPORT BÁO CÁO (Nice-to-have)

> **Lưu ý:** Đây là chức năng thuộc nhóm Nice-to-have (**FR-10** trong tài liệu Requirement), chỉ triển khai nếu còn thời gian sau khi hoàn thành toàn bộ Core.

### Mô tả từng message
1. `Admin → Frontend`: Chọn "Xuất báo cáo" trên màn hình Lịch sử/Thống kê/So sánh mô hình, chọn định dạng (Excel/PDF)
2. `Frontend → Backend`: `GET /export?type=access_log|statistics|evaluation&format=excel|pdf&from=...&to=...`
3. `Backend → Database`: Truy vấn dữ liệu tương ứng theo bộ lọc (giống Sequence 4/8 tùy loại báo cáo)
4. `Database --> Backend`: Dữ liệu thô
5. `Backend → Backend`: Sinh file theo định dạng yêu cầu (dùng thư viện, ví dụ `openpyxl` cho Excel hoặc `reportlab`/`weasyprint` cho PDF)
6. `Backend → Backend`: Lưu file tạm hoặc trả trực tiếp dưới dạng stream
7. `Backend --> Frontend`: `200 OK` (file stream, header `Content-Disposition: attachment`)
8. `Frontend → Frontend`: Kích hoạt tải file xuống trình duyệt
9. `Frontend --> Admin`: File được tải về máy Admin

**Nhánh lỗi:** Nếu bước 4 trả về rỗng → Backend trả `204 No Content` hoặc `400 Bad Request {message: "Không có dữ liệu để xuất"}`, Frontend hiển thị thông báo tương ứng, không tải file.

### PlantUML Sequence Diagram

```plantuml
@startuml SEQ09_Export
actor Admin
participant Frontend
participant Backend
database Database

Admin -> Frontend: Chọn "Xuất báo cáo" + định dạng (Excel/PDF)
Frontend -> Backend: GET /export?type=...&format=...&from=...&to=...
Backend -> Database: Truy vấn dữ liệu theo bộ lọc
Database --> Backend: Dữ liệu thô

alt Không có dữ liệu
    Backend --> Frontend: 400 Bad Request {message: "Không có dữ liệu để xuất"}
    Frontend --> Admin: Hiển thị thông báo lỗi
else Có dữ liệu
    Backend -> Backend: Sinh file (Excel: openpyxl / PDF: reportlab)
    Backend --> Frontend: 200 OK (file stream, Content-Disposition: attachment)
    Frontend -> Frontend: Kích hoạt tải file xuống trình duyệt
    Frontend --> Admin: File được tải về máy
end
@enduml
```

---

## GHI CHÚ TỔNG HỢP

- Tất cả các sequence liên quan đến AI (Enrollment, Access Pipeline, Ghi nhận sự kiện Access, Unknown) đều đi qua đầy đủ 6 participant: Admin/Camera → Frontend/Backend → AI Engine → Database, không bỏ sót service nào theo đúng yêu cầu.
- **[ĐÃ CẬP NHẬT]** Sequence 4 (Ghi nhận sự kiện Access) trước đây được tách thành 2 sequence riêng **Check-in** và **Check-out**; theo góp ý GVHD (chuyển hướng Access Control theo số lần), 2 sequence này đã **gộp làm 1** vì cùng chung 1 logic duy nhất (đảo chiều `direction` so với sự kiện gần nhất), không còn phân biệt 2 luồng xử lý khác nhau theo state — cần trình bày rõ điểm đơn giản hóa này khi bảo vệ.
- Sequence 9 (Export) được đánh dấu rõ là Nice-to-have để tránh nhầm lẫn với Acceptance Criteria bắt buộc đã chốt trong tài liệu Requirement.
