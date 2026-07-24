# REST API DESIGN
## Hệ Thống Điểm Danh & Kiểm Soát Ra Vào Bằng Nhận Dạng Khuôn Mặt

**Phiên bản:** 1.2 (mentor review 13/07/2026: thêm API 4.5 tạo sự kiện Access thủ công — FR-16/UC-23; đồng bộ naming `user_code`/`captured_at`/`date` theo Database v1.2; bổ sung `avg_inference_time_ms` cho Evaluation)
**Ngày tạo:** 04/07/2026
**Base URL:** `/api/v1`
**Nguồn phân tích:** 01-Requirement.md, 02-UseCase.md, 03-UserFlow.md, 04-Sequence.md, 05-StateMachine.md, 06-Database.md

**Quy ước chung:**
- Định dạng dữ liệu: `application/json` (trừ upload ảnh dùng `multipart/form-data`).
- Authentication: `Bearer <JWT access token>` trong header `Authorization`, trừ các API đánh dấu **Public**.
- Phân trang: query `?page=1&limit=20`, response bọc trong `{ "data": [...], "meta": { "page", "limit", "total" } }`.
- Format lỗi thống nhất:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Mô tả lỗi ngắn gọn",
    "details": [ { "field": "email", "issue": "invalid format" } ]
  }
}
```
- Role: `super_admin` (SA), `staff` (ST). SA kế thừa toàn bộ quyền của ST (theo UC generalization).

---

## MỤC LỤC NHÓM API

| Nhóm | Use Case liên quan |
|---|---|
| 1. Authentication | UC-01 → UC-04 |
| 2. Admin Management | FR-14 (RBAC) |
| 3. User Management (Enrollment/CRUD) | UC-05 → UC-09 |
| 4. Access Log (Lịch sử, Thống kê, Hiệu chỉnh thủ công) | UC-14, UC-15, UC-23 |
| 5. Unknown Log | UC-16 |
| 6. Camera | UC-22 |
| 7. System Config | UC-20 |
| 8. Evaluation & Benchmarking | UC-17 → UC-19 |
| 9. Recognition Pipeline (nội bộ, phục vụ realtime) | UC-10 → UC-13 (chủ yếu qua WebSocket — xem mục cuối) |

---

## 1. AUTHENTICATION

### 1.1 Đăng nhập

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/auth/login` |
| **Description** | Xác thực Admin/Staff bằng username + password, trả JWT access + refresh token (UC-01) |
| **Authentication** | Public |

**Request**
```json
{
  "username": "admin01",
  "password": "P@ssw0rd123"
}
```

**Response (200)**
```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "eyJhbGciOi...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "admin": {
    "admin_id": 1,
    "username": "admin01",
    "full_name": "Nguyễn Văn A",
    "role": "super_admin"
  }
}
```

**Status Code:** `200 OK` | `400 Bad Request` | `401 Unauthorized` | `403 Forbidden`

**Validation**
- `username`: required, string, max 50.
- `password`: required, string, min 8.

**Business Rule**
- BR-10: password so khớp bằng bcrypt; JWT có thời hạn (`expires_in`).
- E2 (UC-01): nếu `Admin.is_active = false` → từ chối đăng nhập dù đúng mật khẩu.

**Error Response**
```json
// 401 - sai username/password
{ "error": { "code": "INVALID_CREDENTIALS", "message": "Sai tên đăng nhập hoặc mật khẩu" } }

// 403 - tài khoản bị khóa
{ "error": { "code": "ACCOUNT_DISABLED", "message": "Tài khoản đã bị vô hiệu hóa" } }
```

---

### 1.2 Làm mới token

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/auth/refresh` |
| **Description** | Cấp access token mới từ refresh token còn hạn |
| **Authentication** | Public (yêu cầu refresh_token hợp lệ trong body) |

**Request**
```json
{ "refresh_token": "eyJhbGciOi..." }
```

**Response (200)**
```json
{ "access_token": "eyJhbGciOi...", "expires_in": 3600 }
```

**Status Code:** `200 OK` | `401 Unauthorized`

**Validation:** `refresh_token` required.

**Business Rule:** BR-10 — refresh token phải chưa hết hạn và chưa bị blacklist (UC-02 đăng xuất).

**Error Response**
```json
{ "error": { "code": "INVALID_REFRESH_TOKEN", "message": "Refresh token không hợp lệ hoặc đã hết hạn" } }
```

---

### 1.3 Đăng xuất

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/auth/logout` |
| **Description** | Vô hiệu hóa (blacklist) refresh token hiện tại (UC-02) |
| **Authentication** | Bearer token required |

**Request**
```json
{ "refresh_token": "eyJhbGciOi..." }
```

**Response:** `204 No Content`

**Status Code:** `204 No Content` | `401 Unauthorized`

**Validation:** `refresh_token` required.

**Business Rule:** BR-10 — token bị đưa vào blacklist phía server (nếu có bảng blacklist) hoặc client tự xóa.

**Error Response**
```json
{ "error": { "code": "UNAUTHORIZED", "message": "Token không hợp lệ" } }
```

---

### 1.4 Đổi mật khẩu

| Field | Value |
|---|---|
| **Method** | `PATCH` |
| **Endpoint** | `/api/v1/auth/password` |
| **Description** | Actor tự đổi mật khẩu khi đang đăng nhập (UC-03) |
| **Authentication** | Bearer token required |

**Request**
```json
{
  "old_password": "P@ssw0rd123",
  "new_password": "NewP@ss456"
}
```

**Response:** `204 No Content`

**Status Code:** `204 No Content` | `400 Bad Request` | `401 Unauthorized`

**Validation**
- `old_password`: required.
- `new_password`: required, min 8, khác `old_password`.

**Business Rule:** BR-10 — mật khẩu mới hash bằng bcrypt trước khi lưu; E1: mật khẩu cũ sai → từ chối.

**Error Response**
```json
{ "error": { "code": "WRONG_OLD_PASSWORD", "message": "Mật khẩu cũ không đúng" } }
```

