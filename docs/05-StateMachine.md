# STATE MACHINE ANALYSIS
## Hệ Thống Điểm Danh & Kiểm Soát Ra Vào Bằng Nhận Dạng Khuôn Mặt

**Phiên bản:** 1.2 (mentor review 13/07/2026: sửa off-by-one bộ đếm n-frame T4a/T4b; sửa header Transition T5; SM-03 thêm guard BR-12 + đổi `thoi_diem`→`captured_at`; SM-04 tách 401/403; ghi chú FR-16 cho SM-01)
**Ngày tạo:** 04/07/2026  
**Phạm vi:** 4 State Machine: AccessLog (per-user), Recognition Pipeline, Unknown Handling, Admin Login

---

## TỔNG QUAN CÁC STATE MACHINE

| # | State Machine | Phạm vi | Số trạng thái |
|---|---|---|---|
| SM-01 | **AccessLog** *(đổi tên từ Attendance)* | Hướng (direction) của sự kiện ra/vào gần nhất của từng user — không giới hạn số lần/ngày | 2 |
| SM-02 | **Recognition Pipeline** | Vòng lặp xử lý frame realtime (server-side) | 6 |
| SM-03 | **Unknown Handling** | Xử lý khuôn mặt không nhận dạng được | 3 |
| SM-04 | **Admin Login** | Phiên đăng nhập của Admin/Staff | 5 |

---

## SM-01: ACCESSLOG STATE MACHINE (per-user)
> **[ĐÃ THIẾT KẾ LẠI theo góp ý GVHD — chuyển từ "3 state/ngày, có terminal state" sang "2 state toggle, lặp lại vô hạn, không ràng buộc theo ngày"]**

> Theo dõi **hướng (direction) của sự kiện gần nhất** của từng người dùng — không phải trạng thái "trong ngày" như thiết kế cũ, mà là trạng thái xuyên suốt (rolling), có thể toggle qua lại nhiều lần/ngày.
> Kết hợp 3 lớp bảo vệ: **n-frame → Presence Tracking → Cooldown** (giữ nguyên, không đổi so với thiết kế trước).

### Bảng State

| State | Mô tả |
|---|---|
| `OUTSIDE` | Đang ở ngoài (sự kiện gần nhất của user là `OUT`, hoặc chưa có sự kiện nào — mặc định) |
| `INSIDE` | Đang ở trong (sự kiện gần nhất của user là `IN`) |

> **Khác biệt cốt lõi so với thiết kế cũ:** Không còn state `ABSENT`/`CHECKED_IN`/`CHECKED_OUT` gắn với 1 ngày cụ thể. Chỉ còn 2 state phản ánh **vị trí hiện tại** của user, được suy ra từ `direction` của bản ghi `AccessLog` mới nhất — **không có terminal state**, có thể toggle qua lại `OUTSIDE ⇄ INSIDE` không giới hạn số lần, không phụ thuộc ranh giới ngày.

---

### Transition 1: OUTSIDE → INSIDE

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Frame nhận diện trả về `user_id` match với danh tính user |
| **Guard** | (1) `frame_count_consecutive >= 3` — đủ 3 frame liên tiếp cùng danh tính, similarity > threshold  AND  (2) `is_new_track_session = true` — khuôn mặt đã vắng mặt liên tục ≥ T_absence (3–5s) trước lần match này  AND  (3) `time_since_last_event >= 5 phút` — không vi phạm cooldown  AND  (4) `current_state = OUTSIDE` (tức sự kiện gần nhất của user là `OUT` hoặc chưa từng có sự kiện nào) |
| **Action** | `INSERT INTO AccessLog (user_id, event_time=now(), direction='IN', camera_id)`  → Reset `frame_count_consecutive = 0`  → Đặt `track_session_consumed = true`  → Gửi WebSocket event `{type: "access", direction: "IN", user_id, event_time}` tới Frontend |
| **Next State** | `INSIDE` |

---

