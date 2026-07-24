# DATABASE DESIGN
## Hệ Thống Điểm Danh & Kiểm Soát Ra Vào Bằng Nhận Dạng Khuôn Mặt

**Phiên bản:** 1.2 (mentor review 13/07/2026: thêm `BenchmarkReport` + `EvaluationResult.status`/`avg_inference_time_ms` — lấp khoảng hở API tham chiếu entity chưa tồn tại; `AccessLog.source`/`created_by_admin` cho FR-16; thống nhất naming tiếng Anh: `ma_so`→`user_code`, `thoi_diem`→`captured_at`; `Camera.updated_at`)
**Ngày tạo:** 04/07/2026
**DBMS:** PostgreSQL + pgvector extension
**Nguồn phân tích:** 01-Requirement.md, 02-UseCase.md, 04-Sequence.md, 05-StateMachine.md, 07-RestApi.md

---

## 1. DANH SÁCH ENTITY (TỔNG QUAN)

| # | Entity | Mô tả | Nguồn gốc trong tài liệu |
|---|---|---|---|
| 1 | `Admin` | Tài khoản quản trị (super_admin / staff) | FR-14, UC-01→04, BR-10 |
| 2 | `User` | Người được điểm danh (nhân viên/sinh viên) | FR-01, UC-05→09 |
| 3 | `FaceEmbedding` | Vector embedding 512-d của từng ảnh enrollment | FR-01, FR-03, BR-5 |
| 4 | `AccessLog` | Bản ghi **mỗi lượt** ra/vào của User (không giới hạn số lần/ngày) — **[ĐÃ ĐỔI TÊN từ `Attendance`, theo hướng Access Control]** | FR-04, BR-1→4 |
| 5 | `UnknownLog` | Log các trường hợp không nhận diện được | FR-05, BR-6, BR-11 |
| 6 | `Camera` | Thiết bị camera cấp nguồn video | UC-22, NFR Compatibility |
| 7 | `SystemConfig` | Cấu hình hệ thống (threshold, T_absence, cooldown...) | UC-20, BR-7 |
| 8 | `EvaluationResult` | Kết quả đánh giá hiệu năng model theo điều kiện | UC-17, AC#6 |
| 9 | `PasswordResetToken` | Token dùng cho luồng quên mật khẩu | UC-04 |
| 10 | `BenchmarkReport` | Báo cáo so sánh model đã lưu (UC-19 "xem lại báo cáo") — **[MỚI: API 8.4/8.5 đã tham chiếu `benchmark_id` nhưng phiên bản trước chưa có entity tương ứng]** | UC-18, UC-19 |

> **Lưu ý phạm vi:** `EvaluationResult` phục vụ module thực nghiệm khoa học (so sánh model) — là 1 phần Core theo AC#6, không phải phụ trợ.

---

## 2. CHI TIẾT TỪNG ENTITY

### 2.1 Entity: `Admin`

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `admin_id` | `SERIAL` / `BIGINT` | **PK** | |
| `username` | `VARCHAR(50)` | **NOT NULL, UNIQUE** | Dùng để đăng nhập |
| `password_hash` | `VARCHAR(255)` | NOT NULL | bcrypt hash (BR-10) |
| `email` | `VARCHAR(100)` | **NOT NULL, UNIQUE** | Dùng cho reset password (UC-04) |
| `full_name` | `VARCHAR(100)` | NOT NULL | |
| `role` | `VARCHAR(20)` | NOT NULL, CHECK (`role IN ('super_admin','staff')`) | RBAC (FR-14) |
| `is_active` | `BOOLEAN` | NOT NULL DEFAULT true | Khóa tài khoản nếu cần |
| `created_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |
| `updated_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |

**Index:**
- `UNIQUE INDEX ux_admin_username (username)`
- `UNIQUE INDEX ux_admin_email (email)`

**Business Rule áp dụng:** BR-10 (bcrypt, JWT), FR-14 (2 role: super_admin/staff).

---

### 2.2 Entity: `User`

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `user_id` | `SERIAL` / `BIGINT` | **PK** | |
| `user_code` | `VARCHAR(30)` | **NOT NULL, UNIQUE** | Mã số sinh viên/nhân viên — *(đổi tên từ `ma_so`: thống nhất naming tiếng Anh toàn schema, tránh trộn 2 ngôn ngữ)* |
| `full_name` | `VARCHAR(100)` | NOT NULL | |
| `email` | `VARCHAR(100)` | UNIQUE, NULLABLE | Không bắt buộc theo FR-01 |
| `is_active` | `BOOLEAN` | NOT NULL DEFAULT true | Soft-delete flag (BR-9) |
| `created_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |
| `updated_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |
| `created_by` | `BIGINT` | **FK → Admin.admin_id**, NOT NULL | Admin/Staff đã enroll user này |

**Index:**
- `UNIQUE INDEX ux_user_code (user_code)`
- `INDEX ix_user_is_active (is_active)` — tăng tốc lọc user active khi load embedding cho matching (FR-03)
- `INDEX ix_user_fullname (full_name)` — hỗ trợ tìm kiếm (UC-09)

**Business Rule áp dụng:** BR-9 (soft-delete: `is_active=false`, không xóa vật lý, giữ nguyên lịch sử AccessLog).

---