---

### 1.5 Yêu cầu quên mật khẩu

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/auth/forgot-password` |
| **Description** | Gửi email chứa reset token khi quên mật khẩu (UC-04) |
| **Authentication** | Public |

**Request**
```json
{ "email": "admin01@example.com" }
```

**Response (200)**
```json
{ "message": "Nếu email tồn tại trong hệ thống, hướng dẫn đặt lại mật khẩu đã được gửi." }
```

**Status Code:** `200 OK` (luôn trả 200 dù email không tồn tại — bảo mật, tránh dò tài khoản)

**Validation:** `email` required, đúng định dạng email.

**Business Rule**
- UC-04 E1: không tiết lộ email tồn tại hay không → luôn trả về thông báo chung.
- Token lưu ở `PasswordResetToken` (hash), có `expires_at`.

**Error Response:** không có (theo thiết kế bảo mật, luôn trả 200).

---

### 1.6 Đặt lại mật khẩu bằng token

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/auth/reset-password` |
| **Description** | Xác thực reset token, đặt mật khẩu mới (UC-04) |
| **Authentication** | Public (xác thực bằng token trong body) |

**Request**
```json
{
  "token": "3f1e9c...",
  "new_password": "NewP@ss456"
}
```

**Response:** `204 No Content`

**Status Code:** `204 No Content` | `400 Bad Request`

**Validation**
- `token`: required.
- `new_password`: required, min 8.

**Business Rule**
- UC-04 E2: token hết hạn/không hợp lệ/`is_used = true` → từ chối.
- Sau khi dùng, `PasswordResetToken.is_used = true` (không cho tái sử dụng).

**Error Response**
```json
{ "error": { "code": "INVALID_OR_EXPIRED_TOKEN", "message": "Token không hợp lệ hoặc đã hết hạn" } }
```

---

## 2. ADMIN MANAGEMENT (FR-14 — chỉ Super Admin)

### 2.1 Danh sách Admin

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/admins?role=staff&is_active=true&page=1&limit=20` |
| **Description** | Xem danh sách tài khoản quản trị |
| **Authentication** | Bearer, role: `super_admin` |

**Request:** query params (tất cả optional): `role`, `is_active`, `page`, `limit`.

**Response (200)**
```json
{
  "data": [
    { "admin_id": 2, "username": "staff01", "full_name": "Trần Thị B", "role": "staff", "is_active": true }
  ],
  "meta": { "page": 1, "limit": 20, "total": 5 }
}
```

**Status Code:** `200 OK` | `403 Forbidden`

**Validation:** `role` ∈ {super_admin, staff}; `page`, `limit` là số nguyên dương.

**Business Rule:** FR-14 — chỉ `super_admin` được xem/quản lý Admin khác.

**Error Response**
```json
{ "error": { "code": "FORBIDDEN", "message": "Bạn không có quyền thực hiện thao tác này" } }
```

---

### 2.2 Tạo tài khoản Admin/Staff

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/admins` |
| **Description** | Super Admin tạo tài khoản Staff/Admin mới |
| **Authentication** | Bearer, role: `super_admin` |

**Request**
```json
{
  "username": "staff02",
  "password": "Temp@1234",
  "email": "staff02@example.com",
  "full_name": "Lê Văn C",
  "role": "staff"
}
```

**Response (201)**
```json
{ "admin_id": 3, "username": "staff02", "role": "staff", "is_active": true, "created_at": "2026-07-04T08:00:00Z" }
```

**Status Code:** `201 Created` | `400 Bad Request` | `403 Forbidden` | `409 Conflict`

**Validation**
- `username`, `email` unique; `role` ∈ {super_admin, staff}; `password` min 8.

**Business Rule:** FR-14, BR-10 (hash bcrypt trước khi lưu).

**Error Response**
```json
{ "error": { "code": "DUPLICATE_USERNAME", "message": "Username đã tồn tại" } }
```

---

### 2.3 Khóa/mở khóa Admin

| Field | Value |
|---|---|
| **Method** | `PATCH` |
| **Endpoint** | `/api/v1/admins/{admin_id}/status` |
| **Description** | Bật/tắt `is_active` của một tài khoản Admin/Staff |
| **Authentication** | Bearer, role: `super_admin` |

**Request**
```json
{ "is_active": false }
```

**Response (200)**
```json
{ "admin_id": 3, "is_active": false, "updated_at": "2026-07-04T08:10:00Z" }
```

**Status Code:** `200 OK` | `403 Forbidden` | `404 Not Found`

**Validation:** `is_active`: required, boolean; không cho tự khóa chính mình (`admin_id` ≠ token subject).

**Business Rule:** FR-14 — bảo vệ khỏi tình huống không còn Super Admin nào hoạt động.

**Error Response**
```json
{ "error": { "code": "CANNOT_DISABLE_SELF", "message": "Không thể tự khóa tài khoản của chính mình" } }
```

---

## 3. USER MANAGEMENT (Enrollment / CRUD)

### 3.1 Danh sách người dùng

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/users?search=&is_active=true&page=1&limit=20` |
| **Description** | Xem danh sách/tìm kiếm User theo tên, mã số, trạng thái (UC-09) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Request:** query: `search` (tên/mã số), `is_active`, `page`, `limit`.

**Response (200)**
```json
{
  "data": [
    { "user_id": 10, "user_code": "SV001", "full_name": "Phạm Văn D", "email": null, "is_active": true }
  ],
  "meta": { "page": 1, "limit": 20, "total": 42 }
}
```

**Status Code:** `200 OK` | `401 Unauthorized`

**Validation:** `page`, `limit` dương; `is_active` boolean nếu có.

**Business Rule:** Không.

**Error Response**
```json
{ "error": { "code": "UNAUTHORIZED", "message": "Cần đăng nhập để thực hiện thao tác này" } }
```

---

### 3.2 Xem chi tiết một người dùng

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/users/{user_id}` |
| **Description** | Xem thông tin chi tiết + danh sách embedding (metadata, không trả vector) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response (200)**
```json
{
  "user_id": 10,
  "user_code": "SV001",
  "full_name": "Phạm Văn D",
  "email": "d@example.com",
  "is_active": true,
  "created_by": 1,
  "created_at": "2026-06-01T00:00:00Z",
  "embeddings": [
    { "embedding_id": 101, "source_image_path": "/media/enroll/10/1.jpg", "is_active": true, "created_at": "2026-06-01T00:00:00Z" }
  ]
}
```

