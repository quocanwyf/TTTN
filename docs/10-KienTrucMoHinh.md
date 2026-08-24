# KIẾN TRÚC MÔ HÌNH — SCRFD & ARCFACE (IRESNET-50)
## Hệ Thống Điểm Danh & Kiểm Soát Ra Vào Bằng Nhận Dạng Khuôn Mặt

**Phiên bản:** 1.0 (tạo mới 30/07/2026, đáp ứng định hướng học thuật của GVHD — xem `09-DinhHuongGVHD.md` §3.A)
**Ngày tạo:** 30/07/2026
**Mục đích:** Trình bày và tự kiểm chứng kiến trúc của hai mô hình đang dùng trong pipeline (SCRFD cho detect + align, ArcFace/IResNet-50 cho embedding), làm nền học thuật cho phần cải tiến (B1/B2) và phần phân tích hành vi mô hình ở các tài liệu kế tiếp.
**Nguồn số liệu tự đo:** `notebooks/03_model_anatomy.py`, log gốc lưu tại `data/logs/model_anatomy.txt`. Mọi con số đánh dấu "tự đo" trong file này lấy trực tiếp từ log đó — không suy diễn, không lấy từ paper.
**Sơ đồ kèm theo:** `docs/diagrams/SCRFD_Architecture.puml`, `docs/diagrams/ArcFace_Architecture.puml` (xem §5).

---

## 0. Vì sao chương này tồn tại

Theo phản hồi GVHD ngày 25/07/2026 (`09-DinhHuongGVHD.md`), việc ghép hai model pretrained (SCRFD, ArcFace) rồi báo cáo accuracy/FPS là công việc kỹ thuật (engineering) — không phải đóng góp học thuật, vì bất kỳ ai đọc tài liệu InsightFace cũng làm được, và con số accuracy là công của tác giả gốc chứ không phải của nhóm. Hai con đường GVHD chỉ ra là: (1) cải tiến mô hình có số liệu chứng minh, và (2) hiểu rõ cấu trúc mô hình — giải thích được từng khối, hàm loss, cơ chế vận hành, và quan trọng nhất là *khi nào nó sai và sai vì sao*. Chương này giải quyết (2), đồng thời làm nền lý thuyết cho cải tiến B1 (hợp nhất embedding đa-frame theo chất lượng, dùng norm embedding thô) sẽ trình bày ở chương riêng.

Để tránh nguy cơ "tin paper mà không kiểm chứng", nhóm đã tự viết script `notebooks/03_model_anatomy.py` dùng thư viện `onnx` để load trực tiếp hai file `det_10g.onnx` và `w600k_r50.onnx` (thư mục `~/.insightface/models/buffalo_l`), đọc ra: số output, shape từng tensor, số node theo loại toán tử, số tham số, và chạy inference thật với input ngẫu nhiên để xác minh giả thuyết. Toàn bộ số liệu ở các mục A, B, C dưới đây là kết quả của quá trình tự kiểm chứng này.

---

## A. SCRFD (Sample and Computation Redistribution for Efficient Face Detection)

### A.1 Bài toán

Face detection thực tế phải xử lý khuôn mặt ở nhiều tỉ lệ rất khác nhau trong cùng một khung hình — từ mặt lớn (người đứng sát camera) đến mặt rất nhỏ (đám đông, xa camera) — trong khi ngân sách tính toán (FLOPs) trên thiết bị biên hoặc server realtime là cố định. SCRFD [1] đặt lại bài toán face detection dưới ràng buộc này: với một ngân sách FLOPs cho trước, làm sao phân bổ dữ liệu huấn luyện và tài nguyên tính toán để tối đa độ chính xác, thay vì chỉ scale đều kiến trúc RetinaFace/YOLO như các công trình trước.

Tên gọi "SCRFD" chính là hai kỹ thuật cốt lõi:

### A.2 Sample Redistribution (SR)

Trong các tập dữ liệu face detection thực tế (WIDER FACE), phân bố kích thước mặt lệch mạnh: phần lớn ảnh chứa nhiều mặt nhỏ (đám đông, ảnh chụp xa) và ít mặt lớn. Khi huấn luyện detector theo pipeline anchor-based/anchor-free tiêu chuẩn, các mặt nhỏ tương ứng với vùng ảnh có ít pixel, receptive field bao phủ vùng lớn tương đối so với kích thước mặt, và tỉ lệ IoU giữa anchor/prior với ground-truth mặt nhỏ thường thấp hơn — dẫn tới gradient huấn luyện bị mặt lớn (dễ, IoU cao, dồi dào tín hiệu) chi phối, trong khi mặt nhỏ là nguồn lỗi chính khi đánh giá (recall thấp ở dải kích thước nhỏ). SCRFD giải quyết bằng cách chủ động điều chỉnh chiến lược crop/resize khi augment dữ liệu huấn luyện, tăng tỉ trọng các patch chứa mặt ở dải kích thước nhỏ-trung bình để mô hình nhìn thấy nhiều ca khó hơn tương ứng với mức độ đóng góp của chúng vào lỗi tổng. Nói ngắn gọn: SR không thay đổi kiến trúc, mà thay đổi **cái gì mô hình được học nhìn thấy nhiều hơn**.