### 2.3 Entity: `FaceEmbedding`

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `embedding_id` | `SERIAL` / `BIGINT` | **PK** | |
| `user_id` | `BIGINT` | **FK → User.user_id**, NOT NULL | |
| `embedding_vector` | `VECTOR(512)` (pgvector) | NOT NULL | Output ArcFace |
| `source_image_path` | `VARCHAR(255)` | NOT NULL | Đường dẫn ảnh gốc dùng enrollment |
| `is_active` | `BOOLEAN` | NOT NULL DEFAULT true | Đồng bộ theo `User.is_active` (BR-9) |
| `created_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |

**Index:**
- `INDEX ix_faceembedding_user_id (user_id)`
- `INDEX ix_faceembedding_active (is_active)` — phục vụ query FR-03: `SELECT ... WHERE is_active = true`
- (Tùy chọn mở rộng) `ivfflat`/`hnsw` index trên `embedding_vector` nếu quy mô > vài nghìn user (ngoài phạm vi hiện tại — FR-03 nêu rõ brute-force đủ cho 150–400 vector)

**Business Rule áp dụng:** BR-5 (multi-embedding: 5–8 record/user, chiến lược max similarity — **không lưu giá trị max trong bảng này**, mà tính runtime).

**Cardinality:** 1 `User` — N `FaceEmbedding` (N = 5–8 theo FR-01).

---

### 2.4 Entity: `AccessLog`
> **[ĐÃ THIẾT KẾ LẠI theo góp ý GVHD — chuyển từ "1 record/user/ngày với check_in_time/check_out_time" sang "1 record/sự kiện", không giới hạn số lượng/ngày]**

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `access_log_id` | `SERIAL` / `BIGINT` | **PK** | |
| `user_id` | `BIGINT` | **FK → User.user_id**, NOT NULL | |
| `event_time` | `TIMESTAMP` | NOT NULL DEFAULT now() | Thời điểm sự kiện được ghi nhận |
| `direction` | `VARCHAR(10)` | NOT NULL, CHECK (`direction IN ('IN','OUT')`) | Hướng sự kiện — thay thế hoàn toàn cho `state` cũ |
| `camera_id` | `INT` | **FK → Camera.camera_id**, NULLABLE | Camera ghi nhận sự kiện — NULLABLE vì sự kiện `MANUAL` không đến từ camera nào |
| `source` | `VARCHAR(10)` | NOT NULL DEFAULT 'AUTO', CHECK (`source IN ('AUTO','MANUAL')`) | **[MỚI — FR-16/BR-13]** Phân biệt sự kiện pipeline tự động vs hiệu chỉnh thủ công |
| `created_by_admin` | `BIGINT` | **FK → Admin.admin_id**, NULLABLE | **[MỚI — FR-16]** Chỉ set khi `source='MANUAL'` — audit người hiệu chỉnh |
| `note` | `VARCHAR(255)` | NULLABLE | Ghi chú của Admin khi tạo sự kiện thủ công |
| `created_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |

> **Lưu ý quan trọng:** Bảng này **chỉ có thao tác INSERT**, không bao giờ UPDATE một bản ghi đã tồn tại (khác với `Attendance` cũ vốn phải UPDATE `check_out_time` cho record đã insert lúc check-in). Mỗi sự kiện ra/vào là 1 dòng độc lập, bất biến (immutable) sau khi ghi — phù hợp bản chất log của hệ thống Access Control.

**Index:**
- `INDEX ix_accesslog_user_time (user_id, event_time DESC)` — phục vụ 2 mục đích: (1) query nóng nhất của pipeline — "lấy sự kiện gần nhất của user để xác định direction kế tiếp theo cơ chế đảo chiều" (FR-04): `SELECT direction FROM AccessLog WHERE user_id=? ORDER BY event_time DESC LIMIT 1`; (2) hỗ trợ tra cứu lịch sử theo thời gian giảm dần (UC-14).
- `INDEX ix_accesslog_time (event_time)` — hỗ trợ thống kê theo ngày (UC-15), dùng `DATE(event_time)` để nhóm theo ngày khi cần (không cần cột `ngay` riêng vì có thể derive runtime, xem mục 6 để thảo luận trade-off này).

**Business Rule áp dụng:** BR-1 (n-frame), BR-2 (presence tracking), BR-3 (cooldown), BR-4 (đảo chiều direction — đã cập nhật, không còn state machine 3 trạng thái/ngày).

**Cardinality:** 1 `User` — N `AccessLog` (N = số lượt ra/vào, không giới hạn/ngày); 1 `Camera` — N `AccessLog`.

**Khác biệt cốt lõi so với thiết kế `Attendance` cũ:**

| Thiết kế cũ (`Attendance`) | Thiết kế mới (`AccessLog`) |
|---|---|
| 1 record/user/ngày (`UNIQUE(user_id, ngay)`) | N record/user/ngày, không giới hạn |
| 2 cột thời gian (`check_in_time`, `check_out_time`) trên cùng 1 dòng | 1 cột thời gian (`event_time`) mỗi dòng — mỗi sự kiện độc lập |
| Có INSERT (check-in) rồi UPDATE (check-out) trên cùng record | Chỉ có INSERT, không bao giờ UPDATE |
| Cột `state` (ABSENT/CHECKED_IN/CHECKED_OUT) — trạng thái tại 1 thời điểm | Cột `direction` (IN/OUT) — thuộc tính của **từng sự kiện**, không phải trạng thái tổng thể |
| Muốn biết "user đang ở trong hay ngoài" → đọc trực tiếp cột `state` | Muốn biết "user đang ở trong hay ngoài" → lấy `direction` của record mới nhất (`ORDER BY event_time DESC LIMIT 1`) |

---