**Status Code:** `200 OK` | `404 Not Found`

**Validation:** `user_id` là số nguyên hợp lệ.

**Business Rule:** Không trả `embedding_vector` thô qua REST (dữ liệu sinh trắc học nhạy cảm — BR-11).

**Error Response**
```json
{ "error": { "code": "USER_NOT_FOUND", "message": "Không tìm thấy người dùng" } }
```

---

### 3.3 Đăng ký người dùng mới (Enrollment)

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/users` |
| **Description** | Tạo User mới + upload 5–8 ảnh để trích embedding (UC-05, «include» UC-10) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |
| **Content-Type** | `multipart/form-data` |

**Request**
```
user_code: "SV002"
full_name: "Ngô Thị E"
email: "e@example.com"            (optional)
images: [file1.jpg, file2.jpg, ..., file8.jpg]   (5–8 files)
```

**Response (201)**
```json
{
  "user_id": 11,
  "user_code": "SV002",
  "full_name": "Ngô Thị E",
  "is_active": true,
  "embeddings_created": 7,
  "rejected_images": [
    { "filename": "file4.jpg", "reason": "NO_FACE_DETECTED" }
  ]
}
```

**Status Code:** `201 Created` | `400 Bad Request` | `409 Conflict` | `422 Unprocessable Entity`

**Validation**
- `user_code`: required, unique, max 30.
- `full_name`: required, max 100.
- `email`: optional, unique nếu có, đúng định dạng.
- `images`: 5–8 file, định dạng jpg/png, mỗi ảnh ≤ 5MB.

**Business Rule**
- BR-5: mỗi ảnh hợp lệ (qua detect + align) sinh 1 `FaceEmbedding`; chiến lược matching dùng max similarity, không lưu giá trị trung bình.
- UC-05 A1: ảnh không phát hiện được mặt → liệt kê trong `rejected_images`, không chặn toàn bộ nếu còn ≥5 ảnh hợp lệ.
- UC-05 E1: nếu không có ảnh nào hợp lệ → trả lỗi, không tạo User.

**Error Response**
```json
// 422 - không đủ ảnh hợp lệ
{
  "error": {
    "code": "INSUFFICIENT_VALID_IMAGES",
    "message": "Không đủ ảnh hợp lệ để đăng ký (cần tối thiểu 5 ảnh detect được khuôn mặt)",
    "details": [ { "field": "images", "issue": "only 3/8 images passed face detection" } ]
  }
}

// 409 - trùng mã số
{ "error": { "code": "DUPLICATE_USER_CODE", "message": "Mã số đã tồn tại" } }
```

---

### 3.4 Cập nhật thông tin người dùng

| Field | Value |
|---|---|
| **Method** | `PATCH` |
| **Endpoint** | `/api/v1/users/{user_id}` |
| **Description** | Sửa thông tin cá nhân của User (UC-06) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Request**
```json
{ "full_name": "Ngô Thị E2", "email": "e2@example.com" }
```

**Response (200)**
```json
{ "user_id": 11, "full_name": "Ngô Thị E2", "email": "e2@example.com", "updated_at": "2026-07-04T09:00:00Z" }
```

**Status Code:** `200 OK` | `400 Bad Request` | `404 Not Found` | `409 Conflict`

**Validation:** giống 3.3, tất cả field optional (partial update); ít nhất 1 field.

**Business Rule:** Chỉ cập nhật khi `User.is_active = true` (UC-06 precondition).

**Error Response**
```json
{ "error": { "code": "USER_INACTIVE", "message": "Không thể cập nhật người dùng đã bị vô hiệu hóa" } }
```

---

### 3.5 Thêm ảnh enrollment mới cho người dùng

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/users/{user_id}/embeddings` |
| **Description** | Bổ sung ảnh mới, trích embedding mới (UC-06 A1, «include» UC-10) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |
| **Content-Type** | `multipart/form-data` |

**Request**
```
images: [file9.jpg, file10.jpg]
```

**Response (201)**
```json
{
  "embeddings_created": 2,
  "rejected_images": []
}
```

**Status Code:** `201 Created` | `400 Bad Request` | `404 Not Found` | `422 Unprocessable Entity`

**Validation:** 1–8 ảnh mỗi lần, định dạng jpg/png, ≤5MB.

**Business Rule:** UC-06 E1 — ảnh không hợp lệ bị từ chối, không ảnh hưởng embedding cũ.

**Error Response**
```json
{ "error": { "code": "NO_FACE_DETECTED", "message": "Không phát hiện khuôn mặt trong ảnh tải lên" } }
```

---

### 3.6 Xóa một embedding cụ thể

| Field | Value |
|---|---|
| **Method** | `DELETE` |
| **Endpoint** | `/api/v1/users/{user_id}/embeddings/{embedding_id}` |
| **Description** | Xóa ảnh enrollment lỗi/không mong muốn khỏi hồ sơ User |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response:** `204 No Content`

**Status Code:** `204 No Content` | `404 Not Found` | `422 Unprocessable Entity`

**Validation:** `embedding_id` phải thuộc `user_id` tương ứng.

**Business Rule:** Phải còn lại ≥1 embedding active sau khi xóa (không cho xóa hết, vì User sẽ không thể matching — FR-03 precondition).

**Error Response**
```json
{ "error": { "code": "LAST_EMBEDDING", "message": "Không thể xóa embedding cuối cùng của người dùng" } }
```