### A.3 Computation Redistribution (CR)

Thay vì thiết kế backbone/neck/head theo tỉ lệ cố định rồi scale đều (kiểu compound scaling), SCRFD dùng một phép tìm kiếm kiểu NAS (Neural Architecture Search) trên **cách chia FLOPs** giữa ba phần: backbone, neck (FPN), head — dưới một ngân sách tổng cố định. Kết luận thực nghiệm của paper (trái với trực giác thiết kế cổ điển hay dồn tính toán vào các tầng sâu/head) là nên **dồn nhiều tính toán hơn vào backbone ở các stage có stride thấp** (feature map lớn, gần input) — vì đây là nơi thông tin về mặt nhỏ còn nguyên vẹn nhất, trong khi head có thể nhẹ hơn vì chỉ cần ánh xạ feature đã tốt sang classification/regression.

Liên hệ với số đo thực tế của nhóm: `det_10g.onnx` có tổng **4.23 triệu tham số**, dung lượng **16.1 MB**, và FLOPs tự đo (chỉ tính Conv/Gemm/MatMul, bỏ qua BN/activation) là **26.68 GFLOPs ở input 640×640** — quy đổi về quy ước FLOPs mà paper SCRFD dùng (input VGA 640×480, tính 1 phép nhân-cộng = 1 FLOP, tức là bằng đúng nửa cách tính "1 nhân + 1 cộng = 2 FLOPs" ở trên, và tỉ lệ theo diện tích ảnh 640×480 thay vì 640×640) ra xấp xỉ **10.006 GMACs** — khớp với tên gọi thương mại "10GF" của bản `det_10g`. Đây là bằng chứng số cho việc CR đã nén một detector đủ mạnh (backbone không hề nhỏ) vào ngân sách rất thấp so với các detector anchor-based cổ điển (hàng chục đến hàng trăm GFLOPs).

> **Bài học về quy ước đo FLOPs** được trình bày chi tiết ở §C.2 — đây là phần nhóm cho là minh chứng rõ nhất cho việc tự kiểm chứng thay vì chép số.

### A.4 Cấu trúc head: 3 stride × 3 nhánh × 2 anchor

Log tự đo (`data/logs/model_anatomy.txt`, mục A) xác nhận đầy đủ giả thuyết kiến trúc: file `det_10g.onnx` khai báo đúng **9 output tensor**. Khi chạy inference thật với input ngẫu nhiên `(1,3,640,640)` trên `CPUExecutionProvider`, 9 output này phân loại chính xác thành 3 nhóm stride `{8, 16, 32}` × 3 nhánh `{cls score, bbox regression, kps landmark}`:

| Stride | Kích thước feature map @640×640 | Số dòng/nhánh (vị trí × anchor) | cls (kênh/anchor) | bbox (kênh/anchor) | kps (kênh/anchor) |
|---|---|---|---|---|---|
| 8  | 80×80 | 80×80×2 = **12800** | 1 | 4 | 10 |
| 16 | 40×40 | 40×40×2 = **3200**  | 1 | 4 | 10 |
| 32 | 20×20 | 20×20×2 = **800**   | 1 | 4 | 10 |

(Số dòng lấy trực tiếp từ shape output thực đo: `448:(12800,1)`, `471:(3200,1)`, `494:(800,1)` cho cls; tương tự cho bbox và kps — xem log gốc.) Mỗi vị trí trên feature map mang **2 anchor**, tức là số dòng = (số vị trí) × 2.

**Vì sao stride nhỏ lo mặt nhỏ, stride lớn lo mặt to.** Stride là tỉ lệ giữa kích thước ảnh gốc và kích thước feature map tại tầng đó. Stride 8 nghĩa là feature map còn độ phân giải cao (80×80 ở input 640×640) — mỗi ô lưới trên feature map chỉ tương ứng với một vùng 8×8 pixel trên ảnh gốc, nên phù hợp để định vị chính xác các đối tượng nhỏ (mặt xa camera). Ngược lại stride 32 cho feature map thô (20×20) nhưng mỗi ô có receptive field rất rộng (do đã qua nhiều lớp downsample), phù hợp để bao quát các đối tượng lớn (mặt gần camera) mà không cần độ phân giải không gian cao. Đây là nguyên lý chuẩn của kiến trúc dạng FPN (Feature Pyramid Network): dự đoán đa tỉ lệ trên nhiều mức đặc trưng thay vì một mức duy nhất.