### Transition 2: INSIDE → OUTSIDE

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Frame nhận diện trả về `user_id` match với danh tính user |
| **Guard** | (1) `frame_count_consecutive >= 3`  AND  (2) `is_new_track_session = true` (đã vắng mặt ≥ T_absence rồi quay lại)  AND  (3) `time_since_last_event >= 5 phút`  AND  (4) `current_state = INSIDE` |
| **Action** | `INSERT INTO AccessLog (user_id, event_time=now(), direction='OUT', camera_id)`  → Reset `frame_count_consecutive = 0`  → Đặt `track_session_consumed = true`  → Gửi WebSocket event `{type: "access", direction: "OUT", user_id, event_time}` tới Frontend |
| **Next State** | `OUTSIDE` |

---

### Transition 3: Guard thất bại (giữ nguyên state)

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Frame nhận diện tiếp tục match user này |
| **Guard** | Vi phạm 1 trong 3 guard (chưa đủ n-frame, hoặc cùng 1 track session chưa kết thúc, hoặc vi phạm cooldown) |
| **Action** | Không có — hệ thống bỏ qua, quay lại vòng lặp. **Không** INSERT bất kỳ bản ghi nào |
| **Next State** | Giữ nguyên state hiện tại (`OUTSIDE` hoặc `INSIDE`) |

> **Ghi chú thiết kế:** Đây là điểm khác biệt quan trọng nhất so với thiết kế cũ — **không còn terminal state**. Từ `INSIDE`, user hoàn toàn có thể quay lại `OUTSIDE` rồi lại `INSIDE` bao nhiêu lần tùy ý trong ngày, miễn thỏa 3 guard mỗi lần. Ranh giới "ngày" không còn là 1 phần của guard logic — trạng thái là **rolling/liên tục theo thời gian thực**, không reset lúc 0h. Việc "reset đầu ngày mới" (từng là Transition 4 ở thiết kế cũ) **bị loại bỏ hoàn toàn** vì không còn phù hợp: user đi làm ca đêm bắc qua nửa đêm vẫn giữ đúng trạng thái, không bị hệ thống hiểu nhầm là "ABSENT" khi sang ngày mới.

---

### Cách xác định state hiện tại (query, không lưu cột state)

Khác với thiết kế cũ (`Attendance.state` là 1 cột lưu trực tiếp), state của SM-01 mới **không được persist thành 1 cột trạng thái tổng hợp** — mà được **suy ra (derive) tại runtime** từ bản ghi `AccessLog` gần nhất của user:

```sql
SELECT direction FROM AccessLog WHERE user_id = ? ORDER BY event_time DESC LIMIT 1;
-- Nếu không có row nào → state = OUTSIDE (mặc định)
-- Nếu direction = 'IN'  → state = INSIDE
-- Nếu direction = 'OUT' → state = OUTSIDE
```

Đây là điểm khác biệt thiết kế có chủ đích: SM-01 giờ là 1 state machine **ephemeral về mặt lưu trữ** (giống SM-02/SM-03) — chỉ bảng `AccessLog` mới là nguồn sự thật (source of truth) được persist, còn "state hiện tại" chỉ là 1 phép tính runtime từ dòng mới nhất, tránh hoàn toàn rủi ro lệch dữ liệu giữa 2 nơi lưu trạng thái (so với thiết kế cũ phải đảm bảo đồng bộ `state` với `check_in_time`/`check_out_time` qua transaction).

> **Bổ sung (FR-16 — mentor review):** sự kiện hiệu chỉnh thủ công (`source = 'MANUAL'`) cũng chỉ là 1 row `AccessLog` bình thường — state derive từ row mới nhất **không phân biệt nguồn**, nên cơ chế hiệu chỉnh thủ công "nắn" lại state một cách tự nhiên, không cần thêm transition hay logic đặc biệt nào trong state machine này. Đây là lợi ích trực tiếp của quyết định derive-at-runtime.

---

## SM-02: RECOGNITION PIPELINE STATE MACHINE

