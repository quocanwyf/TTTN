# USER FLOW ANALYSIS
## Hệ Thống Điểm Danh & Kiểm Soát Ra Vào Bằng Nhận Dạng Khuôn Mặt

**Phiên bản:** 1.2 (mentor review 13/07/2026: đồng bộ endpoint `POST /users` theo tài liệu REST API; enrollment tối thiểu 5 ảnh hợp lệ; thêm guard chống spam UnknownLog — BR-12)
**Ngày tạo:** 04/07/2026
**Phạm vi:** Toàn bộ luồng tương tác giữa Admin/Staff, Camera, AI Engine, Database, Frontend, Backend — dựa trên Requirement & Use Case đã chốt trước đó.

---

## QUY ƯỚC CHUNG

Mỗi flow được mô tả theo 5 thành phần: **Bắt đầu → Luồng xử lý → Điều kiện rẽ nhánh → Điểm kết thúc**, sau đó minh họa bằng **Mermaid Flowchart** và **PlantUML Activity Diagram**. Các actor/component xuất hiện xuyên suốt:

| Thành phần | Vai trò trong flow |
|---|---|
| **Admin** (Super Admin/Staff) | Người thao tác trên giao diện |
| **Frontend** | React Dashboard — nhận input, hiển thị kết quả |
| **Backend** | FastAPI — điều phối nghiệp vụ, gọi AI Engine, gọi Database |
| **AI Engine** | Pipeline detection + alignment + embedding + matching |
| **Camera** | Webcam — nguồn video stream |
| **Database** | PostgreSQL + pgvector — lưu trữ User, FaceEmbedding, AccessLog, UnknownLog, EvaluationResult |

---

## FLOW 1: ĐĂNG NHẬP (LOGIN)

### Mô tả
- **Bắt đầu:** Admin/Staff mở trang Dashboard, chưa có token hợp lệ
- **Luồng xử lý:**
  1. Admin nhập username/password trên Frontend
  2. Frontend gửi request `POST /auth/login` tới Backend
  3. Backend truy vấn Database lấy thông tin tài khoản theo username
  4. Backend kiểm tra `is_active` và so khớp password (bcrypt verify)
  5. Backend sinh JWT access token (+ refresh token), trả về Frontend
  6. Frontend lưu token, chuyển hướng vào Dashboard theo role
- **Điều kiện rẽ nhánh:**
  - Tài khoản không tồn tại → lỗi 401, dừng flow
  - Tài khoản tồn tại nhưng `is_active = false` → lỗi 403, dừng flow
  - Sai password → lỗi 401, dừng flow
  - Đúng thông tin → cấp token, tiếp tục
- **Điểm kết thúc:** Admin vào Dashboard thành công HOẶC nhận thông báo lỗi và ở lại trang login

### Mermaid Flowchart

```mermaid
flowchart TD
    A([Bắt đầu: Mở trang Login]) --> B[Admin nhập username/password]
    B --> C[Frontend gửi POST /auth/login]
    C --> D[Backend truy vấn Database theo username]
    D --> E{Tài khoản có tồn tại?}
    E -- Không --> F[Trả lỗi 401: Sai thông tin]
    E -- Có --> G{is_active = true?}
    G -- Không --> H[Trả lỗi 403: Tài khoản bị khóa]
    G -- Có --> I{Password khớp bcrypt hash?}
    I -- Không --> F
    I -- Có --> J[Backend sinh JWT access + refresh token]
    J --> K[Frontend lưu token]
    K --> L[Chuyển hướng vào Dashboard theo role]
    F --> M([Kết thúc: Hiển thị lỗi])
    H --> M
    L --> N([Kết thúc: Đăng nhập thành công])
```

### PlantUML Activity Diagram

```plantuml
@startuml Flow1_Login
start
:Admin mở trang Login;
:Nhập username/password;
:Frontend gửi POST /auth/login;
:Backend truy vấn Database theo username;
if (Tài khoản tồn tại?) then (không)
  :Trả lỗi 401 - Sai thông tin;
  stop
else (có)
  if (is_active = true?) then (không)
    :Trả lỗi 403 - Tài khoản bị khóa;
    stop
  else (có)
    if (Password khớp bcrypt hash?) then (không)
      :Trả lỗi 401 - Sai thông tin;
      stop
    else (có)
      :Backend sinh JWT access + refresh token;
      :Frontend lưu token;
      :Chuyển hướng vào Dashboard theo role;
      stop
    endif
  endif
endif
@enduml
```

