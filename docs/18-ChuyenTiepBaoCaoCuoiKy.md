# CHUYỂN TIẾP: TỪ BÁO CÁO ĐỊNH KỲ LẦN 2 SANG QUYỂN BÁO CÁO CUỐI KỲ

**Mục đích:** tài liệu bàn giao, đọc một mình là đủ để bắt tay viết quyển TTTN cuối kỳ mà không cần đọc lại lịch sử hội thoại. Mọi dữ kiện kỹ thuật trong đây đều đã kiểm chứng trực tiếp trên code, có ghi `file:dòng` để kiểm tra lại.

**Đọc kèm khi cần chi tiết:** `docs/09` (định hướng học thuật) · `docs/10` (kiến trúc mô hình) · `docs/12` (kết quả 6B) · `docs/14` (chẩn đoán 6C) · `docs/15` (can thiệp 6D) · `docs/16` (đối chiếu văn liệu) · `docs/17` (báo cáo tiến độ tổng hợp).

---

## 0. TÓM TẮT MỘT TRANG

Quyển cuối kỳ **không phải** bản nối dài của BCĐK2. Ba khác biệt lớn:

1. **Trọng tâm dịch chuyển.** BCĐK2 lấy nghiên cứu mô hình làm điểm nhấn. Quyển cuối kỳ phải cân lại theo ba đầu ra: **hoàn thiện mô hình** (chốt dùng cấu trúc nào, vì sao) · **kết quả đầu ra + thương mại hoá** · **định hướng mở rộng cho ĐATN**. Phần đào sâu mô hình để dành cho ĐATN.
2. **Có thêm một khối sản phẩm hoàn toàn mới** chưa từng xuất hiện trong BCĐK1/BCĐK2: quản lý khách vãng lai, đăng ký tự phục vụ + liveness trên trình duyệt, hàng đợi phê duyệt, tích hợp phần cứng ESP32-CAM, dashboard thống kê, xuất Excel.
3. **Nhiều nội dung trong bản mô tả sản phẩm đang sai hoặc chưa kiểm chứng** — xem §5. Không được bê nguyên văn vào quyển.

**Ràng buộc chi phối tất cả:** quy chế giới hạn **30–45 trang nội dung**. Nguyên liệu hiện có (`docs/10`–`docs/17`) khoảng 8.700 dòng markdown ≈ 150+ trang nếu bê nguyên. Bài toán chính là **nén và chọn cái gì bị cắt**, không phải "viết thêm gì".

---

## 1. RÀNG BUỘC KHUNG MẪU

Nguồn: `huong-dan-nop-bao-cao-thuc-tap-tot-nghiep/Phu luc_Hinh thuc va quy cach trinh bay quyen TTTN QD 922-210313.doc`

| Mục | Quy định |
|---|---|
| **Số trang nội dung** | **30–45 trang** (từ Mở đầu đến hết Phụ lục) |
| Bố cục bắt buộc, đúng thứ tự | Bìa xanh nước biển (không bìa kiếng) → Bìa đệm → Phiếu giao đề cương → **Mục lục → Lời cảm ơn → Danh mục ký hiệu và chữ viết tắt → Danh mục các bảng → Danh mục các hình vẽ → Kế hoạch thực hiện công việc nhóm** → Mở đầu → Chương 1..N → Kết luận & Kiến nghị → Tài liệu tham khảo → Phụ lục |
| Đánh số trang | i, ii, iii… từ Mục lục đến Kế hoạch nhóm; 1, 2, 3… từ Mở đầu đến Phụ lục |
| Nội dung Mở đầu | Lý do chọn đề tài · Mục đích nghiên cứu · **Tình hình nghiên cứu** · Phạm vi · Phương pháp · Kết cấu |
| Định dạng giấy | A4; top/bottom/right 2,0 cm; left 3,0 cm; header/footer 1,0 cm |
| Đoạn văn | Justified; before/after 3 pt; line spacing multiple 1,1–1,2 |
| Chữ | Times New Roman size 12 hoặc 13. Tên chương: in hoa, in đậm, size 13–15. Mục trong chương: in đậm size 13 |
| Đánh số đề mục | 1.1, 1.1.1, 1.1.1.a — số đầu là số chương |
| Hình vẽ | Số thứ tự ghi **phía dưới** hình. Đánh theo chương (Hình 1.1, Bảng 2.3). Cuối mỗi bảng/hình phải ghi chú, nêu rõ nguồn |
| Header | Trái: "Báo cáo TTTN Đại học" · Phải: "Chương và tên chương" |
| Footer | Trái: "Nhóm_E23" · Phải: số trang |
| Phụ lục | **Không được dày hơn phần chính** |
| Cấm | Trích tục ngữ/thành ngữ, hoa văn, hình vẽ trang trí ở đầu trang/chương |
| Phần cứng | *"Nếu đề tài có sản phẩm phần cứng thì phải đảm bảo các chỉ tiêu kỹ thuật về độ bền, an toàn, **có vỏ hộp**, hoạt động ổn định"* → **không định vị ESP32 là "sản phẩm phần cứng của đề tài"**, xem §5 |
| Tài liệu tham khảo | Xếp theo abc, tách mục Tiếng Việt / Tiếng Anh / Website |

**Thông tin bìa** (lấy từ BCĐK2, giữ nguyên):
- Đề tài: *"Hệ thống điểm danh và kiểm soát ra vào bằng nhận dạng khuôn mặt ứng dụng trong trường học, doanh nghiệp và tòa nhà thông minh"*
- Người hướng dẫn: Thầy Nguyễn Minh Tuấn · Mã nhóm: **E23** · Ngành: Công nghệ thông tin
- Nguyễn Quốc An (N22DCCN002) · Trần Quốc Huy (N22DCAT026) · Nguyễn Minh Hy (N22DCAT028)
- Lớp: E22CQCNTT01-N

> Bìa ngoài **vẫn dùng tên đề tài chính thức**, không dùng tên sản phẩm "SmartGate".

---

## 2. NGUYÊN TẮC VIẾT (chốt, áp dụng xuyên suốt)

1. **Không ghi ngày họp, không ghi "thầy nhận xét", không kể lịch sử từng đợt báo cáo.** Quyển cuối kỳ là một báo cáo hoàn chỉnh theo mẫu, không phải nhật ký tiến độ. Mọi định hướng học thuật viết như lập luận của chính nhóm.
2. **Không đặt ✅ cạnh thứ chưa chạy.** Dùng thang 4 mức ở §6.1.
3. **Không để một con số không có log đứng trong quyển** (nguyên tắc nhóm tự đặt ở `docs/09` §5).
4. **Kết quả âm được giữ nguyên** (nguyên tắc N4). Đây là điểm mạnh, không phải điểm yếu.
5. **Giới hạn đặt ngay cạnh con số**, không dồn xuống cuối chương.
6. Tên sản phẩm **SmartGate**: giới thiệu đúng một lần ở Mở đầu (*"để thuận tiện trình bày, hệ thống được gọi tắt là SmartGate"*), sau đó dùng nhất quán. Không logo, không slogan, không thương hiệu hoá.