> Mô tả vòng lặp xử lý của **Backend + AI Engine** theo từng frame đến từ Camera.  
> Đây là state machine **ephemeral** (không persist vào DB) — chạy liên tục trong bộ nhớ.

### Bảng State

| State | Mô tả |
|---|---|
| `IDLE` | Chờ frame tiếp theo từ Camera qua WebSocket |
| `DETECTING` | Đang chạy SCRFD detection trên frame |
| `EMBEDDING` | Đang align + extract embedding cho từng khuôn mặt phát hiện được |
| `MATCHING` | Đang tính cosine similarity so với embedding DB, lấy max per user |
| `CONFIRMED` | Đã đủ 3-frame liên tiếp, sẵn sàng chuyển sang AccessLog/Unknown handling |
| `ACCUMULATING` | Đang tích lũy frame (chưa đủ 3-frame liên tiếp) |

---

### Transition T1: IDLE → DETECTING

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Nhận frame mới từ Camera qua WebSocket |
| **Guard** | WebSocket connection alive; frame không null/corrupted |
| **Action** | Gọi `AI.detect(frame)` |
| **Next State** | `DETECTING` |

---

### Transition T2a: DETECTING → EMBEDDING

| Thành phần | Nội dung |
|---|---|
| **Trigger** | `AI.detect(frame)` trả về kết quả |
| **Guard** | Kết quả chứa ít nhất 1 bounding box + landmark |
| **Action** | Với mỗi khuôn mặt: gọi `AI.align_and_embed(face_crop)` |
| **Next State** | `EMBEDDING` |

---

### Transition T2b: DETECTING → IDLE

| Thành phần | Nội dung |
|---|---|
| **Trigger** | `AI.detect(frame)` trả về kết quả |
| **Guard** | Kết quả rỗng (không phát hiện khuôn mặt nào) |
| **Action** | Không có — bỏ qua frame này |
| **Next State** | `IDLE` |

---

### Transition T3: EMBEDDING → MATCHING

| Thành phần | Nội dung |
|---|---|
| **Trigger** | `AI.align_and_embed()` trả về embedding 512-d |
| **Guard** | Embedding vector hợp lệ (không null) |
| **Action** | Query `SELECT embedding_vector FROM FaceEmbedding WHERE is_active=true`; Gọi `AI.match(embedding, db_embeddings)` → tính cosine similarity, lấy max per user |
| **Next State** | `MATCHING` |

---

### Transition T4a: MATCHING → ACCUMULATING

| Thành phần | Nội dung |
|---|---|
| **Trigger** | `AI.match()` trả về `{user_id, max_similarity}` |
| **Guard** | `max_similarity >= threshold`; **sau khi tăng bộ đếm**, `frame_count_consecutive < 3` (tức frame hiện tại là frame match thứ 1 hoặc 2) |
| **Action** | `frame_count_consecutive++` (tăng **trước** khi kiểm tra guard); Lưu `last_matched_user_id = user_id` vào in-memory state |
| **Next State** | `ACCUMULATING` → quay lại `IDLE` chờ frame tiếp theo |

> **[SỬA off-by-one — mentor review]** Thiết kế cũ kiểm tra `frame_count < 3` **trước** khi tăng → frame thứ 3 chỉ đưa counter lên 3, phải chờ đến frame thứ **4** mới CONFIRMED, mâu thuẫn với BR-1 ("3 frame liên tiếp") và luận điểm Q&A "3 frame ≈ 200ms". Quy ước thống nhất: **tăng counter trước, kiểm tra sau** — frame match thứ 3 CONFIRMED ngay.

---

### Transition T4b: MATCHING → CONFIRMED

| Thành phần | Nội dung |
|---|---|
| **Trigger** | `AI.match()` trả về `{user_id, max_similarity}` |
| **Guard** | `max_similarity >= threshold`; `last_matched_user_id == user_id` (cùng danh tính); **sau khi tăng bộ đếm**, `frame_count_consecutive >= 3` (frame hiện tại là frame match thứ 3 liên tiếp — xác nhận ngay tại frame này) |
| **Action** | Reset `frame_count_consecutive = 0`; Chuyển sang **SM-01 AccessLog** để xác định direction (IN/OUT) và ghi sự kiện |
| **Next State** | `CONFIRMED` → trigger SM-01 |

