# ĐỊNH HƯỚNG GVHD — KIM CHỈ NAM HỌC THUẬT CỦA ĐỒ ÁN

**Phiên bản:** 1.0 (25/07/2026)
**Nguồn:** Phản hồi trực tiếp của GVHD sau buổi báo cáo tiến độ 25/07/2026 (nhóm trình bày pipeline SCRFD+ArcFace đã chạy được + kế hoạch so sánh 2 cặp model + kế hoạch chọn threshold).
**Mục đích:** Tài liệu ĐỌC TRƯỚC mỗi khi lập kế hoạch, viết báo cáo, hay quyết định làm gì tiếp. Mọi đề xuất công việc phải kiểm tra lại với §2 và §3 của file này trước khi bắt tay.

> **Cảnh báo lệch hướng:** Trước 25/07/2026, nhóm mặc định coi *"hệ thống chạy được + accuracy/F1/FPS cao"* là đích đến. GVHD đã bác bỏ cách hiểu đó. Nếu một kế hoạch, một đoạn báo cáo, hay một quyết định kỹ thuật nào chỉ hướng tới "làm cho nó chạy tốt hơn" mà không trả lời được §2, thì nó đang lệch hướng.

---

## 1. Nguyên văn phản hồi của GVHD

Bối cảnh: nhóm báo cáo 3 ý — (a) hiện dùng SCRFD-10GF + ArcFace R50 (w600k), (b) pipeline detect→align→embed→match đã chạy realtime, (c) threshold đang để tạm 0.55, sẽ chọn bằng ROC/FAR-FRR sau khi có dataset.

GVHD phản hồi từng ý:

| Nhóm báo cáo | GVHD phản hồi |
|---|---|
| Hiện dùng SCRFD + ArcFace | *"Hai mô hình này cũ rồi, một là phải có cải tiến mô hình, hai là phải hiểu rõ cấu trúc mô hình này."* |
| Pipeline đã chạy được realtime | *"Có thể so sánh được các mô hình khác thì tốt, không được thì cứ chạy chính nó và phân tích kĩ để thấy được khả năng dự đoán của nó."* |
| Threshold tạm 0.55, sẽ chọn bằng ROC | *"Độ chính xác không quan trọng trong học thuật, nếu bạn hiểu rõ cấu trúc mô hình, cách vận hành nó thì việc cải thiện rất dễ."* |

Kết: *"Hy vọng các bạn tìm hiểu theo hướng thầy gợi ý, vào nhập học sẽ gặp để bàn kĩ hơn."*

---

## 2. Diễn giải — ba comment là MỘT thông điệp

**Thông điệp gốc:** ghép các model pretrained lại rồi báo cáo "accuracy 95%, 36 FPS" là **công việc kỹ thuật (engineering), không phải công việc học thuật**. Lý do: bất kỳ ai đọc tài liệu InsightFace cũng làm được, và con số accuracy đó là **công của tác giả ArcFace**, không phải đóng góp của nhóm.

GVHD đưa ra đúng hai đường để đồ án có giá trị học thuật — nguyên văn "một là... hai là...":

1. **Cải tiến mô hình** — nhóm phải đóng góp một thành phần của riêng mình vào pipeline, rồi **chứng minh bằng số liệu** rằng nó tốt hơn bản gốc.
2. **Hiểu rõ cấu trúc mô hình** — nếu không cải tiến thì tối thiểu phải giải thích được *tại sao nó hoạt động*: kiến trúc từng khối, hàm loss, cơ chế; và quan trọng nhất là ***khi nào nó sai và sai vì sao***.

Câu *"hiểu rõ cấu trúc thì việc cải thiện rất dễ"* cho thấy GVHD coi (2) là **con đường dẫn tới** (1), không phải hai lựa chọn tách rời. → **Quyết định của nhóm: làm cả hai**, lấy (2) làm nền cho (1).

Câu *"không được thì cứ chạy chính nó và phân tích kĩ để thấy được khả năng dự đoán"* là **phương án B mà GVHD cho sẵn**: nếu không kịp so sánh nhiều model, được phép chỉ đào sâu SCRFD+ArcFace — nhưng đầu ra phải là **phân tích năng lực dự đoán**, không phải một con số accuracy.

