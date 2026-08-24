# BÁO CÁO TIẾN ĐỘ CHI TIẾT — BUỔI GẶP GVHD 08/08/2026

**Người báo cáo:** Nguyễn Minh Tuấn
**Đề tài:** Hệ thống điểm danh & kiểm soát ra vào bằng nhận dạng khuôn mặt
**Phạm vi:** toàn bộ tiến trình từ đầu đồ án đến 07/08/2026
**Cam kết về số liệu:** mọi con số trong tài liệu này truy ngược được về một file cụ thể trong `data/eval/` hoặc `data/logs/`. Chỗ nào lấy từ paper mà không tự đo đều được ghi rõ.

---

## CÁCH ĐỌC TÀI LIỆU NÀY

Mỗi phát hiện quan trọng được giải thích ở **ba cấp độ**, đánh dấu bằng ký hiệu:

| Ký hiệu | Dành cho ai | Nội dung |
|---|---|---|
| 🟢 **NÓI ĐƠN GIẢN** | Người không chuyên môn | Ví von, không có công thức, không có thuật ngữ |
| 🟡 **NÓI KỸ HƠN** | Người biết một chút về AI/lập trình | Có thuật ngữ nhưng thuật ngữ nào cũng được định nghĩa ngay tại chỗ |
| 🔴 **NÓI CHUYÊN MÔN** | GVHD | Số liệu, phương pháp, điều kiện, hạn chế, cách kiểm chứng |

Đọc riêng một cấp vẫn hiểu được trọn vẹn mạch. Đọc cả ba thì hiểu sâu hơn.

**Mục lục**