---

### Transition T4c: MATCHING → IDLE (Unknown)

| Thành phần | Nội dung |
|---|---|
| **Trigger** | `AI.match()` trả về `Unknown` hoặc `max_similarity < threshold` với mọi user |
| **Guard** | Không có user nào vượt threshold |
| **Action** | Reset `frame_count_consecutive = 0`; Trigger **SM-03 Unknown Handling** |
| **Next State** | `IDLE` |

---

### Transition T5: ACCUMULATING → ACCUMULATING (danh tính thay đổi — reset bộ đếm)

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Frame tiếp theo match danh tính **khác** với `last_matched_user_id` |
| **Guard** | `current_matched_user_id != last_matched_user_id` |
| **Action** | Reset `frame_count_consecutive = 1`; Cập nhật `last_matched_user_id` |
| **Next State** | `ACCUMULATING` (restart với danh tính mới) |

---

## SM-03: UNKNOWN HANDLING STATE MACHINE

> Xử lý khuôn mặt không nhận dạng được (similarity < threshold với mọi user active).  
> State machine **ngắn/tuyến tính** — không có vòng lặp phức tạp.

### Bảng State

| State | Mô tả |
|---|---|
| `TRIGGERED` | Nhận tín hiệu Unknown từ Recognition Pipeline |
| `LOGGING` | Đang crop ảnh, lưu file, ghi DB |
| `NOTIFIED` | Đã ghi xong, đã gửi notification tới Frontend |

---

### Transition U1: TRIGGERED → LOGGING

| Thành phần | Nội dung |
|---|---|
| **Trigger** | SM-02 Recognition Pipeline chuyển sang trạng thái Unknown |
| **Guard** | Bounding box hợp lệ (tọa độ crop không vượt biên frame) **AND** track session Unknown mới (chưa ghi log trong track hiện tại) **AND** đã hết cooldown Unknown 60s/camera — **BR-12, chống spam log** |
| **Action** | `crop_face(frame, bounding_box)` → `save_image(face_crop)` vào storage (`/unknown_logs/YYYYMMDD/`) → `INSERT INTO UnknownLog (image_path, captured_at=now(), camera_id)` |
| **Next State** | `LOGGING` |

---

### Transition U2: LOGGING → NOTIFIED

| Thành phần | Nội dung |
|---|---|
| **Trigger** | DB INSERT thành công |
| **Guard** | `rowsAffected == 1` (ghi thành công) |
| **Action** | Gửi WebSocket event `{type: "unknown", image_path, captured_at}` tới Frontend Dashboard |
| **Next State** | `NOTIFIED` → kết thúc, trả control về SM-02 (`IDLE`) |

---

### Transition U_Error: LOGGING → IDLE (lỗi)

| Thành phần | Nội dung |
|---|---|
| **Trigger** | DB INSERT thất bại hoặc lỗi lưu file |
| **Guard** | Exception hoặc `rowsAffected == 0` |
| **Action** | Ghi error log server-side; **không crash** pipeline chính — bỏ qua sự kiện này |
| **Next State** | Trả control về SM-02 (`IDLE`) |

---

## SM-04: ADMIN LOGIN STATE MACHINE

> Quản lý phiên đăng nhập của Admin (super_admin / staff).  
> Bao gồm: đăng nhập, duy trì phiên, refresh token, đăng xuất, và hết hạn tự động.

### Bảng State

| State | Mô tả |
|---|---|
| `LOGGED_OUT` | Chưa đăng nhập hoặc đã đăng xuất — trạng thái mặc định |
| `AUTHENTICATING` | Đang xác thực credentials với Backend |
| `LOGGED_IN` | Đã đăng nhập thành công, có JWT access token hợp lệ |
| `REFRESHING` | Access token hết hạn, đang dùng refresh token để lấy access token mới |
| `SESSION_EXPIRED` | Refresh token hết hạn hoặc bị thu hồi — phiên không thể tái tạo |