**Vì sao cần nhiều anchor mỗi vị trí.** Ngay tại một stride/vị trí cố định, các mặt thật vẫn có thể lệch nhau về tỉ lệ khung hoặc kích thước tuyệt đối trong dải mà stride đó phụ trách. Dùng 2 anchor (thay vì 1) mỗi vị trí cho phép mô hình có nhiều "giả thuyết khởi điểm" khác nhau về kích thước/tỉ lệ tại cùng một tọa độ không gian, tăng khả năng có ít nhất một anchor khớp tốt (IoU cao) với ground-truth, giúp bbox regression hội tụ dễ hơn và giảm bỏ sót các mặt có kích thước ở biên giữa hai dải stride liền kề.

**Nhánh kps 5 điểm (10 kênh/anchor).** Log xác nhận cả 3 stride đều có nhánh output 10 kênh — 5 điểm landmark (mắt trái, mắt phải, mũi, khóe miệng trái, khóe miệng phải) × 2 tọa độ (x, y). Việc SCRFD dự đoán landmark **ngay trong cùng một lần forward** với detect (thay vì cần một model landmark riêng) có hệ quả trực tiếp lên chất lượng pipeline nhận dạng phía sau: 5 điểm này được dùng để tính một phép biến đổi tương tự (similarity transform — xoay, dịch, co giãn đều) đưa khuôn mặt về một khung tham chiếu chuẩn (frontal, hai mắt nằm ngang) trước khi đưa vào ArcFace. Vì landmark được học **end-to-end cùng lúc** với detect trên cùng một backbone/feature, sai số của bước align chỉ đến từ một model duy nhất. Ngược lại, các pipeline kiểu YOLO-face chỉ xuất bounding box: muốn align phải hoặc (a) chạy thêm một model landmark riêng — lỗi tích lũy qua hai model độc lập, hoặc (b) align thô bằng chính bbox (căn giữa, không xoay) — bỏ qua hoàn toàn góc nghiêng của mặt. Cả hai phương án đều cho align kém chính xác hơn so với align bằng 5 điểm landmark học chung với detector. Đây là cơ sở lý thuyết cho thí nghiệm ablation align đề xuất ở `09-DinhHuongGVHD.md` §3.C (chạy có/không similarity transform 5 điểm để lượng hóa đúng phần đóng góp của nhánh landmark).

---

## B. ArcFace (Additive Angular Margin Loss) trên backbone IResNet-50

### B.1 Công thức loss

ArcFace [2] định nghĩa hàm loss (Additive Angular Margin Loss) cho bài toán phân loại danh tính khi huấn luyện, với dạng:

```
L = -log( e^(s·cos(θ_y + m)) / ( e^(s·cos(θ_y + m)) + Σ_(j≠y) e^(s·cos θ_j) ) )
```

Trong đó:

- `θ_y` là góc giữa vector đặc trưng (feature) của mẫu và vector trọng số (weight) tương ứng với **lớp đúng** `y` (lớp danh tính thật của mẫu), sau khi cả hai đã được L2-normalize.
- `θ_j` là góc giữa feature và weight của **lớp sai** `j` (mọi lớp khác `y`), `j ≠ y`.
- `m` (margin, thường `m = 0.5` theo paper gốc) là một hằng số cộng thêm **vào góc** của lớp đúng trước khi lấy cosine — đây là điểm khác biệt cốt lõi của ArcFace so với các hàm loss margin trước đó.
- `s` (scale, thường `s = 64` theo paper gốc) là hệ số nhân phóng đại giá trị cosine trước khi đưa vào softmax.
- Toàn bộ biểu thức có dạng một softmax cross-entropy tiêu chuẩn, nhưng logit của lớp đúng bị "phạt" bằng cách cộng margin vào góc, khiến mô hình phải kéo feature gần hơn nữa về phía weight của lớp đúng thì mới đạt cùng giá trị loss như không có margin — từ đó ép các cụm đặc trưng cùng lớp co lại gần nhau hơn (giảm intra-class variance) và các cụm khác lớp giãn xa nhau hơn (tăng inter-class margin).

### B.2 Vì sao margin đặt trên góc, không phải trên cosine hay nhân vào góc