### Cái GÌ bị hạ cấp (không bỏ, nhưng không được làm điểm nhấn)

- Accuracy / Precision / Recall / F1 / FAR như **kết quả cuối cùng** của đồ án.
- Con số FPS như một thành tích.
- Việc chọn threshold như một đóng góp.
- "Hệ thống chạy đầy đủ, không crash" như một luận điểm học thuật.

Những mục này **vẫn phải làm và vẫn nằm trong quyển** (chúng là yêu cầu chức năng FR-07, FR-08, AC#5 và là phần "hệ thống" của đồ án thực tập), nhưng đổi **vai trò**: từ *kết quả* thành **công cụ đo** phục vụ §3.

### Cái GÌ được nâng cấp thành trọng tâm

- Kiến trúc mô hình, hàm loss, cơ chế vận hành — giải thích được, vẽ được, tự kiểm chứng được.
- Đóng góp cải tiến của riêng nhóm + bảng **ablation** chứng minh.
- Phân tích **hành vi và giới hạn** của model: sai ở đâu, sai vì sao, giải thích bằng kiến trúc.

---

## 3. Ba khối công việc phái sinh

### A. Hiểu rõ cấu trúc (nền của mọi thứ còn lại)

Phải nắm và trình bày được:

**SCRFD** — *Sample and Computation Redistribution for Efficient Face Detection* (2021). Điểm mấu chốt nằm trong chính cái tên, là hai phép tái phân bổ: (i) *sample redistribution* — augment lệch về phía mặt nhỏ khi train vì mặt nhỏ là ca khó nhất; (ii) *computation redistribution* — tìm kiếm kiểu NAS cách chia FLOPs giữa backbone/neck/head dưới ngân sách cố định, kết luận là nên dồn tính toán vào backbone ở stride thấp (trái trực giác thông thường). Head xuất 3 nhánh trên 3 stride (8/16/32): classification, bbox regression, **5 landmark**. `det_10g` ≈ 10 GFLOPs ở đầu vào VGA 640×640. **Nhánh landmark là lý do pipeline align được — và là lý do YOLO-face sẽ thua ở khâu align.**

**ArcFace** — phải viết được công thức và giải thích được *tại sao margin đặt trên GÓC*: logit của class đúng là `s·cos(θ_y + m)` (thường s=64, m=0.5), các class khác giữ `s·cos(θ_j)`. Vì cả feature và weight đều L2-normalize nên mọi thứ nằm trên siêu cầu → khoảng cách **góc** là metric duy nhất có nghĩa. Đây chính là lý do code dùng `np.dot` trên vector đã normalize (`backend/app/services/matching.py:60`) thay vì L2 thô — **chỗ này nhóm đã làm đúng, chỉ cần biết giải thích**. Backbone **IResNet-50** (ResNet cải biên: stem 3×3 stride 1 không downsample sớm để giữ chi tiết ở 112×112; thứ tự BN-Conv-BN-PReLU-Conv-BN), đầu ra qua BN-Dropout-FC-BN thành 512-d. `w600k` = train trên WebFace600K.

**Tự kiểm chứng thay vì tin paper** (việc cụ thể, không phụ thuộc dataset, làm được ngay): viết script dùng `onnx` load `det_10g.onnx` và `w600k_r50.onnx`, in ra graph — số output, shape từng tầng, số tham số, FLOPs. Sẽ tự thấy 3 stride × 3 nhánh của SCRFD và cấu trúc IResNet. Số liệu này đưa thẳng vào quyển và vào đề xuất gặp GVHD.

### B. Cải tiến (đóng góp riêng của nhóm)

**Nguyên tắc quan trọng:** KHÔNG cần train lại model mới được coi là cải tiến. Cải tiến ở khâu tổng hợp/quyết định vẫn là đóng góp hợp lệ, và khả thi trong thời gian còn lại.

| # | Phương án | Nội dung | Đánh giá |
|---|---|---|---|
| **B1** | **Hợp nhất embedding đa frame theo chất lượng** | Guard n-frame hiện đang **bỏ đi thông tin**: chỉ đếm "3 frame liên tiếp cùng danh tính" rồi dùng embedding frame cuối. Thay vào đó gộp embedding của cả 3 frame có trọng số chất lượng → embedding tốt hơn từng cái riêng lẻ, rồi mới so khớp. Tín hiệu chất lượng **đã có sẵn**: `det_score` của SCRFD, và đặc biệt là **norm của embedding thô** (theo insight MagFace/AdaFace: norm tương quan với chất lượng ảnh). Code hiện dùng `normed_embedding` nên **đang vứt bỏ chính tín hiệu đó**. | **Khuyến nghị mạnh nhất.** Gắn liền kiến trúc, giải thích được bằng loss, gần như miễn phí về tốc độ, cải thiện thẳng vào hệ thống của nhóm |
| **B2** | **Chuẩn hoá điểm / threshold thích ứng** | Một ngưỡng dùng chung cho mọi người là điểm yếu (người có gallery đa dạng thì điểm cao hơn). Chuẩn hoá điểm theo cohort (kỹ thuật kinh điển trong speaker verification: trừ mean, chia std của điểm với các *người khác*) → điểm giữa các user so sánh được với nhau, giảm phụ thuộc ngưỡng toàn cục | **Khuyến nghị.** Rẻ, có cơ sở lý thuyết |
| B3 | Test-time augmentation bằng flip | Embed cả ảnh gốc + ảnh lật ngang rồi cộng. Chính tác giả ArcFace dùng khi eval | Rẻ, lợi nhỏ. Chi phí gấp đôi khâu embed (không phải bottleneck — detect mới là) |
| B4 | Whitening/centering trên tập dữ liệu của nhóm | Trừ mean của domain + PCA whitening, xử lý domain gap (model train ảnh web, chạy trên webcam trong phòng cụ thể) | Dự phòng |

**Chốt: làm B1 + B2.** Luôn báo cáo dạng **ablation** — bảng cộng dồn từng bước (baseline → +B1 → +B1+B2), mỗi dòng một con số. Bảng ablation là hình thức trình bày mà giới học thuật đọc là hiểu ngay nhóm đã đóng góp cái gì.

### C. Phân tích khả năng dự đoán (thay cho việc báo accuracy)

Đầu ra phải là **bức tranh hành vi của model**, không phải một con số:

- **Phân bố góc intra-class vs inter-class**: histogram similarity của cặp cùng người và cặp khác người, đo độ chồng lấn. Đây mới là câu trả lời thật cho "model phân biệt tốt đến đâu" — **độc lập với threshold**.
- **Chia nhỏ theo điều kiện**: accuracy riêng cho thiếu sáng / xa 2–3m / nghiêng nhiều / đeo kính → cho biết model **sập ở đâu**, không phải sập bao nhiêu.
- **Gallery ca sai**: in ảnh các ca nhận sai kèm điểm, giải thích *vì sao* bằng kiến trúc (align lệch? mặt quá nhỏ nên qua backbone còn quá ít pixel? ngược sáng?).
- **Ablation align**: chạy lại có/không similarity transform 5 điểm → **lượng hoá đúng phần đóng góp của nhánh landmark SCRFD**, và giải thích luôn tại sao YOLO-face thua. Một thí nghiệm, hai kết luận.
- **t-SNE/UMAP** không gian embedding 512-d → thấy cụm nào dính vào nhau.
- **Độ nhạy theo threshold**: đường F1 theo ngưỡng phẳng hay dốc? Phẳng = hệ thống bền vững; dốc = con số đẹp chỉ là ăn may.

---

## 4. Sửa lỗi trong ma trận so sánh model

**Lỗi của kế hoạch trước 25/07:** cả hai model đối chứng đều **CŨ HƠN baseline** (YOLO-face, FaceNet 2015). So như vậy chỉ chứng minh được "ArcFace hơn đồ 2015" — điều thế giới đã biết từ 2019, và chính là cái GVHD phê. **Bắt buộc thêm một model MỚI HƠN baseline:**

- **AdaFace** (CVPR 2022) — margin thích ứng theo **chất lượng ảnh**, dùng norm của feature làm proxy cho độ mờ/nhoè. Đặc biệt hợp bài toán này vì ảnh webcam thiếu sáng / xa 2–3m có chất lượng thấp. *(Ưu tiên chọn)*
- **MagFace** (CVPR 2021) — buộc độ dài vector tỉ lệ với chất lượng/độ tin cậy của ảnh.

Cả hai **cùng input 112×112 → 512-d** như ArcFace nên thay vào pipeline gần như chỉ đổi một chỗ → chi phí thấp mà đáp trả trực diện câu "cũ rồi".

**Cặp 2 sửa lại thành một trục tiến hoá của hàm loss:** FaceNet (2015, triplet) → **ArcFace (2019, additive angular margin — baseline)** → AdaFace (2022, adaptive margin theo chất lượng). Kể được câu chuyện này thì mới ra dáng học thuật.

**Cặp 1 giữ nguyên:** SCRFD vs YOLOv11n-face (khâu detect), nhưng nhớ hạn chế đã biết — YOLO-face không có 5 landmark nên phải align bằng bbox, chênh lệch đo được bao gồm cả phần mất mát do align (chính là lý do phải làm ablation align ở §3.C).

**Lưu ý về weight (đã phát hiện 25/07/2026):** file `models/detection/yolo11n.pt` hiện tại là **YOLO11n gốc 80 class COCO** (`person`, `bicycle`, `car`…), KHÔNG phải `yolov11n-face`. Dòng ghi "tải YOLOv11n-face" ở Giai đoạn 1 của `08-ExecutionPlan.md` là ghi nhầm. Chưa gây hại vì chưa chạy, nhưng **phải tải đúng bản fine-tune trên WIDER FACE** trước khi làm đối chứng.

---

## 5. Số liệu cần kiểm chứng lại

**FPS:** số đã đo và ghi trong `08-ExecutionPlan.md` là **18.2 FPS** (213 frame / 20.5s, có ngày và câu lệnh). Khi báo cáo 25/07 nhóm nói **35–36 FPS**. Nếu là lần đo mới (ít mặt hơn / frame nhỏ hơn) thì **phải chạy lại script và lưu log**, vì GVHD hoàn toàn có thể yêu cầu chạy tại chỗ. Không để một con số không có log đứng trong báo cáo.

---

## 6. Chuẩn bị cho buổi gặp sau nhập học

GVHD đã mở lời muốn bàn kĩ → **không đến tay không**. Mang **1–2 trang đề xuất**:

- (a) Sơ đồ kiến trúc SCRFD + ArcFace **tự vẽ**, kèm số liệu **tự trích từ file ONNX** (§3.A).
- (b) Chọn 1–2 cải tiến từ §3.B, kèm lý giải **bằng kiến trúc** (tại sao nó phải hoạt động).
- (c) Bảng so sánh có **AdaFace 2022** để trả lời "cũ rồi" (§4).
- (d) Danh mục các phân tích ở §3.C.

Rồi hỏi đúng một câu: ***"thầy thấy hướng cải tiến nào đáng làm nhất trong thời gian còn lại?"***

---

## 7. Checklist tự kiểm trước khi chốt bất kỳ kế hoạch nào

- [ ] Việc này trả lời được câu "đóng góp học thuật của nhóm là gì?" hay chỉ làm hệ thống chạy tốt hơn?
- [ ] Có giải thích được bằng **kiến trúc / hàm loss**, hay chỉ là "thử thấy tốt hơn"?
- [ ] Kết quả trình bày được dạng **ablation** hoặc **phân tích hành vi**, hay chỉ là một con số?
- [ ] Có trả lời được "mô hình cũ rồi" — tức có mốc so sánh **mới hơn** baseline?
- [ ] Nếu model sai, có **giải thích được vì sao sai**, hay chỉ ghi nhận là sai?

Bất kỳ mục nào trả lời "không" → kế hoạch đó đang lệch hướng, quay lại §2.