---

## 3. TRẠNG THÁI THẬT CỦA CODE (đã kiểm chứng, không lấy từ mô tả)

### 3.1 Có thật, chạy được

| Hạng mục | File |
|---|---|
| Lõi nhận dạng detect→align→embed→match | `backend/app/services/face_pipeline.py`, `matching.py` |
| Cache embedding trong RAM + so khớp cosine | `matching.py` |
| Ba lớp chống nhiễu (n-frame, presence, cooldown) | `backend/app/services/access_control.py` |
| Auth JWT + RBAC | `backend/app/core/security.py`, `deps.py` |
| Quản lý người dùng + enrollment | `backend/app/routers/users.py`, `services/enrollment.py` |
| **Quản lý khách vãng lai** | `backend/app/routers/visitors.py` (177 dòng), `models/visitor.py`, `db/init/002+003` |
| **Đăng ký tự phục vụ + liveness trình duyệt** | `frontend/src/pages/SelfServicePage.tsx` (286 dòng), `hooks/useFaceLandmarker.ts` |
| **Hàng đợi phê duyệt → tự tạo user** | `backend/app/routers/enrollment_requests.py` (174 dòng), `db/init/004` |
| **Thống kê dashboard** | `backend/app/routers/dashboard_stats.py` |
| **Xuất Excel (openpyxl)** | `backend/app/routers/access_logs.py:182` |
| Dashboard thời gian thực + Demo Mode webcam | `frontend/src/pages/DashboardPage.tsx:416` (`getUserMedia` → `/ws/recognition/{camera_id}`) |
| WebSocket realtime | `backend/app/routers/realtime_ws.py` |
| **Kiểm thử tự động: 29 hàm test** | `test_access_control.py` 12 · `test_matching_improvements.py` 16 · `test_health.py` 1 |

### 3.2 Có code nhưng KHÔNG hoạt động

**ESP32-CAM.** Firmware `esp32_firmware/src/main.cpp` (287 dòng) + endpoint `backend/app/routers/hardware.py` (145 dòng).

- **Đã thử nghiệm vật lý thật:** `data/latest_esp32_raw.jpg` và `latest_esp32_enhanced.jpg` được ghi bởi `hardware.py:68-69` lúc **19/08/2026 13:02**. Ảnh 640×480, khớp `FRAMESIZE_VGA` khai ở `main.cpp:75`, mang đặc trưng cảm biến OV2640.
- **Nhưng SCRFD phát hiện 0 khuôn mặt** — đã quét 24 tổ hợp (2 ảnh × 4 góc xoay × 3 mức gamma), tất cả đều 0.
- Nguyên nhân nhìn thấy trên ảnh: mặt quá sát ống kính, nhoè chuyển động, ngược sáng mạnh, xoay 90° do hướng gá.
- **Ý nghĩa cho quyển:** thử nghiệm hiện trường **tái hiện độc lập** đúng kết luận phòng thí nghiệm ở `docs/12` §6.1 kết luận 3 — *"thiếu sáng + nén hỏng ở khâu phát hiện"*. Viết theo hướng này thì Chương 3 nối chặt vào Chương 4 và một kết quả âm trở thành bằng chứng cho phương pháp.

### 3.3 KHÔNG có dòng code nào (grep toàn repo ra 0 kết quả)

| | Từ khoá đã grep |
|---|---|
| **QR** | `qrcode`, `qr_code`, `qr` |
| **Telegram / Zalo** | `telegram`, `zalo`, `bot_token` |
| **Chống giả mạo ở backend** | `liveness`, `spoof`, `anti_spoof` |

> Liveness MediaPipe **chỉ tồn tại ở frontend, trang tự đăng ký**. Ở khâu nhận dạng (cổng) hiện **không có bất kỳ cơ chế chống giả mạo nào**.

### 3.4 Lỗi đã phát hiện

| # | Lỗi | Vị trí | Chi tiết |
|---|---|---|---|
| L1 | **Gamma làm ảnh TỐI ĐI thay vì sáng lên** | `hardware.py:29-32` | `gamma=0.5` → `invGamma=2.0` → số mũ 2.0 làm tối (mức xám 128 → 64). Comment ghi "Kéo sáng vùng tối" nhưng code làm ngược. CLAHE chạy sau nên không cứu lại được. Sửa: đặt `gamma=2.0` |
| L2 | **Múi giờ sai** | `access_control.py:188`, `dashboard_stats.py:15`, `access_logs.py:308` | Toàn bộ dùng `datetime.utcnow()`. Mốc "hôm nay" = nửa đêm UTC = **07:00 giờ VN**. Biểu đồ theo giờ vẽ theo giờ UTC nhưng hiển thị như giờ địa phương → demo lúc 9h sáng thì cột sáng lên là **cột số 2**. **Nhìn thấy được trên màn hình lúc demo** |
| L3 | **MediaPipe tải model từ CDN ngoài** | `useFaceLandmarker.ts:20-27` | wasm từ `cdn.jsdelivr.net`, model `.task` từ `storage.googleapis.com` → mâu thuẫn luận điểm "on-premise, không phụ thuộc cloud" |
| L4 | **`host_user_id` cho phép null** | `models/visitor.py` | Tạo được khách **không có người bảo lãnh** — mà người bảo lãnh chính là neo tin cậy của cả luồng khách |
| L5 | **Endpoint đăng ký công khai, danh tính tự khai** | `routers/enrollment_requests.py:24` | Xem §4 |

---

## 4. LỖ HỔNG RÀNG BUỘC DANH TÍNH — và quy trình đã chốt để vá

### 4.1 Hiện trạng

`POST /enrollment-requests` (`enrollment_requests.py:24`) — docstring ghi *"API Public dành cho Mobile Web (Không cần Admin Token)"*, và đúng vậy: **không có `Depends` xác thực nào**.

Nhận 6 trường, **cả 6 do người gửi tự khai**: `full_name`, `user_code`, `email`, `phone`, `role` (tự chọn trong `resident|staff|contractor`), `images`.

Kiểm tra duy nhất: role hợp lệ, 1–5 ảnh, `user_code` chưa tồn tại. **Không đối chiếu với bất kỳ danh sách cư dân nào** — vì hệ thống không có danh sách đó.

**Kịch bản:** người lạ biết đường dẫn → nhìn số căn hộ trên hộp thư → khai tên + mã căn đó + ảnh mặt mình → admin thấy một yêu cầu không có gì để đối chiếu → duyệt → `enrollment_requests.py:120` tạo `User` với `is_active=True` + embedding → **mặt người lạ mở được cửa**.

Deploy công khai làm nặng thêm: giả định "chỉ người ở sảnh mới quét được QR" biến mất.

**Ba vấn đề phụ:** người gửi tự chọn `role`; không giới hạn tần suất/captcha (script có thể làm đầy ổ đĩa); chủ căn hộ thật không được thông báo gì.