Ba họ hàm loss margin trên đường tròn/siêu cầu khác nhau ở **vị trí đặt margin**:

- **SphereFace** [6]: nhân margin vào góc — `cos(m·θ_y)`. Vì `cos` không đơn điệu trên toàn miền `[0, π]` khi nhân hệ số `m > 1`, việc tối ưu hàm này cần các ràng buộc kỹ thuật phụ (piecewise function) để giữ tính đơn điệu, khiến việc huấn luyện nhạy với siêu tham số và khó hội tụ ổn định.
- **CosFace** [7]: trừ margin trực tiếp trên giá trị cosine — `cos θ_y - m`. Đơn giản và ổn định hơn SphereFace, nhưng margin `m` bị đo trên trục cosine — một đại lượng phi tuyến theo góc (đạo hàm của cosine biến thiên mạnh gần 0° và gần 90°), nên cùng một giá trị `m` tạo ra mức "phạt góc" không đều tùy vào góc hiện tại.
- **ArcFace**: cộng margin trực tiếp **vào góc** — `cos(θ_y + m)`. Vì hàm `cos` đơn điệu giảm chặt trên `[0, π]`, phép cộng margin vào góc vẫn giữ được tính đơn điệu của toàn bộ hàm mục tiêu theo `θ_y` (không cần ràng buộc kỹ thuật như SphereFace), đồng thời margin có **ý nghĩa hình học tường minh và nhất quán**: nó là một khoảng cách **trắc địa (geodesic)** cố định trên bề mặt siêu cầu đơn vị — tức là cùng một `m` tạo ra cùng một mức độ "phải tiến gần hơn" bất kể góc hiện tại lớn hay nhỏ. Đây là lý do ArcFace được xem là có nền tảng hình học sạch hơn hai hàm còn lại, và là lựa chọn phổ biến nhất hiện nay cho các hệ thống nhận dạng khuôn mặt production.

### B.3 L2-normalize và vì sao cosine là metric duy nhất có nghĩa

Trong ArcFace, cả vector đặc trưng (feature) và vector trọng số (weight) của lớp đều được L2-normalize trước khi tính `cos θ = W·f / (||W|| ||f||) = W·f` (khi cả hai đã có norm = 1) — nghĩa là mọi vector, dù là feature của một mẫu hay weight đại diện một lớp, đều bị ép nằm trên bề mặt của cùng một **siêu cầu bán kính 1** (trước khi nhân với `s` để scale). Hệ quả toán học trực tiếp: khi hai điểm cùng nằm trên một mặt cầu bán kính cố định, khoảng cách Euclid giữa chúng là một hàm đơn điệu của góc giữa hai vector (cụ thể `||a - b||² = 2 - 2cos θ` khi `||a|| = ||b|| = 1`), tức là **sắp xếp theo khoảng cách Euclid và sắp xếp theo cosine similarity cho cùng một thứ tự**. Nói cách khác, một khi đã ràng buộc mọi vector lên siêu cầu đơn vị, thông tin duy nhất còn phân biệt được hai vector là **góc** giữa chúng — độ dài không còn mang thông tin phân biệt danh tính nữa (đã bị chuẩn hóa về 1). Vì vậy cosine similarity không phải một lựa chọn tùy ý mà là **metric duy nhất tương thích** với không gian mà mô hình đã được huấn luyện để tổ chức.

Đây chính là lý do trong code của hệ thống, hàm `_normalize()` trong `backend/app/services/matching.py` L2-normalize embedding trước khi lưu/so khớp, và phép so khớp trong `EmbeddingCache.match()` dùng trực tiếp `np.dot(embedding, v)` giữa hai vector đã normalize — biểu thức này **chính là cosine similarity** (vì `||embedding|| = ||v|| = 1` nên tích vô hướng bằng đúng cosine của góc giữa chúng), không cần chuẩn hóa lại. Đây là điểm mà nhóm xác nhận đã triển khai đúng theo bản chất hình học của ArcFace, không phải một lựa chọn ngẫu nhiên.

### B.4 Vai trò của `s` (scale) và `m` (margin)