---

### 3.7 Vô hiệu hóa người dùng (Soft-delete)

| Field | Value |
|---|---|
| **Method** | `DELETE` |
| **Endpoint** | `/api/v1/users/{user_id}` |
| **Description** | Soft-delete User (đặt `is_active=false`), giữ nguyên lịch sử AccessLog (UC-07) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response:** `204 No Content`

**Status Code:** `204 No Content` | `404 Not Found` | `409 Conflict`

**Validation:** `user_id` phải tồn tại.

**Business Rule**
- BR-9: `User.is_active=false` + toàn bộ `FaceEmbedding.is_active=false` trong **1 transaction**.
- UC-07 E1: User đã bị vô hiệu hóa trước đó → trả lỗi.

**Error Response**
```json
{ "error": { "code": "ALREADY_INACTIVE", "message": "Người dùng đã ở trạng thái vô hiệu hóa" } }
```

---

### 3.8 Khôi phục người dùng

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/users/{user_id}/restore` |
| **Description** | Kích hoạt lại User đã soft-delete (UC-08, chỉ Super Admin) |
| **Authentication** | Bearer, role: `super_admin` |

**Response (200)**
```json
{ "user_id": 11, "is_active": true, "updated_at": "2026-07-04T09:30:00Z" }
```

**Status Code:** `200 OK` | `403 Forbidden` | `404 Not Found` | `409 Conflict`

**Validation:** User phải đang `is_active=false`.

**Business Rule:** BR-9 + UC-08 — chỉ `super_admin` (RBAC), Staff bị từ chối 403 dù đúng nghiệp vụ.

**Error Response**
```json
{ "error": { "code": "NOT_INACTIVE", "message": "Người dùng hiện không ở trạng thái bị vô hiệu hóa" } }
```

---

## 4. ACCESS LOG (Lịch sử & Thống kê ra/vào)
> **[ĐÃ CẬP NHẬT theo góp ý GVHD — Access Control theo số lần]** Toàn bộ nhóm API này thiết kế lại từ `Attendance` (1 record/ngày, `check_in_time`/`check_out_time`/`state`) sang `AccessLog` (N record/ngày, mỗi record là 1 sự kiện độc lập với `event_time` + `direction`).

### 4.1 Xem lịch sử ra/vào

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/access-logs?user_id=10&from=2026-07-01&to=2026-07-04&direction=OUT&page=1&limit=20` |
| **Description** | Tra cứu lịch sử các sự kiện ra/vào theo bộ lọc — mỗi user/ngày có thể có **nhiều dòng** kết quả (UC-14) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response (200)**
```json
{
  "data": [
    {
      "access_log_id": 5001,
      "user_id": 10,
      "full_name": "Phạm Văn D",
      "event_time": "2026-07-04T08:01:12Z",
      "direction": "IN",
      "camera_id": 1
    },
    {
      "access_log_id": 5002,
      "user_id": 10,
      "full_name": "Phạm Văn D",
      "event_time": "2026-07-04T12:00:45Z",
      "direction": "OUT",
      "camera_id": 1
    },
    {
      "access_log_id": 5003,
      "user_id": 10,
      "full_name": "Phạm Văn D",
      "event_time": "2026-07-04T13:05:20Z",
      "direction": "IN",
      "camera_id": 1
    }
  ],
  "meta": { "page": 1, "limit": 20, "total": 3 }
}
```

**Status Code:** `200 OK` | `400 Bad Request`

**Validation:** `from`/`to` định dạng `YYYY-MM-DD`, `from ≤ to`; `direction` ∈ {IN, OUT} nếu có.

**Business Rule:** BR-4 (direction xác định bằng đảo chiều) — dữ liệu trả về là danh sách sự kiện thô, sắp xếp theo `event_time` giảm dần, **không** gộp thành cặp vào/ra như thiết kế cũ.

**Error Response**
```json
{ "error": { "code": "INVALID_DATE_RANGE", "message": "Khoảng thời gian không hợp lệ" } }
```

---

### 4.2 Xem chi tiết 1 sự kiện Access

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/access-logs/{access_log_id}` |
| **Description** | Xem chi tiết 1 bản ghi sự kiện ra/vào |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response (200)**
```json
{
  "access_log_id": 5001, "user_id": 10, "event_time": "2026-07-04T08:01:12Z",
  "direction": "IN", "camera_id": 1
}
```

**Status Code:** `200 OK` | `404 Not Found`

**Validation:** `access_log_id` số nguyên hợp lệ.

**Business Rule:** Không.

**Error Response**
```json
{ "error": { "code": "ACCESS_LOG_NOT_FOUND", "message": "Không tìm thấy bản ghi sự kiện ra/vào" } }
```

---

### 4.3 Xem trạng thái hiện tại của 1 người dùng

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/access-logs/current-status/{user_id}` |
| **Description** | **[API MỚI — bổ sung theo hướng Access Control]** Vì không còn cột `state` được persist, Dashboard cần 1 endpoint riêng để biết "user đang ở trong hay ngoài", suy ra từ sự kiện gần nhất |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response (200)**
```json
{
  "user_id": 10,
  "current_state": "INSIDE",
  "last_event": { "direction": "IN", "event_time": "2026-07-04T13:05:20Z" }
}
```

**Status Code:** `200 OK` | `404 Not Found`

**Validation:** `user_id` tồn tại.

**Business Rule:** BR-4 — `current_state` là kết quả **derive runtime** từ `SELECT direction FROM AccessLog WHERE user_id=? ORDER BY event_time DESC LIMIT 1` (không có row nào → `OUTSIDE` mặc định).

**Error Response**
```json
{ "error": { "code": "USER_NOT_FOUND", "message": "Không tìm thấy người dùng" } }
```

---