- [PHẦN A — Hệ thống làm gì, dùng gì](#phần-a)
- [PHẦN B — Giai đoạn 6A: mổ xẻ kiến trúc](#phần-b)
- [PHẦN C — Giai đoạn 6B: xây hạ tầng đo và đo lần đầu](#phần-c)
- [PHẦN D — Giai đoạn 6C: chẩn đoán cơ chế hỏng](#phần-d)
- [PHẦN E — Giai đoạn 6D: can thiệp vào kiến trúc](#phần-e)
- [PHẦN F — Kiểm định thống kê](#phần-f)
- [PHẦN G — Đối chiếu văn liệu](#phần-g)
- [PHẦN H — Còn lại gì, và ba câu hỏi xin ý kiến thầy](#phần-h)
- [PHỤ LỤC 1 — Từ điển thuật ngữ](#phụ-lục-1)
- [PHỤ LỤC 2 — Câu hỏi vặn và trả lời sẵn](#phụ-lục-2)

---

## TÓM TẮT MỘT PHÚT

🟢 **Nói đơn giản.** Nhóm làm một hệ thống camera nhận diện mặt người để chấm công và mở cửa. Hệ thống chạy được rồi. Nhưng thầy hướng dẫn nói: *lắp ghép các phần có sẵn của người khác lại rồi khoe "máy đúng 99%" thì đó là công của người khác, không phải công của em.* Thầy yêu cầu phải **hiểu tại sao cái máy đó hoạt động, nó sai lúc nào và sai vì sao**, rồi từ chỗ hiểu đó mà **sửa chính cái máy**. Nhóm đã làm đúng như vậy: tìm ra chính xác **cái gì làm hệ thống mù**, chứng minh bằng thí nghiệm, rồi thử 12 cách sửa cấu trúc máy khác nhau và đo từng cách.

🟡 **Nói kỹ hơn.** Đồ án đi qua hai lần đổi định hướng do GVHD chỉ đạo, chuyển từ *kỹ thuật* (xây hệ thống chạy được) sang *học thuật* (nghiên cứu về mô hình). Kết quả nghiên cứu: xác định được chế độ hỏng chủ đạo là **kích thước khuôn mặt nhỏ** chứ không phải ảnh nhoè; loại trừ được nguyên nhân "lệch phân bố thống kê" bằng 3 thí nghiệm độc lập; và tìm ra rằng **cắt bớt độ sâu của mạng ít gây hại hơn cắt lớp cuối**, dù lớp cuối chiếm gần 30% tham số.

🔴 **Nói chuyên môn.** Trạng thái: đã hoàn tất toàn bộ phần nghiên cứu (6A/6B/6C/6D + nhóm THÊM + bootstrap CI + đối chiếu văn liệu), chưa viết quyển. Đóng góp có thể phát biểu được: (1) tách bạch và định lượng được **"quên do chưng cất"** — 15.3pp F1 mất do bản thân quy trình chưng cất, không phải do kiến trúc, đo bằng dòng đối chứng E0 mà literature nén mô hình nói chung không đo tách riêng; (2) chứng minh **cắt độ sâu hiệu quả hơn cắt lớp FC** ở cùng mức tiết kiệm tham số, ngược trực giác "đâu nhiều tham số thì đó dư thừa"; (3) một kết quả âm được chẩn đoán tới tận tiền đề: **tầng nông KÉM bền hơn tầng sâu** dưới suy giảm thông thấp, lật ngược giả định ban đầu của nhóm.

---

<a name="phần-a"></a>
# PHẦN A — HỆ THỐNG LÀM GÌ, DÙNG GÌ

## A.1 Bài toán, nói cho rõ ràng

🟢 **Nói đơn giản.** Có một cái camera đặt ở cửa. Người đi tới, camera nhìn mặt, hệ thống phải trả lời **hai câu**: (1) *"Đây có phải người trong danh sách không?"* và (2) *"Nếu phải thì là ai?"*. Trả lời đúng thì mở cửa và ghi vào sổ điểm danh. Trả lời sai có hai kiểu sai, và **hai kiểu sai này không giống nhau về mức độ nghiêm trọng**:

| Kiểu sai | Nghĩa là gì | Hậu quả |
|---|---|---|
| **Bỏ sót** | Người có trong danh sách nhưng máy không nhận ra | Phiền — phải đứng lại thử lại |
| **Cho qua nhầm** | Người lạ nhưng máy tưởng là người trong danh sách | **Nguy hiểm** — người lạ vào được |

Một hệ thống tốt phải **ưu tiên tránh kiểu sai thứ hai**, chấp nhận kiểu sai thứ nhất nhiều hơn một chút.

🟡 **Nói kỹ hơn.** Đây là bài toán **face recognition dạng 1-N (identification)** kèm **ngưỡng từ chối (open-set)**. "1-N" nghĩa là so khuôn mặt đang thấy với N khuôn mặt đã đăng ký trong cơ sở dữ liệu. "Open-set" nghĩa là phải chấp nhận khả năng người trước camera **không thuộc N người đó** — khác với bài toán đóng (closed-set) chỉ cần chọn ra người giống nhất.

Hai kiểu sai có tên chuẩn:
- **FAR** (False Acceptance Rate) — tỉ lệ chấp nhận nhầm người lạ. Đây là lỗi **an ninh**.
- **FRR** (False Rejection Rate) — tỉ lệ từ chối nhầm người thật. Đây là lỗi **tiện lợi**.

Hai tỉ lệ này **đánh đổi lẫn nhau**: siết chặt để giảm FAR thì FRR tăng, và ngược lại. Cái quyết định điểm cân bằng là **ngưỡng** (threshold).

🔴 **Nói chuyên môn.** Kết quả đo trên hệ thống hiện tại: **FAR = 0.0000 ở mọi cấu hình và mọi điều kiện ảnh**, tỉ lệ nhận sai danh tính = 0.0000; toàn bộ lỗi là bỏ sót. Tức hệ thống hỏng theo **hướng an toàn** (fail-safe). Cần đọc kèm hạn chế: gallery chỉ 20 danh tính, số cặp so sánh sai tăng theo cỡ gallery, nên **FAR đo được lạc quan hơn thực tế triển khai**.

---

## A.2 Đường đi của một khuôn mặt — pipeline 4 bước

🟢 **Nói đơn giản.** Từ lúc camera thấy mặt tới lúc cửa mở, hệ thống làm 4 việc, theo đúng thứ tự:

```
   [Ảnh camera]
        │
   ① TÌM MẶT ────── "Trong khung hình này, mặt người nằm ở đâu?"
        │
   ② CĂN CHỈNH ──── "Xoay và cắt cho mặt nằm ngay ngắn, cùng một tư thế chuẩn"
        │
   ③ RÚT ĐẶC TRƯNG ─ "Biến khuôn mặt thành một dãy số mô tả người này"
        │
   ④ SO SÁNH ────── "Dãy số này giống dãy số của ai trong danh sách nhất?"
        │
   [Là anh A / Không nhận ra]
```

Ví von: bước ① là *tìm người trong đám đông*; bước ② là *bảo người đó đứng thẳng, nhìn thẳng, đúng chỗ vạch kẻ*; bước ③ là *ghi lại đặc điểm nhận dạng vào giấy*; bước ④ là *so tờ giấy đó với xấp hồ sơ có sẵn*.

**Điểm quan trọng phải nhớ:** bốn bước này **nối tiếp nhau**, nên **sai ở bước trước thì các bước sau không cứu được**. Đây là chìa khoá để hiểu toàn bộ phần chẩn đoán ở PHẦN D.

🟡 **Nói kỹ hơn.** Bốn bước với tên kỹ thuật và mô hình cụ thể đang dùng:

| Bước | Tên kỹ thuật | Mô hình dùng | Đầu vào → Đầu ra |
|---|---|---|---|
| ① | **Face detection** | SCRFD-10GF (`det_10g.onnx`) | Ảnh bất kỳ → danh sách hộp bao (bounding box) + 5 điểm mốc trên mặt |
| ② | **Face alignment** | Phép biến đổi tương tự (similarity transform) từ 5 điểm mốc | Ảnh + 5 điểm → ảnh mặt 112×112 pixel, đã xoay ngay ngắn |
| ③ | **Face embedding** | ArcFace IResNet-50 (`w600k_r50.onnx`) | Ảnh 112×112 → vector 512 chiều |
| ④ | **Matching** | Cosine similarity + ngưỡng | Vector → tên người hoặc "không rõ" |

Ba thuật ngữ cần định nghĩa ngay:

- **5 điểm mốc (5 landmarks)** = mắt trái, mắt phải, mũi, khoé miệng trái, khoé miệng phải. Năm điểm này đủ để xác định mặt đang nghiêng bao nhiêu độ và to nhỏ thế nào.
- **Phép biến đổi tương tự (similarity transform)** = phép xoay + dịch + phóng to/thu nhỏ **đều theo mọi hướng** (không làm méo). Dùng 5 điểm mốc để tính ra phép biến đổi đưa mặt về đúng một khung chuẩn: hai mắt nằm ngang, ở đúng toạ độ cố định.
- **Vector 512 chiều (embedding)** = dãy 512 con số. Ý tưởng: hai ảnh của **cùng một người** cho hai dãy số **gần nhau**; hai người **khác nhau** cho hai dãy số **xa nhau**. "Gần/xa" đo bằng cosine similarity.

- **Cosine similarity** = số đo độ giống nhau giữa hai vector, chạy từ −1 (ngược hẳn) đến +1 (trùng khít). Ý nghĩa hình học: nó đo **góc** giữa hai vector, không quan tâm độ dài. Đây là lý do mọi vector đều được chuẩn hoá về độ dài 1 (L2-normalize) trước khi so.

🔴 **Nói chuyên môn.** Số liệu tự đo của hai mô hình (`notebooks/03_model_anatomy.py` → `data/logs/model_anatomy.txt`):

| Hạng mục | SCRFD `det_10g.onnx` | ArcFace `w600k_r50.onnx` (IResNet-50) |
|---|---|---|
| Input | `(1,3,H,W)` động | `(None,3,112,112)` |
| Output | 9 tensor = 3 stride × 3 nhánh | `(1,512)` |
| Số tham số | **4,225,835** (~4.23 M) | **43,590,976** (~43.59 M) |
| Dung lượng weight | 16.1 MB | 166.3 MB |
| Cấu tạo node | 9 output, 2 anchor/vị trí, stride {8,16,32} | 130 node: 53 Conv, 26 BN, 25 PReLU, 24 Add, 1 Flatten, 1 Gemm |
| FLOPs tự đo | 26.68 GFLOPs @640×640 | 12.62 GFLOPs @112×112 |
| Quy đổi theo quy ước paper | **~10.006 GMACs** @VGA 640×480 | không áp dụng |
| Norm embedding thô | không áp dụng | 9.5840 với input ngẫu nhiên; **21.0–25.9** với ảnh mặt thật |

**Một tỉ lệ đáng chú ý và có hệ quả kiến trúc:** detector **nhẹ hơn 10 lần về tham số** (4.23M vs 43.59M) nhưng **tốn gấp đôi FLOPs** (10.0 GMACs vs 6.31 GMACs). Nguyên nhân: detector quét toàn khung 640×480, còn embedder chỉ xử lý crop 112×112. Hệ quả: **chi phí mỗi khung hình gần như không đổi theo số người trong khung** — thêm một khuôn mặt chỉ tốn thêm một lượt ArcFace rẻ, lượt detect đắt vẫn chạy một lần. Khớp với số FPS đo được.

**Hiệu năng hệ thống đã đo có log:** 22.4 FPS trung bình ở trạng thái ổn định, đỉnh 35.6 FPS — vượt yêu cầu ≥ 15 FPS.

---

## A.3 Ba con số dùng để chấm điểm — định nghĩa cho kỹ, vì cả tài liệu dùng chúng

🟢 **Nói đơn giản.** Muốn nói "máy này tốt hơn máy kia" thì phải có thước đo. Nhóm dùng ba thước:

- **Recall** — trong 100 người thật sự có trong danh sách đi qua, máy nhận ra được bao nhiêu? Cao là tốt.
- **F1** — một con số gộp cả hai kiểu sai lại. Cao là tốt. Dùng khi muốn một con số duy nhất để xếp hạng.
- **AUC** — trả lời câu hỏi *"nếu bỏ qua chuyện chỉnh ngưỡng chặt hay lỏng, thì bản thân cái máy phân biệt người giỏi tới đâu?"*. Đây là thước **công bằng nhất** khi so hai máy, vì nó không bị ảnh hưởng bởi việc ai chỉnh ngưỡng khéo hơn ai.

🟡 **Nói kỹ hơn.**

- **Ngưỡng (threshold)** — con số ranh giới. Nếu cosine similarity giữa mặt đang thấy và mặt trong hồ sơ **cao hơn ngưỡng** thì kết luận "đúng người này"; thấp hơn thì "không nhận ra". Ngưỡng thấp = dễ dãi (recall cao nhưng FAR cao). Ngưỡng cao = khắt khe (FAR thấp nhưng bỏ sót nhiều).
- **F1** = trung bình điều hoà của precision và recall. Precision = "trong những lần máy nói ĐÚNG, bao nhiêu phần thật sự đúng"; recall = "trong những ca thật sự đúng, máy bắt được bao nhiêu".
- **AUC** (Area Under the ROC Curve) = diện tích dưới đường cong ROC. Đọc trực quan: **xác suất để một cặp cùng-người có điểm similarity cao hơn một cặp khác-người bốc ngẫu nhiên.** AUC = 1.0 là hoàn hảo, 0.5 là đoán mò. **AUC không phụ thuộc ngưỡng** — đó là lý do nó là chỉ số công bằng nhất.

🔴 **Nói chuyên môn — hai quyết định phương pháp bắt buộc, đã áp dụng xuyên suốt:**

**(a) MACRO-average, không phải micro.** Tập test lệch rất nặng: 10–190 ảnh/người, trung bình 40.2 ảnh; riêng một danh tính chiếm **23.6%** tổng số ảnh, ba danh tính đông nhất chiếm **50.6%**. Nếu gộp chung 804 ảnh rồi chia (micro-average), "accuracy toàn hệ thống" thực chất phần lớn là accuracy trên một người duy nhất. Vì vậy **mọi chỉ số đều tính cho từng danh tính rồi lấy trung bình 20 giá trị**, kèm độ lệch chuẩn giữa các danh tính.

**(b) Ảnh detect trượt vẫn nằm trong mẫu số.** Ảnh mà detector không tìm thấy mặt được gán điểm −1 (luôn dưới mọi ngưỡng) → tính là **bị từ chối**, không bị loại khỏi phép đo. Đây không phải chi tiết vụn: nếu loại chúng ra thì **detector càng kém — bỏ sót càng nhiều mặt khó — chỉ số lại càng ĐẸP**, vì đúng những ca khó nhất tự biến mất khỏi mẫu số. Lỗi này đã xảy ra ở bản đầu của script và được sửa trước khi chốt số.

**Chỉ số độc lập ngưỡng của hệ thống hiện tại** (`data/eval/arcface_scrfd_landmark/metrics_summary.json`):

| Đại lượng | Giá trị |
|---|---|
| Similarity **cùng người** (804 cặp) | trung bình 0.7383, std 0.0695, thấp nhất 0.0630 |
| Similarity **khác người** (16 556 cặp) | trung bình 0.0416, std 0.0516, cao nhất 0.2351 |
| **AUC** | **0.999236** |
| EER (Equal Error Rate) | 0.0024 tại ngưỡng 0.23 |
| Vùng chồng lấn | [0.0630, 0.2351] — chỉ **0.25%** cặp cùng người rơi vào đó |

---

## A.4 Bối cảnh: hai lần đổi định hướng

Phần này giải thích **vì sao khối lượng công việc phân bố như hiện tại**. Không nắm phần này thì phần sau đọc sẽ thấy lệch.

```
Giai đoạn 1-5          6A + 6B              6C + 6D
(hệ thống)      →   (hiểu + cải tiến)  →  (cơ chế + cấu trúc)
    │                     │                     │
    │              ĐỔI HƯỚNG 1            ĐỔI HƯỚNG 2
    │               25/07/2026             31/07/2026
    │            "cũ rồi — phải hiểu    "cải tiến phải là
    │             cấu trúc / cải tiến"    CẤU TRÚC MẠNG"
```

**Lần 1 — 25/07/2026.** Nhóm báo cáo ba ý: đang dùng SCRFD + ArcFace, pipeline chạy realtime, ngưỡng để tạm 0.55 sẽ chọn bằng ROC sau. GVHD phản hồi từng ý:

| Nhóm báo cáo | GVHD phản hồi (nguyên văn) |
|---|---|
| Đang dùng SCRFD + ArcFace | *"Hai mô hình này cũ rồi, một là phải có cải tiến mô hình, hai là phải hiểu rõ cấu trúc mô hình này."* |
| Pipeline chạy realtime | *"Có thể so sánh được các mô hình khác thì tốt, không được thì cứ chạy chính nó và phân tích kĩ để thấy được khả năng dự đoán của nó."* |
| Ngưỡng tạm 0.55 | *"Độ chính xác không quan trọng trong học thuật, nếu bạn hiểu rõ cấu trúc mô hình, cách vận hành nó thì việc cải thiện rất dễ."* |

**Thông điệp gốc:** ghép model pretrained rồi báo cáo "accuracy 95%, 36 FPS" là **công việc kỹ thuật, không phải công việc học thuật** — vì bất kỳ ai đọc tài liệu InsightFace cũng làm được, và con số đó là công của tác giả ArcFace.

**Cái bị hạ cấp** (vẫn làm, vẫn trong quyển, nhưng đổi vai trò từ *kết quả* thành *công cụ đo*): F1/Precision/Recall/FAR như kết quả cuối cùng · FPS như thành tích · chọn ngưỡng như đóng góp · "hệ thống chạy đủ, không crash" như luận điểm.

**Lần 2 — 31/07/2026.** Nhóm đã làm hai cải tiến (gộp embedding đa khung hình + trọng số theo chất lượng ảnh) và đo có đối chứng đầy đủ. GVHD làm rõ: đó là **cải tiến cách DÙNG mô hình**, không phải cải tiến mô hình. Cải tiến phải là can thiệp vào chính đồ thị mạng — thêm hoặc bớt lớp. Đồng thời thêm yêu cầu viết bài báo hội nghị.

> **Nhận định thẳng thắn:** lần đổi hướng thứ 2 làm mất giá trị *luận điểm* của khoảng 3 ngày công. Nhóm giữ nguyên phần đó trong quyển với vai trò **hạ tầng đo** — và chính hạ tầng này về sau được tái dùng **100%** để đo 12 biến thể kiến trúc. Không có nó thì giai đoạn 6D không thể chạy xong trong 2 ngày.

---

<a name="phần-b"></a>
# PHẦN B — GIAI ĐOẠN 6A: MỔ XẺ KIẾN TRÚC

*(30/07/2026 · tài liệu gốc: `docs/10-KienTrucMoHinh.md`)*

## B.0 Đầu — mục tiêu của giai đoạn này

Đáp ứng vế thứ hai trong chỉ đạo của thầy: *"hiểu rõ cấu trúc mô hình này"*.

**Nguyên tắc tự đặt ra:** không chép số từ paper. Mọi con số phải **tự đo từ file trọng số**, và nếu số tự đo lệch với số công bố thì phải **truy ra nguyên nhân lệch**, không được chỉnh số cho khớp.

## B.1 Giữa — mổ SCRFD (detector)

🟢 **Nói đơn giản.** SCRFD là "con mắt" — nó quét cả khung hình để tìm xem mặt người nằm ở đâu. Vấn đề của nó: mặt người trong ảnh có cái to (đứng sát camera) có cái bé xíu (đứng xa). Nếu chỉ nhìn ở một mức phóng đại thì hoặc bỏ sót mặt bé, hoặc bỏ sót mặt to. Cách giải: **nhìn ảnh ở ba mức phóng đại cùng lúc**.

🟡 **Nói kỹ hơn.** Ba mức đó gọi là ba **stride** {8, 16, 32}.

- **Stride** = tỉ lệ thu nhỏ giữa ảnh gốc và bản đồ đặc trưng (feature map) tại tầng đó. Stride 8 nghĩa là ảnh 640×640 được thu về bản đồ 80×80 — mỗi ô trên bản đồ ứng với một vùng 8×8 pixel trên ảnh gốc.
- **Stride nhỏ (8)** = bản đồ còn mịn, mỗi ô ứng với vùng nhỏ → **chuyên trị mặt nhỏ**.
- **Stride lớn (32)** = bản đồ thô (20×20), nhưng mỗi ô "nhìn" được vùng rất rộng → **chuyên trị mặt to**.
- **Anchor** = "giả thuyết khởi điểm" về kích thước/tỉ lệ của mặt tại một vị trí. Mỗi vị trí có 2 anchor để tăng khả năng ít nhất một cái khớp tốt với mặt thật.

🔴 **Nói chuyên môn.** Log tự đo xác nhận đúng **9 output tensor** = 3 stride × 3 nhánh:

| Stride | Feature map @640×640 | Số dòng/nhánh (vị trí × anchor) | cls | bbox | kps |
|---|---|---|---|---|---|
| 8 | 80×80 | 80×80×2 = **12 800** | 1 kênh | 4 kênh | 10 kênh |
| 16 | 40×40 | 40×40×2 = **3 200** | 1 | 4 | 10 |
| 32 | 20×20 | 20×20×2 = **800** | 1 | 4 | 10 |

Ba nhánh: `cls` = điểm tin cậy có phải mặt không; `bbox` = 4 số toạ độ hộp bao; `kps` = **10 kênh = 5 điểm mốc × 2 toạ độ (x,y)**.

**Điểm kiến trúc có hệ quả trực tiếp lên chất lượng pipeline:** SCRFD dự đoán landmark **ngay trong cùng một lần forward** với detect, trên cùng backbone. Vì landmark học **end-to-end cùng lúc** với detect, sai số của bước align chỉ đến từ **một model duy nhất**. Ngược lại, pipeline kiểu YOLO-face chỉ xuất bbox — muốn align phải hoặc chạy thêm model landmark riêng (lỗi tích luỹ qua hai model độc lập), hoặc align thô bằng bbox (bỏ qua hoàn toàn góc nghiêng). **Đây chính là cơ sở lý thuyết cho thí nghiệm ablation align ở PHẦN C, và thí nghiệm đó về sau cho kết quả mạnh nhất trong nhóm.**

**Bài học phương pháp — vụ FLOPs lệch 2.67 lần.** Nhóm đo được 26.68 GFLOPs @640×640, trong khi tên model là `det_10g` ngụ ý 10 GFLOPs. Truy ra hai nguyên nhân, không phải một:

1. **Đơn vị đo.** Paper báo cáo theo **GMACs** — 1 MAC (nhân + cộng) tính là **1 đơn vị**; nhóm dùng quy ước FLOPs tính 1 MAC = **2 FLOPs**. → hệ số 2.
2. **Kích thước ảnh chuẩn.** Paper tính ở **VGA 640×480** theo chuẩn benchmark của cộng đồng face detection, không phải ảnh vuông 640×640. Diện tích chỉ bằng 3/4. → hệ số 0.75.

Quy đổi: `26.68 × 0.5 × 0.75 = 10.006 GMACs` — khớp gần như chính xác với "10GF" trong tên file.

> Nhóm coi đây là minh chứng cụ thể nhất cho việc số liệu được **tự kiểm chứng bằng tính toán lại**: khi số tự đo và số công bố không khớp, nhóm truy ra đúng nguyên nhân (quy ước đơn vị + quy ước kích thước ảnh) thay vì bỏ qua hoặc chỉnh cho khớp.

## B.2 Giữa — mổ ArcFace / IResNet-50 (embedder)

🟢 **Nói đơn giản.** ArcFace là "bộ nhớ mặt" — nó biến một khuôn mặt thành 512 con số. Cái hay của nó nằm ở **cách nó được dạy**: người ta không chỉ dạy nó "phân biệt A với B", mà bắt nó phải **đẩy A và B ra xa nhau thêm một khoảng nữa**, dù đã phân biệt được rồi. Kết quả: giữa hai người bất kỳ luôn có một "khoảng an toàn", nên khi gặp ảnh mờ hơi lệch một chút thì vẫn chưa lẫn sang người khác.

🟡 **Nói kỹ hơn.**

- **Additive Angular Margin** = "cộng thêm biên độ vào góc". Khi huấn luyện, thay vì tính điểm bằng `cos θ` (θ là góc giữa vector khuôn mặt và vector đại diện của lớp đúng), ArcFace tính bằng `cos(θ + m)` — cố tình làm cho lớp đúng trông *tệ hơn thực tế*, buộc mạng phải cố hơn nữa. Kết quả là các cụm bị đẩy tách xa nhau.
- **Vì sao đặt biên trên GÓC mà không phải trên cosine?** Vì góc là **khoảng cách trắc địa (geodesic)** trên mặt siêu cầu — cộng một hằng số vào góc thì biên rộng **đều nhau** ở mọi vị trí. Cộng vào cosine thì biên hẹp lại ở vùng góc nhỏ, không đồng đều.
- **`s` (scale) và `m` (margin)** = hai siêu tham số. `m = 0.5` là biên độ cộng vào góc. `s = 64` là hệ số nhân để kéo giãn thang điểm: vì `cos θ ∈ [−1,1]` là khoảng quá hẹp, không nhân lên thì chênh lệch giữa logit đúng và sai quá nhỏ để softmax tạo gradient đủ mạnh. *(Hai số này lấy từ paper gốc, nhóm không train lại nên không tự đo được ảnh hưởng của chúng — ghi rõ để không nhận vơ.)*

🔴 **Nói chuyên môn — IResNet-50 khác ResNet gốc ở 4 điểm, mỗi điểm có lý do gắn với bài toán khuôn mặt:**

| # | Khác biệt | Số tự đo xác nhận | Vì sao |
|---|---|---|---|
| 1 | **Stem Conv 3×3 stride 1**, không downsample sớm | Node `Conv_0`: weight `[64,3,3,3]`, `strides=[1,1]`, `pads=[1,1,1,1]` | ResNet gốc dùng Conv 7×7 stride 2 + maxpool stride 2 → giảm 4 lần độ phân giải ngay đầu. Hợp lý ở ImageNet 224×224 (nhiều nền thừa), nhưng ở 112×112 với mặt đã crop sát thì **downsample sớm phá huỷ chi tiết nhận dạng** (viền mắt, sống mũi) trước khi mạng kịp học |
| 2 | **Thứ tự block: BN-Conv-BN-PReLU-Conv-BN** | 26 BN, 25 PReLU trên 53 Conv | Thêm BN ngay trước Conv ổn định phân bố đầu vào mỗi khối — cần thiết vì stem không giảm độ phân giải nên các stage sau phải gánh nhiều độ phân giải hơn, dễ mất ổn định gradient |
| 3 | **PReLU thay ReLU** | Toàn bộ 25 activation là PReLU | PReLU học được hệ số góc phần âm thay vì cắt cụt về 0 → gradient vẫn chảy ở vùng âm, giảm "neuron chết" |
| 4 | **Head: BN → Dropout → FC → BN** | Đúng 1 node Gemm, output `(1,512)` | BN cuối chuẩn hoá chính vector embedding. ResNet gốc dùng GAP rồi FC ra logits, **không cần** không gian embedding có tính chất hình học tốt — nó chỉ cần logits đúng lớp |

### Xác định cấu hình block bằng BA phép đếm độc lập cùng khớp

Số node đo được không chỉ *gợi ý* đây là IResNet-50, mà **xác định chính xác cấu hình `[3, 4, 14, 3]` = 24 residual block**:

| Đại lượng | Suy ra từ `[3,4,14,3]` | Đo được | Khớp |
|---|---|---|---|
| Số node `Add` | 24 (mỗi block đúng 1 skip connection) | **24** | ✔ |
| Số node `PReLU` | 24 (mỗi block 1) + 1 của stem = 25 | **25** | ✔ |
| Số node `Conv` | 48 (24 block × 2) + 1 stem + 4 downsample = 53 | **53** | ✔ |

Ba phép đếm **độc lập với nhau** (ba loại op khác hẳn nhau) mà cùng khớp không dư không thiếu → xác suất trùng hợp ngẫu nhiên gần bằng 0. Khẳng định được cấu trúc mà **không cần tin tên file hay tin paper**.

**Đối chứng độc lập thứ tư:** checkpoint AdaFace IR-50 tải từ một repo hoàn toàn khác có state_dict chứa đúng `body.0` … `body.23` — **24 block**, khớp.

### Phát hiện thứ ba: norm embedding mang thông tin chất lượng ảnh

Output của `w600k_r50.onnx` **không được L2-normalize sẵn trong graph** — chạy input ngẫu nhiên cho vector có norm **9.5840** (khác 1.0 rõ rệt). Việc chia cho norm là bước hậu xử lý **ngoài** đồ thị ONNX.

Đo trên pipeline thật (6 khuôn mặt thật): norm nằm trong **21.0–25.9**, và **đi cùng chiều với `det_score`** (điểm tin cậy phát hiện của SCRFD). Tức ảnh mà detector tự tin cũng cho embedding norm cao hơn — khớp với hướng nghiên cứu MagFace/AdaFace rằng **norm trước khi chuẩn hoá tương quan với chất lượng ảnh**.

Đây là **tín hiệu chất lượng có sẵn, gần như miễn phí** (chỉ cần lấy norm của vector đã có), và là cơ sở trực tiếp cho cải tiến B1 ở giai đoạn sau.

## B.3 Đuôi — ba thứ mang sang giai đoạn sau

1. 🚩 **29.47% tham số của IResNet-50 nằm trong MỘT lớp** `Linear(25088→512)` — **12 845 056 / 43 585 600 tham số**. Đây là lớp mà mọi CNN tổng quát đã bỏ từ 2015 để thay bằng Global Average Pooling. **Câu hỏi mở ra toàn bộ 6C và 6D: dòng nhận dạng khuôn mặt giữ nó vì nó thật sự làm việc gì đó, hay giữ theo quán tính?**
2. Cấu hình `[3,4,14,3]` được xác định bằng phương pháp có thể kiểm chứng lại → là nền để **sửa** kiến trúc ở 6D (biết chính xác cắt cái gì).
3. Norm embedding mang tín hiệu chất lượng → cơ sở cho cải tiến B1.

---

<a name="phần-c"></a>
# PHẦN C — GIAI ĐOẠN 6B: XÂY HẠ TẦNG ĐO VÀ ĐO LẦN ĐẦU

*(31/07/2026 · tài liệu gốc: `docs/12-KetQuaThucNghiem.md`)*

## C.0 Đầu — vì sao có giai đoạn này, và số phận của nó

🟢 **Nói đơn giản.** Muốn nói "tôi cải tiến được" thì phải **cân đo được**. Giai đoạn này làm hai việc: (1) dựng bộ dụng cụ đo cho chính xác và công bằng; (2) thử hai ý tưởng cải tiến đầu tiên.

Về sau thầy nói hai cải tiến đó **không tính là cải tiến mô hình** (vì chúng sửa cách dùng chứ không sửa cái máy). Nhưng **bộ dụng cụ đo thì vẫn dùng tiếp, và chính nó khiến toàn bộ phần nghiên cứu sau chạy xong trong 2 ngày.**

## C.1 Giữa — dữ liệu và thiết kế đo

🔴 **Dữ liệu.** Nguồn: LFW (Labeled Faces in the Wild) — bộ ảnh khuôn mặt công khai chuẩn của ngành.

| Tập | Nội dung | Số ảnh |
|---|---|---|
| `data/enrollment/` | 20 danh tính, 5 ảnh/người — **gallery** (hồ sơ đã đăng ký) | 100 |
| `data/test/` | các ảnh còn lại của đúng 20 danh tính đó — **probe** | 804 |
| `data/strangers/` | 50 danh tính **KHÔNG** đăng ký, 1–3 ảnh/người — đo FAR | 64 |

Seed 42, danh sách đầy đủ ở `data/dataset_manifest.json`, tái lập được.

**Một chi tiết về tính trung thực của phép đo:** 20 danh tính này được **enroll vào chính hệ thống thật** bằng `notebooks/05_enroll_lfw.py` — script gọi thẳng `services/enrollment.py`, tức đi đúng con đường mà API `POST /users` đi. Gallery dùng để đo **là gallery thật của hệ thống**, không phải bản sao riêng dựng cho báo cáo.

**Kiến trúc phép đo** (`notebooks/eval_common.py`) — ba thành phần thay thế được độc lập:

```
detector (SCRFD | YOLOv11n-face) → aligner (5-landmark | bbox) → embedder (ArcFace | AdaFace | FaceNet)
```

Nhờ vậy **mỗi thí nghiệm chỉ đổi đúng MỘT thành phần** — đây là điều kiện để kết luận nhân quả có nghĩa. Bước tốn kém (detect + align + embed) chạy đúng một lần cho mỗi cấu hình rồi ghi ra `data/eval/<tag>/embeddings.npz`; mọi phân tích sau đọc từ file đó nên chạy trong vài giây và **truy ngược được về đúng một file dữ liệu thô**.

**Chốt chặn tiền xử lý — thứ suýt làm hỏng toàn bộ số liệu.**

🟡 Mạng ArcFace nhận ảnh theo thứ tự kênh màu **RGB**, mạng AdaFace nhận **BGR** — ngược nhau. Đưa nhầm thứ tự **không làm model sập hẳn**, nó vẫn chạy và vẫn cho ra số trông hợp lý, chỉ âm thầm làm FAR xấu đi. Đây là kiểu lỗi **không nhìn thấy được**.

🔴 Giải pháp: `sanity_check_embedder()` chạy tự động trước mỗi lần đo, đo cách biệt intra/inter trên vài ảnh enrollment và **dừng hẳn script** nếu cách biệt < 0.30. Kết quả chốt chặn: ArcFace **0.6659**, AdaFace **0.6538**, FaceNet **0.7159** — cả ba lành mạnh. *(Cách biệt của AdaFace xấp xỉ ArcFace cũng là bằng chứng gián tiếp rằng template align 5 điểm của hai bên tương thích.)*

## C.2 Giữa — sáu kết luận đo được

| # | Kết luận | Bằng chứng số |
|---|---|---|
| 1 | **Cách align quan trọng hơn chọn detector khoảng một bậc độ lớn** | Bỏ similarity transform 5 điểm: cách biệt intra/inter tụt **10.47pp**. Đổi hẳn detector ở cùng điều kiện: chỉ lệch **0.96pp** |
| 2 | 🚩 **Kẻ thù số một là mặt nhỏ, không phải nhoè** | Recall **0.9943** khi nhoè mạnh (`blur13`), nhưng chỉ **0.5267** khi mặt còn 24px (`small24_blur7`) |
| 3 | **Hai kiểu hỏng phải tách bạch** | Thiếu sáng + nén hỏng ở khâu **phát hiện** (79/171 ảnh không tìm thấy mặt); mặt nhỏ + nhoè hỏng ở khâu **nhận dạng** (detect đủ nhưng embedding nghèo). Hai cách chữa hoàn toàn khác nhau |
| 4 | Guard n-frame cũ bỏ phí 2/3 thông tin đã tính | Gộp embedding cả chuỗi thay vì lấy frame cuối: FRR **0.0484 → 0.0214** |
| 5 | Trọng số chất lượng có tác dụng, **nhưng chỉ khi chất lượng dao động** | FRR còn **0.0089** ở điều kiện nặng; **kém hơn gộp đều** ở điều kiện vừa. Giải thích chính xác bởi tương quan r(norm, similarity) = **+0.42** ở tập suy giảm so với **+0.12** ở tập sạch |
| 6 | Hệ thống hỏng theo hướng an toàn | FAR = 0.0000 và tỉ lệ nhận sai danh tính = 0.0000 ở **mọi** cấu hình, **mọi** điều kiện |

🟢 **Kết luận số 2 nói bằng lời thường:** ai cũng tưởng ảnh mờ là kẻ thù. Thực tế thì làm mờ ảnh đi rất nhiều, máy vẫn nhận đúng 99%. Nhưng để người đứng xa camera một chút — mặt chỉ còn nhỏ như con tem — thì máy chỉ nhận đúng khoảng một nửa. **Đây là phát hiện định hướng toàn bộ phần nghiên cứu về sau.**

🟡 **Vì sao lại thế?** Vì trước khi đưa vào mạng, mọi ảnh mặt đều bị **resize về đúng 112×112**. Bước resize này vốn đã cắt bỏ phần lớn chi tiết tần số cao (chi tiết nhỏ, sắc nét). Nên làm mờ thêm cũng không mất gì nhiều — thứ bị mờ vốn sẽ bị vứt. Nhưng nếu mặt gốc chỉ có 24 pixel thì **thông tin đã mất từ lúc chụp**, phóng to lên 112 cũng không tạo lại được.

## C.3 Giữa — trả lời trực tiếp câu "mô hình cũ rồi" của thầy

Đã đưa AdaFace 2022 (mới hơn baseline 3 năm) vào so sánh sòng phẳng. **Mỗi model có ngưỡng riêng** vì thang similarity khác nhau — dùng chung ngưỡng là lỗi phương pháp.

| Model (năm · hàm loss) | Điều kiện | ngưỡng | F1 macro | FAR | intra | inter cao nhất | cách biệt | AUC |
|---|---|---|---|---|---|---|---|---|
| FaceNet 2015 · triplet | nguyên bản | 0.64 | 0.9778 | 0.0067 | 0.8341 | **0.7326** | 0.6862 | 0.998806 |
| **ArcFace 2019** · angular margin | nguyên bản | 0.35 | **0.9975** | 0.0000 | 0.7383 | 0.2351 | **0.6967** | 0.999236 |
| AdaFace 2022 · adaptive margin | nguyên bản | 0.37 | **0.9975** | 0.0000 | 0.7385 | 0.2693 | 0.6957 | **0.999851** |
| FaceNet 2015 | suy giảm nặng | 0.54 | 0.6106 | 0.0067 | 0.5862 | 0.6939 | 0.4442 | 0.962717 |
| **ArcFace 2019** | suy giảm nặng | 0.24 | **0.8996** | 0.0000 | 0.5075 | 0.2365 | **0.4658** | **0.998960** |
| AdaFace 2022 | suy giảm nặng | 0.24 | 0.8434 | 0.0000 | 0.4640 | 0.2945 | 0.4222 | 0.997282 |

**(a) FaceNet 2015 thua rõ, nhưng thua ở chỗ ít ai để ý.**

🟢 FaceNet nhìn hai ảnh của cùng một người thì cho điểm giống nhau rất cao — 0.83, cao nhất bảng. Thoạt nhìn tưởng nó giỏi nhất. Nhưng nó nhìn **hai người khác nhau** cũng cho tới **0.73**. Tức nó khen ai cũng giống ai — vô dụng.

🔴 Toàn bộ không gian embedding của FaceNet bị dồn vào một chỏm hẹp của siêu cầu. Đây chính là vấn đề mà additive angular margin của ArcFace sinh ra để khắc phục: ép biên **trên góc** đẩy các lớp tách xa nhau, đưa inter cao nhất từ 0.73 xuống **0.24**. Ở điều kiện suy giảm khoảng cách càng rõ: F1 0.6106 vs 0.8996.

> **Bài học đọc số, áp dụng cho cả tài liệu này: không bao giờ đánh giá một embedder bằng similarity cùng người — phải đọc CÁCH BIỆT.**

**(b) AdaFace 2022 KHÔNG tốt hơn ArcFace trên phép đo này** — ngang nhau trên ảnh sạch, và **kém hơn** ở điều kiện suy giảm (0.8434 vs 0.8996). Kết quả đi ngược kỳ vọng ban đầu (chọn AdaFace chính vì margin thích ứng theo chất lượng, tưởng sẽ thắng ở ảnh xấu).

Nhóm loại trừ hai nguyên nhân kỹ thuật **trước khi** kết luận:
- **Không phải lỗi tiền xử lý:** chốt chặn intra/inter cho AdaFace ra 0.6538 ≈ ArcFace 0.6659. Nếu sai thứ tự kênh BGR/RGB thì con số này đã tụt hẳn (đo được: sai kênh làm cách biệt tụt ~10% và similarity khác người tăng gần gấp đôi).
- **Không phải lỗi align:** cùng lý lẽ — template 5 điểm lệch sẽ làm điểm AdaFace tụt rõ ngay ở chốt chặn.

**Nguyên nhân còn lại và hợp lý nhất: tập huấn luyện.** ArcFace `w600k_r50` train trên WebFace600K (~600 nghìn danh tính); checkpoint AdaFace có sẵn là IR-50 train trên MS1MV2 (~85 nghìn danh tính). **Chênh gần 7 lần** — đủ để lấn át lợi thế của hàm loss mới hơn.

> **Nên phép so này KHÔNG PHẢI "loss ArcFace tốt hơn loss AdaFace"**, mà là *"cấu hình ArcFace-w600k đang có tốt hơn cấu hình AdaFace-MS1MV2 đang có"*. Muốn kết luận về hàm loss thì phải so hai model train trên **cùng** một tập — nằm ngoài khả năng của đồ án. **Đây là hạn chế phải nêu, không được lờ đi để lấy một kết luận gọn hơn.**

**(c) Trả lời thẳng câu hỏi của thầy:** đã đưa được một mốc mới hơn baseline 3 năm vào bảng và đo sòng phẳng. Trong điều kiện của đồ án này, ArcFace 2019 **chưa bị vượt** — và quan trọng hơn: nhóm biết **vì sao** (chênh lệch dữ liệu train), biết **cách kiểm chứng** (chốt chặn tiền xử lý), và biết **giới hạn của kết luận** (không so được thuần hàm loss).

## C.4 Đuôi — 6B để lại gì cho 6C

| Để lại | Dùng vào việc gì |
|---|---|
| Nghịch lý "mặt nhỏ vs nhoè" (0.53 vs 0.99) | **Câu hỏi trung tâm của toàn bộ 6C** |
| Hạ tầng đo 3 thành phần thay thế được | Tái dùng **100%** để đo 12 biến thể ở 6D |
| Bộ ảnh suy giảm tổng hợp (`degradations.py`) | Dùng lại y nguyên cho mọi thí nghiệm về sau |
| Chốt chặn tiền xử lý | Chạy tự động trước **mọi** lần đo, kể cả 6D |
| ⚠️ Một giả định đội lốt kết luận | `docs/12` §4.1(a) **mặc định** rằng mặt nhỏ hỏng vì "mất thông tin" mà **chưa kiểm chứng** → chính là chỗ 6C phải sửa |

---

<a name="phần-d"></a>
# PHẦN D — GIAI ĐOẠN 6C: CHẨN ĐOÁN CƠ CHẾ HỎNG

*(31/07/2026 · tài liệu gốc: `docs/14-KetQuaChanDoan6C.md`)*

> **Đây là chỗ đồ án chuyển từ "thử rồi giải thích" sang "giải thích rồi mới thử".**

## D.0 Đầu — nhận ra cái gì không ổn

🟢 **Nói đơn giản.** Sau 6B, nhóm biết một sự thật: **mặt nhỏ làm hệ thống mù**. Nhưng biết *hiện tượng* không có nghĩa là biết *nguyên nhân*. Giống bác sĩ thấy bệnh nhân sốt — sốt vì nhiễm trùng hay sốt vì siêu vi thì cách chữa hoàn toàn khác nhau. Chữa nhầm thì vừa mất thời gian vừa có thể làm nặng thêm.

Ở đây có **hai chẩn đoán khả dĩ**, và chúng dẫn tới hai cách chữa khác nhau **một trời một vực**:

| | Chẩn đoán 1 — **"Mất thông tin"** | Chẩn đoán 2 — **"Lạ mắt"** |
|---|---|---|
| Nội dung | Mặt 24 pixel thì chi tiết **thật sự đã mất**, phóng to lên không tạo lại được | Mặt phóng to trông "lạ" so với những gì mạng từng học (mượt bất thường, có vệt nội suy) nên mạng phản ứng sai |
| Ví von | Ảnh chụp thiếu nét, không có gì để phục hồi | Ảnh vẫn đủ nét nhưng chụp dưới ánh đèn màu lạ, máy chưa quen |
| Cách chữa | **Phải sửa kiến trúc mạng** — tốn cả tuần | **Chỉnh lại vài con số thống kê** — tốn 5 phút |

🔴 **Tên kỹ thuật:** **H_info** (information loss) vs **H_shift** (distribution shift). `docs/12` §4.1(a) đã **mặc định H_info** mà chưa kiểm chứng — một giả định đội lốt kết luận, và là điều reviewer bắt được đầu tiên.

## D.1 Giữa — bảy quy tắc tự đặt ra trước khi bắt đầu

Bảy quy tắc này là ranh giới giữa nghiên cứu chuyên nghiệp và dò tìm nghiệp dư. Vi phạm bất kỳ điều nào thì kết quả **không dùng được cho bài báo**.

| # | Nguyên tắc | Vì sao |
|---|---|---|
| **N1** | **Nghịch lý trước, can thiệp sau.** Không thêm/bớt lớp nào trước khi trả lời được "hỏng vì cơ chế gì" | Can thiệp là *phép thử* cho giả thuyết, không phải mục đích |
| **N2** | **Ghi dự đoán ra file TRƯỚC khi chạy**, có ngày giờ, không sửa về sau | Chặn việc hợp lý hoá ngược sau khi thấy kết quả. Rẻ nhất, hiệu lực cao nhất |
| **N3** | **Mỗi can thiệp phải có một dòng đối chứng** — làm cùng lượng việc nhưng thiếu đúng cơ chế đang xét | Không có đối chứng thì con số đo được diễn giải kiểu gì cũng được |
| **N4** | **Kết quả âm được giữ nguyên trong báo cáo** | Đây là điểm mạnh, không phải điểm yếu |
| **N5** | **Chống rò rỉ dữ liệu bằng CODE, không bằng trí nhớ** | Rò rỉ **không nhìn thấy được bằng mắt** — hậu quả duy nhất là kết quả đẹp lên khó giải thích |
| **N6** | **Mỗi biến thể kiến trúc có ngưỡng riêng** | Đổi kiến trúc là đổi thang similarity. Dùng chung ngưỡng là lỗi phương pháp |
| **N7** | **Trước khi kết luận, liệt kê mọi cách giải thích khác và loại từng cái bằng số** | Chính là mục "alternative explanations" reviewer tìm đầu tiên |

🟡 **N2 giải thích cho người ngoài ngành:** nếu chạy thí nghiệm trước rồi mới giải thích, thì bộ não người sẽ **luôn** tìm ra một lời giải thích nghe hợp lý cho bất kỳ kết quả nào — kể cả kết quả ngẫu nhiên. Ghi dự đoán ra trước rồi khoá lại là cách duy nhất tự bắt được mình.

**Cách thực thi N5 (chống rò rỉ) — bằng code:**

Chia LFW thành tập học **rời hẳn** 70 danh tính dùng để đánh giá (20 đã enroll + 50 người lạ):

| | Số ID | Số ảnh |
|---|---|---|
| LFW toàn bộ | 5 749 | — |
| Loại ra (tập đánh giá) | 70 | — |
| **Tập học** | **5 679** | **12 017** |

Hàm `assert_no_leakage()` đọc `data/dataset_manifest.json`, so giao và **ném lỗi dừng chương trình** nếu khác rỗng. Được gọi ở **dòng đầu** của mọi script train.

## D.2 Giữa — năm thí nghiệm chẩn đoán

> **Tổng thời gian máy dưới 10 phút. Không train một trọng số nào.** D1 chỉ đọc file trọng số; D2 chỉ forward; D3 chỉ tính lại thống kê BatchNorm.

---

### 🔬 D1 — Lớp FC 12.85 triệu tham số thực sự làm gì?

**Nghịch lý.** 29.47% tham số nằm trong một lớp mà ngành CNN tổng quát đã bỏ từ 2015.

**Hai giả thuyết cạnh tranh:**

| | **H_spatial** | **H_thua** |
|---|---|---|
| Nội dung | FC đang học **trọng số theo vị trí** — mỗi ô trong lưới 7×7 ứng một vùng khác nhau trên mặt | FC đối xử **gần như đều** mọi vị trí, tức ≈ GAP kèm 12.58M tham số thừa |
| Hệ quả | Không cắt được | Cắt được gần như miễn phí |

**Cách đo.**

🟡 Sau khi ảnh mặt 112×112 đi qua toàn bộ mạng, nó biến thành một khối 3 chiều kích thước **(512, 7, 7)** — hiểu là **512 "bản đồ" nhỏ, mỗi bản đồ là một lưới 7×7 ô**. Lớp `Flatten` trải phẳng khối này thành 512×7×7 = **25 088** con số, rồi lớp `Linear(25088→512)` gộp lại thành 512 số cuối cùng.

Vì `Flatten` duyệt theo thứ tự C-H-W (kênh → hàng → cột), cột thứ `c·49 + h·7 + w` của ma trận trọng số (512 × 25088) chính là trọng số nối kênh `c` tại ô `(h, w)`. Reshape ma trận về `(512, 512, 7, 7)`, lấy chuẩn Frobenius trên hai trục đầu → **49 con số = sức nặng mạng dồn vào từng ô của lưới 7×7**.

🔴 **Chốt chặn phương pháp.** Toàn bộ kết luận dựa vào đúng **một giả định**: thứ tự Flatten là C-H-W. Nên giả định đó được kiểm chứng **bằng code** (`verify_flatten_order()`), không bằng tài liệu. Lý do: nếu sai, heatmap thu được là **rác nhưng vẫn trông như một heatmap hợp lệ** — kiểu lỗi không nhìn thấy được.

**Kết quả** (đối chiếu với dự đoán đã ghi trước):

| Đại lượng | Giá trị | Dự đoán ghi trước | Đúng? |
|---|---|---|---|
| Tỉ lệ max/min giữa 49 ô | **2.10×** | 1.5 – 3.0× | ✅ |
| Độ lệch chuẩn tương đối | **0.162** | 0.10 – 0.30 | ✅ |
| Ô mạnh nhất | **(hàng 4, cột 3)** | hàng 2–4, cột 3–5 | ⚠️ lệch 1 hàng xuống |
| Ô yếu nhất | (hàng 0, cột 0) — góc trên trái | 4 góc | ✅ |
| Tâm 3×3 / 4 góc | 1.62× | — | |

Bản đồ chuẩn hoá (trung bình = 1) — trơn, có cấu trúc rõ, **không nhiễu**:

```
hàng 0 (trán/tóc) : 0.57  0.70  0.80  0.88  0.87  0.78  0.70
hàng 1            : 0.76  0.91  0.98  1.04  1.02  0.99  0.92
hàng 2            : 0.82  1.00  1.10  1.16  1.12  1.11  1.00
hàng 3 (mắt/mũi)  : 0.84  1.05  1.14  1.18  1.15  1.16  1.06
hàng 4 (mũi/miệng): 0.85  1.03  1.18  1.20  1.18  1.20  1.05
hàng 5            : 0.79  1.01  1.14  1.18  1.16  1.14  1.02
hàng 6 (cằm)      : 0.68  0.93  1.11  1.18  1.16  1.09  0.91
```

**Đọc kết quả — ba điều, mỗi điều dẫn tới một hệ quả thiết kế:**

**(a) Vị trí CÓ ý nghĩa, nhưng ý nghĩa nhỏ.** Chênh 2.1× là thật và có cấu trúc (không phải nhiễu), nên GAP — vốn ép mọi ô về đúng một trọng số — sẽ mất một phần thông tin. Nhưng **2.1× quá nhỏ để biện minh cho 12.85M tham số**: cùng hiệu ứng đó có thể tái tạo bằng một lớp depthwise 7×7 (GDC) tốn ~26 nghìn tham số — **rẻ hơn gần 500 lần**.
→ **Dự đoán cụ thể cho 6D: E2 (GDC) ≥ E1 (GAP), và cả hai cùng gần baseline.**

**(b) Cấu trúc thu được khớp với giải phẫu khuôn mặt sau khi align.** Hàng 0 (trán/tóc/nền) yếu rõ rệt — 0.57 ở góc trái, thấp nhất bảng; vùng giữa từ hàng 2 đến hàng 5 đều ≥ 1.1. Điều này **không được lập trình vào mạng** — nó xuất hiện từ dữ liệu.
→ Đây là **bằng chứng gián tiếp rằng phép align 5 điểm đang đặt các vùng giải phẫu vào đúng vị trí ổn định giữa các ảnh**. Nếu align sai lệch nhiều, bản đồ sẽ **phẳng** vì không ô nào ứng với một vùng cố định.

**(c) Chỗ dự đoán SAI, và nó đáng ghi lại.** Dự đoán ghi trước là đỉnh nằm ở vùng mắt/sống mũi (hàng 2–3); thực tế đỉnh ở **hàng 4 (mũi/miệng)** và toàn bộ nửa dưới khuôn mặt mạnh hơn nửa trên.
→ Cho thấy trực giác *"mắt là vùng quan trọng nhất"* — đúng với thị giác người — **không tự động đúng với mạng đã học**. Lý giải khả dĩ (chưa kiểm chứng, ghi ở mục hạn chế): hàng trên của ảnh đã align chứa tóc và nền, hai thứ **thay đổi mạnh giữa các ảnh của cùng một người**, nên mạng học cách hạ trọng số ở đó.

🟢 **Nói lại D1 bằng lời thường:** nhóm mở nắp cái máy, nhìn vào phần chiếm gần một phần ba trọng lượng, và hỏi "cái này có làm việc gì thật không". Câu trả lời: **có, nhưng ít** — và cái ít đó có thể làm bằng một linh kiện rẻ hơn 500 lần. Ngoài ra còn phát hiện thêm một chuyện thú vị: **máy nhìn vào nửa dưới khuôn mặt nhiều hơn nửa trên**, ngược với cách con người nhìn.

**Giá trị kèm theo:** heatmap này trả lời được câu hỏi *"mạng nhìn vào đâu trên khuôn mặt"* **bằng chính trọng số của nó** — không cần Grad-CAM, không cần chạy ảnh nào.

---

### 🔬 D2 — Mặt nhỏ và ảnh nhoè hỏng theo hai cơ chế khác nhau?

**Nghịch lý.** `blur13` giữ recall 0.9943; `small24_blur7` chỉ còn 0.16 (AdaFace) / 0.53 (ArcFace). **Cả hai đều là phép lọc thông thấp, cả hai detector không sót ảnh nào.** Vậy vì sao chênh gần gấp đôi?

🟡 **"Phép lọc thông thấp" nghĩa là gì:** phép biến đổi giữ lại phần thay đổi chậm (vùng màu lớn, hình dạng tổng thể) và loại bỏ phần thay đổi nhanh (cạnh sắc, kết cấu da, chi tiết nhỏ). Cả làm mờ lẫn thu nhỏ đều thuộc loại này — nên nghịch lý càng đáng ngờ.

**Chữ ký dự đoán của hai giả thuyết:**

| | H_info | H_shift |
|---|---|---|
| Chữ ký | Phân kỳ **tăng dần đều** qua các stage | Phân kỳ **đã lớn ngay stage 1–2** rồi đi ngang |

**Cách đo.** Với **cùng một ảnh gốc**, tạo hai đầu vào 112×112 (bản sạch / bản suy giảm), đăng ký forward hook trên output từng stage, đo **phân kỳ tương đối** `‖a_sạch − a_suygiảm‖ / ‖a_sạch‖`. 200 ảnh test, AdaFace IR-50.

🟡 *Forward hook* = một cái "móc" cài vào giữa mạng để chụp lại giá trị đi qua tại điểm đó, không làm thay đổi gì.
*Phân kỳ tương đối* = mức lệch giữa hai tín hiệu, chia cho độ lớn của tín hiệu gốc — để so được giữa các tầng có thang giá trị khác nhau.

🔴 **Ba chốt chặn — mỗi cái chặn một cách hiểu sai:**

1. **Dùng chung một phép align** — landmark lấy từ ảnh sạch, áp cho cả bản suy giảm. Nếu để detector chạy lại trên ảnh xấu thì chênh lệch đo được **lẫn cả sai số hình học của align**.
2. **Có dòng đối chứng `blur13`** (N3) — ta *biết* nó vô hại. Không có nó thì con số phân kỳ của `small24_blur7` **diễn giải kiểu gì cũng được**.
3. **Chuẩn hoá theo phân kỳ ở ĐẦU VÀO.** Hai điều kiện phá pixel ở mức khác nhau ngay từ đầu; so activation thô là so hai thứ xuất phát từ hai điểm khác nhau. Chỉ tỉ số `phân kỳ_stage / phân kỳ_đầu_vào` mới trả lời được câu hỏi thật: **mạng khuếch đại hay dập tắt nhiễu loạn khi đi sâu?**

**Kết quả thô:**

| Điều kiện | đầu vào | stem | stage1 | stage2 | stage3 | stage4 | cos(embedding) |
|---|---|---|---|---|---|---|---|
| `blur13` *(đối chứng)* | 0.158 | 0.108 | 0.397 | 0.657 | 0.490 | 0.600 | **0.8779** |
| `small28` | 0.291 | 0.179 | 0.567 | 0.979 | 0.884 | 1.154 | 0.4288 |
| `small24_blur7` | 0.326 | 0.195 | 0.596 | 1.036 | 0.954 | **1.232** | **0.3133** |

**Sau khi chia cho phân kỳ đầu vào — mạng khuếch đại bao nhiêu lần:**

| Điều kiện | stem | stage1 | stage2 | stage3 | **stage4** |
|---|---|---|---|---|---|
| `blur13` | 0.68 | 2.51 | 4.15 | 3.10 | **3.80** |
| `small28` | 0.61 | 1.95 | 3.36 | 3.04 | **3.96** |
| `small24_blur7` | 0.60 | 1.83 | 3.18 | 2.93 | **3.78** |

**Đối chiếu dự đoán — có 2/6 sai:**

| Dự đoán | Thực tế | |
|---|---|---|
| Cả hai phân kỳ đáng kể ngay stage 1 (0.25–0.60) | 0.397 và 0.596 | ✅ |
| Chênh lệch ở stage 4 ≥ 1.5× | **2.05×** | ✅ |
| `blur13` ở stage 4 < 0.45 | **0.600** | ❌ |
| `small24_blur7` ở stage 4 > 0.70 | **1.232** | ✅ |
| `small24_blur7` tăng **đơn điệu** qua các stage | tăng nhưng **tụt ở stage 3** rồi vọt lại | ❌ |
| `blur13` đi ngang / giảm sau stage 2 | đúng: 0.657 → 0.490 → 0.600 | ✅ |

**Phán định theo quy tắc ghi trước: nghiêng H_info.**

**Nhưng có một quan sát KHÔNG nằm trong dự đoán, và nó quan trọng hơn cả phán định trên:**

> **Hệ số khuếch đại ở stage cuối gần như BẰNG NHAU cho cả ba điều kiện: 3.80 / 3.96 / 3.78.**
> Và tỉ số phân kỳ ở stage 4 (**2.05×**) gần đúng bằng tỉ số phân kỳ ngay tại **đầu vào** (0.326 / 0.158 = **2.06×**).

🟢 **Nghĩa là gì, nói bằng lời thường:** ai cũng tưởng mạng "càng đi sâu càng làm hỏng thêm" khi gặp ảnh mặt nhỏ. **Không phải.** Mạng đối xử với mọi ảnh xấu như nhau — nó phóng đại sai lệch lên đúng khoảng 3.8 lần bất kể ảnh xấu kiểu gì. **Toàn bộ chênh lệch giữa "vô hại" và "chí mạng" đã có sẵn từ trước khi mạng chạm vào ảnh** — nằm ở chính mức pixel.

🔴 Đây là điều mà **chỉ có dòng đối chứng + phép chuẩn hoá theo đầu vào mới lộ ra**. Nhìn riêng cột `small24_blur7` thì ta sẽ kể một câu chuyện về "độ sâu khuếch đại lỗi" — **hoàn toàn không có trong dữ liệu**.

**Hệ quả:** D2 **không** phân định được H_info với H_shift. Nó **thu hẹp** câu hỏi lại: chênh lệch nằm ở đầu vào, nên câu hỏi trở thành *"phần chênh lệch ở đầu vào đó là thông tin đã mất hẳn, hay chỉ là thống kê lạ mà mạng chưa từng thấy?"* — và đó chính xác là câu hỏi D3 trả lời.

*Quan sát bổ sung này được ghi vào JSON dưới khoá `unanticipated_observation` và **không** được dùng để sửa quy tắc phán định — quy tắc giữ nguyên như lúc viết, kể cả khi nó dẫn tới một kết luận mà chính tài liệu này đang làm nhẹ đi.*

---

### 🔬 D3 — Thí nghiệm 5 phút có khả năng giết chết một tuần công việc

**Ý tưởng.**

🟢 Trước khi bỏ cả tuần đi sửa cấu trúc máy, thử cách rẻ nhất: **chỉnh lại vài con số chuẩn hoá bên trong máy** cho hợp với loại ảnh mới. Nếu chỉ vậy mà máy tốt lên thì **không cần sửa cấu trúc gì cả** — và cả kế hoạch một tuần kia là công dã tràng.

🟡 **BatchNorm là gì.** Là một lớp nằm rải khắp mạng, có nhiệm vụ chuẩn hoá tín hiệu đi qua nó về một thang cố định — giống như "chỉnh âm lượng tự động" giữa các tầng. Để làm được, nó lưu hai con số học được từ dữ liệu huấn luyện: `running_mean` (giá trị trung bình) và `running_var` (độ dao động). Nếu ảnh mới có thống kê khác hẳn ảnh huấn luyện, hai con số này lệch → lớp chuẩn hoá làm sai.

🔴 **Thao tác.** Chỉ tính lại `running_mean` / `running_var` của **78 lớp BatchNorm** trên phân bố ảnh suy giảm. **Không train một trọng số nào. Không gradient. Không optimizer.** Reset running stats → `model.train()` chỉ cho BN → forward ~2000 ảnh với `no_grad` → `model.eval()`.

> **Một thí nghiệm 5 phút có khả năng phủ định một tuần công việc thì phải chạy TRƯỚC, không phải sau. Đây là toàn bộ lý do 6C tồn tại.**

**Bốn chốt chặn:**

| | Nội dung |
|---|---|
| **N5** | Ảnh hiệu chỉnh lấy từ `trainset_manifest.json` — 5 679 ID rời hẳn tập đánh giá; `assert_no_leakage()` ở dòng đầu |
| **N3** | Đo lại trên **cả** ảnh sạch và `blur13`. BN mới ảnh hưởng mọi đầu vào — mặt nhỏ tốt lên mà ảnh sạch tệ đi thì đó là **đánh đổi**, không phải cải thiện |
| **N6** | Ngưỡng riêng cho từng mô hình, chốt trên điều kiện sạch rồi áp cho mọi điều kiện *(ngoài đời không ai biết trước hôm nay camera mờ bao nhiêu để chỉnh ngưỡng theo)* |
| — | Chỉ số chính **độc lập ngưỡng**: `genuine_mean` và AUC. Recall chỉ là số phụ |

*Gallery được tính **lại** bằng chính mô hình đã hiệu chỉnh — đổi model thì ngoài đời phải enroll lại; so gallery cũ với probe mới là so hai không gian embedding khác nhau.*

**Kết quả — ngược hẳn dự đoán.**

Mô hình gốc (ngưỡng riêng 0.270):

| Điều kiện | genuine_mean | AUC | macro-recall |
|---|---|---|---|
| clean | 0.7385 | 0.9999 | 0.9952 |
| blur13 | 0.6694 | 0.9994 | 0.9952 |
| `small24_blur7` | 0.2592 | 0.9830 | 0.3869 |

Sau hiệu chỉnh BN trên **1 965 ảnh suy giảm** (ngưỡng riêng 0.390):

| Điều kiện | genuine_mean | AUC | macro-recall |
|---|---|---|---|
| clean | 0.6864 *(−0.052)* | 0.9980 | 0.9924 |
| blur13 | 0.6236 *(−0.046)* | 0.9965 | 0.9835 |
| `small24_blur7` | **0.1680** *(−0.091)* | **0.9107** *(−0.072)* | **0.0066** |

> Dự đoán ghi trước là **tăng 0.03 – 0.12**. Thực tế **giảm 0.091**. Không chỉ sai về độ lớn mà **sai cả dấu** — chỗ dự đoán sai nặng nhất của cả giai đoạn 6C.

**Loại trừ cách giải thích khác (N7) — hai dòng đối chứng bắt buộc.**

Một kết quả âm mạnh như trên có **hai cách giải thích tầm thường** phải loại trước khi được phép kết luận bất cứ điều gì:

- **(a)** *"Bất kỳ phép tính lại thống kê nào trên ~2k ảnh LFW cũng phá mạng"* — vì ta đang thay thống kê ước lượng từ MS1MV2 (hàng triệu ảnh) bằng thống kê từ một tập nhỏ và hẹp. → Đối chứng: hiệu chỉnh trên **1 988 ảnh SẠCH**, mọi thứ khác giữ nguyên.
- **(b)** *"Thiếu mẫu nên ước lượng phương sai bị nhiễu"* → Đối chứng: lặp lại với **8 000 ảnh**.

| Phép hiệu chỉnh | clean genuine | clean AUC | `small24_blur7` genuine | `small24_blur7` AUC |
|---|---|---|---|---|
| — *(mô hình gốc)* | 0.7385 | 0.9999 | 0.2592 | 0.9830 |
| **1 988 ảnh SẠCH** *(đối chứng a)* | 0.7324 | 0.9997 | 0.2357 | 0.9729 |
| 1 965 ảnh suy giảm | 0.6864 | 0.9980 | **0.1680** | **0.9107** |
| 7 890 ảnh suy giảm *(đối chứng b)* | 0.6849 | 0.9979 | **0.1661** | **0.9092** |

**Đối chứng (a) là mấu chốt.** Hiệu chỉnh BN **tự nó gần như vô hại**: làm trên ảnh sạch chỉ khiến AUC nhúc nhích 0.9999 → 0.9997, macro-recall **không đổi một phần vạn nào**. Vậy thiệt hại ở dòng dưới **không** đến từ "tính lại thống kê trên tập nhỏ", mà đến **đúng từ việc kéo thống kê về phía phân bố suy giảm**.

**Đối chứng (b) đóng nốt lối thoát còn lại.** Gấp **4 lần** số ảnh (1 965 → 7 890) làm kết quả xê dịch đúng 0.002 trên genuine_mean và 0.0015 trên AUC — nằm trong nhiễu. **Thiếu mẫu không phải nguyên nhân**; con số đã hội tụ từ 2 000 ảnh.

**Kết luận D3:**

> **Thích ứng thống kê BatchNorm về phía phân bố ảnh mặt nhỏ không những không cứu được, mà còn PHÁ THÊM** — AUC 0.9830 → 0.9107, similarity cặp đúng người mất 35% giá trị. Trong khi đúng phép hiệu chỉnh ấy làm trên ảnh sạch thì gần như không để lại dấu vết.

🔴 **Cơ chế khả dĩ (ghi rõ là suy luận, chưa kiểm chứng riêng):** trọng số của mạng đã được học **đồng thời** với thống kê BN của MS1MV2. Thay thống kê đó bằng thống kê của một miền khác đặt mọi tầng sau vào một thang chuẩn hoá mà trọng số **chưa từng thấy** — và mất mát do lệch thang lớn hơn phần lợi thu được từ việc khớp miền. Đây cũng là lý do AdaBN chỉ hiệu quả khi lệch miền **nhẹ**.

**Hệ quả trực tiếp:** nhánh multi-scale (E7) **được biện minh bằng bằng chứng, không phải bằng trực giác** — cách chữa rẻ đã được thử một cách nghiêm túc và thất bại.

---

### 🔬 D4 — Tách "mất thông tin" khỏi "lệch thống kê"

**Vì sao phải có D4.** D3 chỉ bác được **một cách chữa cụ thể** của H_shift (thống kê bậc 1–2), chưa bác được **bản thân H_shift**: vẫn có thể lập luận rằng lệch phân bố là thật, chỉ có điều BN không mô tả nổi nó.

**Thiết kế.** Mọi cánh đều thu ảnh về **cùng một số pixel bằng cùng một phép INTER_AREA** — tức đi qua **cùng một nút cổ chai thông tin** — và chỉ khác nhau ở cách **phóng ngược lên**: `nearest` / `linear` / `cubic` / `lanczos4` / `linear+unsharp`. **Biến độc lập duy nhất là thống kê tầng thấp.**

🟡 *Nội suy (interpolation)* = cách "đoán" giá trị pixel mới khi phóng to ảnh. `nearest` = lấy đúng pixel gần nhất (tạo khối vuông răng cưa). `linear`/`cubic`/`lanczos4` = trộn nhiều pixel lân cận theo công thức ngày càng phức tạp (mượt hơn). `unsharp` = làm nét thêm sau khi phóng.

**Bản v1 TỰ VÔ HIỆU — và vì sao vẫn giữ trong báo cáo.**

Bản v1 suy giảm ảnh gốc rồi detect + align lại. Kết quả: biên độ tỉ lệ năng lượng tần số cao giữa các kernel chỉ **0.0061**, **dưới ngưỡng 0.02 mà chính nhóm đã ghi trước** → **thí nghiệm không có biến độc lập**, vì phép align cuối cùng resize vùng mặt về 112px và xoá gần hết dấu vết của kernel. Theo đúng quy tắc đã ghi, v1 bị tuyên **VÔ HIỆU** và không được dùng để kết luận gì.

**Giữ lại vì hai lý do:** (i) đó là bằng chứng rằng điều kiện tiên quyết **thật sự có hiệu lực** chứ không phải câu chữ trang trí; (ii) v1 cho một kết quả riêng vẫn đúng: cánh `nearest` làm **detector sập hoàn toàn — 0/868 ảnh tìm thấy mặt**. Thống kê tầng thấp ảnh hưởng **rất mạnh tới detector**, dù chưa nói được gì về embedder. Hai khâu hỏng theo hai kiểu khác nhau.

**v2 — hai điểm vận hành.** Áp phép thu-phóng **ngay trên crop 112×112 đã align**, nên kernel là thứ cuối cùng chạm vào tensor đầu vào. Biên độ tần số cao đạt 0.098–0.138 ≫ 0.05 → **điều kiện tiên quyết đạt**.

**(a) 24 px trên crop** — recall vẫn 0.9952, tức đang thử ở chỗ **model chưa hỏng**:

| Cánh | tần số cao | genuine | AUC |
|---|---|---|---|
| *(ảnh sạch, mốc trên)* | 0.2004 | 0.7385 | 0.9999 |
| nearest | 0.2971 | 0.5782 | 0.9985 |
| linear | 0.1664 | 0.5831 | 0.9987 |
| cubic | 0.1599 | 0.5871 | 0.9988 |
| lanczos4 | 0.1593 | 0.5815 | 0.9986 |
| linear+unsharp | 0.1717 | 0.5835 | 0.9988 |

Biên độ genuine **0.0089** → khớp dự đoán, phán định **H_info**.

**(b) 11 px trên crop** — mức tương đương `small24_blur7`, tức **đúng điểm hỏng**:

| Cánh | tần số cao | lệch so ảnh sạch | genuine | AUC | macro-recall |
|---|---|---|---|---|---|
| nearest | 0.2712 | **0.0708** | **0.1485** | 0.8875 | 0.4470 |
| linear | 0.1739 | 0.0265 | 0.1997 | 0.9632 | 0.6898 |
| cubic | 0.1731 | 0.0273 | **0.2172** | **0.9691** | 0.7369 |
| lanczos4 | 0.1729 | 0.0275 | 0.2117 | 0.9643 | 0.7475 |
| linear+unsharp | 0.1838 | **0.0166** | 0.1897 | 0.9567 | 0.6771 |

Biên độ genuine **0.0687** > ngưỡng 0.04 → **theo đúng quy tắc ghi trước, phán định "H_shift còn sống"**, và **dự đoán của nhóm lại sai một lần nữa**.

**Nhưng cơ chế đi NGƯỢC lại chính phán định đó (N7).** Phán định trên chỉ nói "kết quả phụ thuộc vào kernel". Nó **không** nói phụ thuộc **theo hướng nào** — và hướng mới là chỗ H_shift chết:

> **H_shift dự đoán:** thống kê càng gần ảnh thật thì càng tốt → cột "lệch so ảnh sạch" phải **tương quan âm** với genuine.
>
> **Thực tế:** `linear+unsharp` **gần ảnh sạch nhất** (lệch 0.0166) nhưng chỉ xếp **thứ 4/5** (0.1897) — **thua cả `linear`** mà nó sinh ra để sửa. Còn `cubic` lệch **gấp 1.6 lần** unsharp lại **tốt nhất**.

🟢 **Nói bằng lời thường:** giả thuyết "ảnh trông lạ nên máy nhầm" dự đoán rằng làm ảnh trông **giống ảnh thật hơn** thì máy phải nhận tốt hơn. Nhóm làm đúng thế — và máy nhận **tệ đi**. Tức nguyên nhân nằm ở chỗ khác.

**Trạng thái ghi vào báo cáo, không làm tròn theo hướng có lợi:**

| | |
|---|---|
| Theo quy tắc đăng ký trước | H_shift **chưa bị loại** ở điểm vận hành 11px |
| Theo hướng của hiệu ứng | Cơ chế quan sát được **mâu thuẫn** với H_shift; giải thích khớp hơn là "chất lượng tái tạo" (một dạng H_info) |
| Mức tin cậy | Phần diễn giải này hình thành **SAU khi thấy số liệu** → nó là **giả thuyết cho lần sau**, không phải kết luận đã kiểm chứng |

---

### 🔬 D5 — Đóng nốt lỗ hổng mà D4 để lại

**Vì sao có D5.** Quan sát ở §D4 hình thành **sau khi thấy số liệu** — đúng quy trình thì **không được dùng trực tiếp để kết luận**, phải kiểm lại bằng một thí nghiệm mới. D5 là phép kiểm đó.

**Thiết kế — một chốt chặn logic sạch hơn D4.** Giữ nguyên cánh `nearest` (tệ nhất nhóm D4), **cộng thêm Gaussian blur** ở hai liều (σ = 0.8 và 1.6).

> **Điểm mấu chốt: blur chỉ có thể XOÁ thông tin, không thể tái tạo thông tin đã mất.** Khác với `cubic`/`lanczos4` vốn là phép nội suy có thể bị nghi ngờ là "tái tạo tín hiệu thật". Đây là cách duy nhất đổi thống kê tầng thấp mà **không để lại kẽ hở "có lẽ nó thêm thông tin thật"**.

**Đăng ký trước (N2):** `recovery = (gen[nearest_smooth] − gen[nearest]) / (gen[cubic] − gen[nearest])`.
≥ 0.5 ở cả hai liều và tăng theo liều → H_shift còn sống. < 0.2 ở cả hai liều → H_shift bị loại.

**Kết quả — recovery ÂM ở liều thấp:**

| Cánh | tần số cao | genuine | AUC | macro-recall | recovery |
|---|---|---|---|---|---|
| `nearest` *(mốc dưới)* | 0.2712 | 0.1485 | 0.8875 | 0.4470 | 0 *(định nghĩa)* |
| `nearest_smooth_lo` (σ=0.8) | 0.1651 | **0.1274** | 0.8448 | **0.2988** | **−0.3071** |
| `nearest_smooth_hi` (σ=1.6) | 0.1614 | 0.1599 | 0.9159 | 0.5337 | **0.1659** |
| `linear` | 0.1739 | 0.1997 | 0.9632 | 0.6898 | — |
| `cubic` *(mốc trên)* | 0.1731 | 0.2172 | 0.9691 | 0.7369 | 1 *(định nghĩa)* |

Điều kiện tiên quyết đạt: tần số cao giảm đơn điệu theo liều (0.2712 → 0.1651 → 0.1614), **vượt xuống dưới cả `linear`/`cubic`** — tức thống kê tầng thấp thực sự đã dịch chuyển đúng hướng H_shift đòi hỏi, **còn nhiều hơn cần thiết**.

**Cả hai liều đều dưới ngưỡng 0.2 → theo đúng quy tắc đã đăng ký, H_shift BỊ LOẠI.**

**Điều đáng chú ý hơn cả ngưỡng:** ở liều thấp, recovery **âm** — làm mượt `nearest` khiến kết quả **tệ hơn chính `nearest`** (macro-recall 0.4470 → 0.2988), dù thống kê đã xích gần `linear`/`cubic` hơn.

> Đây là bằng chứng trực tiếp, không chỉ là "không giúp gì", mà là **thống kê tầng thấp tự nó không phải biến quyết định** — nếu nó là biến quyết định thì xích gần thống kê mục tiêu phải luôn có lợi hoặc trung tính, **không thể có lợi âm**.

*Đối chứng có sẵn (N3): `nearest`, `linear`, `cubic` lấy lại nguyên số từ D4 — cả ba khớp **tuyệt đối** (0.1485 / 0.1997 / 0.2172), xác nhận hai thí nghiệm đo đúng cùng một hệ thống.*

---

## D.3 Đuôi — câu phát biểu cơ chế, và điều CHƯA chứng minh được

### 🚩 Kết quả chính của 6C

> **Chế độ hỏng chủ đạo là kích thước khuôn mặt, không phải độ nhoè; nguyên nhân là THÔNG TIN đã mất ở mức pixel chứ không phải lệch phân bố thống kê — nên phải chữa bằng KIẾN TRÚC, và mọi cách chữa bằng chuẩn hoá đều đã được thử và thất bại.**

**Năm bằng chứng độc lập chống lưng, không cái nào một mình đủ:**

1. **D2** — mạng khuếch đại mọi nhiễu loạn theo **cùng hệ số ≈3.8×**; chênh lệch đã có sẵn ở mức pixel.
2. **D3** — thích ứng BN về phía mặt nhỏ làm AUC **tụt 0.983 → 0.911**; hai dòng đối chứng loại trừ cả "lỗi phương pháp" lẫn "thiếu mẫu".
3. **D4-v2 @24px** — đổi hẳn kiểu thống kê tầng thấp gần như **không đổi kết quả** (biên độ 0.0089).
4. **D4-v2 @11px** — bơm tần số cao (`unsharp`) làm kết quả **tệ đi**, tức thứ H_shift bảo là thiếu thì thêm vào lại có hại.
5. **D5 @11px** — làm mượt bằng blur (chỉ xoá được, không thêm được) cho **recovery âm** ở liều thấp → H_shift bị loại chính thức.

### Điều CHƯA chứng minh được — ghi để không tự lừa mình

- **D1 chỉ nói lớp FC lệch nhẹ theo vị trí; nó KHÔNG chứng minh GAP/GDC sẽ giữ được chất lượng** — đó là việc của E1/E2 ở 6D. D1 chỉ làm cho dự đoán trở nên **có căn cứ**.
- **D5 cô lập được "blur không giúp gì" nhưng CHƯA chỉ ra chính xác `cubic`/`lanczos4` tái tạo được đặc điểm gì mà `nearest` không có.** Đủ để chốt hướng chữa, chưa đủ để viết một cơ chế định lượng cho bài báo.
- **Toàn bộ 6C chạy trên suy giảm TỔNG HỢP từ LFW**, không phải ảnh camera thật.

---

<a name="phần-e"></a>
# PHẦN E — GIAI ĐOẠN 6D: CAN THIỆP VÀO KIẾN TRÚC

*(31/07 – 01/08/2026 · tài liệu gốc: `docs/15-KetQua6D.md`)*

## E.0 Đầu — vấn đề kỹ thuật phải gỡ trước

🟢 **Nói đơn giản.** Muốn biết một bộ phận trong máy có cần thiết không thì phải **tháo nó ra rồi thử**. Nhưng máy này không phải máy cơ khí — tháo một bộ phận ra thì cả máy **ngừng hoạt động ngay**, vì các phần còn lại đã được điều chỉnh để làm việc với đúng bộ phận đó. Muốn máy chạy lại thì phải **dạy lại từ đầu**, mà dạy lại thì cần siêu máy tính và hàng tuần lễ. Nhóm chỉ có một card đồ hoạ 4 GB.

🟡 **Nói kỹ hơn — nút thắt và ba mẹo gỡ.**

**Nút thắt:** bỏ block khỏi mạng pretrained thì mạng hỏng; train lại từ đầu thì bất khả thi với **4 GB VRAM**.

**Mẹo 1 — Kế thừa trọng số.** Mạng mới (student) **giữ nguyên trọng số** của mạng gốc (teacher) ở mọi phần có hình dạng khớp. Nên nó không bắt đầu từ số ngẫu nhiên mà đã ở gần đích ngay từ đầu → hội tụ rất nhanh.

**Mẹo 2 — Chưng cất thay vì phân loại.**

> **Chưng cất (knowledge distillation) là gì:** thay vì dạy mạng mới "bức ảnh này là ông A" (cần nhãn tên người), ta dạy nó **"với bức ảnh này, hãy cho ra dãy số giống hệt dãy số mà mạng gốc cho ra"**. Mạng gốc đóng vai thầy giáo, mạng mới là học trò.

Hàm mục tiêu: `loss = 1 − cos(student(x), teacher(x))` — càng nhỏ càng khớp thầy.

Ba lợi ích cộng dồn: **không cần nhãn danh tính** → không phải dựng lớp phân loại 5749 lớp (tiết kiệm VRAM) → và **không có đường nào để nhãn rò rỉ**.

**Mẹo 3 — Cache embedding teacher một lần.** Tính sẵn output của thầy cho toàn bộ ảnh train, lưu ra đĩa. Lúc train chỉ còn forward/backward của student → **teacher tốn 0 VRAM, 0 thời gian**.

🔴 **Kết quả gỡ nút:** dưới 3 GB VRAM, **~25 phút/biến thể** trên RTX 3050. Cấu hình chung cho **mọi** biến thể (không tune riêng, để biến độc lập là kiến trúc): `epochs=3`, `batch=32`, `lr=1e-3`, `seed=42`, AMP, 11 973 ảnh sạch từ 5 679 ID rời hẳn tập đánh giá. `assert_no_leakage()` ở dòng đầu.

---

## E.1 ⚠️ PHÁT HIỆN PHẢI ĐỌC TRƯỚC MỌI CON SỐ KHÁC

**E0 là dòng đối chứng: chưng cất mà KHÔNG đổi một lớp kiến trúc nào.**

🟢 **Nói đơn giản.** Trước khi thử tháo bộ phận nào, nhóm làm một phép thử kiểm tra: **dạy lại y hệt cái máy cũ, không tháo gì cả**. Về lý thuyết học trò phải giống hệt thầy. Kết quả:

| | Ảnh sạch | Ảnh xấu (mặt nhỏ + mờ) |
|---|---|---|
| Máy gốc (thầy) | 99.75% | **84.34%** |
| Máy dạy lại, y hệt cấu tạo (E0) | 99.75% | **69.00%** |

**Không đổi một con ốc nào mà mất 15.3 điểm phần trăm.** Vậy nếu không có phép thử này, mọi thiệt hại đo được về sau sẽ bị **đổ oan cho việc tháo bộ phận**, trong khi phần lớn là do **chính việc dạy lại**.

🟡 **Vì sao lại mất?** Vì bài học dùng để dạy lại **chỉ có ảnh sạch**. Không có bức ảnh mờ hay mặt nhỏ nào trong giáo trình. Nên học trò học được cách bắt chước thầy rất tốt **trên loại ảnh nó đã thấy**, nhưng không có sức ép nào bắt nó giữ lại khả năng của thầy **ngoài phạm vi đó**. Đây là một dạng **"quên do chưng cất"** (distillation forgetting) — khác quên thảm hoạ (catastrophic forgetting) kinh điển ở chỗ không có tác vụ thứ hai, chỉ đơn thuần là **vùng dữ liệu huấn luyện hẹp hơn nhiều** so với MS1MV2 gốc.

🔴 **Hệ quả phương pháp, không được bỏ qua:**

> **Mọi con số Δ trong PHẦN E chỉ có nghĩa SO VỚI E0 (0.6900), không phải so với teacher gốc (0.8434).** Nếu so E1–E8 trực tiếp với 0.8434 thì phần lớn khoảng cách sẽ bị **gán nhầm cho kiến trúc**, trong khi phần lớn thực ra do quy trình chưng cất.

**Đây chính là lý do quy tắc N3 bắt buộc phải có dòng đối chứng.** Và bản thân phát hiện này là một kết quả đáng báo cáo (N4) — xem PHẦN E.5 để biết nhóm đã chữa được bao nhiêu phần của nó.

---

## E.2 Giữa — nhóm BỚT: tại sao bớt, và bớt cái gì

🟢 **Tại sao lại đi BỚT chứ không THÊM?** Ba lý do:

1. **Câu hỏi từ 6A vẫn treo ở đó**: một lớp chiếm 29.47% tham số — nó có xứng đáng không? Chỉ có cách tháo ra mới biết.
2. **Bớt thì đo được ngay.** Bớt bao nhiêu tham số, nhanh lên bao nhiêu — đo được chính xác. Thêm thì phải chờ mạng học được cái mới, tốn thời gian và dễ nhập nhằng.
3. **Bớt có giá trị thực tế**: mạng nhẹ hơn thì chạy được trên máy yếu hơn, tốn ít điện hơn, phản hồi nhanh hơn.

🟡 **Sáu biến thể — mỗi cái trả lời đúng một câu hỏi khoa học:**

| # | Can thiệp | Câu hỏi khoa học nó trả lời |
|---|---|---|
| **E0** | *(đối chứng)* chưng cất, **không đổi kiến trúc** | Bao nhiêu phần chênh lệch là do **bản thân việc chưng cất**? |
| **E1** | `Flatten+FC` → **GAP**+FC | Lớp 25088→512 có cần thật không? |
| **E2** | `Flatten+FC` → **GDC**+FC | GAP có hại cho khuôn mặt không? **E1 vs E2 kiểm chứng trực tiếp luận điểm MobileFaceNet** |
| **E3** | stage3: 14 → 8 block | Stage sâu nhất có dư thừa? |
| **E4** | IR-26 (2,3,4,2) | Giới hạn nén ở đâu? |
| **E5** | E2 + E3 gộp | Hai cách cắt có cộng dồn? |

**Ba loại "đầu ra" (head) cần phân biệt rõ:**

| Tên | Cách hoạt động | Số tham số | Ví von |
|---|---|---|---|
| **Flatten+FC** *(bản gốc)* | Trải phẳng cả 512×7×7 = 25 088 số rồi cho một lớp dày đặc gộp lại | **12 846 592** | Mỗi ô trên lưới 7×7 có bộ trọng số riêng cho từng kênh — cực kỳ chi tiết, cực kỳ tốn |
| **GAP+FC** | **Lấy trung bình** cả lưới 7×7 thành 1 số cho mỗi kênh, rồi FC | **263 680** | Xoá sạch thông tin vị trí — "ở đâu trên mặt" không còn quan trọng |
| **GDC+FC** | Một lớp **depthwise 7×7**: mỗi kênh có một bộ 49 trọng số riêng cho 49 ô | **289 792** | Giữ lại thông tin vị trí, nhưng cực rẻ |

🟡 *GAP = Global Average Pooling. GDC = Global Depthwise Convolution. "Depthwise" nghĩa là mỗi kênh xử lý độc lập, không trộn với kênh khác — đó là lý do nó rẻ.*

**Số nền của các cấu hình độ sâu (tự đo, RTX 3050, batch 1, 112×112):**

| Cấu hình | #block | Params | vs base | GFLOPs | Latency |
|---|---|---|---|---|---|
| IR-50 (3,4,14,3) | 24 | 43 585 600 | 100.0% | 12.59 | 11.95 ms |
| IR-38 (3,4,8,3) | 18 | 36 496 960 | 83.7% | 9.82 | 9.29 ms |
| IR-26 (2,3,4,2) | 11 | 26 679 040 | 61.2% | 6.58 | 5.63 ms |

---

## E.3 Giữa — kết quả nhóm BỚT

| # | Biến thể | Kiến trúc | Params | Δparams | Latency | F1 clean | F1 mixed | **F1 mixed_hard** | **Δ vs E0** |
|---|---|---|---|---|---|---|---|---|---|
| **E0** | *(đối chứng)* | (3,4,14,3) flatten_fc | 43 585 600 | — | 33.14 ms | 0.9975 | 0.9406 | **0.6900** | — |
| E1 | GAP thay FC | (3,4,14,3) gap_fc | 31 002 688 | −28.9% | 26.71 ms | 0.9772 | 0.7698 | 0.4230 | **−26.70** |
| E2 | GDC thay FC | (3,4,14,3) gdc_fc | 31 028 800 | −28.8% | 27.25 ms | 0.9958 | 0.8754 | 0.5295 | **−16.05** |
| **E3** | stage3: 14→8 | (3,4,8,3) flatten_fc | 36 496 960 | −16.3% | 29.56 ms | 0.9963 | 0.9080 | **0.6139** | **−7.61** |
| E4 | IR-26 | (2,3,4,2) flatten_fc | 26 679 040 | −38.8% | **18.88 ms** | 0.9941 | 0.8826 | 0.5519 | −13.81 |
| E5 | GDC + stage3 | (3,4,8,3) gdc_fc | 23 940 160 | −45.1% | 35.80 ms | 0.9878 | 0.8402 | 0.4866 | −20.34 |

*Ngưỡng riêng từng biến thể (N6), chốt trên `clean`, ngân sách macro-FAR 0.01.*

**Ba điều kiện đánh giá — định nghĩa:**
- `clean` = ảnh nguyên bản
- `mixed` = trộn nhiều mức suy giảm vừa phải
- `mixed_hard` = suy giảm nặng (mặt nhỏ + mờ) — **đây là điều kiện phân biệt được các biến thể**, vì trên ảnh sạch thì gần như biến thể nào cũng ~0.99

---

### 📌 Phát hiện 1 — E2 > E1: vị trí CÓ quan trọng, đúng như D1 dự đoán trước khi chạy

🟢 Cắt lớp cuối bằng cách "lấy trung bình cả khuôn mặt" (E1) làm máy mù đi rất nhiều. Cắt bằng cách "vẫn nhớ từng vùng nhưng ghi gọn lại" (E2) thì đỡ hơn hẳn — **hơn 10 điểm phần trăm**, dù hai cách tiết kiệm gần bằng nhau (28.9% vs 28.8% tham số).

🔴 GDC vượt GAP ở **mọi** điều kiện, và **khoảng cách nới rộng khi ảnh xấu đi**: sạch +1.9pp → mixed_hard **+10.65pp**.

**Cơ chế:** khớp đúng những gì D1 chỉ ra. Vị trí trong lưới 7×7 *có* mang thông tin (tỉ lệ năng lượng 2.10×, có cấu trúc, không phải nhiễu). Khi ảnh suy giảm — tín hiệu danh tính đã yếu sẵn — **phần thông tin theo vị trí đó trở nên quan trọng hơn tỉ lệ với mức độ khan hiếm tín hiệu còn lại**. GAP xoá hẳn trục đó bằng phép trung bình đều; GDC giữ lại bằng ~26k tham số.

> **Đây là bằng chứng số trực tiếp ủng hộ lập luận MobileFaceNet cho đúng bài toán này** — khác với lời phê phán GAP chung chung, ở đây có phép đo trên chính mạng đang dùng, và **dự đoán được ghi TRƯỚC khi chạy** dựa trên D1.

---

### 📌 Phát hiện 2 (quan trọng nhất) — Cắt ĐỘ SÂU hiệu quả hơn cắt LỚP FC, đi ngược trực giác

🟢 **Trực giác nói gì:** lớp FC chiếm gần 30% trọng lượng máy, nên đó phải là chỗ dư thừa nhất, cắt đi là lời nhất.

**Thực tế ngược lại:** cắt bớt **chiều sâu** của máy (bỏ 6 tầng xử lý) tiết kiệm ít hơn (16.3% so với 28.8%) nhưng **hại ít hơn một nửa** (7.61 điểm so với 16.05 điểm).

> **Bài học: tham số nhiều KHÔNG đồng nghĩa với dư thừa.**

🔴 Xếp theo chỉ số hiệu quả **"pp mất trên mỗi % tham số cắt"** (thấp = hiệu quả hơn):

| Hạng | Biến thể | pp mất / % cắt |
|---|---|---|
| 1 | **E4** (IR-26) | **0.356** |
| 2 | E5 (GDC+stage3) | 0.451 |
| 3 | E3 (stage3 14→8) | 0.468 |
| 4 | E2 (GDC) | 0.557 |
| 5 | E1 (GAP) | 0.925 |

Nhóm cắt độ sâu (E3, E4) hiệu quả hơn nhóm cắt đầu ra (E1) theo chỉ số này ở **mọi** mức. E4 còn có **latency thấp nhất bảng (18.9 ms, −43% so với E0)** — ứng viên tốt nhất nếu ưu tiên tốc độ thời gian thực.

---

### 📌 Phát hiện 3 — final_loss lúc train dự đoán được độ bền, không cần thấy ảnh xấu

🟢 **Phát hiện tình cờ nhưng hữu dụng.** Trong lúc dạy lại các biến thể, máy có báo một con số cho biết **học trò bắt chước thầy khớp tới đâu** — đo hoàn toàn trên ảnh sạch. Hoá ra **thứ tự của con số đó khớp y hệt thứ tự về độ bền trước ảnh xấu**. Tức có thể **biết trước biến thể nào bền hơn ngay từ lúc dạy**, không cần chạy hết bộ kiểm tra ảnh xấu.

🔴 `final_loss` (giá trị `1 − cos` cuối cùng lúc train):

| Biến thể | E0 | E3 | E4 | E2 | E5 | E1 |
|---|---|---|---|---|---|---|
| final_loss | 0.0943 | 0.1166 | 0.2122 | 0.2352 | 0.2888 | 0.4839 |
| Hạng F1 mixed_hard | 1 | 2 | 3 | 4 | 5 | 6 |

**Khớp tuyệt đối 6/6, không đảo một cặp nào.** Về sau mở rộng lên **9 điểm dữ liệu** (thêm E6/E7/E8) vẫn giữ vững: **Spearman ρ = 0.983**, chỉ đảo hạng đúng một cặp có loss cách nhau 0.0002 (trong nhiễu).

**Phát biểu:** *mức độ một biến thể bắt chước được teacher trên dữ liệu SẠCH — đo hoàn toàn không dùng ảnh suy giảm — dự đoán gần như hoàn hảo mức độ nó giữ được chất lượng khi ảnh suy giảm.* Đây là **chỉ số sàng lọc rẻ**, đáng làm luận điểm phụ cho bài báo.

*Ghi rõ: kết quả này KHÔNG được đăng ký trước (phát sinh sau khi có đủ 6 biến thể để so) — nên nó là **quan sát mạnh**, không phải giả thuyết đã kiểm chứng theo quy trình N2.*

---

### 📌 Phát hiện 4 — Hai cách cắt KHÔNG cộng dồn có lợi

🟢 Tưởng rằng cắt cả hai chỗ thì tiết kiệm gấp đôi mà hại cũng chỉ cộng lại. Thực tế: E5 (cắt cả hai) **tệ hơn cả hai cái riêng lẻ**, gần bằng tổng hai thiệt hại cộng thẳng.

🔴 E5 mất **20.34pp** — nhiều hơn E2 (16.05) hay E3 (7.61) riêng lẻ. Cộng tuyến tính hai thiệt hại cho 23.66pp; E5 thực tế 20.34 — vẫn dưới mức cộng thẳng nhưng **gần sát, không có dấu hiệu hai thiệt hại triệt tiêu bớt nhau**.

**Kết luận thực dụng:** không nên kết hợp khi ngân sách tham số đã chật. Nên chọn **một** trong hai — **E3 nếu cần chất lượng, E4 nếu cần tốc độ**. Đây là kết quả âm, giữ nguyên theo N4.

---

## E.4 Giữa — nhóm THÊM: E6, E7, E8

🟢 **Sau khi biết bớt cái gì thì đau, câu hỏi ngược lại là: thêm cái gì thì lợi?** Ba phép thử:

| | Thêm gì | Ý tưởng |
|---|---|---|
| **E6** | Một **cổng điều chỉnh** vào mỗi tầng | Cho máy tự quyết định "với bức ảnh này, kênh thông tin nào đáng tin, kênh nào nên bớt nghe" |
| **E7** | Cho lớp cuối **nhìn cả tầng nông lẫn tầng sâu** | Nếu thông tin bị phá dần khi đi sâu, thì lấy luôn từ tầng nông trước khi bị phá |
| **E8** | **Thêm 4 tầng nữa** *(đối chứng âm)* | Kiểm tra xem cứ thêm tham số là tốt lên hay không |

🟡 **Định nghĩa từng cái:**

- **SE block (Squeeze-and-Excitation)** — một khối nhỏ gắn vào mỗi tầng, làm 3 bước: (1) **Squeeze**: nén cả bản đồ đặc trưng của mỗi kênh thành 1 con số bằng trung bình; (2) **Excitation**: cho các con số đó qua 2 lớp nhỏ + sigmoid, ra một hệ số 0–1 cho mỗi kênh; (3) **Scale**: nhân hệ số đó vào kênh tương ứng. Kết quả: mạng **tự điều chỉnh mức độ tin cậy từng kênh tuỳ theo nội dung ảnh**. Chi phí chỉ ~0.5% tham số.
  *"Khởi tạo identity"* = lúc bắt đầu, mọi hệ số đặt bằng 1 → mạng ban đầu giống hệt E0, mọi thay đổi về sau đều do học được, không phải do khởi tạo may mắn.
- **Fusion head đa tầng** — thay vì chỉ lấy đầu ra tầng cuối, ta "trích" (tap) thêm đầu ra ở stage2, stage3, gộp cả ba lại rồi mới đưa vào lớp cuối.
- **Đối chứng âm** — một phép thử mà ta **kỳ vọng nó KHÔNG có tác dụng**. Nếu nó lại có tác dụng thì chứng tỏ phép đo đang bắt nhầm cái gì đó.

🔴 **Thông số ba biến thể:**

| Biến thể | Kiến trúc | Params | Δ vs E0 |
|---|---|---|---|
| E6 | (3,4,14,3) + SE gate mỗi block, identity init | 43 814 872 | **+0.53%** |
| E7 | (3,4,14,3) + head fusion (tap stage2+3+4) | 31 200 064 | −28.4% |
| E8 | (3,4,**18**,3) flatten_fc | 48 311 360 | +10.8% |

*E7 là biến thể **duy nhất không kế thừa được gì cho head** — 461k tham số train từ đầu; backbone vẫn kế thừa 24/24 block như E0.*

**Kết quả:**

| Biến thể | Latency | Δlatency | Ngưỡng | F1 clean | F1 mixed | **F1 mixed_hard** | **Δ vs E0** | final_loss |
|---|---|---|---|---|---|---|---|---|
| E0 *(đối chứng)* | 22.97 ms | — | 0.28 | 0.9975 | 0.9406 | **0.6900** | — | 0.0943 |
| **E6** | 28.30 ms | **+23.2%** | 0.27 | 0.9975 | 0.9499 | **0.7125** | **+2.25** | 0.0945 |
| E7 | 17.43 ms | −24.1% | 0.38 | 0.9219 | 0.7331 | **0.3166** | **−37.34** | 0.6437 |
| E8 | 18.68 ms | −18.7% | 0.28 | 0.9975 | 0.9494 | **0.6892** | **−0.08** | 0.0953 |

**Cả ba dự đoán đăng ký trước đều đúng vùng, không có bất ngờ nào phải diễn giải lại.**

---

### ✅ E6 — CÓ tác dụng, và có cơ chế thật đứng sau

🟢 **Đây là biến thể duy nhất trong toàn bộ 12 phép thử đơn giản là TỐT HƠN đối chứng** mà không phải trả giá gì về ảnh sạch. Cải thiện 2.25 điểm phần trăm trên ảnh xấu. Cái giá phải trả là **chậm đi 23%**.

🟡 **Vì sao chậm nhiều thế dù chỉ thêm 0.53% tham số?** Vì SE block gồm những phép toán **nhỏ nhưng phải làm tuần tự** (gộp toàn cục → 2 lớp nhỏ → sigmoid → nhân lại), lặp lại ở mỗi block. GPU giỏi làm nhiều việc song song, dở làm nhiều việc nhỏ nối tiếp. **Chi phí thời gian không tỉ lệ với số tham số** — cùng hiện tượng đã thấy ở GDC (E2/E5).

**Nhưng "+2.25pp" chỉ là một con số cao hơn. Có cơ chế thật không, hay chỉ là may?**

🔴 Nhóm chạy một thí nghiệm chẩn đoán riêng — **E6-D1** — với hai giả thuyết đăng ký trước:

| | **H_thích_nghi** | **H_dung_lượng_tĩnh** |
|---|---|---|
| Nội dung | Cổng **tái cấu hình theo nội dung ảnh** — lệch nhiều hơn cả khác biệt tự nhiên giữa hai người | Cổng gần như cố định; lợi ích chỉ đến từ thêm ~0.5% tham số/phi tuyến, giống câu chuyện của E8 |

**Cách đo.** Cài hook vào `se_fc2` của cả 24 block. So hai đại lượng trên 702 ảnh test:
- `same_image_delta` = cổng lệch bao nhiêu khi **chính ảnh đó** bị suy giảm
- `cross_image_delta` = cổng lệch bao nhiêu giữa **hai khuôn mặt SẠCH khác nhau** (hoán vị cố định seed=42)

**Kết quả: ratio tổng thể = 2.3444 — vượt xa ngưỡng 1.3 đã đăng ký → H_thích_nghi thắng rõ rệt.**

> Suy giảm ảnh tạo ra dịch chuyển cổng **lớn gấp ~2.3 lần khác biệt tự nhiên giữa hai người khác nhau**. Không phải hiệu ứng cận biên: **22/24 block** riêng lẻ đều vượt ngưỡng.

| Stage | Ratio trung bình |
|---|---|
| stage1 | 2.17 |
| stage2 | **3.45** (cao nhất) |
| stage3 | 2.06 (thấp nhất) |
| stage4 | 2.35 |

**Phát hiện phụ củng cố thêm (ngoài dự đoán ban đầu):** cổng không đơn thuần "to tiếng hơn" một cách đồng loạt khi ảnh xấu — block 21 **tăng** biên độ mạnh (0.114→0.306, ×2.68) trong khi block 22 lại **GIẢM** (0.116→0.049, ×0.42) mà vẫn có ratio thích nghi cao. Nghĩa là các kênh được **tái phân bổ khác nhau** tuỳ nội dung ảnh — đúng đặc điểm của một cơ chế nội dung-thích ứng, **không phải một độ khuếch đại chung máy móc**.

**Điểm bất thường đã cam kết trước sẽ báo cáo thẳng nếu xảy ra — và nó đã xảy ra:** ratio **KHÔNG** tăng đơn điệu theo stage (đỉnh ở stage2, không phải stage4) — không khớp mẫu hình D1–D5. **Đây là điểm chưa giải thích được, ghi nguyên chứ không cố đọc thành xu hướng đẹp.**

**Kết luận cho E6:** lợi ích +2.25pp **có một cơ chế thật đứng sau**, không phải "thêm tham số ngẫu nhiên may mắn khớp dữ liệu". Nhưng quy mô lợi ích vẫn nhỏ và sát biên thống kê — cách đọc đúng là **"cơ chế có thật nhưng hiện chưa được khai thác hết"** (identity-init + chỉ 3 epoch có thể chưa đủ để cổng học tận dụng hết khả năng nó đã cho thấy), không phải "cơ chế mạnh nhưng đo chưa ra".

---

### ❌ E7 — KHÔNG có tác dụng, và được chẩn đoán tới tận tiền đề

🟢 **Ý tưởng ban đầu nghe rất hợp lý.** Nếu ảnh mặt nhỏ mất chi tiết, và mạng thì càng đi sâu càng gộp chi tiết lại, thì hãy **lấy thông tin ra sớm hơn** — ở những tầng nông, nơi chi tiết còn nguyên. Ý tưởng này còn được 4 thí nghiệm chẩn đoán trước đó chống lưng.

**Kết quả: thảm hại. Tệ hơn đối chứng 37 điểm phần trăm.** Nhóm không dừng ở đó mà truy tới cùng — và phát hiện ra **chính tiền đề ban đầu là sai**.

**Bước 1 — nghi ngờ đầu tiên: "chỉ vì train chưa đủ lâu".**

🔴 E7 là biến thể duy nhất có head train từ đầu (461k tham số), 3 epoch có thể chưa đủ. Bằng chứng ủng hộ: `final_loss` 0.6437 — **cao gấp ~6.8 lần E0**.

Còn một dấu hiệu nữa, phải nêu rõ vì nó ảnh hưởng cách đọc bảng:

> ⚠️ Ở điều kiện `clean`, hàm chọn ngưỡng **không tìm được ngưỡng nào** trong lưới [0, 0.95] đạt macro-FAR ≤ 0.01 cho E7 — rơi vào nhánh dự phòng, chọn ngưỡng cho F1 tốt nhất bất kể FAR. **macro-FAR thực tế là 0.34 (clean) / 0.20 (mixed) / 0.13 (mixed_hard)** — cao hơn ngân sách 13–34 lần, trong khi mọi biến thể khác đều đạt FAR ≤ 0.01. Nghĩa là **F1 clean 0.9219 của E7 không đến từ một không gian embedding phân tách tốt**, mà từ một ngưỡng buộc phải đánh đổi FAR rất cao để giữ recall.

**→ Train lại 12 epoch (E7b), gấp 4 lần.** Kết quả:

| Đại lượng | E7 (3 epoch) | **E7b (12 epoch)** | Dự đoán E7b | Khớp? |
|---|---|---|---|---|
| final_loss | 0.644 | **0.280** | 0.15 – 0.35 | ✅ |
| F1 clean | 0.9219 | **0.9599** | — | cải thiện rõ |
| macro-FAR (ngưỡng tốt nhất, sạch) | 0.34 | **0.0** | < 0.05 | ✅ |
| **F1 mixed_hard** | 0.3166 | **0.3208** | 0.45 – 0.65 | ❌ **rơi vào kịch bản "< 0.35 dù loss giảm mạnh"** |

> **Phát hiện chính — tách bạch được HAI vấn đề mà bản 3-epoch gộp lẫn làm một:** train lâu hơn **giải quyết hoàn toàn** vấn đề "không gian embedding chưa phân tách" (FAR 0.34→0.0, F1 clean +3.8pp). Nhưng **không hề đụng tới** vấn đề độ bền: F1 mixed_hard gần như đứng yên (+0.4pp) dù loss giảm hơn một nửa.
>
> **Giả thuyết "chỉ vì 3 epoch chưa đủ" SAI.** Hội tụ và độ bền là **hai trục độc lập** đối với head fusion.

**Bước 2 — nếu không phải do train, thì do đâu? Đo trực tiếp độ bền tại từng điểm trích (E7-D1).**

🔴 Đo `cos` giữa embedding tại từng tap point khi ảnh sạch vs ảnh suy giảm (cao = bền hơn):

```
cos_stage2 (0.14)  <  cos_stage3 (0.29)  <  cos_stage4 (0.33)
   tầng nông            tầng giữa            tầng sâu
```

> **Càng SÂU càng BỀN — ngược hẳn tiền đề gốc của E7.**

🟡 **Vì sao lại thế? Giải thích bằng bản chất của phép suy giảm đang xét:**

- Tầng nông có **trường tiếp nhận (receptive field) nhỏ** — mỗi neuron chỉ "nhìn" một vùng bé trên ảnh, nên nó mã hoá **chi tiết tần số cao cục bộ**: cạnh, kết cấu da, nếp nhăn nhỏ.
- Blur và downscale là **phép lọc thông thấp** — chúng xoá **đúng loại thông tin đó**.
- Tầng sâu đã gộp (pool) qua nhiều lớp, mã hoá **đặc trưng ngữ nghĩa toàn cục** — vốn dĩ **bất biến hơn** với nhiễu cục bộ ở mức pixel.

> **Tiền đề "tap nông = tín hiệu sạch hơn" bị đảo ngược bởi chính bản chất của loại suy giảm đang xét.**

🔴 **Điều này nhất quán, không mâu thuẫn, với D2** nếu đọc kỹ: D2 đo trên embedding **CUỐI** (sau toàn bộ head), không đo ở tap point trung gian. D2 chỉ nói "hệ số khuếch đại ở stage4 gần bằng phân kỳ đầu vào" — **D2 KHÔNG hề nói tầng nông sạch hơn tầng sâu**. Đó là một suy diễn thêm vào lúc viết kế hoạch mà chưa được D2 xác nhận trực tiếp.

**Bước 3 — một cách giải thích khác đáng ghi nhận (N7, chưa kiểm chứng riêng).**

`FusionHead` áp **GAP cho CẢ 3 nhánh**, kể cả nhánh stage4 — trong khi E0 giữ nguyên bản đồ không gian 7×7 trước khi vào FC. Toàn bộ 6D đã xác nhận **GAP là loại head kém bền nhất** (E1/GAP = 0.4230, thấp nhất bảng).

**Giả thuyết:** phần lớn khoảng cách giữa E7b (0.3208) và E0 (0.6900) **không phải do stage2/stage3 gây hại**, mà do bản thân **nhánh stage4 đã bị GAP hoá** — kế thừa đúng điểm yếu đã biết của E1. **Chưa kiểm chứng bằng thí nghiệm riêng** (cần một biến thể fusion dùng GDC thay GAP cho nhánh stage4) — ghi vào hướng phát triển.

*Đối chứng sanity nhỏ:* `cos_stage4` (0.3283) đo trên E7b khá gần `cos(embedding)` mà D2 đo trên teacher AdaFace gốc cho `small24_blur7` (0.3133) — hai số đo trên hai mô hình khác nhau nhưng **cùng bậc độ lớn**, không có dấu hiệu drift bất thường do chưng cất.

> **Đây là kết quả âm có giá trị cao nhất của đồ án:** một ý tưởng nghe hợp lý, được biện minh bằng 4 thí nghiệm trước đó, bị chính thực nghiệm **bác bỏ tiền đề**. Nhóm giữ nguyên trong báo cáo (N4).

---

### ⚪ E8 — KHÔNG có tác dụng, và đó chính là điều cần chứng minh

🟢 E8 thêm 4 tầng, thêm 10.8% tham số, và kết quả... **gần như không đổi gì (−0.08 điểm phần trăm)**.

**Đây là kết quả tốt, không phải thất bại.** Vì nó chứng minh: **thêm tham số không tự động làm máy tốt lên**. Nhờ có E8 mà mới nói được "+2.25pp của E6 là do cơ chế SE, không phải do thêm tham số".

🔴 Δ mixed_hard = −0.08pp, về cơ bản bằng E0 trong biên độ nhiễu. Khớp với phát hiện ở E3/E4 rằng **độ sâu thêm vào không giúp nếu không có áp lực train đủ để tận dụng** (4 block mới khởi tạo ngẫu nhiên, chỉ 3 epoch để học).

**Đối xứng đáng chú ý:** E3/E4 cho thấy **CẮT** độ sâu ít hại hơn cắt FC; E8 cho thấy **THÊM** độ sâu cũng không giúp. → **Gợi ý stage3 (14 block) đã ở gần điểm bão hoà lợi ích biên của độ sâu cho bài toán này, theo cả hai hướng.**

---

## E.5 Phụ lục — E0_aug: chữa được bao nhiêu phần của 15.3pp?

🟢 **Nhớ lại vấn đề ở E.1:** dạy lại máy mà không đổi gì cũng mất 15.3 điểm. Giả thuyết: vì **giáo trình chỉ có ảnh đẹp**. Cách kiểm tra rẻ nhất: **cho một nửa giáo trình là ảnh xấu**, xem có lấy lại được không.

🔴 **Thiết kế — biến độc lập DUY NHẤT.** Kiến trúc **hệt E0** (đã xác nhận bằng `arch_variants._self_check()`: 43 585 600 tham số, 467 tensor kế thừa, giống tuyệt đối). Chỉ đổi **thành phần** 50% ảnh train thành bản suy giảm của chính ảnh đó (9 mức trộn). Target = **embedding teacher tính TRÊN ẢNH SUY GIẢM** — không phải embedding sạch, tức **không ép bất biến nhân tạo**, mà dạy đúng hành vi teacher khi ảnh xấu.

> **Chốt N3 quan trọng:** tổng số ảnh/epoch **giữ nguyên 11 973** (không phải 2×) — để biến độc lập duy nhất là *"có thấy ảnh suy giảm lúc train hay không"*, tách bạch khỏi biến *"nhiều dữ liệu hơn"*. Thực tế bốc được 5876/11973 ảnh suy giảm (49.1%).

**Kết quả:**

| | E0 (toàn sạch) | **E0_aug** (50% suy giảm) | **E0_aug_ext** (9 epoch) | Teacher gốc |
|---|---|---|---|---|
| F1 clean | 0.9975 | **0.9975** | **0.9975** | 0.9975 |
| F1 mixed | 0.9406 | 0.9664 | **0.9715** | — |
| **F1 mixed_hard** | 0.6900 | **0.7655** | **0.7916** | **0.8434** |
| Recall mixed_hard | 0.5360 | 0.6369 | — | — |
| AUC mixed_hard | 0.9778 | 0.9948 | — | — |

**Hồi phục được 66% khoảng cách 15.34pp, với chi phí F1 clean bằng ĐÚNG 0.**

*(3 epoch hồi phục 49%; train dài lên 9 epoch hồi phục thêm 2.61pp → tổng 66%. Tức **số epoch giải thích được ~33% phần còn thiếu, KHÔNG phải phần lớn**.)*

⚠️ **Lưu ý đọc số:** `final_loss` của E0_aug (0.1058) **không so sánh trực tiếp được** với E0 (0.0943) hay bảng E1–E5 — vì nó đo trên phân bố train 50% suy giảm (mục tiêu tự nó khó khớp hơn). Loss tăng nhẹ là **dự kiến và có chủ đích**, không phải dấu hiệu học tệ hơn.

**Loại trừ cách giải thích khác (N7):**

| Giả thuyết | Xử lý |
|---|---|
| (a) "7.55pp chỉ là nhiễu đo" | ✅ **Loại được** — biên độ nhiễu đo ở D3 khi lặp với cỡ mẫu gấp 4 lần là 0.0015–0.002, nhỏ hơn ~40 lần. Recall cũng tăng đồng hướng +10.09pp, không phải một chỉ số lẻ |
| (b) "Chỉ vì thấy nhiều dữ liệu hơn" | ✅ **Loại được bằng thiết kế (N3)** — tổng ảnh/epoch giữ nguyên |
| (c) "Ảnh suy giảm train trùng ảnh probe → rò rỉ" | ✅ **Loại được** — N5 đảm bảo 5679 ID train rời hẳn 70 ID đánh giá; ảnh suy giảm dùng train là suy giảm của **người khác** |
| (d) "Target teacher-trên-ảnh-xấu tự nó dễ khớp hơn nên loss giảm ảo" | ⚠️ **Không loại hoàn toàn** — nhưng bằng chứng gián tiếp làm nó kém khả dĩ: final_loss của E0_aug **cao hơn** E0, không thấp hơn. Nếu target "dễ khớp giả" thì phải thấy loss thấp bất thường |

**~5.18pp còn lại chưa giải thích được** — ba nguyên nhân khả dĩ, không loại trừ lẫn nhau: (1) chỉ 50% ảnh/epoch suy giảm trong khi eval là 100%; (2) mỗi ảnh chỉ thấy **một mức suy giảm cố định** suốt các epoch, ít đa dạng hơn augmentation ngẫu nhiên-lại-mỗi-epoch; (3) tập train vẫn hẹp (11 973 ảnh, 5 679 ID) so với MS1MV2 mà teacher từng thấy.

---

## E.6 Đuôi — bảng tổng kết: cái gì có tác dụng, cái gì không, và vì sao

| Biến thể | Δ F1 mixed_hard | Có tác dụng? | **VÌ SAO** |
|---|---|---|---|
| **E0_aug_ext** | **+10.16** *(vs E0)* | ✅✅ **Tốt nhất** | Chữa đúng nguyên nhân: student chưa từng thấy ảnh xấu lúc học. Không đổi kiến trúc, chi phí F1 clean = 0 |
| **E6** (SE gate) | **+2.25** | ✅ Nhẹ, sát biên | Cổng SE **thật sự thích nghi theo nội dung ảnh** (ratio 2.34, 22/24 block) — nhưng identity-init + 3 epoch chưa đủ khai thác hết. Đánh đổi +23% latency |
| E8 (thêm block) | −0.08 | ⚪ Không (đúng vai trò) | Thêm tham số không tự động giúp; 4 block mới khởi tạo ngẫu nhiên, 3 epoch không đủ học. **Đây là đối chứng, kết quả này là điều cần chứng minh** |
| **E3** (cắt stage3) | −7.61 | ✅ Nén tốt nhất | Độ sâu ở stage sâu nhất **có dư thừa**; cắt 6 block chỉ mất 7.61pp |
| E4 (IR-26) | −13.81 | ✅ Nhanh nhất | Nén 38.8% tham số, **latency −43%** — hiệu quả nhất theo pp-mất/%-cắt (0.356) |
| E2 (GDC) | −16.05 | ⚠️ Kém hơn cắt sâu | Giữ được thông tin vị trí bằng ~26k tham số, nhưng **không thay thế hoàn toàn** được 12.85M tham số của FC dưới điều kiện khó |
| E5 (GDC+cắt sâu) | −20.34 | ❌ Không | Hai cách cắt **không cộng dồn có lợi**, gần như cộng dồn bất lợi |
| E1 (GAP) | −26.70 | ❌ Không | GAP **xoá hẳn trục vị trí** — mà D1 đã chứng minh trục đó mang thông tin thật (2.10×) |
| **E7 / E7b** (fusion) | −37.34 / −36.9 | ❌ Không | **Tiền đề sai**: tầng nông KÉM bền hơn tầng sâu dưới suy giảm thông thấp. Cộng thêm việc GAP hoá cả nhánh sâu nhất |

### 🚩 Câu phát biểu cơ chế của 6D

> **Cắt độ sâu mạng giữ được độ bền dưới suy giảm ảnh TỐT HƠN cắt lớp đầu ra ở cùng mức tiết kiệm tham số** — vì lớp FC, dù thừa tham số trên ảnh sạch (D1: lệch vị trí chỉ 2.10×), mã hoá một phần thông tin theo vị trí mà **khi tín hiệu danh tính đã yếu thì trở thành phần quan trọng hơn tỉ lệ**. GDC thu hẹp khoảng cách này so với GAP (đúng dự đoán D1) nhưng không xoá được hoàn toàn.
>
> **Độc lập với trục kiến trúc:** mức độ một biến thể khớp được teacher trên ảnh SẠCH lúc train **dự đoán gần như hoàn hảo** mức độ nó giữ được chất lượng khi ảnh suy giảm (khớp hạng 6/6, ρ=0.983 trên 9 điểm) — một chỉ số rẻ để sàng lọc biến thể mới **mà không cần bộ ảnh suy giảm**.
>
> **Kèm cảnh báo bắt buộc:** mọi số đo **tương đối với E0**, không phải teacher gốc — bản thân quy trình chưng cất trên tập ảnh sạch hẹp đã tốn 15.3pp mà kiến trúc không đổi.

---

<a name="phần-f"></a>
# PHẦN F — KIỂM ĐỊNH THỐNG KÊ

🟢 **Vấn đề.** Nếu máy A đúng 71% và máy B đúng 69%, có được nói "A tốt hơn B" không? **Chưa chắc.** Vì nếu đổi sang một bộ ảnh kiểm tra khác, có thể B lại hơn A. Chênh 2% có thể chỉ là do **may rủi bốc trúng ảnh nào**.

**Cách kiểm tra:** bốc lại bộ ảnh kiểm tra 2000 lần khác nhau, mỗi lần tính lại chênh lệch. Nếu **cả 2000 lần A đều hơn B** thì mới yên tâm. Nếu có nhiều lần B hơn A thì phải nói "chưa phân biệt được".

🟡 **Tên kỹ thuật: bootstrap ghép cặp (paired bootstrap).** "Ghép cặp" nghĩa là mỗi lần bốc mẫu thì **dùng đúng cùng một bộ ảnh cho cả hai biến thể** — nhờ vậy loại được phần biến thiên do "hôm nay bốc trúng ảnh khó/dễ", chỉ còn lại khác biệt thật giữa hai biến thể.
**CI95** (khoảng tin cậy 95%) = khoảng mà chênh lệch thật nằm trong đó với xác suất 95%. **Nếu khoảng này chứa số 0 thì không kết luận được gì.**

🔴 **Kết quả — và việc này tự phủ định HAI tuyên bố trước đó của chính nhóm:**

| So sánh | Điều kiện | Δ (pp) | CI95 (pp) | Loại trừ 0? | p≈ | Đọc |
|---|---|---|---|---|---|---|
| E2 − E1 | mixed_hard | +10.64 | [7.62, 13.71] | ✅ | ~0 | vững chắc |
| E2 − E1 | clean | +1.87 | [0.89, 3.18] | ✅ | ~0 | vững chắc cả ở ảnh sạch |
| E3 − E4 | mixed_hard | +6.20 | [3.15, 9.50] | ✅ | ~0 | vững chắc |
| **E2 − E4** | mixed_hard | −2.24 | **[−5.69, +1.08]** | ❌ | 0.202 | **KHÔNG phân biệt được** |
| E2 − E5 | mixed_hard | +4.28 | [1.23, 7.49] | ✅ | 0.005 | vững chắc |
| E5 − E1 | mixed_hard | +6.36 | [3.27, 9.20] | ✅ | ~0 | vững chắc |
| **E6 − E0** | mixed_hard | +2.25 | **[+0.02, +4.67]** | ✅ *(sát biên)* | **0.045** | **CHẠM mép 0** |
| E8 − E0 | mixed_hard | −0.08 | [−2.27, +2.03] | ❌ | 0.944 | đúng vai trò đối chứng âm |
| E0_aug − E0 | mixed_hard | +7.55 | [4.84, 10.59] | ✅ | ~0 | vững chắc |
| E0_aug − E0 | clean | 0.00 | [0.00, 0.00] | — | — | **giống hệt ở MỌI lần trong 2000 lần** |

### Hai điều chỉnh bắt buộc khi viết quyển

**1. Xếp hạng đúng là `E3 > {E4 ≈ E2} > E5 > E1`, không phải một chuỗi tuyến tính chặt.**
Bảng điểm thô gợi ý E4 > E2, nhưng bootstrap cho thấy **cặp đó không tách khỏi nhiễu lấy mẫu** (CI phủ 0, p=0.202) — dù hai cặp liền kề ở hai phía (E3–E4 và E2–E5) đều vững chắc. **Không mâu thuẫn** với kết luận "cắt độ sâu tốt hơn cắt FC" (E3 và E4 đều ≥ E2 về điểm), chỉ riêng cặp E4–E2 sát nhau quá không tách được.

**2. E6 phải trình bày là "cải thiện nhẹ, cần xác nhận thêm bằng seed khác", không phải kết quả chắc chắn.**
Đúng về hướng (CI vẫn loại trừ 0), nhưng **cận dưới CI chỉ +0.02pp — gần như chạm 0**.

### Phát hiện phụ quan trọng về chính phép đo

Độ rộng CI ở `clean` chỉ **~0.8–4pp**, nhưng ở `mixed_hard` nở ra **~9–10pp** — lớn hơn 9–10 lần.

> Ước lượng nhiễu "~1pp" mà nhóm dùng ở các phần trước **chỉ đúng cho điều kiện gần trần (clean)**, và **đánh giá thấp nhiễu thật** ở `mixed_hard`. Nguyên nhân: ảnh suy giảm nặng làm mỗi quyết định đúng/sai nhạy hơn nhiều với việc bốc trúng ảnh nào, cộng với cỡ mẫu rất lệch (10–190 ảnh/người).
>
> Vì độ rộng CI riêng (~9–10pp) **cùng bậc độ lớn** với nhiều khác biệt đang bàn (2–27pp), **so sánh CI biên độc lập là KHÔNG ĐỦ** — đây chính là lý do bắt buộc dùng bootstrap **ghép cặp**.

---

<a name="phần-g"></a>
# PHẦN G — ĐỐI CHIẾU VĂN LIỆU

*(01/08/2026 · tài liệu gốc: `docs/16-DoiChieuVanHoc.md`)*

🟢 **Trước khi khoe "tôi nghĩ ra cái này", phải kiểm tra xem người ta đã nghĩ ra chưa.** Nhóm đã rà lại. Kết quả **không hoàn toàn thuận lợi**, và nêu đủ.

| Phần | Đối chiếu với văn liệu |
|---|---|
| **GDC thay GAP** (E2 > E1) | ⚠️ **Trùng** với thiết kế MobileFaceNet. **Nhưng:** nhóm tự suy ra từ D1 (heatmap trọng số) rồi mới kiểm chứng bằng E1/E2 → là một **tái xác nhận độc lập bằng phương pháp khác**, có giá trị riêng |
| **"Mặt nhỏ là chế độ hỏng chủ đạo"** | ✅ **Khớp** với ngưỡng đã biết trong literature nhận dạng |
| **E0_aug** | ❌ **KHÔNG phải ý tưởng mới.** Ít nhất 4–5 công trình LR-FR đã dùng đúng sơ đồ này; một số còn đi xa hơn (chưng cất ở nhiều tầng trung gian qua attention map, thêm pha adaptive BN sau train, chưng cất hai giai đoạn) |

### Cách trình bày đã chốt cho E0_aug

**Không được viết như "cải tiến do nhóm nghĩ ra"** — reviewer biết literature này sẽ bác ngay. Khung đúng:

> *"Kỹ thuật chưng cất với ảnh suy giảm đã được nghiên cứu trong bối cảnh LR-FR kinh điển (teacher HR → student LR). **Đóng góp của phần này không phải kỹ thuật, mà là NGỮ CẢNH ÁP DỤNG MỚI:** chúng tôi cho thấy kỹ thuật này cũng chữa được một vấn đề khác — 'quên do chưng cất' phát sinh khi chưng cất để **NÉN KIẾN TRÚC** (không đổi độ phân giải đầu vào, chỉ đổi số block/head) — một nguồn mất mát độ bền (15.3pp, đo bằng đối chứng E0 tách bạch kiến trúc khỏi quy trình chưng cất) mà literature nén kiến trúc nói chung **KHÔNG đo tách riêng ra**."*

**Đây vẫn là luận điểm hợp lệ và có giá trị** — vai trò đối chứng của E0 chính là điều literature nén mô hình nói chung không làm. Chỉ là phải đổi khung từ *"kỹ thuật mới"* sang *"kỹ thuật đã biết, áp vào một nguồn lỗi mới được tách bạch và đo riêng"*.

### Vấn đề quy mô — phải nói rõ để tránh so sánh không công bằng

| Kiến trúc | Params | FLOPs | LFW |
|---|---|---|---|
| MobileFaceNet | ~1M | 439.7 MFLOPs | 99.7% |
| GhostFaceNet | tương đương/nhỏ hơn | 51–275 MFLOPs | 99.73% |
| ShuffleFaceNet | 2.6M | 557.5 MFLOPs | 99.67% |
| **E0** (đối chứng, IR-50 đầy đủ) | **43.6M** | — | 99.75% (clean) |
| **E4** (biến thể nhẹ nhất còn tốt) | **26.7M** | — | 99.41% (clean) |

> **Mọi biến thể E0–E8 vẫn nặng hơn MobileFaceNet/GhostFaceNet 20–40 lần.** Không nên so trực tiếp accuracy/params như thể cùng một cuộc đua — đó là **hai bài toán khác nhau**: *nén có kế thừa từ backbone lớn* vs *thiết kế nhỏ-gọn từ đầu*. Mục tiêu của đồ án là **hiểu CƠ CHẾ nén ở đâu hiệu quả**, không phải tạo mạng nhỏ nhất.

### Giới hạn phương pháp — có tên riêng trong văn liệu, nên trích dẫn thay vì mô tả suông

**QMUL-SurvFace** tự giới thiệu là benchmark LR-FR **duy nhất** dùng ảnh độ phân giải thấp **THẬT** từ camera giám sát (463 507 ảnh / 15 573 danh tính). Các benchmark khác (SCface, COXface, PaSC) và phần lớn literature LR-FR đều dùng suy giảm tổng hợp giống cách của nhóm.

→ Phần "Hạn chế" nên sửa từ mô tả suông thành có điểm neo: *"như phần lớn literature LR-FR, nghiên cứu này dùng suy giảm tổng hợp; benchmark duy nhất dùng ảnh thật là QMUL-SurvFace [cite], nằm ngoài phạm vi thời gian — hướng phát triển tự nhiên là kiểm định lại các kết luận (đặc biệt 'mặt nhỏ > nhoè') trên một tập ảnh giám sát thật."*

---

<a name="phần-h"></a>
# PHẦN H — CÒN LẠI GÌ, VÀ BA CÂU HỎI XIN Ý KIẾN THẦY

## Trạng thái

| | |
|---|---|
| ✅ **Xong** | Hệ thống (GĐ 1–5) · Hiểu kiến trúc (6A) · Hạ tầng đo + đo lần đầu (6B) · Chẩn đoán cơ chế 5 thí nghiệm (6C) · Can thiệp kiến trúc 12 biến thể (6D + THÊM) · 2 thí nghiệm chẩn đoán hậu kiểm (E6-D1, E7-D1) · Bootstrap CI · Đối chiếu văn liệu |
| ⬜ **Còn lại** | **Viết quyển** · **Demo end-to-end** (bật lại Docker, chạy thử ≥30 phút, quay video dự phòng, đổi mật khẩu `super_admin`) · **Bài báo hội nghị** |

**Tổng số thí nghiệm đã chạy có đăng ký dự đoán trước:** 5 chẩn đoán (D1–D5) + 2 chẩn đoán hậu kiểm (E6-D1, E7-D1) + 12 biến thể chưng cất (E0–E8, E0_aug, E0_aug_ext, E7b) + bootstrap 2000 lần.

## Ba câu hỏi

### Câu 1 — Trọng tâm quyển

Nhóm dự định lấy **6C (cơ chế) + 6D (can thiệp cấu trúc)** làm trọng tâm học thuật, phần hệ thống (GĐ 1–5) chỉ một chương kỹ thuật.
**Thầy thấy tỉ lệ này hợp lý chưa, hay nên giữ phần hệ thống nặng hơn cho phù hợp tính chất đồ án thực tập?**

### Câu 2 — Luận điểm chính của bài báo

Ba ứng viên, xin thầy chọn giúp:

| | Luận điểm | Mạnh | Yếu |
|---|---|---|---|
| **(a)** | *"Cắt độ sâu hiệu quả hơn cắt lớp FC"* | Đi ngược trực giác, số vững chắc thống kê, có cơ chế từ D1 chống lưng | Phạm vi hẹp |
| **(b)** | *"Quên do chưng cất khi nén kiến trúc"* | Tách bạch và đo riêng được 15.3pp mà literature không đo; có đối chứng E0; có cách chữa (E0_aug) hồi phục 66% | Kỹ thuật chữa thì không mới |
| **(c)** | *"Tầng nông KÉM bền hơn tầng sâu dưới suy giảm thông thấp"* | Kết quả âm lật ngược tiền đề, được chẩn đoán 3 bước | Mới có bằng chứng gián tiếp, chưa tách bạch được yếu tố GAP |

### Câu 3 — Có nên mở rộng dữ liệu trước khi viết quyển không?

Toàn bộ kết luận hiện dựa trên **suy giảm tổng hợp từ LFW**. Có thể bổ sung **AgeDB-30 / CFP-FP** (đều miễn phí cho mục đích nghiên cứu phi thương mại) để kiểm tra tổng quát hoá — chi phí ước **nửa ngày tới một ngày công** (build split mới + chạy lại pipeline cho ít nhất E0, E3, E0_aug, E6).
**Thầy thấy đáng làm trước khi viết quyển, hay để vào phần hướng phát triển?**

---

<a name="phụ-lục-1"></a>
# PHỤ LỤC 1 — TỪ ĐIỂN THUẬT NGỮ

Tra nhanh mọi thuật ngữ xuất hiện trong tài liệu.

### Về bài toán và phép đo

| Thuật ngữ | Nghĩa |
|---|---|
| **Gallery** | Bộ hồ sơ đã đăng ký — những khuôn mặt hệ thống "biết" |
| **Probe** | Khuôn mặt đang cần tra — ảnh camera vừa chụp |
| **FAR** (False Acceptance Rate) | Tỉ lệ chấp nhận nhầm người lạ — lỗi **an ninh** |
| **FRR** (False Rejection Rate) | Tỉ lệ từ chối nhầm người thật — lỗi **tiện lợi** |
| **Ngưỡng** (threshold) | Con số ranh giới quyết định "nhận" hay "không nhận" |
| **Recall** | Trong các ca thật sự đúng, máy bắt được bao nhiêu phần |
| **Precision** | Trong các lần máy nói "đúng", bao nhiêu phần thật sự đúng |
| **F1** | Trung bình điều hoà của precision và recall — một số gộp để xếp hạng |
| **Macro-average** | Tính chỉ số cho **từng người** rồi lấy trung bình — chống lệch cỡ mẫu |
| **Micro-average** | Gộp chung mọi ảnh rồi tính — bị người có nhiều ảnh chi phối |
| **AUC** | Diện tích dưới đường ROC = xác suất một cặp cùng-người có điểm cao hơn một cặp khác-người bốc ngẫu nhiên. **Không phụ thuộc ngưỡng** |
| **EER** | Điểm mà FAR = FRR |
| **pp** (điểm phần trăm) | Đơn vị chênh lệch giữa hai tỉ lệ. 0.69 → 0.71 là chênh **2pp** |
| **genuine_mean** | Similarity trung bình của các cặp **cùng người** |
| **intra / inter** | Similarity trong cùng một người / giữa hai người khác nhau |
| **Cách biệt** (margin) | intra − inter cao nhất. **Đây mới là thước đúng để so embedder**, không phải intra |

### Về mô hình và kiến trúc

| Thuật ngữ | Nghĩa |
|---|---|
| **Embedding** | Vector số mô tả khuôn mặt (ở đây: 512 chiều) |
| **Cosine similarity** | Độ giống nhau giữa hai vector, đo bằng góc, chạy từ −1 đến +1 |
| **L2-normalize** | Chia vector cho độ dài của chính nó → mọi vector đều dài 1 |
| **Norm** | Độ dài vector. **Norm trước khi chuẩn hoá mang thông tin chất lượng ảnh** |
| **Backbone** | Phần thân chính của mạng, làm nhiệm vụ rút đặc trưng |
| **Head** | Phần đuôi mạng, biến đặc trưng thành đầu ra cuối |
| **Stem** | Vài lớp đầu tiên của mạng, xử lý ảnh thô |
| **Stage** | Một nhóm các block cùng độ phân giải. IR-50 có 4 stage |
| **Residual block** | Khối có "đường tắt" (skip connection) cho tín hiệu đi vòng qua — giúp mạng sâu vẫn train được |
| **Stride** | Tỉ lệ thu nhỏ giữa ảnh gốc và bản đồ đặc trưng |
| **Receptive field** | Vùng trên ảnh gốc mà một neuron "nhìn thấy được" |
| **Feature map** | Bản đồ đặc trưng — đầu ra của một lớp conv, dạng lưới 2 chiều × nhiều kênh |
| **BatchNorm (BN)** | Lớp chuẩn hoá tín hiệu về thang cố định; lưu `running_mean`/`running_var` học từ dữ liệu train |
| **PReLU** | Hàm kích hoạt học được hệ số góc phần âm (ReLU cắt cụt về 0) |
| **Dropout** | Kỹ thuật tắt ngẫu nhiên một số neuron lúc train để chống overfit |
| **GAP** (Global Average Pooling) | Lấy trung bình cả bản đồ 7×7 thành 1 số/kênh — **xoá thông tin vị trí** |
| **GDC** (Global Depthwise Conv) | Mỗi kênh có 49 trọng số riêng cho 49 ô — **giữ vị trí, cực rẻ** |
| **Depthwise** | Mỗi kênh xử lý độc lập, không trộn với kênh khác |
| **SE block** | Squeeze-Excitation: nén → tính hệ số → nhân lại, cho mạng tự điều chỉnh mức tin cậy từng kênh |
| **Params** | Số tham số của mạng — tỉ lệ với dung lượng file |
| **FLOPs / MACs** | Số phép tính. **1 MAC = 1 nhân + 1 cộng = 2 FLOPs** (quy ước khác nhau giữa các paper!) |
| **Latency** | Thời gian xử lý một ảnh (ms) |
| **ArcFace / additive angular margin** | Hàm loss cộng biên độ `m` vào **góc** khi train, ép các lớp tách xa nhau |
| **`s`, `m`** | Siêu tham số ArcFace: `s=64` (scale, kéo giãn thang điểm), `m=0.5` (margin trên góc) |

### Về phương pháp nghiên cứu

| Thuật ngữ | Nghĩa |
|---|---|
| **Chưng cất** (knowledge distillation) | Dạy mạng nhỏ bắt chước đầu ra của mạng lớn, thay vì học từ nhãn |
| **Teacher / Student** | Mạng gốc / mạng đang được dạy |
| **Kế thừa trọng số** | Student giữ nguyên trọng số teacher ở phần khớp hình dạng |
| **final_loss** | Giá trị loss cuối cùng lúc train — ở đây `1 − cos(student, teacher)` |
| **Epoch** | Một lượt duyệt hết toàn bộ tập train |
| **Batch** | Số ảnh xử lý cùng một lúc |
| **lr** (learning rate) | Tốc độ học — bước nhảy mỗi lần cập nhật trọng số |
| **Seed** | Số khởi tạo bộ sinh ngẫu nhiên — cố định để tái lập được |
| **AMP** | Mixed precision — dùng số 16-bit thay 32-bit để tiết kiệm VRAM |
| **Ablation** | Thí nghiệm bỏ đi một thành phần để xem nó đóng góp bao nhiêu |
| **Đối chứng** (control) | Dòng làm cùng lượng việc nhưng **thiếu đúng cơ chế đang xét** |
| **Đối chứng âm** | Phép thử ta **kỳ vọng không có tác dụng** — dùng để kiểm tra phép đo |
| **Rò rỉ dữ liệu** (leakage) | Dữ liệu train lọt vào tập đánh giá → kết quả đẹp giả |
| **Đăng ký trước** (pre-registration) | Ghi dự đoán ra file **trước khi chạy**, khoá lại |
| **Bootstrap** | Bốc lại mẫu nhiều lần để ước lượng độ tin cậy |
| **CI95** | Khoảng tin cậy 95%. **Chứa số 0 = không kết luận được** |
| **p-value** | Xác suất thấy chênh lệch này nếu thực ra không có khác biệt. Càng nhỏ càng chắc |
| **Spearman ρ** | Hệ số tương quan **hạng** — đo mức khớp về **thứ tự**, không phải giá trị |
| **Pareto** | Biểu đồ đánh đổi: chất lượng ↔ chi phí (params/latency) |
| **Alternative explanations** | Các cách giải thích khác cho cùng kết quả — phải loại từng cái |

### Về điều kiện ảnh trong thí nghiệm

| Ký hiệu | Nghĩa |
|---|---|
| `clean` | Ảnh nguyên bản LFW |
| `mixed` | Trộn nhiều mức suy giảm vừa phải |
| `mixed_hard` | Suy giảm nặng — **điều kiện phân biệt được các biến thể** |
| `blur13` | Làm mờ Gauss mạnh (kernel 13) — **hoá ra gần như vô hại** |
| `small24_blur7` | Thu mặt còn 24px rồi phóng lại + mờ nhẹ — **chí mạng** |
| `nearest / linear / cubic / lanczos4` | Các phép nội suy khi phóng ảnh, từ thô đến mượt |
| `unsharp` | Làm nét thêm sau khi phóng |
| **H_info** | Giả thuyết "thông tin đã mất ở mức pixel" — **thắng** |
| **H_shift** | Giả thuyết "chỉ là thống kê lạ" — **bị loại bởi D3+D4+D5** |

---

<a name="phụ-lục-2"></a>
# PHỤ LỤC 2 — CÂU HỎI VẶN VÀ TRẢ LỜI SẴN

| Câu hỏi có thể gặp | Trả lời |
|---|---|
| *"Sao mọi biến thể đều tệ hơn model gốc?"* | Mốc so sánh **đúng** là E0 (0.6900), không phải teacher gốc (0.8434). 15.3pp chênh lệch là do **quy trình chưng cất**, đã tách bạch bằng dòng đối chứng E0 và đã chữa được **66%** bằng E0_aug_ext, chi phí F1 clean **bằng 0** |
| *"E6 tốt hơn có 2.25pp, có ý nghĩa gì không?"* | Có ý nghĩa thống kê nhưng **sát ngưỡng** (p≈0.045, cận dưới CI +0.02pp). Nhóm trình bày là "cải thiện nhẹ cần xác nhận thêm bằng seed khác". Giá trị nằm ở chỗ **cơ chế đã được chứng minh riêng** — E6-D1 cho ratio thích nghi 2.34, 22/24 block vượt ngưỡng |
| *"E4 nhẹ hơn E2 mà điểm cao hơn, sao không chọn E4?"* | Bootstrap cho thấy **không phân biệt được** hai biến thể này (p=0.202, CI phủ 0). Xếp hạng đúng: **E3 > {E4 ≈ E2}**. Nếu ưu tiên tốc độ thì E4 (latency −43%) là lựa chọn hợp lý |
| *"E7 hỏng là do em làm sai à?"* | Không. Đã loại trừ "chưa đủ train" bằng E7b (12 epoch: hội tụ tốt, FAR về 0, F1 clean +3.8pp, **nhưng độ bền không đổi**). Nguyên nhân là **tiền đề khoa học ban đầu sai** — E7-D1 đo trực tiếp cho thấy tầng nông (cos 0.14) kém bền hơn tầng sâu (cos 0.33) |
| *"Sao dùng LFW mà không dùng ảnh camera thật?"* | Hạn chế đã ghi rõ. Benchmark duy nhất dùng ảnh giám sát thật là **QMUL-SurvFace**, ngoài phạm vi thời gian. Kết luận rút ra là về **xu hướng và thứ hạng**, không phải con số tuyệt đối cho một hiện trường cụ thể |
| *"Ngưỡng 0.35 lấy đâu ra?"* | Quét ROC với ngân sách FAR. **Mỗi biến thể có ngưỡng RIÊNG** (N6) — đổi kiến trúc là đổi thang similarity, dùng chung ngưỡng là lỗi phương pháp. Ngưỡng chốt trên `clean` rồi áp cho mọi điều kiện, vì ngoài đời không ai biết trước hôm nay camera mờ bao nhiêu |
| *"Có chắc không rò rỉ dữ liệu train sang test?"* | Chống bằng **code, không bằng trí nhớ**: `assert_no_leakage()` **ném lỗi dừng chương trình**, gọi ở dòng đầu mọi script train. 5 679 ID train rời hẳn 70 ID đánh giá |
| *"AdaFace mới hơn sao lại thua ArcFace?"* | Không phải loss thua loss. ArcFace train trên ~600K danh tính, AdaFace trên ~85K — **chênh gần 7 lần**. Đã loại trừ lỗi tiền xử lý (chốt chặn 0.6538 ≈ 0.6659) và lỗi align. Muốn so thuần hàm loss phải train lại cùng tập — ngoài khả năng đồ án |
| *"Sao lớp FC chiếm 29% tham số mà cắt lại hại hơn cắt block?"* | Đó chính là **phát hiện chính**. D1 cho thấy FC mã hoá thông tin theo vị trí (lệch 2.10×, có cấu trúc khớp giải phẫu mặt). Khi ảnh suy giảm, tín hiệu danh tính đã yếu → phần thông tin vị trí đó **trở nên quan trọng hơn tỉ lệ**. **Tham số nhiều không đồng nghĩa dư thừa** |
| *"E8 thêm block mà không tốt lên — vậy làm để làm gì?"* | Đó là **đối chứng âm**, và kết quả −0.08pp chính là điều cần chứng minh: **thêm tham số không tự động làm mạng tốt lên**. Nhờ E8 mới nói được "+2.25pp của E6 là do cơ chế SE, không phải do thêm tham số" |
| *"Kết quả có tái lập được không?"* | Seed cố định 42, manifest đầy đủ (`dataset_manifest.json`, `trainset_manifest.json`), mọi con số truy ngược được về một file trong `data/eval/`. Dự đoán đăng ký trước ở `preregistered_predictions.md`, có ngày giờ |
| *"Sao nhiều dự đoán sai thế?"* | Có 4 chỗ dự đoán sai được ghi thẳng (D1 vị trí đỉnh, D2 hai chỉ số, D3 **sai cả dấu**, D4 phán định). **Đây là điểm mạnh của quy trình, không phải điểm yếu** — nếu dự đoán nào cũng đúng thì đó là dấu hiệu dự đoán được viết sau khi thấy kết quả |
| *"Latency E5/E8 trông bất thường"* | Đã ghi vào hạn chế. E5 (35.8ms chậm hơn cả E0 dù ít tham số nhất) đã đo lặp 2 lần, ổn định — nguyên nhân: depthwise conv (groups=512) không song song hoá tốt ở batch=1 trên GPU nhỏ. E8 (18.68 vs 22.97) **chưa loại trừ được là nhiễu đo** (E0 dao động 33→41ms giữa hai lần), **không kết luận "E8 nhanh hơn E0"** |

---

**Tài liệu chi tiết:** `docs/09` (định hướng GVHD) · `docs/10` (kiến trúc) · `docs/12` (kết quả 6B) · `docs/13` (kế hoạch nghiên cứu) · `docs/14` (chẩn đoán 6C) · `docs/15` (can thiệp 6D) · `docs/16` (đối chiếu văn liệu)