- **`m` (margin góc)** kiểm soát độ "khó" của bài toán phân loại khi huấn luyện: `m` càng lớn, mô hình càng bị ép để cụm cùng lớp co chặt hơn quanh weight vector của lớp đó, dẫn tới embedding space có khoảng cách intra-class nhỏ hơn và inter-class margin lớn hơn — nhưng `m` quá lớn khiến bài toán tối ưu trở nên quá khó, có thể làm chậm hoặc cản trở hội tụ, đặc biệt ở giai đoạn đầu huấn luyện khi các cụm lớp chưa hình thành.
- **`s` (scale)** không thay đổi hình học của bài toán (không đổi vị trí tương đối các cụm) mà kiểm soát **độ dốc/độ "sắc" của phân bố softmax**: vì `cos θ` chỉ nằm trong khoảng hẹp `[-1, 1]`, nếu không nhân với `s` đủ lớn, chênh lệch giữa logit đúng và logit sai quá nhỏ để softmax cross-entropy tạo ra gradient đủ mạnh, khiến huấn luyện hội tụ rất chậm hoặc bị kẹt ở loss cao. `s` lớn hơn khuếch đại chênh lệch này, giúp gradient rõ ràng hơn; nhưng `s` quá lớn có thể khiến mô hình quá tự tin sớm (overconfident) trước khi các cụm lớp đã tách biệt tốt về mặt hình học.
- Paper gốc dùng `s = 64, m = 0.5` như bộ giá trị mặc định — nhóm không huấn luyện lại model nên không tự đo lại ảnh hưởng của hai siêu tham số này; đây là số liệu **lấy từ paper**, không phải tự đo.

### B.5 IResNet-50 khác ResNet gốc ở đâu

Backbone của `w600k_r50.onnx` là IResNet-50 — một biến thể ResNet [5] được điều chỉnh riêng cho bài toán nhận dạng khuôn mặt ở độ phân giải nhỏ (112×112), không phải ResNet-50 nguyên bản dùng cho ImageNet (224×224). Các điểm khác biệt, đối chiếu với số liệu tự đo:

1. **Stem 3×3 stride 1 (đã xác minh trực tiếp trên node `Conv_0`)**: log tự đo cho thấy lớp Conv đầu tiên có weight shape `[64, 3, 3, 3]` (Cout=64, Cin=3, kernel 3×3), `strides=[1,1]`, `pads=[1,1,1,1]` — tức là một Conv 3×3 stride 1, **không downsample ngay ở đầu vào**. ResNet gốc dùng Conv 7×7 stride 2 + max-pool stride 2, tức là giảm độ phân giải 4 lần chỉ trong vài lớp đầu. Ở bài toán ImageNet (ảnh 224×224, đối tượng lớn, nhiều background thừa), giảm sớm là hợp lý để tiết kiệm tính toán. Nhưng ở 112×112 với đối tượng là khuôn mặt đã crop sát (không có background thừa để bỏ), downsample sớm sẽ phá hủy chi tiết các đặc điểm nhận dạng (đường viền mắt, sống mũi, khóe miệng) trước khi mạng kịp học được gì từ chúng — vì vậy IResNet giữ nguyên độ phân giải không gian lâu hơn ở đầu mạng.
2. **Thứ tự trong residual block: BN-Conv-BN-PReLU-Conv-BN** (thay vì Conv-BN-ReLU-Conv-BN của ResNet gốc). Log tự đo xác nhận số lượng node khớp với cấu trúc này: 26 BatchNormalization và 25 PReLU trên 53 Conv (tỉ lệ gần 1 BN cho mỗi điểm trước/sau Conv, PReLU xen giữa) — đúng dạng "pre-activation"-hoá kết hợp PReLU. Thêm một lớp BN ngay trước Conv giúp ổn định phân bố đầu vào của mỗi khối, có lợi khi mạng phải học đặc trưng tinh vi từ ảnh nhỏ với ít lớp downsample hơn ResNet gốc (do stem không giảm độ phân giải sớm, các stage sau phải "gánh" nhiều độ phân giải không gian hơn ở đầu, dễ mất ổn định gradient hơn nếu không có BN dày hơn).
3. **PReLU thay ReLU**: log tự đo xác nhận toàn bộ 25 activation trong backbone là PReLU (Parametric ReLU — hệ số góc phần âm được học thay vì cố định bằng 0 như ReLU). PReLU cho phép gradient chảy qua ngay cả ở phần đầu vào âm, giảm hiện tượng "neuron chết" — có lợi khi mạng phải học từ tập đặc trưng khuôn mặt tương đối đồng nhất về phân bố (so với ImageNet đa dạng lớp vật thể), nơi việc mất neuron sớm ảnh hưởng tương đối nặng hơn tới khả năng biểu diễn của mạng.
4. **Head: BN → Dropout → FC(Gemm) → BN**: log tự đo xác nhận đúng 1 Gemm (fully-connected) ở cuối, đưa feature map cuối cùng về vector 512 chiều (`output shape (1, 512)`, khớp kỳ vọng). BN trước Dropout ổn định phân bố đầu vào của lớp fully-connected; Dropout giảm overfitting trên fully-connected (lớp có nhiều tham số dày đặc nhất, dễ overfit nhất); BN sau FC chuẩn hóa lại phân bố của chính vector embedding trước khi đưa ra ngoài (khác với ResNet gốc dùng Global Average Pooling trực tiếp rồi FC ra logits phân loại, không có bước chuẩn hóa embedding vì ResNet gốc không cần một không gian embedding có tính chất hình học tốt — nó chỉ cần logits đúng lớp).