### 4.2 Luồng khách vãng lai KHÔNG có lỗ hổng này

Mọi endpoint khách bắt buộc admin (`visitors.py:77` vừa tạo vừa trích embedding trong một lượt). Khách đến quầy → admin nhìn thấy người thật → admin tự nhập → chụp tại chỗ → hết hạn tự động. Không có bước tự khai, không có URL công khai.

> **Lỗ hổng chỉ nằm ở luồng tự phục vụ của cư dân, chính vì nó là tự phục vụ.**

### 4.3 Hai neo tin cậy khác nhau — ý đáng viết vào quyển

| | Cư dân / nhân viên | Khách vãng lai |
|---|---|---|
| Neo tin cậy | Danh sách căn hộ ban quản lý có sẵn | **Cư dân bảo lãnh** + admin nhìn tận mắt |
| Ai khởi tạo | Admin tạo lời mời | Admin tạo tại quầy |
| Vòng đời khuôn mặt | Đến khi bị vô hiệu hoá | **Tự hết hiệu lực** theo `valid_until` |

### 4.4 Giải pháp đã chốt: MỨC 2A — đăng ký theo lời mời (chỉ cho cư dân)

```
1. Admin tạo lời mời cho MỘT cư dân cụ thể (họ tên, mã căn hộ, SĐT)
   → hệ thống sinh token ngẫu nhiên, DÙNG MỘT LẦN, hết hạn sau 72 giờ
2. Link kèm token:  /self-service?token=a3f9...   → in QR riêng từng người
3. Cư dân mở link → trang HIỂN THỊ SẴN tên + căn hộ, KHÔNG CHO SỬA
   → chỉ quay mặt theo 5 bước liveness → gửi
4. Token đánh dấu đã dùng
5. Admin duyệt → tạo user + embedding (như hiện tại)
```

Chuyển từ *"ai cũng khai được mình là ai"* sang *"chỉ người được mời mới đăng ký được, danh tính do ban quản lý gán trước"*. Admin lúc duyệt chỉ còn trả lời **một câu**: *"ảnh này có phải người tôi đã mời không?"* — câu này trả lời được.

**Thay đổi code:** bảng mới `enrollment_invitation` (`token_hash`, `full_name`, `user_code`, `role`, `expires_at`, `used_at`, `created_by`) · `POST /enrollment-invitations` (admin) · `GET /enrollment-invitations/{token}` (công khai, trả tên+căn hộ) · sửa `POST /enrollment-requests` bắt buộc token và bỏ các trường tự khai · sửa `SelfServicePage` đọc token, hiển thị chỉ-đọc · thêm giới hạn tần suất. Ước lượng **3–4 giờ**.

**Luồng khách giữ nguyên.** Cơ chế token tổng quát hoá được cho khách (thêm `subject_type`, `host_user_id`, `valid_from/until`) nhưng đó là **tiện lợi, không phải an toàn** → đưa vào Chương 6.

### 4.5 Hệ quả cho quyển

§3.6 đổi vai từ *"Hạn chế: hệ thống không xác thực danh tính tự khai"* (lời thú nhận) thành **"Thiết kế mô hình tin cậy cho luồng tự phục vụ"** (mục có lập luận): phân tích đánh đổi tiện lợi ↔ an toàn, giải thích vì sao chọn lời mời một lần thay vì link chung, và nêu cái vẫn chưa chặn được.

**Điểm vận hành đáng nêu:** tờ giấy in QR **chính là thông tin xác thực** → giao tận tay từng người, không in cả xấp để trên bàn; token hết hạn 72 giờ là để giới hạn thiệt hại nếu thất lạc.

---

## 5. NHỮNG CHỖ KHÔNG ĐƯỢC BÊ NGUYÊN VĂN

Bản mô tả sản phẩm (văn bản marketing "SmartGate") có 12 điểm phải sửa trước khi đưa vào quyển:

| # | Trong bản mô tả | Thực tế | Cách chữa |
|---|---|---|---|
| 1 | "InsightFace (**RetinaFace** + ArcFace)" | Là **SCRFD** `det_10g` | Sửa thành SCRFD. Đây là lợi thế: có số tự đo từ ONNX |
| 2 | "Cosine Similarity Search" trong pgvector | pgvector **lưu trữ**; khớp chạy trên **cache RAM O(n)** | Viết đúng và **giải thích vì sao** (tránh round-trip DB mỗi frame) → thành quyết định thiết kế có lý lẽ |
| 3 | "on-premise, **không phụ thuộc Cloud**" | L3 — MediaPipe tải từ CDN | Self-host wasm + `.task` (10 phút), rồi tuyên bố mới đúng |
| 4 | "WebSocket latency **< 50ms**" | Không có log đo nào | Đo hoặc bỏ số |
| 5 | "3-Guard đảm bảo **không bao giờ** ghi log thừa" | Không chứng minh được "không bao giờ" | Đổi thành phát biểu đo được |
| 6 | "ZKTeco/Hikvision **❌ không có** quản lý khách / self-service" | **Sai thực tế** — cả hai đều có module visitor management | **Rủi ro cao nhất.** Bỏ các ô ❌; đổi trục so sánh sang thứ đo được |
| 7 | "rẻ hơn đối thủ **60–70%**", gói SaaS 500k/2tr | Không có nguồn, và **không chứng minh được ESP32 chạy thì không có quyền so 100k với 5 triệu** | **Bỏ hẳn** — xem §5.1 |
| 8 | "**5.000 chung cư**, 2.000 toà văn phòng" | Chưa có trích dẫn đầy đủ | Nguồn thật + ngày truy cập, hoặc bỏ |
| 9 | "Real Liveness Detection" | Là **challenge–response theo tư thế đầu**; chống ảnh in tĩnh, **không chống video replay** | Ghi đúng tên kỹ thuật + ghi thẳng giới hạn |
| 10 | "được dùng bởi các ngân hàng lớn trong eKYC" | Không kiểm chứng được | Bỏ |
| 11 | Đoạn "ESP32 chưa kiểm thử do hạn chế thiết bị" đặt ở "Giới hạn đề tài" | **Nói thấp hơn thực tế** — đã thử nghiệm vật lý thật 19/08 | Chuyển vào §3.8 dưới dạng "thử nghiệm hiện trường lần 1 và bài học". **Không định vị ESP32 là "sản phẩm phần cứng của đề tài"** (dính điều khoản vỏ hộp/độ bền) |
| 12 | Tên đề tài nói "trường học, doanh nghiệp, toà nhà" nhưng đoạn phạm vi thu hẹp về chung cư | Không mâu thuẫn nếu đặt đúng chỗ | **Không đổi tên đề tài**; đoạn thu hẹp dùng đúng vai trò: thu hẹp **phạm vi thử nghiệm**, đặt ở mục "Đối tượng và phạm vi" trong Mở đầu |

**Hai điểm phải xử lý chủ động thêm:**