### 2.5 Entity: `UnknownLog`

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `unknown_log_id` | `SERIAL` / `BIGINT` | **PK** | |
| `image_path` | `VARCHAR(255)` | NOT NULL | Ảnh crop khuôn mặt |
| `captured_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | *(đổi tên từ `thoi_diem` — thống nhất naming tiếng Anh với `created_at`/`event_time`)* |
| `camera_id` | `INT` | **FK → Camera.camera_id**, NOT NULL | |
| `max_similarity_score` | `FLOAT` | NULLABLE | Điểm similarity cao nhất đo được (dù < threshold) — hữu ích phân tích sau này |
| `is_reviewed` | `BOOLEAN` | NOT NULL DEFAULT false | Admin đã xem log này chưa |

**Index:**
- `INDEX ix_unknownlog_captured_at (captured_at)` — hỗ trợ retention cleanup theo BR-11 (`WHERE captured_at < now() - interval '30 days'`)
- `INDEX ix_unknownlog_camera (camera_id)`

**Business Rule áp dụng:** BR-6 (Unknown handling), BR-11 (retention 30 ngày, cấu hình được).

**Cardinality:** 1 `Camera` — N `UnknownLog`.

---

### 2.6 Entity: `Camera`

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `camera_id` | `SERIAL` / `INT` | **PK** | |
| `camera_name` | `VARCHAR(50)` | NOT NULL | VD: "Cổng chính" |
| `location` | `VARCHAR(100)` | NULLABLE | |
| `connection_string` | `VARCHAR(255)` | NOT NULL | RTSP URL / device index |
| `status` | `VARCHAR(20)` | NOT NULL DEFAULT 'OFFLINE', CHECK (`status IN ('ONLINE','OFFLINE','ERROR')`) | UC-22 |
| `last_heartbeat` | `TIMESTAMP` | NULLABLE | Giám sát trạng thái kết nối |
| `updated_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | **[MỚI]** API 6.2 (PATCH camera) trả `updated_at` — bổ sung cột cho khớp |

**Index:**
- `INDEX ix_camera_status (status)`

**Business Rule áp dụng:** NFR Compatibility (chuẩn hóa VideoCapture/RTSP), UC-22 (giám sát kết nối).

> **Ghi chú thiết kế:** Dù Constraint nêu rõ "1 webcam, không đồng bộ đa camera", vẫn tách `Camera` thành entity riêng (thay vì hardcode `camera_id` dạng constant) để: (1) tương thích IP Camera tương lai (NFR Compatibility), (2) tránh lặp lại thông tin camera (tên, vị trí, connection string) trong từng bản ghi AccessLog/UnknownLog — đúng nguyên tắc chuẩn hóa 3NF (xem mục 4).

---

### 2.7 Entity: `SystemConfig`

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `config_key` | `VARCHAR(50)` | **PK** | VD: `matching_threshold`, `t_absence_seconds`, `cooldown_minutes`, `unknown_retention_days` |
| `config_value` | `VARCHAR(255)` | NOT NULL | Lưu dạng string, parse theo kiểu tương ứng ở tầng ứng dụng |
| `description` | `VARCHAR(255)` | NULLABLE | |
| `updated_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |
| `updated_by` | `BIGINT` | **FK → Admin.admin_id**, NULLABLE | Ai là người cấu hình gần nhất |

**Business Rule áp dụng:** BR-7 (threshold không hardcode), UC-20 (chỉ Super Admin có quyền cấu hình).

**Cardinality:** 1 `Admin` — N `SystemConfig` (1 Admin có thể cập nhật nhiều config qua thời gian; mỗi config row chỉ lưu **admin cập nhật gần nhất**, không phải lịch sử đầy đủ — xem mục 6 "Kiểm tra dư thừa" để thảo luận trade-off này).

---

### 2.8 Entity: `EvaluationResult`

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `evaluation_id` | `SERIAL` / `BIGINT` | **PK** | |
| `model_name` | `VARCHAR(50)` | NOT NULL | VD: "SCRFD", "YOLOv11n-face", "ArcFace-R100" |
| `model_type` | `VARCHAR(20)` | NOT NULL, CHECK (`model_type IN ('detection','recognition')`) | *(đổi sang lowercase — khớp giá trị API 8.1 gửi lên, tránh phải map case ở tầng ứng dụng)* |
| `test_condition` | `VARCHAR(50)` | NOT NULL | VD: "normal", "low_light", "far_distance" — dùng mã điều kiện thống nhất với API |
| `status` | `VARCHAR(10)` | NOT NULL DEFAULT 'RUNNING', CHECK (`status IN ('RUNNING','DONE','FAILED')`) | **[MỚI]** Vòng đời tác vụ đánh giá bất đồng bộ — API 8.1 trả `202 Accepted` + `status: RUNNING`, API 8.4 yêu cầu `status=DONE`, nhưng phiên bản trước chưa có cột này |
| `avg_inference_time_ms` | `FLOAT` | NULLABLE | **[MỚI]** Thời gian xử lý trung bình/ảnh — chỉ số "thời gian xử lý" là yêu cầu tường minh của đề tài (FR-07) nhưng bị thiếu trong schema trước |
| `accuracy` | `FLOAT` | NULLABLE | |
| `precision_score` | `FLOAT` | NULLABLE | |
| `recall_score` | `FLOAT` | NULLABLE | |
| `f1_score` | `FLOAT` | NULLABLE | |
| `far` | `FLOAT` | NULLABLE | False Acceptance Rate |
| `frr` | `FLOAT` | NULLABLE | False Rejection Rate |
| `fps` | `FLOAT` | NULLABLE | |
| `evaluated_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |
| `evaluated_by` | `BIGINT` | **FK → Admin.admin_id**, NOT NULL | |

**Index:**
- `INDEX ix_evalresult_model (model_name, model_type)`
- `INDEX ix_evalresult_condition (test_condition)`

**Business Rule áp dụng:** AC#6 (báo cáo so sánh ≥2 cặp model), UC-17/18/19, BR-7 (threshold qua ROC/F1).

**Cardinality:** 1 `Admin` — N `EvaluationResult`.

---