---

## FLOW 2: ĐĂNG KÝ NGƯỜI DÙNG (ENROLLMENT)

### Mô tả
- **Bắt đầu:** Admin/Staff chọn chức năng "Thêm người dùng mới" trên Dashboard
- **Luồng xử lý:**
  1. Admin nhập thông tin cá nhân (họ tên, mã số, email)
  2. Admin chụp qua Camera hoặc upload 5–8 ảnh khuôn mặt
  3. Frontend gửi request `POST /users` (multipart, kèm ảnh) tới Backend
  4. Backend gọi AI Engine chạy detection + alignment cho từng ảnh
  5. AI Engine trả về embedding 512-d cho từng ảnh hợp lệ (hoặc lỗi cho ảnh không phát hiện được mặt)
  6. Backend lưu bản ghi `User` + các bản ghi `FaceEmbedding` vào Database
  7. Backend trả kết quả về Frontend
  8. Frontend hiển thị thông báo thành công/danh sách ảnh lỗi cần chụp lại
- **Điều kiện rẽ nhánh:**
  - Ảnh không phát hiện được khuôn mặt → đánh dấu lỗi cho ảnh đó, yêu cầu thay ảnh khác (không chặn toàn bộ nếu số ảnh hợp lệ còn lại vẫn ≥ 5)
  - Số ảnh hợp lệ **< 5** → từ chối tạo User, yêu cầu bổ sung/thay ảnh (đồng bộ FR-01: mỗi user cần 5–8 embedding; API trả `422 INSUFFICIENT_VALID_IMAGES`)
  - Số ảnh hợp lệ **≥ 5** → tiếp tục lưu User + các Embedding hợp lệ
- **Điểm kết thúc:** User được tạo thành công với ≥5 FaceEmbedding HOẶC bị từ chối do không đủ ảnh hợp lệ

### Mermaid Flowchart

```mermaid
flowchart TD
    A([Bắt đầu: Chọn Thêm người dùng]) --> B[Admin nhập thông tin cá nhân]
    B --> C[Chụp/Upload 5-8 ảnh khuôn mặt]
    C --> D[Frontend gửi POST /users - multipart]
    D --> E[Backend chuyển từng ảnh cho AI Engine]
    E --> F[AI Engine: Detection + Alignment]
    F --> G{Phát hiện được khuôn mặt?}
    G -- Không --> H[Đánh dấu ảnh lỗi]
    G -- Có --> I[AI Engine trích Embedding 512-d]
    H --> J{Còn ảnh nào chưa xử lý?}
    I --> J
    J -- Có --> F
    J -- Không --> K{Số ảnh hợp lệ >= 5?}
    K -- Không --> L[Từ chối tạo User - 422 INSUFFICIENT_VALID_IMAGES]
    K -- Có --> M[Backend lưu User + FaceEmbedding vào Database]
    M --> N[Backend trả kết quả về Frontend]
    N --> O[Frontend hiển thị thành công + danh sách ảnh lỗi nếu có]
    L --> P([Kết thúc: Thất bại])
    O --> Q([Kết thúc: Thành công])
```

### PlantUML Activity Diagram

```plantuml
@startuml Flow2_Enrollment
start
:Admin chọn "Thêm người dùng mới";
:Nhập thông tin cá nhân;
:Chụp/Upload 5-8 ảnh khuôn mặt;
:Frontend gửi POST /users (multipart);
:Backend chuyển ảnh cho AI Engine;

repeat
  :AI Engine: Detection + Alignment cho 1 ảnh;
  if (Phát hiện được khuôn mặt?) then (không)
    :Đánh dấu ảnh lỗi;
  else (có)
    :Trích Embedding 512-d;
  endif
repeat while (Còn ảnh chưa xử lý?) is (có)
->không;

if (Số ảnh hợp lệ >= 5?) then (không)
  :Từ chối tạo User (422 INSUFFICIENT_VALID_IMAGES);
  :Yêu cầu bổ sung/thay ảnh;
  stop
else (có)
  :Backend lưu User + FaceEmbedding vào Database;
  :Trả kết quả về Frontend;
  :Hiển thị thành công (+ danh sách ảnh lỗi nếu có);
  stop
endif
@enduml
```