### 4.4 Thống kê số lượt ra/vào theo ngày/người

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/access-logs/statistics?from=2026-07-01&to=2026-07-04&group_by=day` |
| **Description** | Thống kê tổng hợp số lượt vào/ra theo ngày hoặc theo người (UC-15) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Request:** query: `from`, `to`, `group_by` ∈ {day, user}, `user_id` (optional khi `group_by=user`).

**Response (200) — group_by=day**
```json
{
  "group_by": "day",
  "data": [
    { "date": "2026-07-01", "total_in": 42, "total_out": 40, "total_events": 82 }
  ]
}
```

**Response (200) — group_by=user**
```json
{
  "group_by": "user",
  "data": [
    { "user_id": 10, "full_name": "Phạm Văn D", "date": "2026-07-04", "total_in": 2, "total_out": 1, "total_events": 3 }
  ]
}
```

**Status Code:** `200 OK` | `400 Bad Request`

**Validation:** `group_by` required, ∈ {day, user}; `from ≤ to`.

**Business Rule:** BR-4 — chỉ số `total_in`/`total_out` đếm trực tiếp từ `direction`, không còn khái niệm "đi làm/vắng" đơn giản như thiết kế `Attendance` cũ (vì 1 user có thể ra/vào nhiều lần/ngày, không có ngưỡng "đủ giờ làm" trong phạm vi đồ án).

**Error Response**
```json
{ "error": { "code": "INVALID_GROUP_BY", "message": "group_by chỉ nhận giá trị 'day' hoặc 'user'" } }
```

---

### 4.5 Tạo sự kiện Access thủ công (hiệu chỉnh chuỗi direction) — [MỚI theo FR-16/UC-23]

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/access-logs` |
| **Description** | Super Admin tạo thủ công 1 sự kiện ra/vào để nắn lại chuỗi direction khi camera bỏ sót lượt (direction desync — xem Risks trong Requirement) |
| **Authentication** | Bearer, role: `super_admin` |

**Request**
```json
{
  "user_id": 10,
  "direction": "OUT",
  "event_time": "2026-07-04T17:30:00Z",
  "note": "Camera bỏ sót lượt ra buổi chiều - hiệu chỉnh theo xác nhận của bảo vệ"
}
```

**Response (201)**
```json
{
  "access_log_id": 5010,
  "user_id": 10,
  "direction": "OUT",
  "event_time": "2026-07-04T17:30:00Z",
  "source": "MANUAL",
  "created_by_admin": 1
}
```

**Status Code:** `201 Created` | `400 Bad Request` | `403 Forbidden` | `404 Not Found` | `409 Conflict`

**Validation**
- `direction`: required, ∈ {IN, OUT}.
- `event_time`: optional (mặc định now), không được ở tương lai, và **phải mới hơn sự kiện gần nhất của user** — bảng `AccessLog` là immutable, không chèn sửa quá khứ (chèn giữa lịch sử sẽ không sửa lại direction của các sự kiện AUTO đã ghi).
- `note`: optional, max 255.

**Business Rule**
- BR-13: `source = 'MANUAL'`, `created_by_admin` lấy từ token; **không áp dụng** 3 guard chống nhiễu (n-frame/presence/cooldown) — đây là thao tác chủ đích của Admin, không phải sự kiện camera.
- Sự kiện MANUAL tham gia chuỗi đảo chiều như sự kiện AUTO (state luôn derive từ bản ghi mới nhất — xem SM-01).

**Error Response**
```json
// 409 - event_time cũ hơn sự kiện gần nhất
{ "error": { "code": "EVENT_TIME_NOT_LATEST", "message": "Thời điểm sự kiện phải mới hơn sự kiện gần nhất của người dùng" } }
```

---

## 5. UNKNOWN LOG

### 5.1 Xem danh sách log Unknown

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/unknown-logs?from=2026-07-01&to=2026-07-04&is_reviewed=false&page=1&limit=20` |
| **Description** | Xem log các trường hợp không nhận diện được (UC-16) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response (200)**
```json
{
  "data": [
    {
      "unknown_log_id": 900, "image_url": "/media/unknown/900.jpg",
      "captured_at": "2026-07-04T10:15:00Z", "camera_id": 1,
      "max_similarity_score": 0.42, "is_reviewed": false
    }
  ],
  "meta": { "page": 1, "limit": 20, "total": 15 }
}
```

**Status Code:** `200 OK` | `400 Bad Request`

**Validation:** `from`/`to` định dạng ngày hợp lệ; `is_reviewed` boolean.

**Business Rule:** BR-6, BR-11.

**Error Response**
```json
{ "error": { "code": "INVALID_DATE_RANGE", "message": "Khoảng thời gian không hợp lệ" } }
```

---

### 5.2 Đánh dấu đã xem log Unknown

| Field | Value |
|---|---|
| **Method** | `PATCH` |
| **Endpoint** | `/api/v1/unknown-logs/{unknown_log_id}` |
| **Description** | Đánh dấu `is_reviewed = true` sau khi Admin xem xét |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Request**
```json
{ "is_reviewed": true }
```

**Response (200)**
```json
{ "unknown_log_id": 900, "is_reviewed": true }
```

**Status Code:** `200 OK` | `404 Not Found`

**Validation:** `is_reviewed` required, boolean.

**Business Rule:** Không.

**Error Response**
```json
{ "error": { "code": "UNKNOWN_LOG_NOT_FOUND", "message": "Không tìm thấy log" } }
```

---

### 5.3 Xóa thủ công log Unknown

| Field | Value |
|---|---|
| **Method** | `DELETE` |
| **Endpoint** | `/api/v1/unknown-logs/{unknown_log_id}` |
| **Description** | Xóa thủ công 1 log Unknown (ngoài retention tự động — BR-11) |
| **Authentication** | Bearer, role: `super_admin` |

**Response:** `204 No Content`

**Status Code:** `204 No Content` | `403 Forbidden` | `404 Not Found`

**Validation:** `unknown_log_id` tồn tại.

**Business Rule:** BR-11 — xóa cả file ảnh vật lý lẫn bản ghi DB.

**Error Response**
```json
{ "error": { "code": "UNKNOWN_LOG_NOT_FOUND", "message": "Không tìm thấy log" } }
```

---

## 6. CAMERA

### 6.1 Danh sách camera & trạng thái

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/cameras` |
| **Description** | Xem danh sách camera và trạng thái kết nối hiện tại (UC-22) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response (200)**
```json
{
  "data": [
    { "camera_id": 1, "camera_name": "Cổng chính", "location": "Sảnh A", "status": "ONLINE", "last_heartbeat": "2026-07-04T10:20:00Z" }
  ]
}
```