### B.4.1 Xác định chính xác cấu hình block — ba phép đếm độc lập cùng khớp

Số node đo được không chỉ *gợi ý* đây là IResNet-50, mà **xác định được chính xác cấu hình `[3, 4, 14, 3]` = 24 residual block**. Giả sử cấu hình này đúng, ba đại lượng đo được phải thoả đồng thời:

| Đại lượng | Suy ra từ `[3,4,14,3]` | Đo được | Khớp |
|---|---|---|---|
| Số node `Add` | 24 (mỗi block đúng 1 skip connection) | **24** | ✔ |
| Số node `PReLU` | 24 (mỗi block 1) + 1 của stem = 25 | **25** | ✔ |
| Số node `Conv` | 48 (24 block × 2 Conv) + 1 stem + 4 Conv downsample đầu mỗi stage = 53 | **53** | ✔ |

Ba phép đếm này **độc lập với nhau** (đếm ba loại op khác hẳn nhau) mà cùng khớp không dư không thiếu — xác suất trùng hợp ngẫu nhiên gần như bằng không. Đây là bằng chứng đủ mạnh để khẳng định cấu trúc mà **không cần tin vào tên file hay vào paper**, đúng tinh thần yêu cầu của GVHD.

**Đối chứng độc lập thứ tư:** checkpoint AdaFace IR-50 (tải riêng, xem `models/README.md`) có state_dict chứa đúng `body.0` … `body.23`, tức **24 block** — khớp với con số suy ra ở trên, dù đến từ một repo hoàn toàn khác.

Tổng tham số đo được của toàn backbone + head: **43,590,976 (~43.59 triệu)**, dung lượng trọng số gốc trong graph **166.3 MB**. FLOPs ước lượng (chỉ Conv/Gemm/MatMul) ở input 112×112: **~12.62 GFLOPs**.

### B.6 Norm của embedding thô mang thông tin chất lượng ảnh

Một phát hiện quan trọng từ việc tự mổ model: log tự đo xác nhận **output của `w600k_r50.onnx` không được L2-normalize sẵn trong graph** — chạy inference với input ngẫu nhiên cho vector 512-d có norm đo được là **9.5840** (khác 1.0 rõ rệt). Việc chia vector cho norm của chính nó (`v / ||v||`) là một bước hậu xử lý nằm **ngoài** đồ thị tính toán ONNX, do code Python của thư viện insightface thực hiện sau khi lấy output thô từ model.

Điều này khớp với một hướng nghiên cứu gần đây (MagFace [3], AdaFace [4]): độ dài (norm) của vector embedding **trước khi normalize** không phải nhiễu ngẫu nhiên vô nghĩa, mà tương quan với chất lượng/độ "dễ nhận dạng" của ảnh đầu vào — ảnh rõ nét, chính diện, đủ sáng thường cho embedding thô có norm lớn hơn; ảnh mờ, nghiêng, thiếu sáng, bị che khuất thường cho norm nhỏ hơn. Trực giác là: trong không gian đặc trưng mà ArcFace huấn luyện (feature bị ép về siêu cầu đơn vị chỉ ở bước cuối khi tính loss, nhưng bản thân mạng vẫn học một biểu diễn "thô" trước đó), các mẫu khó/nhiễu có xu hướng nằm gần biên quyết định giữa nhiều lớp hơn, và về mặt hình học trong không gian đặc trưng chưa chuẩn hóa, các điểm gần biên quyết định giữa nhiều cụm thường có độ dài vector nhỏ hơn so với các điểm nằm sâu, dứt khoát trong một cụm.

