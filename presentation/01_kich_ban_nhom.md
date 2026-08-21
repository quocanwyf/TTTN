# KỊCH BẢN TRÌNH BÀY NHÓM — Tổng quan đồ án
**Đối tượng:** Trần Quốc Huy, Nguyễn Minh Hy (chưa nắm chi tiết kỹ thuật)
**Thời lượng:** ~35-40 phút trình bày + 5-10 phút hỏi đáp/phân công
**Mục tiêu buổi họp:** để 2 bạn hiểu đủ sâu về đề tài, kiến trúc, tiến độ, và biết chính xác **mình cần làm gì** (thu thập dữ liệu, viết quyển, hành chính) từ giờ đến 08/08.

> Ghi chú: script này là bản nói đầy đủ. Bản slide đi kèm (`team_slides.pptx`) chỉ có ý chính — dùng script này để luyện nói hoặc đọc trực tiếp nếu cần.

---

## PHẦN 0 — MỞ ĐẦU (2 phút)

"Chào 2 đứa. Hôm nay mình muốn trình bày lại toàn bộ đồ án thực tập tốt nghiệp mình đang làm — đề tài, vì sao làm vậy, kiến trúc kỹ thuật, hiện đã làm tới đâu, và quan trọng nhất: **2 đứa cần làm gì** để tụi mình cùng kịp deadline. Tài liệu chi tiết (7 file docs kỹ thuật) mình để trong repo, hôm nay chỉ nói phần cốt lõi để nắm bức tranh chung."

Thông tin hành chính nhắc nhanh:
- Nhóm E23, GVHD thầy Nguyễn Minh Tuấn
- 3 thành viên: Nguyễn Quốc An (N22DCCN002), Trần Quốc Huy (N22DCAT026), Nguyễn Minh Hy (N22DCAT028)
- Thực tập 29/06 – 08/08/2026, nộp quyển 10-11/08

---

## PHẦN 1 — ĐỀ TÀI LÀ GÌ, VÌ SAO LÀM (5 phút)

**Tên đề tài:** Hệ thống Điểm danh & Kiểm soát ra vào bằng Nhận dạng khuôn mặt

**Đặt vấn đề (nói bằng ví dụ thực tế, dễ hình dung):**
- Điểm danh thủ công (ký tên, quẹt thẻ) → tốn thời gian, dễ gian lận ("điểm danh hộ" — ký giùm bạn vắng mặt).
- Kiểm soát ra vào bằng thẻ/vân tay → vẫn có thể mượn thẻ nhau, không tự nhiên.
- Face recognition giải quyết cả 2: không thể "làm hộ", không cần thao tác gì (chỉ cần đi ngang camera).

**3 mục tiêu của đồ án (nói rõ để 2 bạn hiểu đây không chỉ là "làm cho có"):**
1. **Business goal:** tự động hóa điểm danh/kiểm soát ra-vào, có lịch sử tra cứu/thống kê.
2. **Technical goal:** xây dựng đúng 1 pipeline AI thị giác máy tính hoàn chỉnh (detect → align → embed → match) chạy real-time.
3. **Academic goal (quan trọng với điểm số):** đây là đồ án tốt nghiệp nên hội đồng sẽ đánh giá **chiều sâu học thuật** — không chỉ "chạy được" mà phải **so sánh định lượng** giữa các model (SCRFD vs YOLOv11n-face, ArcFace vs FaceNet), có số liệu Accuracy/Precision/Recall/F1/FAR đàng hoàng.

**Phạm vi — làm gì / KHÔNG làm gì (rất quan trọng, tránh 2 bạn hiểu lầm rồi đề xuất thêm việc ngoài phạm vi):**
| Có làm | KHÔNG làm (đã chốt, có lý do) |
|---|---|
| 1 webcam, nhận diện real-time | Đa camera, IP camera/RTSP |
| Web dashboard quản lý | Tích hợp khóa cửa vật lý |
| So sánh 2 cặp model | Liveness detection (chống giả mạo ảnh) — chỉ nêu hướng phát triển |
| Train/fine-tune trên Colab, serve local | Train from-scratch |
| 10-15 người dữ liệu thật | Nhận diện khi đeo khẩu trang |

→ Lý do cắt: đây là đồ án thực tập giới hạn thời gian (29/06-08/08), phải tập trung đúng trọng tâm học thuật thay vì ôm đồm tính năng.

---