---

### Transition L1: LOGGED_OUT → AUTHENTICATING

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Admin nhập username/password và nhấn "Đăng nhập" |
| **Guard** | `username != null AND password != null` (validation client-side cơ bản) |
| **Action** | `POST /auth/login {username, password}` |
| **Next State** | `AUTHENTICATING` |

---

### Transition L2a: AUTHENTICATING → LOGGED_IN

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Backend trả `200 OK {access_token, refresh_token, role}` |
| **Guard** | `status == 200`; token không null |
| **Action** | Lưu `access_token` + `refresh_token` vào memory/secure storage; Ghi nhận `role` (super_admin / staff); Điều hướng vào Dashboard theo role |
| **Next State** | `LOGGED_IN` |

---

### Transition L2b: AUTHENTICATING → LOGGED_OUT

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Backend trả `401 Unauthorized` (sai thông tin) hoặc `403 Forbidden` (tài khoản bị khóa) |
| **Guard** | `status == 401` (tài khoản không tồn tại/password sai) OR `status == 403` (`is_active = false` — ACCOUNT_DISABLED, khớp REST API 1.1) |
| **Action** | Hiển thị thông báo lỗi trên form đăng nhập; Không lưu token nào |
| **Next State** | `LOGGED_OUT` |

---

### Transition L3: LOGGED_IN → REFRESHING

| Thành phần | Nội dung |
|---|---|
| **Trigger** | API request trả về `401 Unauthorized` (access token hết hạn) |
| **Guard** | `refresh_token != null AND refresh_token chưa hết hạn` |
| **Action** | `POST /auth/refresh {refresh_token}` (tự động, transparent với user) |
| **Next State** | `REFRESHING` |

---

### Transition L4a: REFRESHING → LOGGED_IN

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Backend trả `200 OK {access_token mới}` |
| **Guard** | `status == 200` |
| **Action** | Cập nhật `access_token` mới vào storage; Retry request gốc đã bị lỗi 401 |
| **Next State** | `LOGGED_IN` |

---

### Transition L4b: REFRESHING → SESSION_EXPIRED

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Backend trả `401` hoặc `403` khi refresh |
| **Guard** | Refresh token hết hạn hoặc bị thu hồi (blacklisted) |
| **Action** | Xóa toàn bộ token khỏi storage |
| **Next State** | `SESSION_EXPIRED` |

---

### Transition L5: LOGGED_IN → LOGGED_OUT

| Thành phần | Nội dung |
|---|---|
| **Trigger** | Admin nhấn "Đăng xuất" |
| **Guard** | Admin đang ở trạng thái LOGGED_IN |
| **Action** | `POST /auth/logout` (optional: blacklist refresh token phía server); Xóa token khỏi storage; Điều hướng về trang đăng nhập |
| **Next State** | `LOGGED_OUT` |

---

### Transition L6: SESSION_EXPIRED → LOGGED_OUT

| Thành phần | Nội dung |
|---|---|
| **Trigger** | User thao tác bất kỳ sau khi SESSION_EXPIRED, hoặc tự động |
| **Guard** | `current_state == SESSION_EXPIRED` |
| **Action** | Hiển thị thông báo "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại"; Điều hướng về trang đăng nhập |
| **Next State** | `LOGGED_OUT` |

---

## PLANTUML STATE DIAGRAMS

### SM-01: AccessLog State Machine