### 2.9 Entity: `PasswordResetToken`

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `token_id` | `SERIAL` / `BIGINT` | **PK** | |
| `admin_id` | `BIGINT` | **FK → Admin.admin_id**, NOT NULL | |
| `token_hash` | `VARCHAR(255)` | **NOT NULL, UNIQUE** | Hash của token/OTP gửi qua email |
| `expires_at` | `TIMESTAMP` | NOT NULL | |
| `is_used` | `BOOLEAN` | NOT NULL DEFAULT false | |
| `created_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |

**Index:**
- `UNIQUE INDEX ux_resettoken_hash (token_hash)`
- `INDEX ix_resettoken_admin (admin_id)`

**Business Rule áp dụng:** UC-04 (quên mật khẩu, token có thời hạn).

**Cardinality:** 1 `Admin` — N `PasswordResetToken` (mỗi lần yêu cầu reset sinh 1 token mới; token cũ nên bị vô hiệu hóa/`is_used` để tránh tái sử dụng).

> **Ghi chú (logout/blacklist refresh token):** API 1.3 (logout) mô tả blacklist refresh token phía server "nếu có". Phạm vi đồ án xử lý logout chủ yếu phía client (xóa token); nếu muốn blacklist đúng nghĩa, cần thêm bảng `RevokedToken(token_hash, revoked_at, expires_at)` — để là **hướng phát triển**, không bắt buộc.

---

### 2.10 Entity: `BenchmarkReport` — [MỚI, mentor review]

> **Lý do bổ sung:** API 8.4/8.5 (`POST /benchmarks`, `GET /benchmarks/{id}`) và UC-19 ("xem lại báo cáo so sánh **đã lưu**") đều giả định báo cáo benchmark được persist — nhưng schema trước không có entity nào tương ứng. Đây là khoảng hở API ↔ DB cần lấp.

| Attribute | Kiểu dữ liệu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `benchmark_id` | `SERIAL` / `BIGINT` | **PK** | |
| `report_name` | `VARCHAR(100)` | NOT NULL | VD: "SCRFD vs YOLOv11n-face - low_light" |
| `evaluation_ids` | `JSONB` | NOT NULL | Mảng ID các `EvaluationResult` được so sánh, VD `[55, 56]` |
| `created_by` | `BIGINT` | **FK → Admin.admin_id**, NOT NULL | |
| `created_at` | `TIMESTAMP` | NOT NULL DEFAULT now() | |

**Trade-off thiết kế (cần nêu khi bảo vệ):** quan hệ Benchmark ↔ Evaluation về logic là **N-N** (1 benchmark so sánh nhiều evaluation, 1 evaluation có thể xuất hiện trong nhiều benchmark). Chuẩn hóa triệt để đòi hỏi bảng nối `benchmark_evaluation`; ở đây chọn lưu `evaluation_ids` dạng **JSONB** — vi phạm 1NF **có chủ đích** vì: (1) chỉ có nhu cầu đọc xuôi "benchmark này gồm những evaluation nào" để render lại báo cáo, không cần query ngược; (2) số lượng bản ghi rất nhỏ trong phạm vi đồ án. Nếu sau này cần query ngược/ràng buộc FK chặt → tách bảng nối (hướng phát triển).

**Business Rule áp dụng:** UC-18/UC-19, AC#6.

**Cardinality:** 1 `Admin` — N `BenchmarkReport`.

---

## 3. BẢNG TỔNG HỢP RELATIONSHIP & CARDINALITY

| # | Relationship | Cardinality | FK đặt ở | Optionality |
|---|---|---|---|---|
| R1 | `Admin` enrolls `User` | 1 — N | `User.created_by` | Admin: optional (không bắt buộc có User nào); User: mandatory (luôn có người tạo) |
| R2 | `User` has `FaceEmbedding` | 1 — N (5–8) | `FaceEmbedding.user_id` | User: optional trong khoảnh khắc tạo (trước khi FaceEmbedding được insert); FaceEmbedding: mandatory |
| R3 | `User` has `AccessLog` | 1 — N | `AccessLog.user_id` | User: optional; AccessLog: mandatory |
| R4 | `Camera` records `AccessLog` | 1 — N | `AccessLog.camera_id` | Camera: optional; AccessLog: **optional** (NULLABLE — sự kiện `source=MANUAL` không gắn camera) |
| R5 | `Camera` captures `UnknownLog` | 1 — N | `UnknownLog.camera_id` | Camera: optional; UnknownLog: mandatory |
| R6 | `Admin` updates `SystemConfig` | 1 — N | `SystemConfig.updated_by` | Admin: optional; SystemConfig: optional (nullable — config có thể seed sẵn không do Admin nào cập nhật) |
| R7 | `Admin` runs `EvaluationResult` | 1 — N | `EvaluationResult.evaluated_by` | Admin: optional; EvaluationResult: mandatory |
| R8 | `Admin` requests `PasswordResetToken` | 1 — N | `PasswordResetToken.admin_id` | Admin: optional; PasswordResetToken: mandatory |
| R9 | `Admin` creates manual `AccessLog` (FR-16) | 1 — N | `AccessLog.created_by_admin` (NULLABLE) | Admin: optional; AccessLog: optional (chỉ sự kiện `MANUAL`) |
| R10 | `Admin` creates `BenchmarkReport` | 1 — N | `BenchmarkReport.created_by` | Admin: optional; BenchmarkReport: mandatory |

**Không có relationship N-N nào được vật lý hóa bằng bảng nối** — mọi FK đều 1-N. Ngoại lệ duy nhất về mặt logic: `BenchmarkReport` ↔ `EvaluationResult` là N-N nhưng được lưu qua `evaluation_ids JSONB` (trade-off có chủ đích, xem mục 2.10).

---

## 4. CHUẨN HÓA ĐẾN 3NF

### 4.1 Nhắc lại định nghĩa

- **1NF:** Mọi thuộc tính chứa giá trị nguyên tử (atomic), không lặp nhóm (repeating group).
- **2NF:** Đạt 1NF + mọi thuộc tính không khóa phụ thuộc **đầy đủ** vào toàn bộ khóa chính (không có partial dependency — chỉ liên quan khi PK là composite).
- **3NF:** Đạt 2NF + không có **transitive dependency** (thuộc tính không khóa phụ thuộc vào thuộc tính không khóa khác thay vì phụ thuộc trực tiếp vào PK).

---

### 4.2 Kiểm tra từng bảng

#### `Admin` — ✅ Đạt 3NF
- PK đơn (`admin_id`) → không có partial dependency (tự động qua 2NF).
- Mọi thuộc tính (`username`, `password_hash`, `email`, `role`, `is_active`) đều mô tả trực tiếp 1 Admin, không phụ thuộc lẫn nhau ngoài PK.
- **Không có transitive dependency**: `role` không suy ra từ `email` hay ngược lại.

#### `User` — ✅ Đạt 3NF
- PK đơn (`user_id`).
- `created_by` là FK trỏ tới `Admin` — không gây transitive dependency vì đây là thuộc tính độc lập mô tả "ai tạo user này", không phải suy ra từ thuộc tính khác của User.
- **Cân nhắc ban đầu:** Nếu thiết kế lưu thêm `created_by_name` (tên Admin) ngay trong bảng `User` để tiện hiển thị — đây sẽ là **vi phạm 3NF** (transitive dependency: `user_id → created_by → created_by_name`). **Quyết định thiết kế:** không lưu `created_by_name`, chỉ lưu FK `created_by`, join khi cần hiển thị.

#### `FaceEmbedding` — ✅ Đạt 3NF
- PK đơn (`embedding_id`).
- `is_active` phụ thuộc trực tiếp PK, được đồng bộ (qua trigger/application logic) theo `User.is_active` — đây **không phải vi phạm chuẩn hóa** mà là **denormalization có chủ đích** cho hiệu năng (xem mục 6.2 phân tích kỹ).

#### `AccessLog` — ✅ Đạt 3NF
- PK đơn (`access_log_id`). Không còn candidate key `(user_id, ngay)` như thiết kế cũ vì mỗi user có thể có nhiều sự kiện/ngày.
- `event_time`, `direction`, `camera_id` đều phụ thuộc trực tiếp và đầy đủ vào PK, không có partial/transitive dependency.
- **Không có transitive dependency**: `direction` là thuộc tính mô tả riêng của **từng sự kiện** (do pipeline tính toán ngay tại thời điểm ghi, dựa trên sự kiện gần nhất — một phép tính runtime, không phải cột lưu trạng thái tổng hợp như `Attendance.state` cũ). Vì vậy thiết kế mới **loại bỏ hoàn toàn** vấn đề denormalization đã từng phải bàn ở thiết kế cũ (xem mục 6.3 — nay đã không còn áp dụng).

#### `UnknownLog` — ✅ Đạt 3NF
- PK đơn, mọi thuộc tính (`image_path`, `captured_at`, `camera_id`, `max_similarity_score`) mô tả trực tiếp 1 sự kiện Unknown.

#### `Camera` — ✅ Đạt 3NF
- PK đơn, không có thuộc tính nào phụ thuộc bắc cầu.
- **Đây chính là bước chuẩn hóa quan trọng nhất trong thiết kế này** (xem 4.3 bên dưới).

#### `SystemConfig` — ✅ Đạt 3NF
- PK là `config_key` (dạng string thay vì surrogate key) — mô hình EAV (Entity-Attribute-Value) đơn giản, phù hợp vì số lượng config nhỏ, không thay đổi cấu trúc thường xuyên.
- `config_value`, `description` phụ thuộc trực tiếp `config_key`.

#### `EvaluationResult` — ✅ Đạt 3NF
- PK đơn. Các metric (`accuracy`, `f1_score`, `far`, `frr`...) đều là kết quả đo lường **độc lập** cho tổ hợp `(model_name, model_type, test_condition)` — không suy ra lẫn nhau về mặt lưu trữ (dù `f1_score` có công thức toán từ precision/recall, đây là **giá trị đo được** cần lưu để audit, không phải cột dư thừa theo nghĩa CSDL).

#### `PasswordResetToken` — ✅ Đạt 3NF
- PK đơn, mọi thuộc tính phụ thuộc trực tiếp `token_id`.

#### `BenchmarkReport` — ⚠️ Vi phạm 1NF có chủ đích
- `evaluation_ids` là JSONB array (giá trị không nguyên tử) → về lý thuyết vi phạm 1NF. Đây là **trade-off có chủ đích** đã phân tích ở mục 2.10 (chỉ đọc xuôi, khối lượng nhỏ, tránh bảng nối N-N trong phạm vi đồ án); các thuộc tính còn lại đạt 3NF bình thường.

---

### 4.3 Case điển hình minh họa quá trình chuẩn hóa: `AccessLog` + `Camera`

**Thiết kế BAN ĐẦU (chưa chuẩn hóa — giả định lúc mới phác thảo):**

```
AccessLog (access_log_id PK, user_id, event_time, direction,
           camera_name, camera_location, camera_connection_string)