**Status Code:** `200 OK`

**Validation:** Không.

**Business Rule:** NFR Reliability.

**Error Response:** Không.

---

### 6.2 Cập nhật cấu hình camera

| Field | Value |
|---|---|
| **Method** | `PATCH` |
| **Endpoint** | `/api/v1/cameras/{camera_id}` |
| **Description** | Cập nhật tên/vị trí/connection string của camera |
| **Authentication** | Bearer, role: `super_admin` |

**Request**
```json
{ "camera_name": "Cổng chính (mới)", "connection_string": "0" }
```

**Response (200)**
```json
{ "camera_id": 1, "camera_name": "Cổng chính (mới)", "connection_string": "0", "updated_at": "2026-07-04T10:25:00Z" }
```

**Status Code:** `200 OK` | `403 Forbidden` | `404 Not Found`

**Validation:** `connection_string` không rỗng nếu có mặt.

**Business Rule:** NFR Compatibility (chuẩn hóa RTSP/VideoCapture).

**Error Response**
```json
{ "error": { "code": "CAMERA_NOT_FOUND", "message": "Không tìm thấy camera" } }
```

---

## 7. SYSTEM CONFIG (UC-20)

### 7.1 Xem toàn bộ cấu hình hệ thống

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/system-configs` |
| **Description** | Xem các cấu hình hiện tại (threshold, T_absence, cooldown, retention_days...) |
| **Authentication** | Bearer, role: `super_admin`, `staff` (read-only cho staff) |

**Response (200)**
```json
{
  "data": [
    { "config_key": "matching_threshold", "config_value": "0.55", "description": "Ngưỡng similarity", "updated_at": "2026-06-20T00:00:00Z" },
    { "config_key": "t_absence_seconds", "config_value": "4", "description": "Thời gian vắng mặt tối thiểu" },
    { "config_key": "cooldown_minutes", "config_value": "5", "description": "Cooldown giữa 2 sự kiện" },
    { "config_key": "unknown_retention_days", "config_value": "30", "description": "Retention ảnh Unknown" }
  ]
}
```

**Status Code:** `200 OK`

**Validation:** Không.

**Business Rule:** BR-7, BR-11.

**Error Response:** Không.

---

### 7.2 Cập nhật một cấu hình (VD: threshold)

| Field | Value |
|---|---|
| **Method** | `PUT` |
| **Endpoint** | `/api/v1/system-configs/{config_key}` |
| **Description** | Cập nhật giá trị 1 cấu hình cụ thể, VD `matching_threshold` (UC-20) |
| **Authentication** | Bearer, role: `super_admin` (chỉ Super Admin) |

**Request**
```json
{ "config_value": "0.58" }
```

**Response (200)**
```json
{ "config_key": "matching_threshold", "config_value": "0.58", "updated_by": 1, "updated_at": "2026-07-04T10:30:00Z" }
```

**Status Code:** `200 OK` | `400 Bad Request` | `403 Forbidden` | `404 Not Found`

**Validation:** với `matching_threshold`: giá trị số thực trong [0,1] (UC-20 Exception E1).

**Business Rule:** BR-7 — threshold nên tham chiếu kết quả ROC/F1 từ UC-17 (endpoint 8.x) trước khi set; ghi nhận `updated_by` từ token.

**Error Response**
```json
{ "error": { "code": "INVALID_THRESHOLD", "message": "Giá trị threshold phải nằm trong khoảng [0,1]" } }
```

---

## 8. EVALUATION & BENCHMARKING (UC-17 → UC-19)

### 8.1 Chạy đánh giá hiệu năng mô hình

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/evaluations` |
| **Description** | Kích hoạt chạy đánh giá 1 mô hình trên tập test theo điều kiện chỉ định (UC-17, «include» UC-10, UC-11) |
| **Authentication** | Bearer, role: `super_admin` |

**Request**
```json
{
  "model_name": "SCRFD",
  "model_type": "detection",
  "test_condition": "low_light"
}
```

**Response (202)**
```json
{
  "evaluation_id": 55,
  "status": "RUNNING",
  "message": "Đánh giá đang chạy nền, tra cứu kết quả qua GET /evaluations/{id}"
}
```

**Status Code:** `202 Accepted` | `400 Bad Request` | `403 Forbidden`

**Validation:** `model_name` required; `model_type` ∈ {detection, recognition}; `test_condition` required (VD: `normal`, `low_light`, `far_distance`).

**Business Rule**
- AC#6: chạy trên test set tách biệt khỏi enrollment set.
- Đây là tác vụ tốn thời gian → xử lý bất đồng bộ (background job), trả `202 Accepted` thay vì chờ đồng bộ.

**Error Response**
```json
{ "error": { "code": "INVALID_MODEL_TYPE", "message": "model_type chỉ nhận 'detection' hoặc 'recognition'" } }
```

---