---

## FLOW 3: NHẬN DIỆN REAL-TIME & GHI NHẬN SỰ KIỆN RA/VÀO (ACCESS EVENT)
> **[ĐÃ CẬP NHẬT theo góp ý GVHD — thay cho "Ghi nhận Check-in/Check-out"]** Không còn khái niệm "state hợp lệ cho transition" — logic mới là đảo chiều `direction` so với sự kiện gần nhất, luôn hợp lệ về mặt state miễn thỏa 2 guard còn lại (n-frame + cooldown), cho phép ra/vào nhiều lần/ngày.

### Mô tả
- **Bắt đầu:** Camera đang stream, hệ thống ở trạng thái giám sát liên tục
- **Luồng xử lý:**
  1. Camera cấp frame liên tục cho Backend qua WebSocket
  2. Backend chuyển frame cho AI Engine
  3. AI Engine chạy Detection (SCRFD) → phát hiện bounding box + landmark
  4. Với mỗi khuôn mặt: AI Engine Align → Extract Embedding (ArcFace) → So khớp Cosine Similarity với toàn bộ FaceEmbedding active trong Database (max similarity theo từng User)
  5. Backend nhận kết quả match/Unknown, kiểm tra điều kiện 3-frame liên tiếp
  6. Nếu match hợp lệ đủ 3 frame: kiểm tra Presence Tracking (đã vắng mặt ≥ T_absence trước đó?) + Cooldown
  7. Nếu thỏa tất cả điều kiện: truy vấn `direction` của sự kiện gần nhất của user, xác định `direction` mới bằng cách **đảo ngược** (không có sự kiện nào hoặc gần nhất là `OUT` → ghi `IN`; gần nhất là `IN` → ghi `OUT`), rồi ghi nhận 1 bản ghi `AccessLog` mới
  8. Nếu Unknown: cắt ảnh khuôn mặt, ghi UnknownLog vào Database
  9. Backend gửi kết quả nhận diện qua WebSocket về Frontend để hiển thị realtime
- **Điều kiện rẽ nhánh:**
  - Không phát hiện khuôn mặt trong frame → bỏ qua, chờ frame kế
  - Similarity max < threshold → Unknown → ghi UnknownLog **nếu thỏa BR-12** (track session Unknown mới + hết cooldown 60s/camera — tránh spam hàng trăm bản ghi khi người lạ đứng lâu trước camera); ngược lại bỏ qua
  - Similarity max > threshold nhưng chưa đủ 3 frame liên tiếp → chưa ghi nhận, tiếp tục theo dõi
  - Đủ 3 frame nhưng vẫn trong cùng Track Session (chưa từng vắng mặt ≥ T_absence) → không sinh sự kiện mới
  - Đủ 3 frame + Track Session mới nhưng vi phạm Cooldown → không ghi nhận, log cảnh báo
  - Đủ tất cả điều kiện (3-frame + Track Session mới + không vi phạm Cooldown) → **luôn ghi nhận** 1 sự kiện `AccessLog` mới với direction đảo chiều — không còn nhánh "state không hợp lệ" như thiết kế cũ
- **Điểm kết thúc:** 1 bản ghi `AccessLog` mới được tạo (direction IN hoặc OUT) HOẶC bản ghi UnknownLog được tạo HOẶC không có hành động nào (frame bị bỏ qua/chưa đủ điều kiện) — vòng lặp quay lại nhận frame tiếp theo

### Mermaid Flowchart

```mermaid
flowchart TD
    A([Bắt đầu: Camera đang stream]) --> B[Camera gửi frame qua WebSocket]
    B --> C[Backend chuyển frame cho AI Engine]
    C --> D[AI Engine: Detection - SCRFD]
    D --> E{Phát hiện khuôn mặt?}
    E -- Không --> B
    E -- Có --> F[Align + Extract Embedding - ArcFace]
    F --> G[So khớp Cosine Similarity với Database - lấy max]
    G --> H{max similarity > threshold?}
    H -- Không --> U{Track Unknown mới + hết cooldown 60s? - BR-12}
    U -- Không --> J[Gửi kết quả qua WebSocket về Frontend]
    U -- Có --> I[Ghi UnknownLog vào Database]
    I --> J
    H -- Có --> K{Đủ 3 frame liên tiếp cùng danh tính?}
    K -- Không --> J
    K -- Có --> L{Track Session mới - đã vắng mặt >= T_absence?}
    L -- Không --> J
    L -- Có --> M{Vi phạm Cooldown?}
    M -- Có --> N[Không ghi nhận - log cảnh báo]
    N --> J
    M -- Không --> O[Truy vấn direction gần nhất -> đảo ngược]
    O --> P[Ghi nhận AccessLog mới - direction IN/OUT]
    P --> J
    J --> B
```