```

**Vấn đề:**
- Nếu 1 Camera có hàng nghìn bản ghi AccessLog (do ghi theo từng sự kiện, tần suất cao hơn thiết kế `Attendance` cũ), thông tin `camera_name`, `camera_location`, `camera_connection_string` bị **lặp lại hàng nghìn lần** → vi phạm nguyên tắc "mỗi sự thật lưu 1 nơi" — rủi ro này còn **nghiêm trọng hơn thiết kế cũ** vì số dòng AccessLog/ngày/user có thể nhiều hơn hẳn so với 1 dòng Attendance/ngày trước đây.
- Đây chính là **transitive dependency**: `access_log_id → camera_name` chỉ đúng gián tiếp qua `camera_id` → vi phạm 3NF.
- Update anomaly: đổi tên camera → phải update N dòng AccessLog (N lớn hơn nhiều so với thiết kế cũ).
- Insert anomaly: không thể lưu thông tin 1 Camera mới nếu chưa có AccessLog nào dùng camera đó.
- Delete anomaly: xóa AccessLog cuối cùng của 1 Camera → mất luôn thông tin Camera đó.

**Thiết kế SAU CHUẨN HÓA (đã áp dụng ở mục 2.4, 2.6):**

```
Camera (camera_id PK, camera_name, location, connection_string, status, last_heartbeat)
AccessLog (access_log_id PK, user_id FK, event_time, direction, camera_id FK)
```

→ Tách `Camera` thành entity riêng, `AccessLog` chỉ giữ FK `camera_id`. Giải quyết cả 3 anomaly trên, đạt 3NF — và việc tách bảng này **càng quan trọng hơn** với thiết kế Access Control theo số lần vì tần suất ghi log cao hơn hẳn.

---

### 4.4 Kết luận chuẩn hóa

Toàn bộ 10 entity trong schema **đã đạt 3NF**, với 2 ngoại lệ có chủ đích được phân tích rõ: (1) `FaceEmbedding.is_active` — denormalization cho hiệu năng (mục 6.2); (2) `BenchmarkReport.evaluation_ids` — JSONB vi phạm 1NF thay cho bảng nối N-N (mục 2.10). Trường hợp `Attendance.state` của thiết kế cũ **không còn tồn tại** sau khi chuyển sang `AccessLog` (vì `direction` là thuộc tính gắn với từng sự kiện, không phải trạng thái tổng hợp cần derive).

---

## 5. ER DIAGRAM (PLANTUML)

```plantuml
@startuml ER_Diagram_FaceAccessControlSystem
skinparam linetype ortho
hide circle
skinparam class {
  BackgroundColor White
  BorderColor Black
  ArrowColor Black
}