- **Hai mô hình khác nhau giữa sản phẩm và nghiên cứu.** Sản phẩm chạy ArcFace `w600k_r50` (ONNX); phần nghiên cứu chưng cất dùng teacher **AdaFace IR-50 MS1MV2** (vì cần checkpoint PyTorch mới cắt/ghép lớp được). Phải có một đoạn giải thích, nếu không sẽ bị đọc thành lỗi nhất quán.
- **FPS.** Dùng đúng cặp số có log: **22,4 trung bình steady-state / 35,6 đỉnh** (`data/logs/fps_bcdk2.txt`, `fps_bcdk2_run2.txt`), kèm điều kiện đo.

### 5.1 Viết lại Chương 5 — bỏ so sánh giá, thay bằng gì

Lập luận: **không chứng minh được ESP32 chạy thì không có quyền so 100k với 5 triệu** — so sánh giá ngầm khẳng định hai bên làm được việc như nhau.

| Bỏ | Thay bằng |
|---|---|
| Gói SaaS 500k/2tr/tháng | **Chi phí linh kiện thực tế của bản dựng** — dữ kiện về sản phẩm của mình, không phải tuyên bố cạnh tranh |
| "Rẻ hơn 60–70%" | **Phân tích điều kiện cần để thương mại hoá**: độ tin cậy phần cứng, chống giả mạo, kiểm thử quy mô lớn, hỗ trợ vận hành, tuân thủ pháp lý |
| Bảng ❌ so ZKTeco/Hikvision | **Định vị theo trục không phải giá**: dữ liệu sinh trắc lưu tại chỗ (Nghị định 13/2023/NĐ-CP — tự đọc lại điều khoản cụ thể trước khi trích), tuỳ biến nghiệp vụ, tích hợp sẵn luồng khách + tự đăng ký |
| "5.000 chung cư…" | Mô tả định tính, hoặc nguồn thật có ngày truy cập |

Đổi tên chương thành **"Kết quả đầu ra và đánh giá tiềm năng thương mại hoá"**. Bản này mạnh hơn về mặt học thuật: nói *"đây là chi phí thật và 5 điều kiện chúng tôi chưa đáp ứng được"* chín chắn hơn *"rẻ hơn 60%"* không dẫn nguồn.

---

## 6. CÁC QUYẾT ĐỊNH ĐÃ CHỐT

| Hạng mục | Quyết định |
|---|---|
| **Cấu trúc** | 6 chương, **44 trang** (xem §7) |
| **Đăng ký cư dân** | **Mức 2A** — lời mời token dùng một lần, hết hạn 72h. §3.6 viết thành "thiết kế mô hình tin cậy" |
| **Đăng ký khách** | **Giữ nguyên** luồng admin tại quầy. Bắt buộc `host_user_id` (sửa L4). Lời mời cho khách → Chương 6 |
| **QR** | Sinh **trong web** bằng `qrcode.react` (frontend-only), nút In → `window.print()` → trình duyệt tự xuất PDF. Không cần thư viện PDF phía server. ~45 phút |
| **Telegram** | **Chỉ gửi văn bản** (tên, thời gian, cổng); ảnh gửi link về hệ thống nội bộ cần đăng nhập. Viết như đã làm |
| **Deploy** | **Phương án A**: FE trên **Vercel** · BE + mô hình **chạy tại chỗ**, mở ra ngoài bằng tunnel (`cloudflared`/`ngrok`) · DB tại chỗ hoặc Neon. Chỗ nối đã có sẵn: `client.ts:10` đọc `VITE_API_BASE_URL` — chỉ là một biến môi trường |
| **Chống giả mạo** | **Ba tầng**, xem §8 |
| **ESP32** | Mức **"Hiện thực một phần"**. §3.8 kể thử nghiệm hiện trường lần 1 + bài học |
| **Gamma (L1)** | Viết chuỗi tiền xử lý như đã hoạt động đúng, **không kèm ảnh minh hoạ trước/sau** |
| **Múi giờ (L2)** | Không nhắc trong quyển; sửa code sau khi nộp, trước demo |
| **Gallery 20 danh tính** | **Để nguyên**, không chạy lại. Đặt câu giới hạn **ngay cạnh** con số FAR |
| **Tên sản phẩm** | Giữ **SmartGate**, giới thiệu một lần ở Mở đầu; bìa vẫn là tên đề tài chính thức |
| **Ảnh chụp** | 3 tấm (đã bỏ cặp ảnh ESP32 raw/enhanced) |

### 6.1 Thang trạng thái dùng trong Bảng 3.3

| Mức | Nghĩa |
|---|---|
| **Hoàn thành** | Đã hiện thực và đã chạy đúng end-to-end |
| **Hiện thực một phần** | Code có, chạy được một phần, còn hạn chế đã biết |
| **Thiết kế, chưa hiện thực** | Đã đặc tả giao diện/luồng, chưa viết code |
| **Ngoài phạm vi TTTN** | Chuyển sang Chương 6 |

### 6.2 Ba lớp tách bạch — nguyên tắc trình bày phần chưa làm xong

1. **Kiến trúc mục tiêu (Chương 2)** — được phép vẽ **đủ cả** ESP32, Telegram. Thiết kế có quyền đi trước hiện thực. Chỉ cần một câu: *"Chương 3 trình bày mức độ hiện thực của từng thành phần."*
2. **Bảng trạng thái hiện thực (Bảng 3.3)** — dùng thang 4 mức ở §6.1.
3. **Phạm vi nghiệm thu (§5.2)** — nói thẳng kịch bản demo chạy trên kênh nào.

---

## 7. CẤU TRÚC QUYỂN — 6 CHƯƠNG, 44 TRANG

```
MỞ ĐẦU ......................................................... 2 tr
CHƯƠNG 1  TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT ......................... 5 tr
CHƯƠNG 2  PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG ....................... 6 tr
CHƯƠNG 3  XÂY DỰNG HỆ THỐNG ................................... 10 tr
CHƯƠNG 4  HOÀN THIỆN MÔ HÌNH NHẬN DẠNG ......................... 8 tr
CHƯƠNG 5  KẾT QUẢ ĐẦU RA VÀ ĐÁNH GIÁ TIỀM NĂNG THƯƠNG MẠI HOÁ .. 6 tr
CHƯƠNG 6  ĐỊNH HƯỚNG MỞ RỘNG CHO ĐỒ ÁN TỐT NGHIỆP ............. 3 tr
KẾT LUẬN VÀ KIẾN NGHỊ .......................................... 2 tr
TÀI LIỆU THAM KHẢO + PHỤ LỤC ................................... 2 tr
                                                        ───────────
                                                             44 tr
```

### MỞ ĐẦU (2 tr)
1. Lý do chọn đề tài · 2. Mục đích nghiên cứu · 3. **Tình hình nghiên cứu** (nguồn: `docs/16`) · 4. Đối tượng và phạm vi ← **chèn đoạn thu hẹp về toà nhà/chung cư ở đây** · 5. Phương pháp nghiên cứu · 6. Kết cấu báo cáo. Giới thiệu tên gọi tắt SmartGate.