### PlantUML Activity Diagram

```plantuml
@startuml Flow3_RealtimeRecognition
start
:Camera đang stream;
repeat
  :Camera gửi frame qua WebSocket;
  :Backend chuyển frame cho AI Engine;
  :AI Engine: Detection (SCRFD);
  if (Phát hiện khuôn mặt?) then (không)
  else (có)
    :Align + Extract Embedding (ArcFace);
    :So khớp Cosine Similarity với Database (max similarity);
    if (max similarity > threshold?) then (không)
      if (Track Unknown mới + hết cooldown 60s? (BR-12)) then (có)
        :Ghi UnknownLog vào Database;
      endif
    else (có)
      if (Đủ 3 frame liên tiếp cùng danh tính?) then (không)
      else (có)
        if (Track Session mới\n(đã vắng mặt >= T_absence)?) then (không)
        else (có)
          if (Vi phạm Cooldown?) then (có)
            :Không ghi nhận - log cảnh báo;
          else (không)
            :Truy vấn direction gần nhất của user;
            :Đảo ngược direction (IN <-> OUT);
            :Ghi nhận AccessLog mới vào Database;
          endif
        endif
      endif
    endif
    :Gửi kết quả qua WebSocket về Frontend;
  endif
repeat while (Camera còn stream?) is (có)
->không;
stop
@enduml
```

---

## FLOW 4: XEM LỊCH SỬ/THỐNG KÊ RA VÀO
> **[ĐÃ CẬP NHẬT — thay cho "Lịch sử/Thống kê Điểm danh"]**

### Mô tả
- **Bắt đầu:** Admin/Staff chọn menu "Lịch sử ra/vào" hoặc "Thống kê" trên Dashboard
- **Luồng xử lý:**
  1. Admin chọn bộ lọc (khoảng thời gian, tên người, hướng ra/vào)
  2. Frontend gửi request `GET /access-logs` hoặc `GET /access-logs/statistics` kèm query params tới Backend
  3. Backend truy vấn bảng `AccessLog` trong Database theo điều kiện lọc
  4. Backend tổng hợp dữ liệu (nếu là thống kê: group by ngày/người, đếm số lượt IN/OUT)
  5. Backend trả kết quả về Frontend
  6. Frontend hiển thị bảng dữ liệu (danh sách nhiều dòng sự kiện/ngày) hoặc biểu đồ
- **Điều kiện rẽ nhánh:**
  - Không có dữ liệu khớp bộ lọc → hiển thị "Không có dữ liệu"
  - Có dữ liệu → hiển thị bảng/biểu đồ tương ứng — **lưu ý:** bảng lịch sử giờ hiển thị dạng danh sách sự kiện (giờ + hướng IN/OUT), 1 user/ngày có thể có nhiều dòng, khác với thiết kế cũ (1 dòng/ngày với 2 cột giờ vào/giờ ra)
- **Điểm kết thúc:** Dữ liệu lịch sử/thống kê được hiển thị trên Dashboard

### Mermaid Flowchart

```mermaid
flowchart TD
    A([Bắt đầu: Chọn Lịch sử/Thống kê]) --> B[Admin chọn bộ lọc: thời gian/người/hướng ra-vào]
    B --> C[Frontend gửi GET /access-logs hoặc /access-logs/statistics]
    C --> D[Backend truy vấn bảng AccessLog trong Database]
    D --> E{Có dữ liệu khớp bộ lọc?}
    E -- Không --> F[Trả về danh sách rỗng]
    F --> G[Frontend hiển thị Không có dữ liệu]
    E -- Có --> H[Backend tổng hợp dữ liệu nếu cần - group by ngày/người, đếm IN/OUT]
    H --> I[Trả kết quả về Frontend]
    I --> J[Frontend hiển thị danh sách sự kiện/biểu đồ]
    G --> K([Kết thúc])
    J --> K
```