```plantuml
@startuml SM01_AccessLog
skinparam state {
  BackgroundColor LightBlue
  BorderColor Navy
  ArrowColor Navy
  FontName Arial
}

title SM-01: AccessLog State Machine (per-user, rolling — không ràng buộc theo ngày)

[*] --> OUTSIDE : Chưa từng có sự kiện nào\n(mặc định)

state OUTSIDE {
  note : Sự kiện gần nhất = OUT\n(hoặc chưa có sự kiện nào)
}

state INSIDE {
  note : Sự kiện gần nhất = IN
}

OUTSIDE --> INSIDE : **match** user_id\n--\n[frame_count >= 3\nAND is_new_track_session\nAND cooldown >= 5min\nAND state = OUTSIDE]\n/ INSERT AccessLog(direction='IN')\n/ emit WS {direction: IN}

INSIDE --> OUTSIDE : **match** user_id\n--\n[frame_count >= 3\nAND is_new_track_session\nAND cooldown >= 5min\nAND state = INSIDE]\n/ INSERT AccessLog(direction='OUT')\n/ emit WS {direction: OUT}

OUTSIDE --> OUTSIDE : **match** user_id\n[Guard THẤT BẠI:\nsame track session\nOR cooldown vi phạm]\n/ Bỏ qua sự kiện — không INSERT

INSIDE --> INSIDE : **match** user_id\n[Guard THẤT BẠI:\nsame track session\nOR cooldown vi phạm]\n/ Bỏ qua sự kiện — không INSERT

note bottom of INSIDE
  Có thể toggle INSIDE <-> OUTSIDE
  không giới hạn số lần/ngày.
  Không có terminal state,
  không reset theo ranh giới ngày.
end note

note right of OUTSIDE
  State không được persist
  thành 1 cột riêng — suy ra
  runtime từ direction của
  AccessLog mới nhất
  (ORDER BY event_time DESC LIMIT 1).
end note
@enduml
```

---

### SM-02: Recognition Pipeline State Machine

```plantuml
@startuml SM02_RecognitionPipeline
skinparam state {
  BackgroundColor LightYellow
  BorderColor DarkGoldenRod
  ArrowColor DarkGoldenRod
  FontName Arial
}

title SM-02: Recognition Pipeline State Machine (in-memory, realtime loop)

[*] --> IDLE

state IDLE {
  note : Chờ frame tiếp theo\ntừ Camera WebSocket
}

state DETECTING {
  note : Đang chạy SCRFD\ndetection
}

state EMBEDDING {
  note : Đang align + extract\nembedding (ArcFace)
}

state MATCHING {
  note : Đang tính cosine similarity\nvới toàn bộ embedding DB
}

state ACCUMULATING {
  note : Tích lũy frame liên tiếp\nframe_count < 3
}

state CONFIRMED {
  note : Đủ 3-frame liên tiếp\nChuyển sang SM-01/SM-03
}

IDLE --> DETECTING : **frame nhận được**\n[WebSocket alive,\nframe hợp lệ]\n/ gọi AI.detect(frame)

DETECTING --> IDLE : **detect() trả về rỗng**\n[không có khuôn mặt]\n/ bỏ qua frame

DETECTING --> EMBEDDING : **detect() có kết quả**\n[>= 1 bounding box]\n/ gọi AI.align_and_embed()

EMBEDDING --> MATCHING : **embedding trả về**\n[embedding hợp lệ]\n/ query DB + gọi AI.match()

MATCHING --> IDLE : **result = Unknown**\n[max_similarity < threshold]\n/ reset frame_count = 0\n/ trigger SM-03 Unknown

MATCHING --> ACCUMULATING : **result = match**\n[similarity >= threshold\nAND sau khi ++,\nframe_count < 3]\n/ frame_count++\n/ lưu last_user_id

MATCHING --> CONFIRMED : **result = match**\n[similarity >= threshold\nAND same user_id\nAND sau khi ++,\nframe_count >= 3]\n/ reset frame_count = 0\n/ trigger SM-01 AccessLog

ACCUMULATING --> IDLE : **chờ frame tiếp theo**\n/ quay về vòng lặp

ACCUMULATING --> ACCUMULATING : **frame tiếp theo –\nkhác danh tính**\n[new_user_id != last_user_id]\n/ reset frame_count = 1

CONFIRMED --> IDLE : **SM-01 đã xử lý**\n/ quay lại vòng lặp

note right of ACCUMULATING
  Cơ chế n-frame (n=3)
  chống nhận nhầm tức thời.
  Nếu danh tính thay đổi giữa
  chừng → reset counter.
end note
@enduml
```