### CHƯƠNG 1 — TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT (5 tr) · nguồn: `docs/10`, `docs/12` §5.3
- 1.1 Bài toán kiểm soát ra vào · hai kiểu sai và mức nghiêm trọng khác nhau (`docs/17` §A.1)
- 1.2 Pipeline 4 bước detect → align → embed → match
- 1.3 SCRFD: Sample/Computation Redistribution · head 3 stride × 3 nhánh × 2 anchor · **nhánh 5 landmark quyết định chất lượng align**
- 1.4 ArcFace: công thức `s·cos(θ_y+m)` · vì sao margin đặt trên góc · IResNet-50 → 512-d
- 1.5 Trục tiến hoá hàm loss (FaceNet 2015 → ArcFace 2019 → AdaFace 2022) và vị trí đề tài
- 1.6 Liveness và chống giả mạo: phân loại hướng tiếp cận, vì sao chọn challenge–response ở đăng ký và silent anti-spoofing ở nhận dạng

### CHƯƠNG 2 — PHÂN TÍCH VÀ THIẾT KẾ (6 tr) · nguồn: `docs/01`–`docs/07`
- 2.1 Yêu cầu chức năng / phi chức năng
- 2.2 Tác nhân và use case *(thêm: Khách vãng lai, Người tự đăng ký)*
- 2.3 Kiến trúc tổng thể ← sơ đồ, **đã sửa RetinaFace → SCRFD**
- 2.4 Thiết kế CSDL — ER + bảng mới `visitor`, `enrollment_request`, `enrollment_invitation`
- 2.5 Thiết kế REST API và kênh WebSocket
- 2.6 **Ba quyết định thiết kế đáng giải trình**: (a) pgvector lưu trữ nhưng khớp trên cache RAM, (b) hợp đồng JSON cho ESP32, (c) **lõi nhận dạng độc lập với nguồn ảnh** — thay nguồn không phải sửa lõi (đây là lý do kênh webcam thay được ESP32; là luận điểm kiến trúc, không phải chống chế)

### CHƯƠNG 3 — XÂY DỰNG HỆ THỐNG (10 tr)
- 3.1 Môi trường và công cụ
- 3.2 Lõi nhận dạng + cache embedding
- 3.3 Ba lớp chống nhiễu
- **3.4 Chống giả mạo** ← mục mới, ~1 tr, xem §8
- 3.5 Xác thực, phân quyền, quản lý người dùng, enrollment
- 3.6 **Đăng ký tự phục vụ: state machine eKYC 5 bước + liveness MediaPipe + cơ chế lời mời** ← mục kỹ thuật đáng viết kỹ nhất; có công thức trích yaw/pitch/roll từ ma trận biến đổi; kết thúc bằng "Thiết kế mô hình tin cậy" (§4.5)
- 3.7 **Quản lý khách vãng lai**
- 3.8 **Tích hợp phần cứng ESP32-CAM**: firmware · endpoint `/upload` · chuỗi tiền xử lý 4 bước · Demo Mode · **thử nghiệm hiện trường lần 1 và bài học** (không kèm ảnh)
- 3.9 Dashboard thời gian thực, thống kê, xuất Excel
- 3.10 **Kênh thông báo Telegram** (chỉ văn bản + lập luận về dữ liệu sinh trắc)
- 3.11 Triển khai
- 3.12 Kiểm thử ← **dùng làm điểm mạnh**: ghi rõ 29 hàm test và phạm vi phủ
- **Bảng 3.3 Trạng thái hiện thực từng hạng mục** (thang 4 mức)

### CHƯƠNG 4 — HOÀN THIỆN MÔ HÌNH NHẬN DẠNG (8 tr) · nén ~8:1 từ `docs/12`, `14`, `15`, `16`
- 4.1 Vì sao phải hoàn thiện mô hình *(lập luận của nhóm, không ghi ngày/nhận xét)*
- 4.2 Phương pháp: 7 nguyên tắc tự đặt — nén còn **nửa trang**
- 4.3 Hạ tầng đo và bộ dữ liệu LFW + 3 mức suy giảm
- 4.4 **Chẩn đoán: mô hình sai ở đâu, sai vì sao** — mặt nhỏ là chế độ hỏng chủ đạo
- 4.5 **Can thiệp cấu trúc** — bảng 12 biến thể + hình Pareto
- 4.6 **Bốn phát hiện chính**
- 4.7 **Quên do chưng cất** — E0 mất 15,3 pp mà không đổi kiến trúc; E0_aug/ext hồi phục
- 4.8 Kết quả âm giữ nguyên (E7/E7b, E8, AdaFace thua ArcFace và **vì sao**)
- 4.9 Kiểm định thống kê — bootstrap CI + **2 điều chỉnh bắt buộc**
- **4.10 🔑 Cấu hình mô hình chốt cho sản phẩm** ← **mục quan trọng nhất chương này**
- 4.11 Hạn chế của phần nghiên cứu

> **Cắt khỏi Chương 4** (giữ ở `docs/14`, `docs/15` làm tài liệu ôn phản biện): chi tiết D4/D5, chi tiết E6-D1/E7-D1 — chỉ giữ kết luận 2–3 câu.

### CHƯƠNG 5 — KẾT QUẢ ĐẦU RA VÀ ĐÁNH GIÁ TIỀM NĂNG THƯƠNG MẠI HOÁ (6 tr)
- 5.1 Kết quả đầu ra: sản phẩm phần mềm · kết quả nghiên cứu · bộ tài liệu
- 5.2 Đánh giá hiệu năng vận hành (FPS **có log**) + **phạm vi nghiệm thu**
- 5.3 Định vị sản phẩm và ngữ cảnh triển khai
- 5.4 So sánh với giải pháp thương mại — **trục không phải giá**, có nguồn
- 5.5 Chi phí linh kiện thực tế của bản dựng
- 5.6 **Tuân thủ pháp lý về dữ liệu sinh trắc học**
- 5.7 **Điều kiện cần để thương mại hoá** — những gì còn thiếu

### CHƯƠNG 6 — ĐỊNH HƯỚNG MỞ RỘNG CHO ĐATN (3 tr)
- 6.1 Nguyên tắc phân định phạm vi TTTN / ĐATN
- 6.2 **Ưu tiên 1 — Hoàn thiện tích hợp phần cứng ESP32-CAM** *(lưu ý: "camera HIC" trong ghi chú GVHD = ESP32-CAM / phần tương tác phần cứng, **không phải** Hikvision)*
- 6.3 **Ưu tiên 2 — Ứng dụng di động cho cư dân**
- 6.4 Ưu tiên 3 — Chống giả mạo chuyên biệt + cơ chế lời mời cho khách + ràng buộc danh tính mức 3 (OTP, nhập danh bạ cư dân, nhật ký kiểm toán)
- 6.5 Đào sâu mô hình: 3 luận điểm ứng viên + mở rộng AgeDB-30/CFP-FP + bài báo hội nghị
- 6.6 Vận hành production: Docker full-stack, HTTPS/Nginx, multi-tenant, màn OLED
- 6.7 Lộ trình dự kiến