### PlantUML Activity Diagram

```plantuml
@startuml Flow4_ViewHistoryStatistics
start
:Admin chọn menu Lịch sử/Thống kê;
:Chọn bộ lọc (thời gian/người/hướng ra-vào);
:Frontend gửi GET /access-logs hoặc /access-logs/statistics;
:Backend truy vấn bảng AccessLog trong Database;
if (Có dữ liệu khớp bộ lọc?) then (không)
  :Trả về danh sách rỗng;
  :Frontend hiển thị "Không có dữ liệu";
else (có)
  :Backend tổng hợp dữ liệu (group by ngày/người, đếm IN/OUT nếu cần);
  :Trả kết quả về Frontend;
  :Frontend hiển thị danh sách sự kiện/biểu đồ;
endif
stop
@enduml
```

---

## FLOW 5: CHẠY ĐÁNH GIÁ HIỆU NĂNG & SO SÁNH MÔ HÌNH

### Mô tả
- **Bắt đầu:** Super Admin chọn chức năng "Chạy đánh giá mô hình" trên Dashboard
- **Luồng xử lý:**
  1. Admin chọn model (SCRFD/YOLOv11n-face hoặc ArcFace/FaceNet), test set, điều kiện thử nghiệm (ánh sáng/khoảng cách/góc)
  2. Frontend gửi request `POST /evaluation/run` tới Backend
  3. Backend kiểm tra test set có ground truth hợp lệ
  4. Backend lần lượt đưa từng ảnh trong test set qua AI Engine (Detection + Recognition với model đã chọn)
  5. Backend so sánh kết quả AI Engine với ground truth, tính Accuracy/Precision/Recall/F1/FPS/Inference time
  6. Backend lưu kết quả vào `EvaluationResult` trong Database
  7. Backend trả kết quả về Frontend hiển thị
  8. (Tùy chọn) Admin chọn ≥2 EvaluationResult đã có để chạy So sánh mô hình (Benchmarking)
  9. Backend truy vấn các EvaluationResult tương ứng, tổng hợp bảng/biểu đồ so sánh, trả về Frontend
- **Điều kiện rẽ nhánh:**
  - Test set không có ground truth hợp lệ → từ chối chạy đánh giá, báo lỗi
  - Test set hợp lệ → tiếp tục chạy đánh giá cho từng ảnh
  - Khi so sánh: thiếu EvaluationResult của 1 trong các model cần so sánh → thông báo "cần chạy đánh giá trước", dừng benchmarking
  - Đủ dữ liệu EvaluationResult → tổng hợp và hiển thị so sánh thành công
- **Điểm kết thúc:** Kết quả EvaluationResult được lưu và hiển thị HOẶC báo cáo so sánh mô hình được hiển thị HOẶC báo lỗi thiếu dữ liệu

### Mermaid Flowchart

```mermaid
flowchart TD
    A([Bắt đầu: Chọn Chạy đánh giá mô hình]) --> B[Admin chọn model, test set, điều kiện thử nghiệm]
    B --> C[Frontend gửi POST /evaluation/run]
    C --> D{Test set có ground truth hợp lệ?}
    D -- Không --> E[Từ chối chạy đánh giá - báo lỗi]
    D -- Có --> F[Backend đưa từng ảnh qua AI Engine - Detection + Recognition]
    F --> G[So sánh kết quả với Ground Truth]
    G --> H[Tính Accuracy/Precision/Recall/F1/FPS/Inference time]
    H --> I[Lưu EvaluationResult vào Database]
    I --> J[Trả kết quả về Frontend hiển thị]
    J --> K{Admin muốn so sánh mô hình?}
    K -- Không --> L([Kết thúc: Chỉ có kết quả đánh giá])
    K -- Có --> M[Admin chọn >= 2 EvaluationResult]
    M --> N{Đủ dữ liệu EvaluationResult cho các model?}
    N -- Không --> O[Thông báo: cần chạy đánh giá trước]
    N -- Có --> P[Backend tổng hợp bảng/biểu đồ so sánh]
    P --> Q[Trả kết quả so sánh về Frontend]
    Q --> R([Kết thúc: Hiển thị báo cáo so sánh])
    O --> S([Kết thúc: Thiếu dữ liệu])
    E --> T([Kết thúc: Lỗi])
```

### PlantUML Activity Diagram

