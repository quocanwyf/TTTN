# KẾT QUẢ THỰC NGHIỆM — GIAI ĐOẠN 6B

**Phiên bản:** 1.0 (31/07/2026)
**Phạm vi:** toàn bộ Giai đoạn 6B của `docs/08-ExecutionPlan.md` — hạ tầng đo (B1), cải tiến của nhóm (B2), phân tích hành vi (B3), so sánh model (B4).
**Đọc trước:** `docs/09-DinhHuongGVHD.md` (định hướng học thuật) và `docs/10-KienTrucMoHinh.md` (kiến trúc SCRFD/ArcFace — mọi giải thích "vì sao" ở đây đều dựa vào chương đó).

> **Vai trò của các con số trong tài liệu này.** Theo định hướng GVHD ngày 25/07/2026, accuracy/F1/FAR **không phải kết quả cuối của đồ án** mà là **công cụ đo**. Vì vậy mỗi mục dưới đây đều trả lời một câu hỏi *hành vi* ("model sai ở đâu, vì sao"), và con số chỉ là bằng chứng cho câu trả lời đó.

---

## 1. Thiết kế thực nghiệm

### 1.1 Dữ liệu

| Tập | Nội dung | Số ảnh |
|---|---|---|
| `data/enrollment/` | 20 danh tính LFW, 5 ảnh/người — **gallery** | 100 |
| `data/test/` | các ảnh còn lại của đúng 20 danh tính đó | 804 |
| `data/strangers/` | 50 danh tính KHÔNG enroll, 1–3 ảnh/người — đo FAR | 64 |

Nguồn, cách chia, seed và danh sách ảnh từng tập: `data/dataset_manifest.json` (seed 42, tái lập được). 20 danh tính này đã được **enroll vào chính hệ thống** bằng `notebooks/05_enroll_lfw.py` — script gọi thẳng `services/enrollment.py`, tức đi đúng đường mà API `POST /users` đi, nên gallery dùng để đo là gallery thật của hệ thống chứ không phải bản sao riêng cho báo cáo.

**Ràng buộc bắt buộc — MACRO-average.** Tập test lệch rất nặng: 10–190 ảnh/người (trung bình 40.2), riêng Colin Powell chiếm 23.6% và 3 người đông nhất chiếm 50.6%. Nếu gộp chung 804 ảnh rồi chia (micro-average), "accuracy toàn hệ thống" thực chất phần lớn là accuracy trên Colin Powell. Mọi chỉ số trong tài liệu này vì vậy tính cho **từng danh tính rồi lấy trung bình 20 giá trị**, kèm **độ lệch chuẩn giữa các danh tính** — con số nói lên tính ổn định.

### 1.2 Kiến trúc phép đo

Ba thành phần thay thế được độc lập (`notebooks/eval_common.py`):

```
detector (SCRFD | YOLOv11n-face) → aligner (5-landmark | bbox) → embedder (ArcFace | AdaFace | FaceNet)
```

Nhờ vậy **mỗi thí nghiệm chỉ đổi đúng MỘT thành phần**: ablation align đổi mỗi aligner, Cặp 1 đổi mỗi detector, Cặp 2 đổi mỗi embedder. Bước tốn kém (detect + align + embed) chạy đúng một lần cho mỗi cấu hình (`02_evaluate.py`) rồi ghi ra `data/eval/<tag>/embeddings.npz`; tất cả phân tích sau đọc từ file đó nên chạy trong vài giây và **truy ngược được về đúng một file dữ liệu thô**.

### 1.3 Hai quyết định phương pháp đáng nêu

**(a) Ảnh detect trượt vẫn nằm trong mẫu số.** Ảnh mà detector không tìm thấy khuôn mặt được gán điểm −1 (luôn dưới mọi ngưỡng) nên tính là **bị từ chối**, thay vì bị loại khỏi phép đo. Đây không phải chi tiết vụn: nếu loại chúng ra, detector càng kém — bỏ sót càng nhiều mặt khó — thì chỉ số lại càng ĐẸP, vì đúng những ca khó nhất tự biến mất khỏi mẫu số. Lỗi này đã xảy ra trong bản đầu của script và được sửa trước khi chốt số.

**(b) Chốt chặn tiền xử lý chạy tự động trước mỗi lần đo.** `sanity_check_embedder()` đo cách biệt intra/inter trên vài ảnh enrollment và **dừng hẳn script** nếu cách biệt < 0.30. Lý do: mạng ArcFace ăn **RGB** còn mạng AdaFace ăn **BGR** (ngược nhau, `models/README.md` §3); dùng nhầm thứ tự kênh **không làm model sập hẳn** nên rất dễ lọt, chỉ làm FAR xấu đi âm thầm. Kết quả chốt chặn: ArcFace **0.6659**, AdaFace **0.6538**, FaceNet **0.7159** — cả ba đều lành mạnh. Cách biệt của AdaFace xấp xỉ ArcFace cũng là bằng chứng gián tiếp rằng template align 5 điểm của hai bên tương thích.

---

## 2. Ngưỡng và điểm vận hành (B1)

*(Số liệu: `data/eval/arcface_scrfd_landmark/metrics_summary.json`, `threshold_sweep.csv`, `per_identity.csv`)*

### 2.1 Số ĐỘC LẬP NGƯỠNG — trả lời "model phân biệt tốt đến đâu"