### KẾT LUẬN VÀ KIẾN NGHỊ (2 tr)

---

## 8. CHỐNG GIẢ MẠO — KẾ HOẠCH ĐÃ CHỐT (2 ngày code)

### 8.1 Ba tầng, viết trong §3.4

| Tầng | Nội dung | Trạng thái |
|---|---|---|
| 1 | Liveness challenge–response 5 bước ở **khâu đăng ký** (MediaPipe, tư thế đầu) | Đã có thật |
| 2 | **Silent anti-spoofing ở khâu nhận dạng** (đường webcam/WS) | Sẽ làm — 2 ngày |
| 3 | Camera hồng ngoại/độ sâu, mô hình chuyên biệt hơn | Chương 6 |

Kèm đoạn giải thích **vì sao liveness mạnh nằm ở khâu đăng ký chứ không phải khâu cổng**: lúc đăng ký người dùng hợp tác và ngồi trước trình duyệt có đủ cảm biến; ở cổng người đi qua không hợp tác, không dừng lại làm theo hướng dẫn được. Đây là lập luận kiến trúc, biến khoảng trống thành quyết định.

### 8.2 Kỹ thuật

Dùng họ **MiniFASNet** (bộ `Silent-Face-Anti-Spoofing`): mô hình ~2 MB, đầu vào 80×80, đầu ra 3 lớp (thật / giả-in-ảnh / giả-màn-hình), vài ms trên GPU. **Ưu tiên bản ONNX** để cắm thẳng vào `onnxruntime-gpu` đang dùng, không phải kéo torch vào backend. Bbox đã có sẵn từ SCRFD.

**Chỗ dễ vấp nhất — biết trước tiết kiệm nửa ngày:** MiniFASNet cần crop **mở rộng ra ngoài bbox** theo tỉ lệ cố định, **không** phải crop chuẩn như ArcFace — vì tín hiệu giả mạo nằm ở **viền**: mép tờ giấy, khung màn hình, phản chiếu, moiré. Cắt sát mặt là xoá mất chính tín hiệu cần tìm, mô hình cho kết quả gần như ngẫu nhiên mà **không báo lỗi gì**. Dành nửa ngày đầu chỉ để dựng đúng khâu tiền xử lý và kiểm tra bằng mắt vài chục crop.

**Chế độ hỏng đáng lo — không phải "ảnh giả lọt qua" mà là "người thật bị từ chối"** trong điều kiện ánh sáng phòng demo (nhạy miền dữ liệu). **Bắt buộc thử trong đúng phòng, đúng ánh sáng, đúng laptop sẽ dùng demo.**

**Chỉ chạy trên đường webcam/WS** — ESP32 hiện gửi một ảnh tĩnh mỗi lượt POST. Phải ghi rõ giới hạn này.

### 8.3 Thêm 1 giờ để thành nội dung học thuật thay vì "cài thư viện"

Cả đồ án giữ chuẩn *"không có số thì không báo cáo"* và *"mọi thí nghiệm đều có đối chứng"*. Nếu §3.4 không có con số nào thì đó là chương duy nhất phá chuẩn của chính nhóm.

```
Tự thu 4 nhóm mẫu, mỗi nhóm ~30 ảnh, dùng chính laptop sẽ demo:
  (1) người thật, ánh sáng bình thường      → kỳ vọng: chấp nhận
  (2) người thật, ánh sáng yếu               → DÒNG ĐỐI CHỨNG cho FRR
  (3) ảnh in ra giấy giơ trước camera        → kỳ vọng: từ chối
  (4) ảnh trên màn hình điện thoại           → kỳ vọng: từ chối
→ Bảng 4 dòng: tỉ lệ chấp nhận / từ chối từng nhóm
```

Nhóm (2) là dòng đối chứng — bắt đúng chế độ hỏng nguy hiểm ở §8.2. Thu 120 ảnh mất chưa tới 1 giờ.

### 8.4 Thứ tự viết

Viết được ngay: Chương 1, 2, 4, 5, 6 và phần lớn Chương 3.
**Để sau 2 ngày code: chỉ §3.4**, vì mục đó cần bảng số thật → dựng sẵn ô trống đánh dấu rõ.

---

## 9. DANH MỤC HÌNH VÀ BẢNG

### 9.1 Hình (13 hình, trong đó 3 ảnh chụp màn hình)

| Nội dung | Loại | Chương |
|---|---|---|
| Pipeline nhận dạng 4 bước | Sơ đồ vẽ | 1 |
| Cấu trúc head SCRFD: 3 stride × 3 nhánh × 2 anchor | Sơ đồ vẽ | 1 |
| Minh hoạ margin trên góc của ArcFace | Sơ đồ vẽ | 1 |
| Kiến trúc tổng thể hệ thống | Sơ đồ vẽ | 2 |
| Use case tổng quát | PlantUML | 2 |
| Sơ đồ tuần tự: luồng ra/vào và ghi log | PlantUML | 2 |
| ER Diagram | PlantUML | 2 |
| **Dashboard + luồng nhận diện thời gian thực** | **Ảnh chụp** | 3 |
| **Trang tự đăng ký: state machine eKYC 5 bước** (ghép 3 khung) | **Ảnh chụp** | 3 |
| **Hàng đợi phê duyệt + quản lý khách vãng lai** (ghép 2 nửa) | **Ảnh chụp** | 3 |
| Heatmap năng lượng lớp FC 7×7 | Đã có sẵn | 4 |
| Phân kỳ activation theo tầng (`small24` vs `blur13`) | Đã có sẵn | 4 |
| Pareto: F1 mixed_hard ↔ params/latency | Đã có sẵn | 4 |

**Hướng dẫn chụp** — cửa sổ trình duyệt ~1400px, không chụp cả màn hình:

- **Dashboard**: đang bật giám sát, có khung video + **bounding box trên mặt**, panel sự kiện realtime có vài dòng log, hai thẻ thống kê và biểu đồ theo giờ.
- **Tự đăng ký**: ghép 3 khung nằm ngang — "Nhìn thẳng" → "Quay trái" → hoàn tất. Thấy rõ chỉ dẫn + vòng tiến trình.
- **Duyệt + khách**: nửa trên hàng đợi có ≥1 yêu cầu PENDING kèm thumbnail; nửa dưới có 1–2 khách còn hạn và 1 khách hết hạn.
- Dự phòng: màn Nhật ký ra vào có dữ liệu và bộ lọc.

### 9.2 Bảng (10 bảng)