```plantuml
@startuml Flow5_EvaluationBenchmarking
start
:Super Admin chọn "Chạy đánh giá mô hình";
:Chọn model, test set, điều kiện thử nghiệm;
:Frontend gửi POST /evaluation/run;

if (Test set có ground truth hợp lệ?) then (không)
  :Từ chối chạy đánh giá - báo lỗi;
  stop
else (có)
  repeat
    :Backend đưa 1 ảnh qua AI Engine\n(Detection + Recognition);
    :So sánh kết quả với Ground Truth;
  repeat while (Còn ảnh trong test set?) is (có)
  ->không;
  :Tính Accuracy/Precision/Recall/F1/FPS/Inference time;
  :Lưu EvaluationResult vào Database;
  :Trả kết quả về Frontend hiển thị;

  if (Admin muốn so sánh mô hình?) then (không)
    stop
  else (có)
    :Admin chọn >= 2 EvaluationResult;
    if (Đủ dữ liệu EvaluationResult cho các model?) then (không)
      :Thông báo cần chạy đánh giá trước;
      stop
    else (có)
      :Backend tổng hợp bảng/biểu đồ so sánh;
      :Trả kết quả so sánh về Frontend;
      stop
    endif
  endif
endif
@enduml
```

---

## FLOW 6: DỌN DẸP ẢNH UNKNOWN QUÁ HẠN (RETENTION - SCHEDULED)

### Mô tả
- **Bắt đầu:** Scheduler kích hoạt định kỳ (ví dụ mỗi ngày lúc 00:00), không có sự can thiệp của Admin
- **Luồng xử lý:**
  1. Scheduler gọi Backend job dọn dẹp
  2. Backend truy vấn Database lấy danh sách `UnknownLog` có `captured_at` vượt quá 30 ngày
  3. Với mỗi bản ghi: Backend xóa file ảnh vật lý trên storage
  4. Backend xóa bản ghi tương ứng trong Database
  5. Backend ghi log kết quả dọn dẹp (số lượng đã xóa, lỗi nếu có)
- **Điều kiện rẽ nhánh:**
  - Không có bản ghi nào quá hạn → kết thúc job không thao tác gì
  - Xóa file ảnh thất bại (file không tồn tại/lỗi quyền truy cập) → ghi log cảnh báo, vẫn tiếp tục xóa bản ghi Database
  - Xóa thành công → tiếp tục xử lý bản ghi tiếp theo
- **Điểm kết thúc:** Toàn bộ UnknownLog quá hạn được xử lý xong, log kết quả được ghi lại

### Mermaid Flowchart

```mermaid
flowchart TD
    A([Bắt đầu: Scheduler kích hoạt định kỳ]) --> B[Backend truy vấn UnknownLog quá 30 ngày]
    B --> C{Có bản ghi nào quá hạn?}
    C -- Không --> D([Kết thúc: Không có gì để xóa])
    C -- Có --> E[Lấy 1 bản ghi UnknownLog]
    E --> F[Xóa file ảnh vật lý]
    F --> G{Xóa file thành công?}
    G -- Không --> H[Ghi log cảnh báo]
    G -- Có --> I[Xóa bản ghi trong Database]
    H --> I
    I --> J{Còn bản ghi khác chưa xử lý?}
    J -- Có --> E
    J -- Không --> K[Ghi log tổng kết dọn dẹp]
    K --> L([Kết thúc])
```

### PlantUML Activity Diagram

```plantuml
@startuml Flow6_RetentionCleanup
start
:Scheduler kích hoạt định kỳ (00:00 mỗi ngày);
:Backend truy vấn UnknownLog quá 30 ngày;
if (Có bản ghi nào quá hạn?) then (không)
  stop
else (có)
  repeat
    :Lấy 1 bản ghi UnknownLog;
    :Xóa file ảnh vật lý;
    if (Xóa file thành công?) then (không)
      :Ghi log cảnh báo;
    endif
    :Xóa bản ghi trong Database;
  repeat while (Còn bản ghi khác chưa xử lý?) is (có)
  ->không;
  :Ghi log tổng kết dọn dẹp;
  stop
endif
@enduml
```

---

## FLOW 7: GIÁM SÁT & XỬ LÝ MẤT KẾT NỐI CAMERA

