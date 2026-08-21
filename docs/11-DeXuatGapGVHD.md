# ĐỀ XUẤT HƯỚNG HỌC THUẬT CHO ĐỒ ÁN — TRÌNH GVHD

**Đồ án:** Hệ thống điểm danh & kiểm soát ra vào bằng nhận dạng khuôn mặt
**Nhóm thực hiện:** *(điền tên 3 thành viên)* · **Ngày:** 30/07/2026
**Bối cảnh:** đáp lại góp ý của thầy ngày 25/07/2026 — *"hai mô hình này cũ rồi, một là phải có cải tiến mô hình, hai là phải hiểu rõ cấu trúc mô hình"*.
**Kèm theo bản in:** 2 sơ đồ kiến trúc nhóm tự vẽ (`SCRFD_Architecture.png`, `ArcFace_Architecture.png`).

---

## 1. Nhóm đã làm gì sau góp ý: tự mổ model thay vì chép số từ paper

Nhóm viết script `notebooks/03_model_anatomy.py` load trực tiếp hai file ONNX đang chạy trong hệ thống, đọc graph và chạy inference thật để **tự xác minh** kiến trúc. Toàn bộ số dưới đây là số tự đo, log gốc lưu tại `data/logs/model_anatomy.txt`.

| Hạng mục | SCRFD `det_10g.onnx` | ArcFace `w600k_r50.onnx` (IResNet-50) |
|---|---|---|
| Tham số / dung lượng | 4,225,835 · 16.1 MB | 43,590,976 · 166.3 MB |
| Cấu trúc đo được | 9 output = 3 stride {8,16,32} × 3 nhánh {cls 1 · bbox 4 · **kps 10 kênh**}, **2 anchor/vị trí** | 130 node: 53 Conv, 26 BN, **25 PReLU**, 24 Add, 1 Gemm → (1, 512) |
| Chi tiết đáng chú ý | FLOPs tự tính 26.68 GFLOPs @640×640 | Stem là **Conv 3×3 stride 1** (ResNet gốc: 7×7 stride 2) |

Ba kết quả nhóm cho là có giá trị nhất:

**(a) Giải được nghịch lý tên gọi "det_10g".** Số tự tính 26.68 GFLOPs lệch 2.6× so với tên model. Truy lại thì nguyên nhân là **khác quy ước đo**, không phải sai: paper báo theo GMACs (1 nhân-cộng = 1 đơn vị) ở độ phân giải VGA 640×480. Quy đổi `26.68 × 0.5 × 0.75 = 10.006 GMACs` — khớp đúng "10GF". Bài học đưa vào quyển: *so sánh FLOPs giữa các paper phải thống nhất cả độ phân giải lẫn quy ước MAC/FLOP.*

**(b) Xác định cấu hình block bằng ba phép đếm độc lập.** Giả thuyết IResNet-50 cấu hình `[3,4,14,3]` = 24 block kéo theo ba dự đoán: 24 node `Add`, 25 `PReLU` (24 block + 1 stem), 53 `Conv` (48 + 1 stem + 4 downsample). Đo ra **đúng cả ba, không dư không thiếu** → khẳng định được kiến trúc mà không cần tin tên file hay tin paper. Checkpoint AdaFace IR-50 tải riêng cũng có đúng `body.0…body.23` — đối chứng thứ tư từ repo khác.

**(c) Phát hiện có giá trị cho cải tiến:** output ArcFace **không được L2-normalize sẵn trong graph** (norm đo được 9.58 ≠ 1) — việc normalize do code Python của insightface làm ở postprocess. Nghĩa là hệ thống hiện tại chỉ giữ `normed_embedding` là **đang vứt bỏ một tín hiệu chất lượng ảnh miễn phí**. Đo lại trên ảnh mặt thật: norm thô dao động **21.0–25.9** và **đi cùng chiều `det_score`** (det 0.920 → norm 25.92; det 0.879 → norm 21.02), đúng insight của MagFace (2021) / AdaFace (2022).

*(Ghi chú số liệu hệ thống: FPS đã đo lại có log từng frame — steady-state trung bình **22.4 FPS**, trung vị 25.6, đỉnh 35.6; con số 35–36 báo thầy hôm 25/07 là giá trị tức thời tốt nhất, không phải trung bình.)*

## 2. Hai cải tiến nhóm đề xuất, lý giải bằng kiến trúc

Nguyên tắc chọn: không train lại model (không đủ thời gian và cũng không cần), mà cải tiến ở khâu tổng hợp/quyết định — vẫn là đóng góp có thể chứng minh bằng số.

**B1 · Hợp nhất embedding đa frame theo trọng số chất lượng** *(ưu tiên 1)*. Hệ thống hiện có guard chống nhiễu: phải thấy cùng một danh tính **3 frame liên tiếp** mới ghi nhận — nhưng chỉ dùng embedding của **frame cuối**, tức là đã bỏ đi 2 embedding còn lại. Đề xuất: gộp cả 3 embedding với trọng số chất lượng rồi mới so khớp. Trọng số lấy từ hai tín hiệu **đã có sẵn, không tốn thêm tính toán**: `det_score` của SCRFD và **norm embedding thô** (mục 1c). *Cơ sở kiến trúc:* ArcFace ép feature lên siêu cầu đơn vị nên chỉ **góc** mới mang thông tin danh tính; trung bình có trọng số nhiều quan sát của cùng một danh tính là phép giảm phương sai trực tiếp trên mặt cầu đó — frame mờ/nghiêng (norm thấp) đóng góp ít hơn, thay vì có nguy cơ trở thành frame quyết định như hiện nay.