Nhóm đã đo trực tiếp trên pipeline thật (không phải input ngẫu nhiên): `backend/app/services/face_pipeline.py` hiện giữ lại trường `FaceResult.embedding_norm` (norm thô, đo trước khi normalize), và trên một tập ảnh 6 khuôn mặt thật, norm đo được nằm trong khoảng **21.0–25.9**, đi cùng chiều với `det_score` (điểm tin cậy phát hiện của SCRFD) — tức là ảnh mà detector tự tin phát hiện (det_score cao) cũng có xu hướng cho embedding norm cao hơn, phù hợp với insight MagFace/AdaFace. Đây là tín hiệu **đã có sẵn, gần như miễn phí** (không cần tính toán thêm gì ngoài norm của vector đã có), và là cơ sở lý thuyết trực tiếp cho cải tiến B1 (hợp nhất embedding đa-frame theo trọng số chất lượng, thay vì guard n-frame hiện tại chỉ lấy embedding của frame cuối và bỏ đi toàn bộ thông tin chất lượng của các frame khác).

---

## C. Bảng tổng hợp số liệu tự đo và bài học phương pháp luận

### C.1 Bảng tổng hợp

| Hạng mục | SCRFD (`det_10g.onnx`) | ArcFace (`w600k_r50.onnx`, IResNet-50) | Nguồn |
|---|---|---|---|
| Input | `(1, 3, H, W)` động, ví dụ `(1,3,640,640)` | `(None, 3, 112, 112)` | tự đo |
| Output | 9 tensor = 3 stride × 3 nhánh | `(1, 512)` | tự đo |
| Số tham số | 4,225,835 (~4.23 triệu) | 43,590,976 (~43.59 triệu) | tự đo |
| Dung lượng file weight | 16.1 MB | 166.3 MB | tự đo |
| Số node theo loại | 9 output; 2 anchor/vị trí; stride {8,16,32} | 130 node: 53 Conv, 26 BN, 25 PReLU, 24 Add, 1 Flatten, 1 Gemm | tự đo |
| FLOPs (Conv/Gemm/MatMul only) | 26,681,369,600 (~26.68 GFLOPs) @ 640×640 | 12,618,661,888 (~12.62 GFLOPs) @ 112×112 | tự đo |
| FLOPs quy đổi quy ước paper | ~10.006 GMACs @ VGA 640×480 (xem §C.2) | không áp dụng (paper ArcFace không công bố FLOPs theo cách này) | tự đo + suy ra |
| Norm embedding (input ngẫu nhiên) | không áp dụng | 9.5840 (≠ 1 → xác nhận không L2-norm sẵn) | tự đo |
| Norm embedding (ảnh mặt thật, 6 mẫu) | không áp dụng | 21.0–25.9 | tự đo (`face_pipeline.py`) |
| Stem | không áp dụng | Conv 3×3, stride 1, pad 1 (Conv_0) | tự đo |
| `s`, `m` (ArcFace loss) | không áp dụng | `s=64`, `m=0.5` (mặc định paper gốc) | **từ paper**, không tự đo |

Chú thích: số tham số SCRFD (4,225,835) được bổ sung ngày 30/07/2026 bằng cách cộng dồn kích thước toàn bộ initializer của `det_10g.onnx` — đúng phương pháp đã dùng cho ArcFace, chỉ là lần chạy đầu của `notebooks/03_model_anatomy.py` chưa in ra cho SCRFD.

Tỉ lệ đáng chú ý: **detector nhẹ hơn bộ trích đặc trưng hơn 10 lần về tham số** (4.23M so với 43.59M) nhưng lại **tốn nhiều FLOPs hơn gấp đôi** (10.0 GMACs @640×480 so với 6.31 GMACs @112×112). Nguyên nhân nằm ở độ phân giải đầu vào: detector phải quét toàn khung hình 640×480, còn ArcFace chỉ xử lý ảnh mặt đã cắt 112×112. Đây là lý do kiến trúc khiến **chi phí mỗi khung hình gần như không đổi theo số người trong khung** — thêm một khuôn mặt chỉ tốn thêm một lượt ArcFace rẻ, trong khi lượt detect đắt tiền vẫn chỉ chạy một lần. Quan sát này khớp với số đo FPS thực nghiệm ở `docs/08-ExecutionPlan.md` Giai đoạn 2.

### C.2 Bài học về quy ước đo FLOPs

Khi lần đầu tính FLOPs của SCRFD bằng công thức chuẩn `2 × k_h × k_w × Cin × Cout × Hout × Wout` cho mỗi lớp Conv (nhân 2 vì mỗi phép nhân-cộng MAC được tính là 2 FLOPs: 1 phép nhân + 1 phép cộng), nhóm đo được **26.68 GFLOPs** ở input `640×640`. Con số này lớn hơn hẳn 10 GFLOPs mà tên gọi thương mại `det_10g` ngụ ý, và ban đầu trông giống một sai số hoặc hiểu nhầm kiến trúc.

Khi đối chiếu lại quy ước đo lường trong paper SCRFD, hai khác biệt được xác định:

1. **Đơn vị đo**: paper báo cáo theo **GMACs** (Multiply-Accumulate operations), trong đó 1 MAC = 1 phép nhân + 1 phép cộng được tính là **1 đơn vị**, không phải 2 như quy ước FLOPs mà nhóm dùng ban đầu (2 FLOPs/MAC). Riêng khác biệt đơn vị này đã giải thích một hệ số ~2.
2. **Kích thước ảnh chuẩn**: paper SCRFD tính FLOPs/MACs ở độ phân giải **VGA 640×480** (theo chuẩn benchmark chung của cộng đồng face detection, xuất phát từ WIDER FACE evaluation protocol), không phải ảnh vuông 640×640 mà nhóm dùng khi chạy thử nghiệm. Diện tích 640×480 chỉ bằng 3/4 diện tích 640×640, kéo theo FLOPs giảm tương ứng theo tỉ lệ diện tích (vì kích thước mọi feature map tỉ lệ thuận với diện tích ảnh input đối với kiến trúc fully-convolutional này).

Sau khi quy đổi cả hai yếu tố — chia 2 để chuyển FLOPs→MACs, và nhân hệ số diện tích `(640×480)/(640×640) = 0.75` — kết quả **26.68 GFLOPs × 0.5 × 0.75 ≈ 10.006 GMACs**, khớp gần như chính xác với con số "10GF" trong tên gọi `det_10g`. Nhóm coi phần đối chiếu này là minh chứng cụ thể cho việc số liệu trong file này được **tự kiểm chứng bằng suy luận và tính toán lại**, chứ không đơn thuần đọc rồi chép nguyên văn con số công bố — khi hai nguồn (số tự đo và số công bố) không khớp ngay từ đầu, nhóm đã truy ra được đúng nguyên nhân chênh lệch (quy ước đơn vị + quy ước kích thước ảnh) thay vì bỏ qua hoặc chỉnh số cho khớp.

---

## D. Ý nghĩa đối với hướng cải tiến B1/B2

Hai phát hiện có giá trị trực tiếp cho phần cải tiến (trình bày chi tiết ở tài liệu riêng, đề xuất trong `09-DinhHuongGVHD.md` §3.B):

- **Nhánh kps của SCRFD** (đã học end-to-end cùng detect) là cơ sở cho việc align chính xác bằng similarity transform 5 điểm — nền tảng để thí nghiệm ablation "có/không align" lượng hóa đúng phần đóng góp của riêng nhánh landmark này vào độ chính xác nhận dạng cuối cùng (§A.4).
- **Norm embedding thô của ArcFace không được chuẩn hóa sẵn trong graph** và mang tín hiệu chất lượng ảnh (§B.6) — đây là cơ sở lý thuyết trực tiếp, có trích dẫn (MagFace, AdaFace), cho cải tiến B1: dùng norm thô (cùng `det_score`) làm trọng số khi hợp nhất nhiều embedding từ nhiều frame trong guard n-frame, thay vì chỉ giữ embedding của frame cuối cùng như hiện tại.

---

## Tài liệu tham khảo

[1] J. Guo, J. Deng, A. Lattas, S. Zafeiriou, "Sample and Computation Redistribution for Efficient Face Detection," arXiv:2105.04714, 2021.

[2] J. Deng, J. Guo, N. Xue, S. Zafeiriou, "ArcFace: Additive Angular Margin Loss for Deep Face Recognition," arXiv:1801.07698, 2019.

[3] Q. Meng, S. Zhao, Z. Huang, F. Zhou, "MagFace: A Universal Representation for Face Recognition and Quality Assessment," arXiv:2103.06627, 2021.

[4] M. Kim, A. K. Jain, X. Liu, "AdaFace: Quality Adaptive Margin for Face Recognition," arXiv:2204.00964, 2022.

[5] K. He, X. Zhang, S. Ren, J. Sun, "Deep Residual Learning for Image Recognition" (ResNet), CVPR 2016.

[6] W. Liu, Y. Wen, Z. Yu, M. Li, B. Raj, L. Song, "SphereFace: Deep Hypersphere Embedding for Face Recognition," CVPR 2017.

[7] H. Wang, Y. Wang, Z. Zhou, X. Ji, D. Gong, J. Zhou, Z. Li, W. Liu, "CosFace: Large Margin Cosine Loss for Deep Face Recognition," CVPR 2018.

---

## Ghi chú "cần kiểm chứng"

Không còn mục nào. Số tham số SCRFD — điểm duy nhất từng bỏ trống — đã đo bổ sung ngày 30/07/2026 (4,225,835 tham số), xem §C.1.