### Mô tả
- **Bắt đầu:** Hệ thống đang trong vòng lặp đọc frame từ Camera (song song với Flow 3)
- **Luồng xử lý:**
  1. Backend đọc frame từ Camera định kỳ (mỗi vòng lặp)
  2. Nếu đọc frame vượt quá timeout cấu hình → đánh dấu trạng thái "mất kết nối"
  3. Backend gửi cảnh báo qua WebSocket tới Frontend hiển thị trạng thái lỗi
  4. Backend tự động thử kết nối lại (retry with backoff)
  5. Nếu retry thành công → cập nhật trạng thái "đã kết nối", tiếp tục Flow 3 bình thường
  6. Nếu retry thất bại liên tục → giữ trạng thái lỗi, tiếp tục retry theo chu kỳ, không crash backend
- **Điều kiện rẽ nhánh:**
  - Đọc frame thành công trong thời gian timeout → không có gì xảy ra, tiếp tục Flow 3
  - Timeout đọc frame → chuyển sang trạng thái lỗi, bắt đầu retry
  - Retry thành công → phục hồi trạng thái bình thường
  - Retry thất bại → giữ trạng thái lỗi, lặp lại retry
- **Điểm kết thúc:** Trạng thái kết nối Camera ổn định trở lại HOẶC hệ thống duy trì trạng thái lỗi có kiểm soát (không crash) cho đến khi phục hồi hoặc Admin can thiệp thủ công

### Mermaid Flowchart

```mermaid
flowchart TD
    A([Bắt đầu: Vòng lặp đọc frame từ Camera]) --> B[Backend đọc frame]
    B --> C{Đọc frame trong thời gian timeout?}
    C -- Có --> A
    C -- Không - Timeout --> D[Đánh dấu trạng thái Mất kết nối]
    D --> E[Gửi cảnh báo qua WebSocket tới Frontend]
    E --> F[Backend thử kết nối lại - retry with backoff]
    F --> G{Retry thành công?}
    G -- Có --> H[Cập nhật trạng thái Đã kết nối]
    H --> A
    G -- Không --> I[Giữ trạng thái lỗi]
    I --> J[Chờ theo chu kỳ backoff]
    J --> F
```

### PlantUML Activity Diagram

```plantuml
@startuml Flow7_CameraMonitoring
start
repeat
  :Backend đọc frame từ Camera;
  if (Đọc frame trong thời gian timeout?) then (có)
  else (không - timeout)
    :Đánh dấu trạng thái "Mất kết nối";
    :Gửi cảnh báo qua WebSocket tới Frontend;
    repeat
      :Backend thử kết nối lại (retry with backoff);
      if (Retry thành công?) then (có)
        :Cập nhật trạng thái "Đã kết nối";
      else (không)
        :Giữ trạng thái lỗi;
        :Chờ theo chu kỳ backoff;
      endif
    repeat while (Retry thành công?) is (không)
    ->có;
  endif
repeat while (Hệ thống đang chạy?) is (có)
->không;
stop
@enduml
```

---

## TỔNG HỢP MỐI QUAN HỆ GIỮA CÁC FLOW

| Flow | Kích hoạt bởi | Chạy song song với | Phụ thuộc |
|---|---|---|---|
| Flow 1 - Đăng nhập | Admin/Staff | Độc lập | Không |
| Flow 2 - Enrollment | Admin/Staff (sau khi đăng nhập) | Có thể chạy song song với Flow 3 | Flow 1 |
| Flow 3 - Nhận diện & Ghi nhận Access | Camera (liên tục, tự động) | Chạy song song với Flow 7 (giám sát camera cho cùng nguồn) | Cần đã có dữ liệu từ Flow 2 (User + FaceEmbedding) để match được |
| Flow 4 - Xem lịch sử/thống kê | Admin/Staff | Độc lập, có thể chạy song song với Flow 3 | Flow 1, dữ liệu từ Flow 3 |
| Flow 5 - Đánh giá & So sánh mô hình | Super Admin | Độc lập với Flow 3 (dùng test set riêng, không ảnh hưởng dữ liệu production) | Flow 1 |
| Flow 6 - Retention cleanup | Scheduler (tự động, định kỳ) | Chạy nền, song song với mọi flow khác | Dữ liệu UnknownLog từ Flow 3 |
| Flow 7 - Giám sát Camera | Hệ thống (tự động, liên tục) | Chạy song song và gắn liền với Flow 3 | Không |