## PHẦN 2 — KHÁI NIỆM KỸ THUẬT CỐT LÕI, GIẢI THÍCH TỪ ĐẦU (8 phút)

*(Phần này giả định 2 bạn chưa biết gì về face recognition — nói chậm, dùng ví dụ)*

**Pipeline nhận diện khuôn mặt gồm 4 bước, hình dung như dây chuyền:**

1. **Detection (SCRFD)** — "máy tìm xem trong ảnh/khung hình webcam có khuôn mặt ở đâu" → trả về khung bao (bounding box) quanh mặt + 5 điểm mốc (mắt trái/phải, mũi, khóe miệng).
2. **Alignment** — dùng 5 điểm mốc đó để "xoay/canh" khuôn mặt về đúng tư thế chuẩn (giống việc bạn nghiêng đầu chụp ảnh thẻ — máy tự "nắn thẳng" lại), giúp bước sau chính xác hơn.
3. **Embedding (ArcFace)** — biến khuôn mặt đã canh thành 1 dãy 512 con số (vector) đại diện cho "đặc trưng khuôn mặt" — như một "vân tay số" của khuôn mặt đó. Ảnh khác nhau của cùng 1 người → vector gần giống nhau; người khác nhau → vector khác xa nhau.
4. **Matching** — so vector vừa trích với các vector đã lưu trong DB (của những người đã đăng ký) bằng "độ giống nhau góc" (cosine similarity). Ai giống nhất và vượt 1 ngưỡng (threshold) → nhận diện ra người đó; không ai vượt ngưỡng → gắn nhãn "Unknown".

**Vì sao mỗi người cần 5-8 ảnh, không phải 1 ảnh?**
→ Vì 1 ảnh có thể chụp góc xấu/thiếu sáng. Lưu nhiều embedding cho mỗi người, khi so khớp lấy **similarity CAO NHẤT** trong số đó (không lấy trung bình) — chỉ cần 1 trong 5-8 ảnh "giống" là đủ nhận ra, giống cách con người nhận ra bạn dù ảnh chụp góc nghiêng hay ảnh chính diện.

**Model nào dùng, tại sao có "so sánh":**
- Detection: **SCRFD** (chính) so với **YOLOv11n-face** (so sánh) — SCRFD có sẵn 5 landmark, YOLO thì không (phải tính bù) → đây cũng là điểm sẽ trình bày với hội đồng như một hạn chế đã lường trước.
- Recognition: **ArcFace** (chính) so với **FaceNet** (so sánh).
- Không tự train từ đầu (rất tốn dữ liệu/thời gian) — dùng model đã pretrained sẵn, chỉ tinh chỉnh ngưỡng/tham số.

---

## PHẦN 3 — KIẾN TRÚC HỆ THỐNG (5 phút)

*(Chiếu sơ đồ kiến trúc — dùng hình đã render PlantUML trong docs/00-Overview.md)*

**4 khối chính:**
- **Webcam** → gửi từng khung hình qua kết nối **WebSocket** (kết nối 2 chiều, liên tục, phù hợp streaming — khác REST API là hỏi-đáp 1 lần).
- **Backend (FastAPI - Python)**: chứa AI Engine (pipeline 4 bước ở trên) + State Machine (logic chống nhiễu) + REST API (CRUD, thống kê) + WebSocket handler.
- **Database (PostgreSQL + pgvector)**: lưu user, embedding (dùng extension `pgvector` chuyên lưu/so sánh vector), lịch sử ra-vào.
- **Frontend (React)**: dashboard cho admin/staff — xem realtime, lịch sử, thống kê, quản lý user.

**Vì sao tách WebSocket và REST riêng:** WebSocket lo phần "streaming liên tục" (nhận diện realtime), REST lo phần "thao tác rời rạc" (đăng nhập, xem lịch sử, CRUD) — tách để mỗi phần tối ưu đúng việc của nó.

---

## PHẦN 4 — LOGIC NGHIỆP VỤ ĐẶC THÙ (7 phút — phần khó nhất, giải thích kỹ)

**4.1 Access Control theo số lần (KHÔNG phải "1 lần vào sáng, 1 lần ra chiều")**

"Ban đầu tụi mình thiết kế kiểu chấm công văn phòng — vào buổi sáng, ra buổi chiều. Nhưng thầy góp ý: đây là kiểm soát ra-vào ở 1 cổng/cửa bằng camera, thực tế người ta ra vào **nhiều lần trong ngày** (đi ăn trưa, ra ngoài công tác...). Nên tụi mình đổi logic:"