### 8.2 Xem kết quả 1 lần đánh giá

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/evaluations/{evaluation_id}` |
| **Description** | Tra cứu trạng thái/kết quả đánh giá (UC-17) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response (200)**
```json
{
  "evaluation_id": 55, "model_name": "SCRFD", "model_type": "detection",
  "test_condition": "low_light", "status": "DONE",
  "accuracy": 0.91, "precision_score": 0.93, "recall_score": 0.89, "f1_score": 0.91,
  "far": 0.02, "frr": 0.08, "fps": 22.4, "avg_inference_time_ms": 44.6,
  "evaluated_at": "2026-07-04T11:00:00Z", "evaluated_by": 1
}
```

**Status Code:** `200 OK` | `404 Not Found`

**Validation:** `evaluation_id` số nguyên hợp lệ.

**Business Rule:** AC#10 — dữ liệu phải reproducible, lưu đủ P/R/F1/FAR/FRR/FPS/inference time (chỉ số "thời gian xử lý" là yêu cầu tường minh của đề tài — FR-07).

**Error Response**
```json
{ "error": { "code": "EVALUATION_NOT_FOUND", "message": "Không tìm thấy kết quả đánh giá" } }
```

---

### 8.3 Danh sách kết quả đánh giá

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/evaluations?model_type=detection&test_condition=low_light&page=1&limit=20` |
| **Description** | Liệt kê các lần đánh giá đã chạy, phục vụ chọn cặp để so sánh |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response (200)**
```json
{ "data": [ { "evaluation_id": 55, "model_name": "SCRFD", "f1_score": 0.91, "fps": 22.4 } ], "meta": { "page": 1, "limit": 20, "total": 8 } }
```

**Status Code:** `200 OK`

**Validation:** filter optional.

**Business Rule:** Không.

**Error Response:** Không.

---