---

### SM-03: Unknown Handling State Machine

```plantuml
@startuml SM03_UnknownHandling
skinparam state {
  BackgroundColor MistyRose
  BorderColor DarkRed
  ArrowColor DarkRed
  FontName Arial
}

title SM-03: Unknown Handling State Machine

[*] --> TRIGGERED : SM-02 phát hiện Unknown\n(max_similarity < threshold)

state TRIGGERED {
  note : Nhận tín hiệu Unknown\ntừ Recognition Pipeline
}

state LOGGING {
  note : crop ảnh + lưu file\n+ INSERT UnknownLog DB
}

state NOTIFIED {
  note : Đã ghi xong\nĐã gửi WS notification
}

TRIGGERED --> LOGGING : **đủ điều kiện ghi log**\n[bounding box hợp lệ\nAND track Unknown mới\nAND hết cooldown 60s (BR-12)]\n/ crop_face()\n/ save_image()\n/ INSERT UnknownLog

TRIGGERED --> [*] : **không đủ điều kiện**\n[bbox ngoài biên OR\nsame track OR cooldown]\n/ bỏ qua (chống spam log)

LOGGING --> NOTIFIED : **DB INSERT thành công**\n[rowsAffected == 1]\n/ emit WS {type: unknown,\nimage_path, captured_at}

LOGGING --> [*] : **DB INSERT thất bại**\n[exception hoặc\nrowsAffected == 0]\n/ ghi error log server\n/ không crash pipeline

NOTIFIED --> [*] : **Done** / trả control về SM-02

note bottom of NOTIFIED
  Retention policy:
  UnknownLog tự động xóa
  sau 30 ngày (cấu hình được)
  bởi Scheduler.
end note
@enduml
```

---

### SM-04: Admin Login State Machine

```plantuml
@startuml SM04_AdminLogin
skinparam state {
  BackgroundColor LightGreen
  BorderColor DarkGreen
  ArrowColor DarkGreen
  FontName Arial
}

title SM-04: Admin Login State Machine

[*] --> LOGGED_OUT

state LOGGED_OUT {
  note : Chưa đăng nhập\nhoặc đã đăng xuất
}

state AUTHENTICATING {
  note : Đang POST /auth/login\nchờ Backend phản hồi
}

state LOGGED_IN {
  note : JWT access token hợp lệ\nAdmin đang thao tác Dashboard
}

state REFRESHING {
  note : Access token hết hạn\nĐang POST /auth/refresh
}

state SESSION_EXPIRED {
  note : Refresh token hết hạn\nPhiên không thể tái tạo
}

LOGGED_OUT --> AUTHENTICATING : **nhập credentials + submit**\n[username != null\nAND password != null]\n/ POST /auth/login

AUTHENTICATING --> LOGGED_IN : **200 OK**\n[status == 200,\naccess_token != null]\n/ lưu tokens\n/ điều hướng Dashboard theo role

AUTHENTICATING --> LOGGED_OUT : **401 / 403**\n[401: không tồn tại/password sai\n403: is_active = false\n(ACCOUNT_DISABLED)]\n/ hiển thị lỗi đăng nhập

LOGGED_IN --> REFRESHING : **API trả 401**\n[access token hết hạn\nAND refresh_token tồn tại]\n/ POST /auth/refresh

LOGGED_IN --> LOGGED_OUT : **Admin nhấn Đăng xuất**\n/ POST /auth/logout\n/ xóa tokens\n/ về trang đăng nhập

REFRESHING --> LOGGED_IN : **200 OK**\n[refresh thành công]\n/ cập nhật access_token\n/ retry request gốc

REFRESHING --> SESSION_EXPIRED : **401 / 403**\n[refresh token hết hạn\nhoặc bị thu hồi]\n/ xóa toàn bộ tokens

SESSION_EXPIRED --> LOGGED_OUT : **user thao tác bất kỳ**\n/ hiển thị "Phiên hết hạn"\n/ về trang đăng nhập

note right of LOGGED_IN
  Role-based access:
  super_admin: full CRUD + config + restore
  staff: CRUD giới hạn, no config
end note
@enduml
```