- Mỗi lần đi ngang camera và được nhận diện → tạo **1 bản ghi sự kiện độc lập** (AccessLog), có hướng `IN` hoặc `OUT`.
- Hướng được xác định bằng cách **đảo ngược so với sự kiện gần nhất của chính người đó** — không có "trạng thái lưu sẵn", mỗi lần cần biết ai đang trong/ngoài thì tra bản ghi mới nhất.
- Ví dụ: An đi vào lúc 8h → ghi `IN`. An đi ra ăn trưa 12h → sự kiện gần nhất là `IN` → ghi `OUT`. An quay lại 13h → gần nhất là `OUT` → ghi `IN`. Cứ vậy không giới hạn số lần/ngày.

**4.2 Ba lớp "chống nhiễu" — tại sao cần, không phải cứ thấy mặt là ghi log ngay**

Nếu ghi log ngay mỗi khi thấy mặt, sẽ có 2 vấn đề: (1) nhận nhầm thoáng qua 1 frame lỗi, (2) người đứng nói chuyện trước camera 10 phút không rời khung hình sẽ bị ghi hàng trăm lần.

- **Lớp 1 — n-frame (3 frame liên tiếp):** phải nhận đúng cùng 1 người ở 3 khung hình liên tiếp mới tính, chống nhận nhầm tức thời (nhiễu 1 frame).
- **Lớp 2 — Presence tracking (T_absence 3-5 giây):** chỉ tính là "1 lượt mới" khi khuôn mặt đã **biến mất khỏi khung hình liên tục ≥ 3-5 giây rồi xuất hiện lại**. → Người đứng nói chuyện 10 phút liên tục = chỉ 1 track, KHÔNG sinh log, vì không có lúc nào "biến mất rồi quay lại".
- **Lớp 3 — Cooldown (5 phút):** lớp bảo vệ dự phòng — nếu 2 lớp trên bị nhiễu (camera giật, mất frame bất thường), vẫn có giới hạn tối thiểu 5 phút giữa 2 sự kiện liên tiếp của cùng người.

→ "3 lớp này chính là phần logic tụi mình tự hào nhất, sẽ có test case chứng minh riêng cho hội đồng."

**4.3 Vấn đề "lệch chuỗi" (direction desync) và cách khắc phục (FR-16)**

"Có 1 điểm yếu tụi mình chủ động nhìn ra trước: nếu camera **bỏ sót 1 lượt** (VD người đi ra nhưng cúi mặt, camera không nhận ra) → toàn bộ chuỗi `IN/OUT` sau đó bị lệch ngược **vĩnh viễn**, hệ thống không tự sửa được. Đây gần như chắc chắn là câu hội đồng sẽ hỏi. Giải pháp: cho phép Super Admin **hiệu chỉnh thủ công** 1 bản ghi (chọn user, hướng, thời điểm) để 'nắn' lại chuỗi — đã làm xong ở Giai đoạn 4."

**4.4 Xử lý người lạ (Unknown)** — tương tự logic trên nhưng đơn giản hơn: mỗi lượt người lạ đứng trước camera chỉ ghi **1 log duy nhất** (không phải chụp liên tục), có cooldown 60 giây/camera để chống spam ảnh + bản ghi.

---

## PHẦN 5 — BẢO MẬT & PHÂN QUYỀN (2 phút)

- Đăng nhập bằng JWT (token có hạn 30-60 phút + refresh token 7 ngày — chuẩn công nghiệp, không phải tự nghĩ ra).
- Mật khẩu **không bao giờ lưu dạng chữ thường** — hash bằng bcrypt.
- 2 vai trò: **super_admin** (toàn quyền, kể cả hiệu chỉnh thủ công AccessLog) và **staff** (chỉ xem, không sửa cấu hình).

---

## PHẦN 6 — TIẾN ĐỘ HIỆN TẠI (5 phút — phần quan trọng để 2 bạn thấy công sức đã bỏ ra)

Roadmap gồm 7 giai đoạn, **đã xong 5/7**:

| GĐ | Nội dung | Trạng thái |
|---|---|---|
| 1 | Setup môi trường (conda, Docker Postgres+pgvector, skeleton FastAPI/React) | ✅ Xong |
| 2 | Pipeline core (detect→align→embed→match) | ✅ Xong — **FPS đo thật 18.2** (mục tiêu ≥15) |
| 3 | Auth + CRUD user + Enrollment | ✅ Xong |
| 4 | Access logic (3 lớp chống nhiễu, AccessLog/UnknownLog, WebSocket realtime) | ✅ Xong |
| 5 | Dashboard (realtime, lịch sử, thống kê, retention job, error handling) | ✅ Xong |
| 6 | **Thực nghiệm** (cần dữ liệu thật, đánh giá, so sánh model) | ⏳ Đang chờ dữ liệu |
| 7 | Hoàn thiện + viết quyển | ⏳ Chưa bắt đầu |

**Con số đáng nói:** đo FPS thật trên webcam laptop cá nhân (RTX 3050) = **18.2 FPS**, vượt mục tiêu tối thiểu 15 FPS — nghĩa là pipeline chạy mượt, không cần Colab/GPU rời, demo hoàn toàn trên máy cá nhân.

*(Nếu máy sẵn sàng: DEMO TRỰC TIẾP ở đây — mở webcam, cho 1-2 bạn đứng trước camera xem hệ thống nhận diện realtime trên dashboard. Đây là phần "aha moment" giúp 2 bạn thấy rõ nhất công sức đã làm.)*

---

## PHẦN 7 — VIỆC CẦN 2 BẠN LÀM NGAY (5 phút — phần hành động, QUAN TRỌNG NHẤT của buổi họp)

**A. Dữ liệu (gấp nhất, cần bắt đầu ngay hôm nay/mai):**
- Cần **10-15 người** tham gia (3 người trong nhóm + rủ thêm bạn bè) — xin phép miệng/nhắn tin từng người (ảnh chỉ dùng cho đồ án, xóa sau khi bảo vệ).
- Mỗi người chụp:
  - **5-8 ảnh enrollment** — chính diện, đủ sáng, hơi nghiêng trái/phải (chụp điện thoại được).
  - **10-15 ảnh test** — điều kiện KHÁC enrollment (thiếu sáng, xa 2-3m, nghiêng nhiều, đeo kính) — KHÔNG dùng lại ảnh enrollment.
  - Thêm 5-10 người **KHÔNG đăng ký** (tập "người lạ") để đo tỷ lệ nhận nhầm.
- Đặt tên file theo quy ước rồi gửi/copy cho An tổng hợp.

**B. Viết quyển báo cáo (30-45 trang, nộp 10-11/08) — cần phân công 3 người:**
- Đề xuất chia theo chương (VD: An phần kỹ thuật/pipeline/kiến trúc, 2 bạn phần requirement/use case/thực nghiệm/kết luận) — bàn cụ thể trong buổi họp này.
- Format theo đúng hướng dẫn của trường (`huong-dan-nop-bao-cao-thuc-tap-tot-nghiep/`).

**C. Hành chính:**
- BCĐK2 nộp 27-28/07 (còn vài ngày) — cần điền cột "Vai trò" từng SV, đề xuất với GVHD.

**Mốc thời gian chốt lại:**
| Việc | Hạn |
|---|---|
| BCĐK2 | 27-28/07 |
| Kết thúc thực tập | 08/08 |
| Nộp quyển TTTN | 10-11/08 |

---

## PHẦN 8 — KẾT + HỎI ĐÁP (3 phút)

"Đó là toàn bộ bức tranh. Câu hỏi lớn nhất cần chốt hôm nay: **ai chụp ảnh với ai, khi nào**, và **chia phần viết quyển ra sao**. Có gì thắc mắc về kỹ thuật hay muốn xem code/docs chi tiết hơn thì hỏi luôn, mình có full 7 file docs trong repo (`docs/00-Overview.md` → `docs/08-ExecutionPlan.md`)."

---

## GHI CHÚ CHUẨN BỊ TRƯỚC BUỔI HỌP

- [ ] Test lại demo webcam + dashboard chạy mượt trước (tránh lỗi giữa chừng làm mất khí thế).
- [ ] Mở sẵn `docs/00-Overview.md` (có sơ đồ kiến trúc) và `docs/08-ExecutionPlan.md` (checklist tiến độ) trên màn hình để chiếu khi cần.
- [ ] Chuẩn bị sẵn danh sách "ai quen ai" để gợi ý nguồn 10-15 người ngay tại buổi họp (đỡ mất thời gian bàn sau).
- [ ] In hoặc chụp lại bảng phân công chương viết quyển để chốt ngay cuối buổi.