| Nội dung | Nguồn |
|---|---|
| Trục tiến hoá hàm loss | `docs/12` §5.3 |
| Yêu cầu chức năng / phi chức năng | `docs/01` |
| Các bảng CSDL và vai trò | `docs/06` |
| Môi trường và công cụ phát triển | BCĐK2 |
| Ba lớp chống nhiễu | `docs/12` |
| **Trạng thái hiện thực từng hạng mục** (thang 4 mức) | mới |
| **Kết quả đo chống giả mạo, 4 nhóm mẫu** | mới, sau 2 ngày code |
| So sánh 3 mô hình embed ở 2 điều kiện | `docs/12` §5.3 |
| 12 biến thể kiến trúc | `docs/15` §1 + §14.3 |
| So sánh với giải pháp thương mại (trục không phải giá) | mới |

**Không đưa vào:** code listing dài (tối đa 1–2 tr ở Phụ lục), ảnh chụp form CRUD thông thường, ảnh Swagger UI.

---

## 10. SỐ LIỆU CHÍNH ĐỂ ĐIỀN VÀO QUYỂN

### 10.1 Kiến trúc (tự đo, `data/logs/model_anatomy.txt`)
- SCRFD `det_10g`: **4,23 triệu tham số**, **16,1 MB**, **26,68 GFLOPs** @640×640 (≈10,006 GMACs theo quy ước paper → khớp tên "10GF"), **9 output tensor** = 3 stride {8,16,32} × 3 nhánh {cls, bbox, kps}, 2 anchor/vị trí, nhánh kps 10 kênh = 5 điểm × 2 toạ độ.
- Kích thước file mô hình: `det_10g.onnx` 16,9 MB · `w600k_r50.onnx` 174,4 MB · gói `buffalo_l` 326 MB.

### 10.2 Hiệu năng
- FPS: **22,4 trung bình steady-state / 35,6 đỉnh** (`data/logs/fps_bcdk2*.txt`).
- Kiểm thử: **29 hàm test** (access_control 12, matching_improvements 16, health 1).

### 10.3 Nhận dạng (`docs/12`)
- Ngưỡng chốt **0,35**; FAR **0,0000** trên gallery **20 danh tính** *(kèm câu giới hạn)*.
- ArcFace F1 **0,9975** (sạch) / **0,8996** (suy giảm nặng) · AdaFace **0,9975** / **0,8434** · FaceNet **0,9778** / **0,6106**.
- Ablation align: bỏ similarity transform 5 điểm → cách biệt intra/inter **tụt 10,47 pp**; đổi hẳn detector chỉ lệch **0,96 pp** → *"cách align quan trọng hơn chọn detector khoảng một bậc độ lớn"*.
- Chế độ hỏng: recall **0,5267** khi mặt còn 24 px vs **0,9943** khi nhoè mạnh → **mặt nhỏ là kẻ thù số một, không phải nhoè**.
- B1 (gộp embedding đa khung theo chất lượng): FRR **0,0484 → 0,0214**; thêm trọng số chất lượng còn **0,0089** ở điều kiện nặng. r(norm, similarity) = **+0,42** (suy giảm) vs **+0,12** (sạch).
- **Mọi lỗi đều là bỏ sót; FAR = 0,0000 và nhận sai danh tính = 0,0000 ở mọi cấu hình.**

### 10.4 Nghiên cứu kiến trúc (`docs/15`)
- **E0 (đối chứng, cùng kiến trúc teacher)**: F1 mixed_hard **0,8434 → 0,6900** = **mất 15,3 pp** mà **không đổi một lớp kiến trúc nào** → mọi Δ chỉ có nghĩa **so với E0**, không so teacher gốc.
- E3 (stage3 14→8 block, −16,3% params): **−7,61 pp** — tốt nhất nhóm BỚT.
- E4 (IR-26, −38,8%): −13,81 pp · E2 (GDC, −28,8%): −16,05 pp · E5: −20,34 pp · E1 (GAP): −26,70 pp.
- **Cắt độ sâu hiệu quả hơn cắt lớp FC** ở cùng mức tiết kiệm — đi ngược trực giác.
- E6 (SE gate): **+2,25 pp** so E0 — biến thể duy nhất tốt hơn đối chứng, đánh đổi **+23% latency**.
- E0_aug: hồi phục lên **0,7655**; E0_aug_ext: **0,7916** (còn cách teacher 5,18 pp).
- final_loss lúc train dự đoán độ bền: Spearman **ρ = 0,983** trên 9 điểm.
- **Hai điều chỉnh bắt buộc khi viết:** cặp **E4 vs E2 KHÔNG có ý nghĩa thống kê** (CI phủ 0) → xếp hạng đúng là **E3 > {E4 ≈ E2} > E5 > E1**, không phải chuỗi chặt; cải thiện **E6 chỉ SÁT NGƯỠNG ý nghĩa (p ≈ 0,045)**.

### 10.5 §4.10 — Cấu hình chốt cho sản phẩm (phải viết chủ động)

Sản phẩm chạy **SCRFD det_10g + ArcFace w600k R50, ngưỡng 0,35, có B1 gộp embedding đa khung**. Các biến thể E0–E8 là **kết quả nghiên cứu, không đưa vào production** — vì riêng quy trình chưng cất đã mất 15,3 pp so với teacher nên không biến thể nào đáng thay.

Nếu không có mục này, phản biện sẽ hỏi: *"nghiên cứu 12 biến thể, vậy sản phẩm chạy biến thể nào?"*

---

## 11. RỦI RO PHẢN BIỆN — xếp hạng sau khi làm §8

### 🔴 Cao
1. **ESP32 không nhận được mặt nào.** Tên đề tài là kiểm soát ra vào mà mắt xích ở cổng chưa chạy. Xử lý: lõi độc lập nguồn ảnh (§2.6c) + thử nghiệm hiện trường tái hiện đúng chẩn đoán phòng thí nghiệm. **Vẫn là điểm yếu, không xoá được bằng câu chữ.**
2. **FAR = 0,0000 trên gallery 20 người** — quá đẹp, sẽ bị nghi. Đặt câu giới hạn ngay cạnh số.

### 🟡 Trung bình
3. **Nghiên cứu 12 biến thể nhưng sản phẩm không dùng cái nào** → §4.10 phải viết chủ động.
4. **Sản phẩm ArcFace, nghiên cứu teacher AdaFace** → cần đoạn giải thích.
5. **Chương 5 dữ kiện thị trường** → đã xử lý bằng §5.1.
6. **Kết luận dựa trên suy giảm tổng hợp từ LFW**, không phải ảnh camera thật → giữ nguyên phần tự nêu.

### 🟢 Thấp
7. Ngưỡng 0,35 chọn trên chính tập báo cáo (+2,16 pp là **giới hạn trên lạc quan**) — chỉ nêu.
8. Không đo được độ trôi theo thời gian — chỉ nêu.
9. Chống giả mạo chưa kiểm chứng trên đường ESP32 — nêu rõ.

> Sau khi làm §8, rủi ro *"không có chống giả mạo ở cổng"* — vốn là thứ **dễ bị thử tại chỗ nhất trong cả quyển** (giơ điện thoại có ảnh, 5 giây) — tụt từ hạng 1 xuống hạng 9. Đây là thay đổi lớn nhất mà 2 ngày công mang lại.

---