**B2 · Chuẩn hoá điểm theo cohort.** Một ngưỡng chung cho mọi người là điểm yếu: người có gallery đa dạng luôn được điểm cao hơn. Đề xuất trừ mean / chia std của điểm so với **các danh tính khác** (kỹ thuật kinh điển trong speaker verification) → điểm giữa các user so sánh được với nhau, giảm phụ thuộc ngưỡng toàn cục.

Cả hai sẽ báo cáo dạng **ablation cộng dồn**: `baseline → +B1 → +B1+B2`, mỗi dòng đủ chỉ số.

## 3. Trả lời trực tiếp câu "mô hình cũ rồi" — ma trận so sánh đã sửa

Nhóm nhận ra kế hoạch cũ có lỗi phương pháp: cả hai model đối chứng (YOLO-face, FaceNet 2015) đều **cũ hơn baseline**, nên chỉ chứng minh được điều thế giới đã biết từ 2019. Đã sửa bằng cách thêm một mốc **mới hơn** baseline:

| Cặp | Nội dung so sánh | Ghi chú phương pháp |
|---|---|---|
| **1 — detect** | SCRFD vs **YOLOv11n-face** (đã tải đúng bản fine-tune WIDER FACE, 1 class, 5.46 MB) | YOLO-face **không xuất landmark** → buộc align bằng bbox; chênh lệch đo được **bao gồm cả phần mất do align**, không phải thuần chất lượng detect |
| **2 — embed (trục tiến hoá hàm loss)** | FaceNet 2015 (triplet) → **ArcFace 2019 (baseline)** → **AdaFace 2022 (margin thích ứng theo chất lượng ảnh)** | AdaFace IR-50 đã tải: **43,623,694 tham số**, 24 block → **cùng bậc backbone với ArcFace (43,590,976)** ⇒ so sánh công bằng, chỉ khác hàm loss |

**Một bẫy nhóm đã tự phát hiện và đo:** mạng ArcFace thực sự ăn **RGB** (insightface nhận BGR nhưng tự `swapRB` bên trong), còn AdaFace ăn **BGR** — ngược nhau. Khi cố tình sai thứ tự kênh, cách biệt intra/inter tụt `0.5311 → 0.4796` và similarity *khác người* tăng gần gấp đôi (`0.0519 → 0.0956`, tức FAR xấu hẳn) — nhưng điểm *cùng người* vẫn 0.575 nên **lỗi không lộ ra**. Vì vậy trước khi chạy bảng so sánh, mỗi model sẽ được thử intra/inter riêng để loại trừ lỗi tiền xử lý trước khi kết luận "model kém".

## 4. Phân tích hành vi mô hình (thay cho việc chỉ báo accuracy)

Dữ liệu đã sẵn sàng: nhóm bỏ phương án chụp tình nguyện viên, chuyển sang **LFW** — 20 danh tính enroll (5 ảnh/người, 100 ảnh), **804 ảnh test**, **50 danh tính lạ** (64 ảnh) để đo FAR; seed cố định 42, có manifest nên **tái lập được**. Đã phát hiện tập test **lệch rất nặng** (10–190 ảnh/người; một người chiếm 23.6%) → mọi chỉ số bắt buộc **macro-average** kèm độ lệch chuẩn giữa các danh tính.

Danh mục phân tích dự kiến: (i) histogram similarity **intra-class vs inter-class** + độ chồng lấn — câu trả lời độc lập với ngưỡng cho "model phân biệt tốt đến đâu"; (ii) **ablation align** có/không similarity transform 5 điểm — một thí nghiệm cho hai kết luận: lượng hoá đóng góp của nhánh landmark SCRFD *và* giải thích vì sao YOLO-face thua; (iii) **gallery ca sai** kèm giải thích nguyên nhân bằng kiến trúc; (iv) độ nhạy F1 theo ngưỡng (đường phẳng = bền vững, dốc = số đẹp ăn may); (v) t-SNE không gian 512-d nếu còn thời gian.

## 5. Câu hỏi xin ý kiến thầy

> **Thầy thấy hướng cải tiến nào đáng làm nhất trong thời gian còn lại?** — cụ thể: nhóm nên dồn sức vào **B1 (hợp nhất embedding đa frame theo chất lượng)** và đào sâu ablation của riêng nó, hay nên giữ cả B1+B2 nhưng mỗi cái nông hơn?

Hai câu hỏi phụ nếu thầy còn thời gian: (a) mốc so sánh AdaFace 2022 đã đủ để trả lời "mô hình cũ rồi" chưa, hay cần thêm một hướng khác? (b) LFW có đủ làm cơ sở kết luận, hay nên bổ sung CFP-FP / AgeDB-30 cho phần "model sập ở đâu"?

---

*Tài liệu chi tiết kèm theo nếu thầy cần: `docs/10-KienTrucMoHinh.md` (chương kiến trúc đầy đủ, có tài liệu tham khảo [1]–[7]), `docs/08-ExecutionPlan.md` (kế hoạch thực nghiệm), `models/README.md` (inventory model + license).*