entity "Admin" as Admin {
  * admin_id : BIGINT <<PK>>
  --
  * username : VARCHAR(50) <<UK>>
  * password_hash : VARCHAR(255)
  * email : VARCHAR(100) <<UK>>
  * full_name : VARCHAR(100)
  * role : VARCHAR(20)
  * is_active : BOOLEAN
  * created_at : TIMESTAMP
  * updated_at : TIMESTAMP
}

entity "User" as User {
  * user_id : BIGINT <<PK>>
  --
  * user_code : VARCHAR(30) <<UK>>
  * full_name : VARCHAR(100)
  email : VARCHAR(100) <<UK, NULLABLE>>
  * is_active : BOOLEAN
  * created_at : TIMESTAMP
  * updated_at : TIMESTAMP
  * created_by : BIGINT <<FK>>
}

entity "FaceEmbedding" as FaceEmbedding {
  * embedding_id : BIGINT <<PK>>
  --
  * user_id : BIGINT <<FK>>
  * embedding_vector : VECTOR(512)
  * source_image_path : VARCHAR(255)
  * is_active : BOOLEAN
  * created_at : TIMESTAMP
}

entity "AccessLog" as AccessLog {
  * access_log_id : BIGINT <<PK>>
  --
  * user_id : BIGINT <<FK>>
  * event_time : TIMESTAMP
  * direction : VARCHAR(10)
  camera_id : INT <<FK, NULLABLE>>
  * source : VARCHAR(10)
  created_by_admin : BIGINT <<FK, NULLABLE>>
  note : VARCHAR(255) <<NULLABLE>>
  * created_at : TIMESTAMP
}

entity "UnknownLog" as UnknownLog {
  * unknown_log_id : BIGINT <<PK>>
  --
  * image_path : VARCHAR(255)
  * captured_at : TIMESTAMP
  * camera_id : INT <<FK>>
  max_similarity_score : FLOAT <<NULLABLE>>
  * is_reviewed : BOOLEAN
}

entity "Camera" as Camera {
  * camera_id : INT <<PK>>
  --
  * camera_name : VARCHAR(50)
  location : VARCHAR(100) <<NULLABLE>>
  * connection_string : VARCHAR(255)
  * status : VARCHAR(20)
  last_heartbeat : TIMESTAMP <<NULLABLE>>
  * updated_at : TIMESTAMP
}

entity "SystemConfig" as SystemConfig {
  * config_key : VARCHAR(50) <<PK>>
  --
  * config_value : VARCHAR(255)
  description : VARCHAR(255) <<NULLABLE>>
  * updated_at : TIMESTAMP
  updated_by : BIGINT <<FK, NULLABLE>>
}

entity "EvaluationResult" as EvaluationResult {
  * evaluation_id : BIGINT <<PK>>
  --
  * model_name : VARCHAR(50)
  * model_type : VARCHAR(20)
  * test_condition : VARCHAR(50)
  * status : VARCHAR(10)
  accuracy : FLOAT <<NULLABLE>>
  avg_inference_time_ms : FLOAT <<NULLABLE>>
  precision_score : FLOAT <<NULLABLE>>
  recall_score : FLOAT <<NULLABLE>>
  f1_score : FLOAT <<NULLABLE>>
  far : FLOAT <<NULLABLE>>
  frr : FLOAT <<NULLABLE>>
  fps : FLOAT <<NULLABLE>>
  * evaluated_at : TIMESTAMP
  * evaluated_by : BIGINT <<FK>>
}

entity "PasswordResetToken" as PasswordResetToken {
  * token_id : BIGINT <<PK>>
  --
  * admin_id : BIGINT <<FK>>
  * token_hash : VARCHAR(255) <<UK>>
  * expires_at : TIMESTAMP
  * is_used : BOOLEAN
  * created_at : TIMESTAMP
}

entity "BenchmarkReport" as BenchmarkReport {
  * benchmark_id : BIGINT <<PK>>
  --
  * report_name : VARCHAR(100)
  * evaluation_ids : JSONB
  * created_by : BIGINT <<FK>>
  * created_at : TIMESTAMP
}