### 8.4 So sánh mô hình (Benchmarking)

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/benchmarks` |
| **Description** | So sánh ≥2 evaluation_id đã có sẵn, sinh báo cáo so sánh (UC-18, «include» UC-17) |
| **Authentication** | Bearer, role: `super_admin` |

**Request**
```json
{
  "evaluation_ids": [55, 56],
  "report_name": "SCRFD vs YOLOv11n-face - low_light"
}
```

**Response (201)**
```json
{
  "benchmark_id": 12,
  "report_name": "SCRFD vs YOLOv11n-face - low_light",
  "comparisons": [
    { "evaluation_id": 55, "model_name": "SCRFD", "f1_score": 0.91, "fps": 22.4 },
    { "evaluation_id": 56, "model_name": "YOLOv11n-face", "f1_score": 0.87, "fps": 30.1 }
  ],
  "created_at": "2026-07-04T11:15:00Z"
}
```

**Status Code:** `201 Created` | `400 Bad Request` | `404 Not Found`

**Validation:** `evaluation_ids`: mảng, tối thiểu 2 phần tử, mỗi phần tử phải tồn tại và `status=DONE`.

**Business Rule:** UC-18 — chỉ so sánh được khi đã có kết quả UC-17 hoàn tất.

**Error Response**
```json
{ "error": { "code": "EVALUATION_NOT_DONE", "message": "Một hoặc nhiều evaluation chưa hoàn tất, không thể so sánh" } }
```

---

### 8.5 Xem báo cáo so sánh đã lưu

| Field | Value |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `/api/v1/benchmarks/{benchmark_id}` |
| **Description** | Xem lại báo cáo so sánh đã tạo (UC-19) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |

**Response (200):** giống response 8.4.

**Status Code:** `200 OK` | `404 Not Found`

**Validation:** `benchmark_id` hợp lệ.

**Business Rule:** Không.

**Error Response**
```json
{ "error": { "code": "BENCHMARK_NOT_FOUND", "message": "Không tìm thấy báo cáo so sánh" } }
```

---

## 9. RECOGNITION PIPELINE — API hỗ trợ (không phải luồng realtime chính)

### 9.1 Test thử ảnh đơn lẻ qua pipeline (debug/demo)

| Field | Value |
|---|---|
| **Method** | `POST` |
| **Endpoint** | `/api/v1/recognition/test` |
| **Description** | Upload 1 ảnh tĩnh để chạy thử detect+embedding+match — phục vụ demo/debug, KHÔNG dùng cho luồng camera thời gian thực (luồng đó dùng WebSocket, xem mục 10) |
| **Authentication** | Bearer, role: `super_admin`, `staff` |
| **Content-Type** | `multipart/form-data` |

**Request:** `image: file.jpg`

**Response (200)**
```json
{
  "detected": true,
  "match_result": "MATCHED",
  "user_id": 10,
  "full_name": "Phạm Văn D",
  "similarity_score": 0.81
}
```

**Status Code:** `200 OK` | `422 Unprocessable Entity`

**Validation:** ảnh jpg/png ≤5MB, chứa đúng 1 khuôn mặt.

**Business Rule:** FR-02, FR-03 — dùng chung pipeline detect + max-similarity matching; không ghi AccessLog/UnknownLog (chỉ mục đích test).

**Error Response**
```json
{ "error": { "code": "NO_FACE_DETECTED", "message": "Không phát hiện khuôn mặt trong ảnh" } }
```

---

# KIỂM TRA CHUẨN RESTFUL

| Tiêu chí | Đánh giá | Ghi chú |
|---|---|---|
| **Danh từ số nhiều cho resource** (`/users`, `/access-logs`, `/cameras`) | ✅ Đạt | `/access-logs` dùng số nhiều đúng chuẩn (khác với `/attendance` ở thiết kế cũ vốn là danh từ không đếm được) |
| **Không dùng verb trong URL** | ⚠️ Có ngoại lệ | `/users/{id}/restore`, `/auth/login`, `/auth/logout`, `/auth/forgot-password`, `/recognition/test`, `/access-logs/current-status/{user_id}` là **action/query endpoint** — đây là ngoại lệ được cộng đồng REST chấp nhận rộng rãi (Google/Stripe API cũng dùng) cho các hành động hoặc phép tính runtime không map trực tiếp vào CRUD (login không "tạo" resource theo nghĩa thuần, restore là state-transition phức tạp hơn 1 PATCH thông thường, `current-status` là 1 giá trị derive chứ không phải sub-resource lưu trữ) |
| **Dùng đúng HTTP method theo ngữ nghĩa** | ✅ Đạt | `GET` (đọc, idempotent, không side-effect), `POST` (tạo mới/hành động không idempotent), `PATCH` (cập nhật một phần), `PUT` (thay thế toàn bộ giá trị — dùng cho `system-configs/{key}` vì set nguyên giá trị), `DELETE` (soft/hard delete) |
| **Cấu trúc phân cấp resource lồng nhau hợp lý** | ✅ Đạt | `/users/{id}/embeddings`, `/users/{id}/embeddings/{id}` thể hiện đúng quan hệ 1-N sở hữu (ownership) |
| **Status code đúng ngữ nghĩa** | ✅ Đạt | 200/201/202/204/400/401/403/404/409/422 dùng đúng theo từng tình huống (202 cho tác vụ bất đồng bộ UC-17, 204 cho DELETE/PATCH không cần trả body) |
| **Stateless (không lưu session phía server ngoài JWT)** | ✅ Đạt | Toàn bộ auth qua JWT Bearer token, không dùng session cookie |
| **Định dạng lỗi thống nhất** | ✅ Đạt | Toàn bộ error response theo 1 schema `{error: {code, message, details}}` |
| **Phân trang & filter qua query string, không qua body cho GET** | ✅ Đạt | Toàn bộ GET dùng query param, không có GET nào nhận body |
| **HATEOAS (liên kết điều hướng trong response)** | ❌ Không áp dụng | Không triển khai HATEOAS — chấp nhận được vì phạm vi đồ án là REST cấp độ 2 (Richardson Maturity Model: resource + HTTP verb + status code đúng chuẩn), HATEOAS (cấp độ 3) là nâng cao, ngoài phạm vi cần thiết cho hệ thống nội bộ quy mô nhỏ (30-50 user) |
| **Versioning rõ ràng** | ✅ Đạt | Toàn bộ endpoint có tiền tố `/api/v1` |
| **Không trả dữ liệu nhạy cảm (vector embedding thô, password hash)** | ✅ Đạt | API `GET /users/{id}` chỉ trả metadata embedding, không trả `embedding_vector`; không endpoint nào trả `password_hash` |

**Kết luận:** Thiết kế đạt chuẩn RESTful ở **Richardson Maturity Model Level 2** (resource-based URL + đúng HTTP verb + đúng status code), có 4 action-endpoint là ngoại lệ hợp lý và phổ biến trong thực tế (`login`, `logout`, `forgot-password`, `restore`, `test`) do bản chất không phải CRUD thuần túy. Đây là mức độ phù hợp và đủ chuẩn cho quy mô + mục tiêu học thuật của đồ án; không cần thiết phải lên Level 3 (HATEOAS).

---

# ĐỀ XUẤT API NÊN DÙNG WEBSOCKET

Theo đúng định hướng kiến trúc đã chốt ở Requirement (mục 1: *"tách luồng WebSocket (streaming) và REST (CRUD/thống kê)"*), các luồng sau **không nên** là REST API mà nên chuyển sang **WebSocket**:

| Luồng nghiệp vụ | Use Case | Lý do dùng WebSocket thay vì REST |
|---|---|---|
| **Stream video/frame từ camera lên server + nhận kết quả detect/recognition real-time** | UC-10, UC-11 | Đây là luồng dữ liệu liên tục tần suất cao (≥15 FPS theo AC#2), REST (HTTP request/response theo model request-response rời rạc) sẽ tạo overhead handshake TCP/TLS lặp lại mỗi frame → không đạt được độ trễ thấp cần thiết. WebSocket giữ 1 kết nối persistent, phù hợp cho streaming 2 chiều (client gửi frame → server trả bounding box + kết quả match ngay khi có). |
| **Đẩy sự kiện Access (IN/OUT) theo thời gian thực lên Dashboard** | UC-12 (kết quả hiển thị live) | Dashboard cần cập nhật ngay khi có người ra/vào mà không cần polling liên tục bằng REST `GET /access-logs` (gây lãng phí tài nguyên và độ trễ hiển thị). WebSocket cho phép server **push** sự kiện ngay khi `AccessLog` được ghi. |
| **Đẩy cảnh báo phát hiện Unknown lên Dashboard ngay lập tức** | UC-13 | Tương tự UC-12 — cần độ trễ thấp cho tính năng cảnh báo bảo mật; REST polling sẽ không kịp thời và tốn tài nguyên. |
| **Đẩy trạng thái kết nối Camera (ONLINE/OFFLINE/ERROR) theo thời gian thực** | UC-22 | Dashboard cần biết ngay khi mất kết nối camera để cảnh báo Admin (NFR Reliability), thay vì phải liên tục gọi `GET /cameras` để polling trạng thái. |
| **Tiến độ chạy đánh giá mô hình (progress bar khi UC-17 đang chạy)** *(tùy chọn nâng cao)* | UC-17 | Vì `POST /evaluations` đã thiết kế bất đồng bộ (202 Accepted), có thể bổ sung kênh WebSocket để đẩy % tiến độ real-time thay vì Dashboard phải polling `GET /evaluations/{id}` liên tục. Đây là cải tiến UX, không bắt buộc — REST polling vẫn chấp nhận được nếu thời gian còn hạn chế của đồ án. |

**Các API còn lại giữ nguyên REST** vì bản chất là thao tác CRUD rời rạc, không yêu cầu độ trễ thấp/liên tục: Authentication, User/Admin Management, Access Log history/statistics (tra cứu theo yêu cầu, không cần push liên tục), Unknown Log management, System Config, Evaluation/Benchmark (trừ phần tiến độ nêu trên).

**Đề xuất kênh WebSocket cụ thể (không phải REST, nêu ở đây để tham chiếu kiến trúc tổng thể):**
- `ws://.../ws/recognition/{camera_id}` — client (frontend/camera worker) gửi frame, server trả kết quả detect + match theo thời gian thực.
- `ws://.../ws/dashboard/events` — server push các sự kiện: `access.created` (kèm `direction: IN|OUT`), `unknown.detected`, `camera.status_changed` tới toàn bộ Dashboard client đang kết nối.