| Đại lượng | Giá trị |
|---|---|
| Similarity **cùng người** (804 cặp) | trung bình **0.7383**, độ lệch chuẩn 0.0695, thấp nhất 0.0630 |
| Similarity **khác người** (16 556 cặp) | trung bình **0.0416**, độ lệch chuẩn 0.0516, cao nhất 0.2351 |
| **AUC** | **0.999236** |
| EER | 0.0024 (tại ngưỡng 0.23) |
| Vùng chồng lấn | [0.0630, 0.2351] — chỉ **0.25%** cặp cùng người rơi vào đó |

Đây mới là câu trả lời thật cho "model phân biệt tốt đến đâu", vì nó **không phụ thuộc vào việc chọn ngưỡng nào**.

### 2.2 Chọn ngưỡng

Quy tắc: **F1 macro lớn nhất trong vùng FAR ≤ 1%**. Trên dữ liệu này F1 đạt cực đại trên **cả một dải** ngưỡng **[0.23, 0.47]**; lấy `max()` trần sẽ rơi vào **mép trái** của dải — điểm vận hành tệ nhất trong số các điểm tối ưu, vì chỉ cần phân bố điểm dịch nhẹ (đổi camera, đổi ánh sáng) là tụt khỏi vùng an toàn. Vì vậy nhóm lấy **điểm giữa dải**: `matching_threshold` = **0.35**, đã ghi vào `SystemConfig` (AC#5).

| Chỉ số tại ngưỡng đã chọn | Giá trị |
|---|---|
| F1 macro | **0.9975** (± 0.0104 giữa 20 danh tính) |
| Precision / Recall macro | 1.0000 / 0.9952 |
| FAR / FRR macro | **0.0000** / 0.0048 |
| Nhận **sai danh tính** (A→B) | **0.0000** |
| *(micro accuracy — chỉ đối chiếu)* | 0.9977 |

Cột "nhận sai danh tính" tách riêng khỏi "từ chối nhầm" vì **hệ quả nghiệp vụ khác hẳn nhau**: từ chối nhầm gây phiền, nhận sai danh tính ghi sai lịch sử ra/vào của hai người cùng lúc.

**Độ nhạy:** F1 thay đổi **0.0000** khi ngưỡng lệch ±0.05 / ±0.10 → đường F1 **phẳng**, tức kết quả không phải nhờ dò trúng một ngưỡng may mắn.

---

## 3. Cải tiến của nhóm — bảng ablation (B2)

*(Số liệu: `data/eval/*/ablation.csv|json`; mã production: `services/matching.py`, `services/access_control.py`)*

### 3.1 Hai cải tiến

**B1 — hợp nhất embedding đa frame theo chất lượng.** Guard n-frame cũ đếm 3 frame liên tiếp cùng danh tính rồi **dùng embedding frame cuối**, tức 2 frame trước chỉ để bỏ phiếu còn vector thì vứt đi. Nay `FrameAccumulator` giữ lại embedding + tín hiệu chất lượng của cả chuỗi, và khi CONFIRMED thì hợp nhất có trọng số trước khi so khớp. *Cơ sở kiến trúc:* ArcFace ép feature lên siêu cầu đơn vị nên **hướng** mang danh tính, còn **độ dài vector thô** tương quan với chất lượng ảnh — mà bước L2-normalize của insightface lại vứt đúng đại lượng đó đi. Trọng số dùng `det_score × norm`, nâng luỹ thừa **p = 4** sau khi chuẩn hoá theo giá trị lớn nhất trong chuỗi.

**B2 — chuẩn hoá điểm theo cohort (T-norm).** Quy điểm về đơn vị "lệch bao nhiêu độ lệch chuẩn so với các danh tính khác trên cùng khuôn mặt đang xét". Ưu điểm lý thuyết: frame thiếu sáng làm *mọi* điểm tụt, mean cohort tụt theo, nên điểm chuẩn hoá gần như không đổi.

### 3.2 Vì sao phải đo ở điều kiện suy giảm

Đo trên LFW nguyên bản, **mọi biến thể đều chạm trần F1 = 1.0000** — bảng ablation trở nên vô nghĩa. Đó không phải bằng chứng rằng cải tiến vô dụng, mà là bằng chứng rằng **phép đo quá dễ so với bài toán thật**: camera ra/vào phải xử lý mặt ở xa 2–3 m, thiếu sáng, nhoè chuyển động — những điều kiện LFW (ảnh web, đã căn giữa, đa số chính diện) không có.

Cách xử lý: sinh phiên bản **suy giảm có kiểm soát** của tập probe (`notebooks/degradations.py`), mỗi ảnh bốc một mức theo seed cố định từ tên file nên **các frame trong cùng một chuỗi có chất lượng khác nhau** — đúng kịch bản mà B1 được thiết kế để xử lý. Gallery enrollment **không bao giờ bị suy giảm** (ngoài đời ảnh đăng ký được chụp có kiểm soát).

*Hạn chế phải ghi rõ:* đây là suy giảm **tổng hợp**. Blur Gauss không giống hệt nhoè chuyển động; hạ gamma + nhiễu không tái tạo đúng nhiễu cảm biến trong tối; thu nhỏ ảnh không giống mất chi tiết quang học ở khoảng cách xa. Kết luận rút ra là về **xu hướng và thứ hạng**, không phải con số tuyệt đối cho một hiện trường cụ thể.

*Về cách mô phỏng chuỗi n-frame:* LFW là ảnh tĩnh nên "chuỗi 3 frame" được ghép từ 3 **ảnh khác nhau** của cùng danh tính. Đây là phép thử **khắt khe hơn thực tế** — 3 ảnh LFW ở 3 bối cảnh khác nhau biến thiên lớn hơn nhiều so với 3 frame cách nhau ~40 ms từ một webcam — nên chiều sai lệch nằm về phía an toàn.

### 3.3 Bảng ablation

Ba mức điều kiện, cùng một tập ảnh, cùng cách gom chuỗi (324 chuỗi, trung bình 2.68 ảnh/chuỗi). Mỗi cấu hình có **ngưỡng riêng** (thang điểm khác nhau sau khi hợp nhất). Cột `intra` = similarity trung bình với đúng danh tính, `intra_min` = **ca tệ nhất** — con số quan trọng nhất với hệ thống kiểm soát ra vào.

**(a) LFW nguyên bản (không suy giảm)**

| Cấu hình | ngưỡng | F1 macro | ±std | FRR | intra | intra_min |
|---|---|---|---|---|---|---|
| Baseline — chỉ embedding frame CUỐI (code Giai đoạn 4) | 0.35 | 0.9996 | 0.0017 | 0.0008 | 0.7374 | 0.0630 |
| +B1 (đối chứng) — gộp trung bình ĐỀU | 0.42 | **1.0000** | 0.0000 | 0.0000 | 0.8046 | 0.6042 |
| +B1 — gộp có TRỌNG SỐ chất lượng | 0.42 | **1.0000** | 0.0000 | 0.0000 | 0.8030 | 0.6003 |
| +B1+B2 — thêm chuẩn hoá cohort | 0.42 | **1.0000** | 0.0000 | 0.0000 | *(thang z)* | — |

**(b) Suy giảm vừa (`mixed`)**

| Cấu hình | ngưỡng | F1 macro | ±std | FRR | intra | intra_min |
|---|---|---|---|---|---|---|
| Baseline | 0.28 | 0.9873 | 0.0384 | 0.0225 | 0.6348 | 0.2135 |
| +B1 gộp đều | 0.39 | **1.0000** | 0.0000 | 0.0000 | 0.7344 | 0.4939 |
| +B1 có trọng số (p = 4) | 0.39 | 0.9929 | 0.0311 | 0.0125 | 0.7331 | 0.2612 |
| +B1+B2 | 0.39 | 0.9929 | 0.0311 | 0.0125 | *(thang z)* | — |

**(c) Suy giảm nặng (`mixed_hard`)** — gần với điều kiện camera ra/vào thật nhất

| Cấu hình | ngưỡng | F1 macro | ±std | FRR | intra | intra_min |
|---|---|---|---|---|---|---|
| Baseline | 0.25 | 0.9737 | 0.0394 | 0.0484 | 0.5117 | 0.0932 |
| +B1 gộp đều | 0.26 | 0.9882 | 0.0335 | 0.0214 | 0.6077 | 0.2181 |
| **+B1 có trọng số (p = 4)** | 0.25 | **0.9953** | **0.0149** | **0.0089** | 0.6085 | **0.2534** |
| +B1+B2 | 0.25 | 0.9953 | 0.0149 | 0.0089 | *(thang z)* | — |

Ở cả ba mức: FAR = 0.0000 và tỉ lệ nhận sai danh tính = 0.0000 cho mọi cấu hình, nên khác biệt nằm hoàn toàn ở **tỉ lệ bỏ sót người thật (FRR)**.

### 3.4 Đọc bảng — kể cả phần không thuận lợi

**1. Phần lớn cái lợi đến từ VIỆC GỘP, không phải từ trọng số.** Ở mức suy giảm nặng, chỉ riêng gộp đều đã kéo FRR từ 0.0484 xuống 0.0214 (giảm hơn một nửa) và intra từ 0.5117 lên 0.6077. Đây chính là lý do dòng "gộp đều" bắt buộc phải có trong bảng: không có nó thì nhóm sẽ nhận nhầm công của phép trung bình thành công của trọng số chất lượng.

**2. Trọng số chất lượng chỉ có ích khi chất lượng THẬT SỰ dao động.** Ở mức nặng nó giảm tiếp FRR 0.0214 → 0.0089 (F1 +2.16 pp so với baseline, so với +1.45 pp của gộp đều) và nâng ca tệ nhất 0.2181 → 0.2534. Nhưng ở mức suy giảm vừa nó **kém hơn gộp đều** (0.9929 so với 1.0000), còn trên LFW nguyên bản thì gần như không khác biệt (intra 0.8030 so với 0.8046). Kết luận trung thực: **cải tiến này không phải luôn tốt hơn — nó đổi một chút hiệu năng ở điều kiện dễ để lấy lại nhiều hơn ở điều kiện khó.** Với bài toán kiểm soát ra vào, đánh đổi đó là hợp lý vì lỗi chỉ xảy ra ở điều kiện khó.

**3. B2 (chuẩn hoá cohort) không cải thiện gì trên tập này** — mức z tối ưu tìm được là 0.00, tức luật quyết định thoái hoá về đúng B1. Lý do rõ ràng: ngưỡng tuyệt đối đã đạt **FAR = 0** ở mọi cấu hình, nên không còn ca nhận nhầm nào để cohort loại bỏ. B2 vẫn được cài đặt đầy đủ (`matching.py::cohort_normalize`, có 6 test) và **tắt mặc định** qua `SystemConfig.cohort_norm_enabled`; nó chỉ có đất dụng võ khi gallery lớn hơn nhiều (số cặp so sánh sai tăng theo cỡ gallery) hoặc khi điều kiện chụp lệch hẳn giữa các user. Ghi nhận một cải tiến **không có tác dụng trên dữ liệu hiện có** đúng hơn là im lặng bỏ nó khỏi báo cáo.

### 3.5 Quét siêu tham số của chính cải tiến

Trọng số thô `det_score × norm` dao động khá hẹp giữa các frame nên trọng số tuyến tính gần như là trung bình đều. Nâng luỹ thừa `p` (sau khi chuẩn hoá theo giá trị lớn nhất trong chuỗi) giãn khoảng cách giữa frame tốt và frame xấu: `p = 0` chính là trung bình đều, `p → ∞` là "chỉ lấy frame tốt nhất".

**Quét nguồn tín hiệu × độ nhọn** (`mixed_hard`, chỉ số intra trung bình):

| p | `norm` | `det_score` | `det_score × norm` |
|---|---|---|---|
| 0 (gộp đều) | 0.6077 | 0.6077 | 0.6077 |
| 1 | 0.6093 | 0.6087 | 0.6101 |
| 2 | 0.6103 | 0.6087 | 0.6107 |
| 4 | **0.6112** | 0.6066 | 0.6085 |
| 8 | 0.6090 | 0.5999 | 0.5999 |
| 16 | 0.5981 | 0.5870 | 0.5856 |

Đọc theo intra trung bình thì `norm` đơn thuần thắng — nhưng nhìn thêm cột ca tệ nhất thì ngược lại: với `norm`, p tăng làm `intra_min` **tụt** 0.2181 → 0.1857; với `det_score × norm`, p = 4 lại **nâng** `intra_min` lên 0.2534 và F1 lên 0.9953. Giải thích hợp lý: `det_score` thấp báo hiệu **chính detector cũng thấy khuôn mặt mơ hồ** — đúng những frame mà embedding dễ là rác nhất — nên nhân thêm nó bảo vệ được trường hợp xấu nhất, dù làm trung bình nhỉnh xuống.

**Chọn p theo tiêu chí minimax.** F1 trung bình của p = 2 và p = 4 trên ba mức điều kiện bằng nhau (0.9961), nên tiêu chí trung bình không phân định được. Lấy **trường hợp tệ nhất trong ba mức**: p = 2 → 0.9882, p = 4 → 0.9929. Chọn **p = 4** (`matching.py::QUALITY_POWER`) — với hệ thống kiểm soát ra vào, điều đáng quan tâm là kịch bản xấu nhất chứ không phải trung bình.

*Cảnh báo về phương pháp (phải nêu trong quyển):* `p` được chọn trên chính các tập dùng để báo cáo, tức có nguy cơ **thiên vị siêu tham số**. Cách khắc phục đúng là chọn `p` trên một tập validation riêng; nhóm chưa làm được vì tổng số danh tính (20) đã nhỏ, chia thêm sẽ khiến mọi con số mất ý nghĩa thống kê. Con số +2.16 pp vì vậy nên đọc là **giới hạn trên lạc quan**, không phải kỳ vọng khi triển khai.

**Chi phí tính toán của B1 = 0.** Hai tín hiệu chất lượng (`det_score`, `norm` embedding thô) đều đã có sẵn sau bước detect/embed; phép hợp nhất là một tổng có trọng số trên 3 vector 512 chiều, chạy **một lần cho mỗi lần CONFIRMED** chứ không phải mỗi frame. Không có thêm một lần suy luận mạng nào.

---

## 4. Phân tích hành vi (B3)

*(Số liệu: `data/eval/*/behavior_report.json`, `by_condition.csv`, `error_gallery.csv`; hình trong `data/eval/figures/`)*

### 4.1 Model sập ở ĐÂU

Đây là câu trả lời cho yêu cầu của GVHD: *"phân tích kĩ để thấy được khả năng dự đoán"* — cần biết model hỏng **ở đâu**, không phải hỏng **bao nhiêu**.

| Điều kiện | n | Recall | intra trung bình | intra thấp nhất | Detect sót |
|---|---|---|---|---|---|
| `blur13` (nhoè mạnh) | 174 | **0.9943** | 0.6716 | 0.0932 | 0 |
| `small28` (mặt thu về 28 px) | 166 | 0.8072 | 0.4246 | 0.1468 | 1 |
| `dark15` (sáng còn 15% + nhiễu) | 143 | 0.8322 | 0.6020 | 0.0679 | 22 |
| `small24_blur7` (mặt 24 px + nhoè) | 150 | **0.5267** | 0.3482 | 0.0892 | 0 |
| `dark25_jpeg15` (tối + nén JPEG q15) | 171 | **0.4795** | 0.4810 | 0.2889 | **79** |

Ba kết luận, mỗi kết luận giải thích được bằng kiến trúc (`docs/10-KienTrucMoHinh.md`):

**(a) Nhoè gần như vô hại, mặt nhỏ thì chí mạng.** `blur13` giữ recall 0.9943 trong khi `small24_blur7` chỉ còn 0.5267. Lý do nằm ở chỗ ArcFace nhận ảnh **112×112 đã align**: làm nhoè một ảnh 250 px rồi thu về 112 px thì phần lớn thông tin tần số cao vốn dĩ đã bị bước resize loại bỏ — mạng gần như không thấy khác biệt. Ngược lại, khi khuôn mặt chỉ còn 24 px thật, việc phóng ngược lên 112×112 **không tạo lại được thông tin đã mất**; backbone IResNet-50 nhận vào một ảnh mờ nhân tạo và chỉ có thể sinh ra một embedding nghèo nàn.

**(b) Hai kiểu hỏng khác hẳn nhau, đừng gộp chung.** `small24_blur7` hỏng ở khâu **nhận dạng** (detect sót 0 ảnh — SCRFD vẫn tìm ra mặt — nhưng intra tụt còn 0.3482). `dark25_jpeg15` hỏng ở khâu **phát hiện**: 79/171 ảnh detector không tìm thấy mặt nào, còn những ảnh qua được lại có intra khá tốt (0.4810, ca tệ nhất 0.2889 — cao nhất bảng). Với hệ thống thật, hai kiểu hỏng này cần hai cách chữa khác nhau: một bên phải đặt camera gần hơn / tăng độ phân giải, một bên phải cải thiện ánh sáng hoặc hạ mức nén trước khi đổ lỗi cho model nhận dạng.

**(c) SCRFD bền với nhoè và mặt nhỏ, nhưng yếu với thiếu sáng + nén.** Tỉ lệ detect sót gần như bằng 0 ở `small28` (1/166) và `blur13` (0/174) — đúng với thiết kế *sample redistribution* của SCRFD (augment lệch về phía mặt nhỏ khi train). Nhưng ở `dark25_jpeg15` thì sập hẳn: nhiễu nén phá cấu trúc cạnh mà nhánh phân loại của detector dựa vào.

### 4.2 Tín hiệu chất lượng — kiểm chứng tiền đề của B1

Cải tiến B1 đứng trên một giả thuyết mượn từ MagFace/AdaFace: **độ dài (norm) của embedding thô mang thông tin chất lượng ảnh**. Nếu giả thuyết sai thì trọng số vô nghĩa. Phép kiểm đúng không phải "norm có tương quan với det_score" (hai mạng khác nhau, hai đại lượng khác nhau) mà là **norm có dự báo được ảnh đó sẽ khớp tốt hay không**:

| Tương quan Pearson | LFW nguyên bản | LFW suy giảm nặng |
|---|---|---|
| r(norm, similarity đúng người) | +0.1163 | **+0.4191** |
| r(det_score, similarity đúng người) | +0.0667 | +0.1375 |
| r(det_score × norm, similarity) — *đại lượng B1 dùng* | +0.1557 | +0.3480 |
| r(det_score, norm) | −0.3071 | +0.1868 |

**Giả thuyết được ủng hộ, nhưng có điều kiện:** tín hiệu chỉ mạnh khi chất lượng thật sự dao động (+0.42 ở tập suy giảm) và gần như biến mất trên ảnh sạch (+0.12) — vì khi mọi ảnh đều tốt thì chẳng có gì để phân biệt. Điều này **giải thích trực tiếp** kết quả ở §3.4: trọng số chất lượng chỉ giúp ở điều kiện khó, đúng ở nơi tín hiệu của nó tồn tại. Hai phần của báo cáo khớp nhau, không phải hai quan sát rời rạc.

Ghi chú: r(det_score, norm) **âm** trên ảnh sạch (−0.31) là bằng chứng cho thấy hai tín hiệu này **không đo cùng một thứ** — càng củng cố việc dùng tích của chúng thay vì chỉ một.

### 4.3 Mổ từng ca sai

**Trên LFW nguyên bản chỉ còn 2 ca sai / 868 ảnh probe.** Nhóm mở cả hai ảnh ra xem, và **không ca nào là lỗi nhận dạng**:

| Ảnh | Điểm cao nhất | Nguyên nhân thật |
|---|---|---|
| `LFW018/Colin_Powell_0048.jpg` | 0.1955 | Ảnh có **nhiều người**; SCRFD chỉ trả về **một** khuôn mặt — khuôn mặt lớn nhất, bbox `(−47, 45, 75, 239)` tràn khỏi mép trái khung hình, tức người đứng trước ống kính chứ không phải Colin Powell (người được gán nhãn, đứng phía sau). Heuristic "lấy mặt lớn nhất" của pipeline chọn nhầm chủ thể. |
| `LFW007/Michael_Schumacher_0008.jpg` | 0.1918 | Detect tốt (det_score 0.877, một mặt rõ chính diện) nhưng người trong ảnh **không phải** người trong 5 ảnh enrollment — **nhiễu nhãn của LFW**. Model cho điểm thấp là hành vi ĐÚNG. |

Đây là kết quả đáng giá hơn một con số accuracy: nó cho biết ở điều kiện tốt, **phần nhận dạng của hệ thống thực tế không còn lỗi nào** — giới hạn còn lại nằm ở khâu *chọn chủ thể trong khung hình nhiều người* và ở *chất lượng nhãn của dataset*. Hệ quả kỹ thuật rút ra: quy tắc "lấy mặt lớn nhất" (`realtime_ws.py` chọn `det_score` cao nhất, script đo chọn diện tích lớn nhất) là **giả định chỉ đúng với camera ra/vào một người một lượt**, cần ghi vào phần hạn chế.

**Trên tập suy giảm nặng: 217 ca sai** = 102 detect trượt + 115 từ chối nhầm + **0 nhận sai danh tính** + **0 người lạ lọt**. Phân bố này quan trọng hơn tổng số: hệ thống hỏng theo hướng **bỏ sót** chứ không bao giờ theo hướng **cho qua nhầm** — đúng hướng an toàn mà một hệ kiểm soát ra vào cần. Danh sách đầy đủ kèm điểm số và mức suy giảm ở `error_gallery.csv`.

### 4.4 Hình đưa vào quyển

| Hình | File | Dùng để nói gì |
|---|---|---|
| Phân bố intra/inter | `figures/arcface_scrfd_landmark_distribution.png` | Hai lớp tách nhau đến đâu, vùng chồng lấn nằm ở đâu |
| ROC (kèm phóng to FPR ≤ 2%) | `figures/arcface_scrfd_landmark_roc.png` | Khả năng phân biệt độc lập ngưỡng |
| Độ nhạy ngưỡng | `figures/arcface_scrfd_landmark_threshold.png` | F1/FAR/FRR theo ngưỡng — đường phẳng hay dốc |
| t-SNE 512-d | `figures/arcface_scrfd_landmark_tsne.png` | Cụm danh tính nào dính vào nhau |
| Tín hiệu chất lượng | `figures/*_mixed_hard_quality_signal.png` | Norm embedding theo điều kiện + tương quan với det_score |
| So sánh model | `figures/model_comparison*.png` | Cặp 1 / Cặp 2 / ablation align |

---

## 5. So sánh model (B4)

*(Số liệu: `data/eval/model_comparison.csv`, `model_comparison_mixed_hard.csv`)*

### 5.1 Cặp 1 — detect: SCRFD vs YOLOv11n-face

Để công bằng, **SCRFD cũng bị ép align bằng bbox** trong phép so này: YOLOv11n-face không có nhánh landmark nên nếu để SCRFD dùng landmark thì chênh lệch đo được sẽ lẫn cả hai nguyên nhân.

| Cấu hình | Điều kiện | Tỉ lệ detect | F1 macro | intra | inter cao nhất | cách biệt | AUC |
|---|---|---|---|---|---|---|---|
| SCRFD + align bbox | nguyên bản | 100.00% | 0.9930 | 0.6538 | 0.2904 | 0.5919 | 0.999351 |
| YOLOv11n-face + align bbox | nguyên bản | 100.00% | 0.9930 | 0.6466 | 0.2838 | 0.5823 | 0.999484 |
| SCRFD + align bbox | suy giảm nặng | **87.10%** | **0.8790** | 0.4903 | 0.2892 | 0.4345 | 0.997001 |
| YOLOv11n-face + align bbox | suy giảm nặng | **38.25%** | **0.5102** | 0.4927 | 0.3079 | 0.4348 | 0.978625 |

**Kết luận — và đây là kết quả đắt giá nhất của Cặp 1:** trên ảnh sạch **hai detector không phân biệt được** (cùng detect 100%, cùng F1 0.9930, cách biệt lệch 0.96 pp — trong sai số). Khác biệt chỉ lộ ra ở điều kiện xấu: SCRFD tìm được **87.10%** khuôn mặt còn YOLOv11n-face chỉ **38.25%** — hơn gấp đôi. Đáng chú ý là **chất lượng embedding trên những ảnh mà YOLO tìm được lại ngang SCRFD** (cách biệt 0.4348 so với 0.4345): vấn đề của YOLO không phải "định vị kém" mà là **không tìm thấy mặt**.

Điều này khớp đúng với thiết kế của SCRFD đã trình bày ở `docs/10-KienTrucMoHinh.md`: *sample redistribution* — augment lệch hẳn về phía mặt nhỏ khi train — và *computation redistribution* — dồn tính toán vào backbone ở stride thấp, đúng nơi mặt nhỏ còn tín hiệu. Nói cách khác, **lý thuyết kiến trúc dự đoán trước kết quả thực nghiệm**, và phép đo này xác nhận. Nếu chỉ đo trên ảnh sạch thì đã kết luận sai rằng "hai detector như nhau".

### 5.2 Ablation align — đóng góp của nhánh 5 landmark

Cùng SCRFD, cùng ArcFace, chỉ đổi cách đưa khuôn mặt về 112×112:

| Cách align | Điều kiện | intra | inter cao nhất | cách biệt | F1 macro |
|---|---|---|---|---|---|
| Similarity transform 5 điểm | nguyên bản | 0.7383 | 0.2351 | **0.6967** | 0.9975 |
| Crop theo bbox (không xoay được) | nguyên bản | 0.6538 | 0.2904 | 0.5919 | 0.9930 |
| Similarity transform 5 điểm | suy giảm nặng | 0.5075 | 0.2365 | **0.4658** | 0.8996 |
| Crop theo bbox | suy giảm nặng | 0.4903 | 0.2892 | 0.4345 | 0.8790 |

Bỏ align bằng landmark làm **cách biệt intra/inter tụt 10.47 pp** (0.6967 → 0.5919) trên ảnh sạch. So sánh trực tiếp: chênh lệch giữa hai *detector* ở cùng điều kiện chỉ là 0.96 pp. Tức **cách align quan trọng hơn chọn detector khoảng một bậc độ lớn** — một kết luận không hiển nhiên trước khi đo, và là lý lẽ thực nghiệm cho lựa chọn kiến trúc của pipeline.

Một thí nghiệm, hai kết luận (đúng như dự tính ở `docs/09` §3.C): nó vừa lượng hoá đóng góp của nhánh landmark trong SCRFD, vừa cho biết **phần thiệt mà YOLOv11n-face phải chịu** — nên chênh lệch ở Cặp 1 khi dùng pipeline đầy đủ **không được diễn giải là chênh lệch chất lượng detect thuần tuý**.

### 5.3 Cặp 2 — embed: trục tiến hoá hàm loss

Cùng SCRFD + align 5 landmark, chỉ đổi mạng trích đặc trưng. **Mỗi model có ngưỡng riêng** vì thang similarity khác nhau — dùng chung ngưỡng là lỗi phương pháp.

| Model (năm · hàm loss) | Điều kiện | ngưỡng | F1 macro | FAR | intra | inter cao nhất | cách biệt | AUC |
|---|---|---|---|---|---|---|---|---|
| FaceNet 2015 · triplet | nguyên bản | 0.64 | 0.9778 | 0.0067 | 0.8341 | **0.7326** | 0.6862 | 0.998806 |
| **ArcFace 2019 · additive angular margin** | nguyên bản | 0.35 | **0.9975** | 0.0000 | 0.7383 | 0.2351 | **0.6967** | 0.999236 |
| AdaFace 2022 · adaptive margin | nguyên bản | 0.37 | **0.9975** | 0.0000 | 0.7385 | 0.2693 | 0.6957 | **0.999851** |
| FaceNet 2015 | suy giảm nặng | 0.54 | 0.6106 | 0.0067 | 0.5862 | 0.6939 | 0.4442 | 0.962717 |
| **ArcFace 2019** | suy giảm nặng | 0.24 | **0.8996** | 0.0000 | 0.5075 | 0.2365 | **0.4658** | **0.998960** |
| AdaFace 2022 | suy giảm nặng | 0.24 | 0.8434 | 0.0000 | 0.4640 | 0.2945 | 0.4222 | 0.997282 |

**(a) FaceNet 2015 thua rõ, nhưng thua ở chỗ ít ai để ý.** Similarity *cùng người* của FaceNet cao nhất bảng (0.8341) — nhìn cột đó dễ tưởng nó tốt nhất. Vấn đề là similarity *khác người* cũng cao ngất: **0.7326**, tức hai người **khác nhau** vẫn đạt 0.73. Toàn bộ không gian embedding bị dồn vào một chỏm hẹp của siêu cầu. Đây chính là điều mà additive angular margin của ArcFace sinh ra để khắc phục: ép biên **trên góc** nên đẩy các lớp tách xa nhau, đưa inter cao nhất từ 0.73 xuống 0.24. Ở điều kiện suy giảm khoảng cách càng rõ: F1 0.6106 so với 0.8996. **Bài học đọc số: không bao giờ đánh giá một embedder bằng similarity cùng người — phải đọc cách biệt.**

**(b) AdaFace 2022 KHÔNG tốt hơn ArcFace trên phép đo này** — ngang nhau trên ảnh sạch (F1 0.9975 cả hai; AdaFace nhỉnh hơn ở AUC 0.999851 so với 0.999236) và **kém hơn** ở điều kiện suy giảm (F1 0.8434 so với 0.8996). Kết quả này đi ngược kỳ vọng ban đầu (chọn AdaFace chính vì margin thích ứng theo chất lượng, tưởng sẽ thắng ở ảnh xấu). Nhóm đã loại trừ hai nguyên nhân kỹ thuật trước khi kết luận:

- **Không phải lỗi tiền xử lý:** chốt chặn intra/inter cho AdaFace ra 0.6538, xấp xỉ ArcFace 0.6659 — nếu sai thứ tự kênh BGR/RGB thì con số này đã tụt hẳn (đo được ở `models/README.md` §3: sai kênh làm cách biệt tụt ~10% và similarity khác người tăng gần gấp đôi).
- **Không phải lỗi align:** cùng lý lẽ — template 5 điểm lệch sẽ làm điểm AdaFace tụt rõ ngay ở chốt chặn.

Nguyên nhân còn lại và hợp lý nhất là **tập huấn luyện**: ArcFace `w600k_r50` train trên WebFace600K (~600 nghìn danh tính) còn checkpoint AdaFace có sẵn là IR-50 train trên MS1MV2 (~85 nghìn danh tính). Chênh lệch gần **7 lần về số danh tính** đủ để lấn át lợi thế của hàm loss mới hơn. Nói cách khác, phép so này **không phải là "ArcFace loss tốt hơn AdaFace loss"** mà là "cấu hình ArcFace-w600k đang có tốt hơn cấu hình AdaFace-MS1MV2 đang có" — muốn kết luận về hàm loss thì phải so hai model train trên **cùng** một tập, điều nằm ngoài khả năng của đồ án (train lại từ đầu). Đây là hạn chế phải nêu, không được lờ đi để lấy một kết luận gọn hơn.

**(c) Trả lời trực tiếp câu hỏi "mô hình cũ rồi" của GVHD:** đã đưa được một mốc **mới hơn baseline 3 năm** vào bảng và đo sòng phẳng. Kết quả cho thấy trong điều kiện của đồ án này, ArcFace 2019 **chưa bị vượt** — và quan trọng hơn: nhóm biết **vì sao** (chênh lệch dữ liệu train), biết **cách kiểm chứng** (chốt chặn tiền xử lý), và biết **giới hạn của kết luận** (không so được thuần hàm loss).

---

## 6. Kết luận và hạn chế

### 6.1 Sáu kết luận rút ra được

1. **Cách align quan trọng hơn chọn detector khoảng một bậc độ lớn.** Bỏ similarity transform 5 điểm làm cách biệt intra/inter tụt 10.47 pp; đổi hẳn detector chỉ lệch 0.96 pp ở cùng điều kiện.
2. **Kẻ thù số một là mặt nhỏ, không phải nhoè.** Recall 0.5267 khi mặt còn 24 px nhưng 0.9943 khi nhoè mạnh — vì bước resize về 112×112 vốn đã loại phần lớn tần số cao, còn thông tin mất do mặt nhỏ thì không lấy lại được.
3. **Hai kiểu hỏng phải tách bạch.** Thiếu sáng + nén hỏng ở khâu **phát hiện** (79/171 ảnh không tìm thấy mặt); mặt nhỏ + nhoè hỏng ở khâu **nhận dạng** (detect đủ nhưng embedding nghèo). Hai cách chữa hoàn toàn khác nhau.
4. **Guard n-frame cũ đang bỏ phí 2/3 thông tin đã tính.** Chỉ riêng việc gộp embedding cả chuỗi thay vì lấy frame cuối đã giảm hơn nửa tỉ lệ bỏ sót ở điều kiện khó (FRR 0.0484 → 0.0214).
5. **Trọng số chất lượng có tác dụng, nhưng chỉ khi chất lượng dao động** (FRR giảm tiếp còn 0.0089 ở điều kiện nặng; kém hơn gộp đều ở điều kiện vừa). Tương quan r(norm, similarity) = +0.42 ở tập suy giảm so với +0.12 ở tập sạch giải thích chính xác vì sao.
6. **Hệ thống hỏng theo hướng an toàn.** Ở mọi cấu hình và mọi điều kiện: FAR = 0.0000 và tỉ lệ nhận sai danh tính = 0.0000; toàn bộ lỗi là **bỏ sót**, không có lỗi **cho qua nhầm**.

### 6.2 Hạn chế — đọc kèm mọi con số ở trên

- **LFW không đại diện cho camera ra/vào.** Ảnh web, đã căn giữa (funneled), đa số chính diện, sáng đều. Vì thế nhóm phải tự sinh bản suy giảm — nhưng đó là **suy giảm tổng hợp**, chỉ mô phỏng gần đúng: blur Gauss ≠ nhoè chuyển động, hạ gamma + nhiễu ≠ nhiễu cảm biến ISO cao, thu nhỏ ảnh ≠ mất chi tiết quang học ở xa. Kết luận rút ra là về **xu hướng và thứ hạng**, không phải con số tuyệt đối cho một hiện trường cụ thể. Ngưỡng 0.35 chọn được **phải hiệu chuẩn lại tại chỗ** khi triển khai thật.
- **Gallery 20 danh tính là nhỏ** → FAR đo được lạc quan hơn thực tế, vì số cặp so sánh sai tăng theo cỡ gallery. Đây cũng là lý do B2 chưa chứng minh được giá trị: chưa có ca nhận nhầm nào để nó loại.
- **Chuỗi n-frame là mô phỏng**, ghép từ 3 ảnh khác nhau của cùng người thay vì 3 khung hình liên tiếp. Sai lệch nghiêng về phía **khắt khe hơn** thực tế, nhưng vẫn là mô phỏng.
- **Siêu tham số p chọn trên chính tập báo cáo** → +2.16 pp nên đọc là **giới hạn trên lạc quan**. Không tách được validation riêng vì chỉ có 20 danh tính.
- **Cặp 2 không so được thuần hàm loss**: ArcFace-w600k train trên ~600K danh tính còn AdaFace-MS1MV2 trên ~85K, chênh gần 7 lần.
- **Quy tắc "lấy mặt lớn nhất / det_score cao nhất"** chỉ đúng khi mỗi lượt có một người trước camera — ca `Colin_Powell_0048` cho thấy nó chọn nhầm chủ thể khi khung hình có nhiều người.
- **Không đo được độ trôi theo thời gian** (cùng người, ảnh cách nhau nhiều tháng) và **không có anti-spoofing** (ảnh in / màn hình điện thoại vẫn qua được).

### 6.3 Nếu có thêm thời gian

Theo thứ tự giá trị: (1) bổ sung **CFP-FP / AgeDB-30** — hai bộ có nhãn pose/tuổi sẵn, thay được phần suy giảm tổng hợp bằng biến thiên thật; (2) mở rộng gallery lên 100+ danh tính để FAR và B2 có ý nghĩa; (3) thay heuristic "mặt lớn nhất" bằng theo vết đa khuôn mặt; (4) thêm anti-spoofing.

---

## 7. Cách chạy lại toàn bộ

```bash
conda run -n tttn python notebooks/04_build_dataset.py --verify-faces   # chia LFW (seed 42)
conda run -n tttn python notebooks/05_enroll_lfw.py                     # enroll 20 danh tính vào DB
conda run -n tttn python notebooks/02_evaluate.py                       # trích embedding (baseline)
conda run -n tttn python notebooks/02_evaluate.py --degrade mixed_hard  # bản suy giảm
conda run -n tttn python notebooks/06_threshold_metrics.py --apply      # quét ngưỡng + ghi SystemConfig
conda run -n tttn python notebooks/07_ablation.py --tag arcface_scrfd_landmark_mixed_hard --power-sweep
conda run -n tttn python notebooks/08_behavior_analysis.py --tag arcface_scrfd_landmark_mixed_hard
conda run -n tttn python notebooks/09_model_comparison.py               # cần các tag của B4
```

Mỗi script ghi kèm `meta.json` / `*_report.json` có ngày giờ, cấu hình và kết quả chốt chặn tiền xử lý — đủ để dựng lại chính xác bảng số trong quyển.