' ==== RELATIONSHIPS ====
Admin ||--o{ User : "enrolls\n(created_by)"
User ||--o{ FaceEmbedding : "has\n(5-8 records)"
User ||--o{ AccessLog : "has\n(N events, không giới hạn/ngày)"
Camera ||--o{ AccessLog : "records"
Camera ||--o{ UnknownLog : "captures"
Admin ||--o{ SystemConfig : "updates"
Admin ||--o{ EvaluationResult : "runs"
Admin ||--o{ PasswordResetToken : "requests"
Admin ||--o{ AccessLog : "manual events\n(created_by_admin, NULLABLE)"
Admin ||--o{ BenchmarkReport : "creates"

note bottom of BenchmarkReport
  evaluation_ids (JSONB) tham chiếu
  logic tới EvaluationResult (N-N)
  — không FK vật lý, xem mục 2.10
end note

@enduml
```

---

## 6. KIỂM TRA DƯ THỪA DỮ LIỆU (REDUNDANCY CHECK)

### 6.1 Phương pháp kiểm tra

Rà soát từng cặp bảng theo 3 tiêu chí:
1. Có cột nào lưu **giá trị tính được từ cột khác** không?
2. Có cột nào lưu **lặp lại thông tin đã có ở bảng khác** (qua FK) không?
3. Nếu có, đây là **lỗi thiết kế** hay **denormalization có chủ đích** (trade-off hiệu năng)?

---

### 6.2 Trường hợp 1: `FaceEmbedding.is_active` — Denormalization có chủ đích

**Phát hiện:** `FaceEmbedding.is_active` có thể **suy ra được** bằng cách join với `User.is_active` (vì mỗi FaceEmbedding thuộc về đúng 1 User, và theo BR-9, khi User bị soft-delete thì mọi FaceEmbedding liên quan cũng phải `is_active=false`).

**Về lý thuyết CSDL thuần túy:** Đây là dữ liệu dư thừa (derived/redundant data) — nếu chuẩn hóa triệt để, có thể bỏ cột này và luôn `JOIN User` để lấy trạng thái active.

**Tại sao vẫn giữ lại (quyết định thiết kế có chủ đích):**

| Lý do | Chi tiết |
|---|---|
| **Hiệu năng truy vấn hot-path** | FR-03 (matching pipeline) chạy **real-time mỗi frame**: `SELECT embedding_vector FROM FaceEmbedding WHERE is_active=true`. Đây là câu query nóng nhất hệ thống. Nếu phải `JOIN User` mỗi lần → tăng latency không cần thiết cho pipeline yêu cầu FPS ≥ 15. **Lưu ý triển khai (mentor review):** thực tế nên **cache toàn bộ embedding active in-memory** khi khởi động và chỉ reload khi enrollment/soft-delete/restore (xem Sequence 3) — cột `is_active` vẫn cần cho lần load/reload cache. |
| **Index trực tiếp** | Có thể đánh index thẳng trên `FaceEmbedding.is_active` mà không cần join, tối ưu cho `pgvector` scan. |
| **Rủi ro kiểm soát được** | Đồng bộ 2 cột `is_active` này thông qua **transaction duy nhất** ở tầng Business Logic (UC-07/UC-08: `UPDATE User SET is_active... ; UPDATE FaceEmbedding SET is_active... WHERE user_id=?`) — đã thể hiện rõ trong Sequence 6 (SEQ06_CRUD_User). Do cùng 1 transaction, không có nguy cơ lệch dữ liệu (data drift) nếu code tuân thủ đúng. |

**Kết luận:** Đây là **denormalization hợp lý**, đã đánh đổi có ý thức giữa "chuẩn hóa tuyệt đối" và "hiệu năng real-time" — cần nêu rõ khi bảo vệ nếu bị hỏi.

---

### 6.3 Trường hợp 2 (thiết kế cũ, ĐÃ KHÔNG CÒN ÁP DỤNG): `Attendance.state`

> **[GHI CHÚ CẬP NHẬT]** Ở thiết kế trước (bảng `Attendance` với `check_in_time`/`check_out_time`/`state` trên cùng 1 record/ngày), cột `state` từng là một trường hợp denormalization có chủ đích cần bàn luận (có thể suy ra từ 2 cột thời gian). Sau khi chuyển sang mô hình `AccessLog` (mỗi sự kiện = 1 dòng bất biến, chỉ INSERT), **vấn đề này không còn tồn tại**:
> - Cột `direction` trong `AccessLog` **không phải dữ liệu dẫn xuất từ cột khác cùng dòng** — nó được backend tính toán tại thời điểm ghi (dựa trên sự kiện gần nhất) rồi lưu lại như 1 thuộc tính độc lập, đúng bản chất của 1 sự kiện lịch sử (immutable event), tương tự `EvaluationResult`'s metrics (mục 6.4) chứ không phải state tổng hợp cần đồng bộ qua nhiều cột như trước.
> - Do đó không còn rủi ro "quên đồng bộ `state` khi UPDATE `check_in_time`/`check_out_time`" như thiết kế cũ, vì bảng `AccessLog` **không có thao tác UPDATE**.
> - Đây là một lợi ích phụ (side benefit) của việc chuyển sang mô hình Access Control theo số lần: đơn giản hóa luôn cả bài toán denormalization từng phải giải thích ở thiết kế trước.

---

### 6.4 Trường hợp 3: `EvaluationResult.f1_score` — Không phải dư thừa

**Phát hiện:** `f1_score` về mặt toán học suy ra được từ `precision_score` và `recall_score` (`F1 = 2·P·R/(P+R)`).

**Tại sao KHÔNG coi là dư thừa vi phạm chuẩn hóa:**
- Đây không phải là dữ liệu **có thể suy ra từ khóa** trong ngữ cảnh chuẩn hóa quan hệ (functional dependency giữa các thuộc tính mô tả cùng 1 thực thể đo lường) — mà là **kết quả tính toán khoa học cần lưu để audit/tái lập** (AC#10: "reproducible").
- Trong ngữ cảnh nghiên cứu/thực nghiệm, lưu cả 3 giá trị (P, R, F1) là **best practice** để tránh sai lệch làm tròn khi tính lại nhiều lần, và để so sánh/biểu đồ trực tiếp mà không cần tính runtime.

**Kết luận:** Không vi phạm nguyên tắc chuẩn hóa CSDL (đây là dữ liệu đo lường độc lập cần persist, không phải thuộc tính suy ra từ PK theo nghĩa transitive dependency).

---

### 6.5 Trường hợp 4: `UnknownLog.max_similarity_score` — Không dư thừa

Không suy ra được từ bất kỳ cột nào khác trong `UnknownLog` hoặc bảng liên quan — là kết quả runtime của AI Engine, cần lưu để phục vụ phân tích sau này (VD: điều chỉnh threshold — BR-7).

---

### 6.6 Trường hợp 5: Không có bảng nào lưu trùng lặp thông tin Camera/User/Admin

Kiểm tra chéo:
- `AccessLog` chỉ lưu `camera_id` (FK), **không** lưu `camera_name` → không dư thừa.
- `UnknownLog` chỉ lưu `camera_id` (FK), **không** lưu `camera_name` → không dư thừa.
- `FaceEmbedding` chỉ lưu `user_id` (FK), **không** lưu `full_name`/`user_code` của User → không dư thừa.
- `EvaluationResult`/`SystemConfig`/`PasswordResetToken` chỉ lưu `admin_id` (FK), **không** lưu `username`/`full_name` của Admin → không dư thừa.

→ Toàn bộ thiết kế tuân thủ nguyên tắc "mỗi sự thật (fact) chỉ lưu ở đúng 1 nơi", chỉ còn 1 trường hợp denormalization có chủ đích đã phân tích ở 6.2 (`FaceEmbedding.is_active`) — mục 6.3 (`Attendance.state`) đã không còn áp dụng sau khi chuyển sang `AccessLog`.

---

### 6.7 Bảng tổng kết Redundancy Check

| Cột nghi vấn | Có suy ra được từ cột khác? | Phân loại | Quyết định |
|---|---|---|---|
| `FaceEmbedding.is_active` | Có (từ `User.is_active`) | Denormalization có chủ đích | **Giữ lại** — tối ưu hot-path matching |
| ~~`Attendance.state`~~ *(thiết kế cũ, đã bỏ)* | — | Không còn tồn tại | Đã thay bằng `AccessLog.direction` — thuộc tính riêng của từng sự kiện, không phải dữ liệu tổng hợp cần derive |
| `EvaluationResult.f1_score` | Có (công thức từ P, R) | Không phải redundancy vi phạm chuẩn hóa | **Giữ lại** — dữ liệu đo lường khoa học cần persist |
| `UnknownLog.max_similarity_score` | Không | Không redundancy | Giữ nguyên |
| Thông tin Camera/User/Admin lặp qua bảng khác | Không (chỉ lưu FK) | Không redundancy | Thiết kế đúng chuẩn |

**Kết luận tổng thể:** Schema **không có dư thừa dữ liệu ngoài ý muốn (unintentional redundancy)**. Chỉ còn **1 trường hợp** denormalization có chủ đích (`FaceEmbedding.is_active`), có lý do kỹ thuật rõ ràng và được kiểm soát qua transaction. Việc chuyển sang `AccessLog` (Access Control theo số lần) vô tình loại bỏ luôn trường hợp denormalization thứ 2 từng phải giải thích ở thiết kế trước.

---

## 7. GHI CHÚ CHO BUỔI BẢO VỆ

| Câu hỏi dự kiến | Luận điểm trả lời |
|---|---|
| Tại sao tách `Camera` thành bảng riêng dù chỉ dùng 1 webcam? | Tránh transitive dependency (vi phạm 3NF) nếu nhúng thông tin camera vào `AccessLog`/`UnknownLog`; đồng thời chuẩn bị cho khả năng mở rộng IP Camera (NFR Compatibility) mà không cần đổi schema. |
| `FaceEmbedding.is_active` có vi phạm 3NF không? | Về lý thuyết là dữ liệu suy ra được (derived data), nhưng đây là **denormalization có chủ đích** cho hiệu năng real-time, được kiểm soát chặt bằng transaction — không phải lỗi thiết kế. |
| Tại sao đổi từ `Attendance` (1 record/ngày) sang `AccessLog` (N record/ngày)? | Theo góp ý GVHD, hệ thống cần phản ánh đúng bản chất **Access Control** — người dùng có thể ra/vào nhiều lần/ngày. Thiết kế mới ghi mỗi lượt là 1 sự kiện bất biến (immutable), xác định `direction` bằng cách đảo chiều so với sự kiện gần nhất, thay vì ràng buộc cứng "1 cặp check-in/check-out/ngày". Đây cũng là thiết kế phổ biến trong các hệ thống access control/turnstile thực tế (mỗi lượt quẹt thẻ là 1 log event). |
| Tại sao `SystemConfig` dùng `config_key` dạng string làm PK thay vì `SERIAL`? | Mô hình EAV đơn giản phù hợp cho số lượng cấu hình nhỏ, ít thay đổi cấu trúc; giúp code truy vấn bằng key có ý nghĩa (`matching_threshold`) thay vì phải nhớ ID số. |
| Có nên audit lịch sử thay đổi `SystemConfig` (ai đổi threshold khi nào, giá trị cũ là gì)? | Thiết kế hiện tại (`updated_by`, `updated_at`) chỉ lưu **lần cập nhật gần nhất** — đủ cho phạm vi đồ án. Hướng phát triển: tách bảng `SystemConfigHistory` nếu cần audit trail đầy đủ (ngoài phạm vi V1.0). |
| Tại sao `BenchmarkReport.evaluation_ids` lưu JSONB thay vì bảng nối N-N? | Trade-off có chủ đích (mục 2.10): chỉ có nhu cầu đọc xuôi để render lại báo cáo, khối lượng nhỏ; chuẩn hóa triệt để (bảng nối) là hướng phát triển nếu cần query ngược/FK chặt. |
| Tại sao `AccessLog` có thêm `source`/`created_by_admin`? | Phục vụ FR-16 (hiệu chỉnh thủ công khi chuỗi direction bị lệch do camera bỏ sót sự kiện) — sự kiện MANUAL cần audit người thao tác; `camera_id` chuyển sang NULLABLE vì sự kiện manual không đến từ camera. |