## 12. BẢNG KẾ HOẠCH THỰC HIỆN CÔNG VIỆC NHÓM

Trang bắt buộc theo quy chế. Mẫu: `TT | Nội dung | Người thực hiện | Thời gian thực hiện | Mức độ hoàn thành`

| Nhóm việc | TT | Nội dung | Người thực hiện |
|---|---|---|---|
| **1. Phân tích & thiết kế hệ thống** | 1 | Khảo sát, phân tích yêu cầu, viết đặc tả use case | Nguyễn Minh Hy |
| | 2 | Thiết kế CSDL và lược đồ quan hệ | Nguyễn Minh Hy |
| | 3 | Thiết kế REST API và kênh WebSocket | Nguyễn Minh Hy |
| **2. Lõi nhận dạng khuôn mặt** | 4 | Cài đặt lõi nhận dạng (detect → align → embed → match) | Nguyễn Quốc An |
| | 5 | Xây dựng cơ chế cache embedding và so khớp | Nguyễn Quốc An |
| | 6 | Cài đặt ba lớp chống nhiễu | Nguyễn Quốc An |
| **3. Backend & quản lý người dùng** | 7 | Xác thực JWT, phân quyền RBAC, quản lý người dùng | Trần Quốc Huy |
| | 8 | Chức năng đăng ký khuôn mặt và quản lý ảnh | Nguyễn Quốc An |
| | 9 | Quản lý khách vãng lai (CRUD + hiệu lực thời gian) | Trần Quốc Huy |
| | 10 | Hàng đợi phê duyệt và tự động tạo người dùng | Trần Quốc Huy |
| **4. Giao diện & giám sát** | 11 | Trang tự đăng ký và liveness trên trình duyệt | Trần Quốc Huy |
| | 12 | Dashboard thời gian thực, thống kê, biểu đồ | Trần Quốc Huy |
| | 13 | Nhật ký ra vào, bộ lọc, xuất Excel | Trần Quốc Huy |
| **5. Phần cứng, tích hợp & triển khai** | 14 | Firmware ESP32-CAM và endpoint tích hợp phần cứng | Nguyễn Minh Hy |
| | 15 | Kênh thông báo Telegram | Nguyễn Minh Hy |
| | 16 | Triển khai và cấu hình môi trường | Nguyễn Minh Hy |
| **6. Nghiên cứu & thực nghiệm mô hình** | 17 | Phân tích kiến trúc mô hình (SCRFD, ArcFace) | Nguyễn Quốc An |
| | 18 | Xây dựng hạ tầng đo và bộ dữ liệu thực nghiệm | Nguyễn Quốc An |
| | 19 | Thí nghiệm chẩn đoán chế độ hỏng của mô hình | Nguyễn Quốc An |
| | 20 | Thí nghiệm can thiệp cấu trúc và kiểm định thống kê | Nguyễn Quốc An |
| **7. Kiểm thử & báo cáo** | 21 | Kiểm thử hệ thống | Trần Quốc Huy |
| | 22 | Tổng hợp và biên soạn báo cáo | Nguyễn Minh Hy |

---

## 13. CHECKLIST CODE PHẢI ĐÚNG TRƯỚC BUỔI DEMO

Những gì quyển ghi là đã làm nhưng code chưa xong. Tổng ~3 ngày công.

| | Việc | Ước lượng | Rủi ro |
|---|---|---|---|
| 1 | **Chống giả mạo + bảng đo 4 nhóm** (§8) | 2 ngày | Trung bình — chế độ hỏng là "người thật bị từ chối" |
| 2 | **Lời mời token cho cư dân (mức 2A)** (§4.4) | 3–4 giờ | Thấp |
| 3 | **Sinh QR trong web + in ra PDF** | 45 phút | Thấp |
| 4 | **Thông báo Telegram (chỉ văn bản)** | 1–2 giờ | Thấp |
| 5 | **Deploy phương án A** | 1–2 giờ | Thấp |
| 6 | Self-host model MediaPipe (L3) | 10 phút | Thấp |
| 7 | Sửa gamma (L1) — `gamma=0.5` → `2.0` | 2 phút | Thấp |
| 8 | Bắt buộc `host_user_id` + kiểm tra host còn `is_active` (L4) | 5 phút | Thấp |
| 9 | Sửa múi giờ (L2) | 30 phút | Thấp — nhưng **nhìn thấy trên màn hình lúc demo** |

**Việc còn treo từ trước, chưa làm:** chạy demo end-to-end thật ≥30 phút, quay video dự phòng, đổi mật khẩu `super_admin`, đo lại và lưu log hiệu năng. `data/logs/` chưa có file mới nào từ 30/07.

---

## 14. GHI CHÚ VỀ DEPLOY (phương án A)

**Vì sao không đẩy backend lên Render free** — bốn rào cản:

1. **Bộ nhớ**: phải nạp ~191 MB trọng số (`det_10g` 16,9 + `w600k_r50` 174,4); gói `buffalo_l` tải nguyên khối là 326 MB. Gói miễn phí 512 MB RAM → gần như không còn chỗ cho bộ đệm suy luận.
2. **CPU**: SCRFD tốn **26,68 GFLOPs mỗi khung hình** @640×640 (số tự đo). Trên CPU dùng chung bị bóp, một khung hình mất nhiều giây → dashboard thời gian thực không chạy nổi.
3. **Ổ đĩa tạm**: `config.py:22` đặt `media_root = "../data"`; gói miễn phí không có đĩa lưu bền → ảnh đăng ký ghi lúc gửi, đọc lúc duyệt, deploy lại giữa hai bước là **mất ảnh**.
4. **Ngủ đông** → cold start nạp lại 191 MB mô hình giữa buổi demo.

Ngoài ra `environment.yml` khai `onnxruntime-gpu` + `torch 2.6.0+cu124` + `ultralytics` — đem nguyên lên vừa vô dụng vừa nặng vài GB.

**DB trên Neon/Supabase thì được**: `db/init/001_schema.sql:5` có `CREATE EXTENSION IF NOT EXISTS vector` và dòng 97 dùng `VECTOR(512)`; cả hai nhà cung cấp đều hỗ trợ pgvector.

**Cách kể trong quyển:** *"giao diện triển khai trên nền tảng hosting công khai, backend và mô hình chạy tại chỗ (on-premise)"* — **củng cố** đúng luận điểm dữ liệu sinh trắc không rời hạ tầng nội bộ ở Chương 5, thay vì mâu thuẫn với nó.

---

## 15. VIỆC ĐẦU TIÊN CỦA SESSION MỚI

1. Đọc file này từ đầu tới cuối.
2. Đối chiếu nhanh §3 với code hiện tại (có thể đã sửa vài lỗi ở §13).
3. Dựng dàn ý chi tiết tới mục cấp 3 cho từng chương theo §7, hoặc viết thẳng nội dung nếu đã đủ rõ.
4. Thứ tự viết theo §8.4: Chương 1, 2, 4, 5, 6 và phần lớn Chương 3 trước; để §3.4 lại sau cùng.