---

## TỔNG HỢP MỐI QUAN HỆ GIỮA CÁC STATE MACHINE

```plantuml
@startuml SM_Overview
skinparam component {
  BackgroundColor LightGray
  BorderColor Black
}

title Mối quan hệ giữa 4 State Machine

[Camera] --> SM02_Recognition : stream frames\n(WebSocket)

SM02_Recognition --> SM01_AccessLog : **CONFIRMED**\n(3-frame match,\nuser_id known)

SM02_Recognition --> SM03_Unknown : **Unknown**\n(max_similarity < threshold)

SM01_AccessLog --> [Frontend Dashboard] : WS event\naccess (direction: IN/OUT)

SM03_Unknown --> [Frontend Dashboard] : WS event\nunknown alert

SM04_AdminLogin --> [Frontend Dashboard] : JWT token\n→ quyền xem Dashboard

[Frontend Dashboard] --> SM04_AdminLogin : trigger\nkhi token hết hạn

note bottom of SM02_Recognition
  In-memory state (ephemeral)
  — không persist DB
  Chạy liên tục trên Backend
end note

note bottom of SM01_AccessLog
  Per-user, rolling (không theo ngày)
  — persist vào DB
  (bảng AccessLog, chỉ INSERT)
  State (INSIDE/OUTSIDE) suy ra
  runtime từ row mới nhất,
  không lưu cột state riêng.
end note

note bottom of SM03_Unknown
  Fire-and-forget
  — persist vào DB
  (bảng UnknownLog)
end note

note bottom of SM04_AdminLogin
  Per-session
  — Frontend state
  (JWT in memory/storage)
end note
@enduml
```

---

## GHI CHÚ THIẾT KẾ

1. **SM-01 (AccessLog)** — khác với thiết kế trước, giờ **không còn 1 cột `state` được persist trực tiếp**. Bảng `AccessLog` chỉ lưu từng sự kiện (`direction` + `event_time`); "trạng thái hiện tại" (INSIDE/OUTSIDE) là **kết quả suy ra tại runtime** từ dòng mới nhất. Nhờ vậy SM-01 giờ cũng "ephemeral về mặt state tổng hợp" giống SM-02/SM-03 — chỉ khác là **sự kiện** (không phải state) mới là thứ được persist.

2. **Lớp bảo vệ chống ghi trùng** được thực thi qua **3 Guard điều kiện đồng thời** trên cả 2 transition (`OUTSIDE→INSIDE` và `INSIDE→OUTSIDE`) — không đổi so với thiết kế trước:
   - Guard 1 (n-frame): `frame_count >= 3` — chống nhận nhầm tức thời
   - Guard 2 (presence): `is_new_track_session = true` — chống ghi trùng khi đứng liên tục
   - Guard 3 (cooldown): `time_since_last_event >= 5 phút` — lớp dự phòng khi presence bị nhiễu

3. **SM-04 (Admin Login)** pattern **LOGGED_IN → REFRESHING → LOGGED_IN** là silent token refresh — transparent với user, không buộc đăng nhập lại khi access token hết hạn nhưng refresh token còn hạn.

4. **[ĐÃ CẬP NHẬT]** SM-01 **không còn terminal state**. Trước đây `CHECKED_OUT` là trạng thái cuối trong ngày (chỉ 1 lần check-in/check-out/ngày); theo góp ý GVHD, hệ thống chuyển sang mô hình **Access Control theo số lần** — user có thể toggle `INSIDE ⇄ OUTSIDE` không giới hạn số lần, không ràng buộc theo ngày. Đây là điểm cần nhấn mạnh khi bảo vệ nếu hội đồng hỏi về case nhân viên ra-vào nhiều lần (trước đây là điểm yếu đã tự nhận trong thiết kế cũ, nay đã được giải quyết).
