# QUYỂN BÁO CÁO THỰC TẬP TỐT NGHIỆP — BẢN NHÁP NỘI DUNG

> **Trạng thái:** bản nháp làm việc, viết theo cấu trúc đã chốt ở `docs/18-ChuyenTiepBaoCaoCuoiKy.md` §7. Chưa định dạng theo khuôn mẫu Word (Times New Roman, đánh số trang i/ii/iii, header/footer...) — bước đó thực hiện sau khi nội dung đã duyệt, dùng skill `docx`.
> **Đã viết:** Mở đầu, Chương 1–6 đầy đủ (kể cả §3.4, dạng thiết kế — bảng số liệu để trống chờ code), Kết luận & Kiến nghị, Tài liệu tham khảo, Phụ lục. Đã chèn 3 ảnh chụp màn hình thật (Hình 3.1–3.3, `bao-cao/images/`), lấy từ một phiên chạy thật của hệ thống ngày 21/08/2026.
> **Hình:** đủ cả 5/5 (Hình 2.1 kiến trúc tổng thể, 3.1 tự đăng ký, 3.2 duyệt+khách, 3.3 dashboard, 4.1 Pareto) — toàn bộ ở `bao-cao/images/`. Bảng số liệu §3.4.4 đã bỏ theo yêu cầu — không để bảng rỗng trong quyển, chỉ mô tả bằng văn xuôi, chờ số thật khi hiện thực chống giả mạo xong.
> **Quy ước trong bản nháp:** `[Hình x.y]` đánh dấu chỗ còn cần vẽ/chèn; số thứ tự hình/bảng hiện đánh theo chương nhưng chưa rà soát trùng lặp toàn cục — cần làm ở bước dàn trang Word cuối cùng.

---

# MỞ ĐẦU

## 1. Lý do chọn đề tài

Kiểm soát ra vào bằng thẻ từ hoặc mã PIN tại các tòa nhà, chung cư, doanh nghiệp vừa và nhỏ tồn tại một khoảng trống cố hữu: thẻ có thể cho mượn, PIN có thể bị lộ, và cả hai đều không xác minh được chính người đang đứng trước cửa có đúng là chủ thẻ/chủ mã hay không. Nhận dạng khuôn mặt giải quyết đúng khoảng trống đó bằng một đặc điểm sinh trắc học gắn liền với từng cá nhân, không thể cho mượn hay chuyển giao. Đồng thời, sự trưởng thành của các mô hình phát hiện và nhận dạng khuôn mặt pretrained chất lượng cao trong vài năm gần đây (SCRFD, ArcFace, AdaFace) khiến việc triển khai một hệ thống nhận dạng khuôn mặt thời gian thực không còn đòi hỏi hạ tầng huấn luyện quy mô lớn — nhưng đồng thời cũng đặt ra câu hỏi học thuật: khi phần lõi mô hình đã có sẵn, đóng góp thật sự của một đề tài nghiên cứu nằm ở đâu? Đây là câu hỏi xuyên suốt cách tiếp cận của đề tài (Chương 1, Chương 4).

## 2. Mục đích nghiên cứu

Đề tài nhắm tới ba mục đích cụ thể: (1) xây dựng một hệ thống hoàn chỉnh, có thể trình diễn được, thực hiện đúng bài toán điểm danh và kiểm soát ra vào bằng nhận dạng khuôn mặt cho một tòa nhà/khu dân cư, bao gồm cả các luồng nghiệp vụ phát sinh trong quá trình phát triển (quản lý khách vãng lai, đăng ký tự phục vụ); (2) hiểu và tự kiểm chứng được cấu trúc, cơ chế hoạt động của các mô hình pretrained đang sử dụng, thay vì chỉ tích hợp theo tài liệu công bố; (3) xác định chính xác các chế độ hỏng của mô hình nhận dạng dưới điều kiện ảnh không lý tưởng, và kiểm chứng bằng thực nghiệm có phương pháp xem những can thiệp cấu trúc nào cải thiện được đúng chế độ hỏng đó.

## 3. Tình hình nghiên cứu

Nhận dạng khuôn mặt có một trục tiến hoá rõ ràng của hàm loss: từ triplet loss (FaceNet, 2015) sang các họ hàm loss có margin trên siêu cầu góc (SphereFace, CosFace, ArcFace — 2019), tới margin thích nghi theo chất lượng ảnh (AdaFace, 2022) — chi tiết ở §1.5. Song song, dòng nghiên cứu nhận dạng khuôn mặt độ phân giải thấp (LR-FR) đã đề xuất nhiều kỹ thuật cho suy giảm chất lượng ảnh: MobileFaceNet (Chen và cộng sự, 2018) thay lớp fully-connected cuối bằng tích chập chiều sâu (GDC) dựa trên trực giác thông tin phân bố không đều theo vị trí không gian; nhiều công trình chưng cất có nhận biết suy giảm (degradation-aware distillation) huấn luyện học sinh nhỏ từ giáo viên lớn bằng ảnh qua mô hình suy giảm tổng hợp.

Đề tài đối chiếu trực tiếp hai phát hiện của Chương 4 với dòng LR-FR này: thay FC bằng GDC (biến thể E2, §4.5) đạt kết quả cùng hướng MobileFaceNet nhưng đường đi khác biệt — tự đo trước bằng chẩn đoán (D1, §4.4) rồi mới đăng ký dự đoán và kiểm chứng có đối chứng, thay vì áp trực giác thiết kế sẵn có; và chưng cất với ảnh suy giảm chủ động (E0_aug, §4.7) không phải kỹ thuật mới, nhưng đóng góp nằm ở việc tách bạch và đo riêng một nguồn suy giảm khác (quên do chưng cất khi nén kiến trúc) mà dòng nghiên cứu nén mô hình nói chung không đo tách riêng. Về sản phẩm thương mại, các hệ thống hiện có (ZKTeco, Hikvision...) đã tích hợp sẵn quản lý khách vãng lai và một số hình thức tự đăng ký — vị trí của đề tài so với các giải pháp này được phân tích theo trục xử lý dữ liệu tại chỗ và tùy biến nghiệp vụ, không theo trục tính năng có/không (Chương 5).

## 4. Đối tượng và phạm vi nghiên cứu

Đối tượng nghiên cứu là một hệ thống điểm danh và kiểm soát ra vào bằng nhận dạng khuôn mặt: lõi nhận dạng (phát hiện, căn chỉnh, trích đặc trưng, so khớp), nghiệp vụ quản lý (người dùng, khách vãng lai, đăng ký tự phục vụ), và thực nghiệm mô hình. Tên đề tài chính thức đề cập ba ngữ cảnh ứng dụng (trường học, doanh nghiệp, tòa nhà thông minh) ở mức định hướng chung; phạm vi thử nghiệm cụ thể (dữ liệu, kịch bản demo, luồng khách vãng lai/tự đăng ký) thu hẹp về ngữ cảnh chung cư/tòa nhà văn phòng — nơi có đầy đủ các vai trò cần kiểm thử (cư dân, khách vãng lai, ban quản lý) trong một khung thời gian thực tập giới hạn.

## 5. Phương pháp nghiên cứu

Đề tài kết hợp ba phương pháp: phát triển phần mềm theo mô hình lặp (phân tích yêu cầu → thiết kế → hiện thực → kiểm thử, lặp lại qua nhiều giai đoạn khi phạm vi sản phẩm mở rộng); tự kiểm chứng thực nghiệm (không tin vào tài liệu công bố của mô hình pretrained mà tự đo trực tiếp trên đồ thị tính toán và dữ liệu thật — Chương 1); và nghiên cứu thực nghiệm có phương pháp cho phần mô hình (đăng ký dự đoán trước khi chạy thí nghiệm, có dòng đối chứng cho mỗi can thiệp, giữ nguyên kết quả âm — bảy nguyên tắc trình bày đầy đủ ở §4.2).

## 6. Kết cấu báo cáo

Báo cáo gồm sáu chương. Chương 1 trình bày cơ sở lý thuyết của hai mô hình lõi (SCRFD, ArcFace) và chống giả mạo khuôn mặt. Chương 2 trình bày phân tích yêu cầu và thiết kế hệ thống. Chương 3 trình bày quá trình xây dựng hệ thống, gồm cả khối sản phẩm mới phát sinh trong quá trình phát triển (khách vãng lai, đăng ký tự phục vụ, tích hợp phần cứng). Chương 4 trình bày phần nghiên cứu hoàn thiện mô hình nhận dạng. Chương 5 trình bày kết quả đầu ra và đánh giá tiềm năng thương mại hoá. Chương 6 trình bày định hướng mở rộng cho đồ án tốt nghiệp. Để thuận tiện trình bày, hệ thống được gọi tắt là **SmartGate** trong suốt phần còn lại của báo cáo.

---

# CHƯƠNG 1. TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT

## 1.1 Bài toán kiểm soát ra vào bằng nhận dạng khuôn mặt

Một camera đặt tại cổng/cửa ra vào phải trả lời liên tục hai câu hỏi cho mỗi khuôn mặt xuất hiện trong khung hình: *đây có phải là người thuộc danh sách được phép hay không*, và *nếu phải thì là ai*. Trả lời đúng thì hệ thống mở cửa (hoặc chỉ ghi nhận, tùy ngữ cảnh triển khai) và ghi một sự kiện vào nhật ký ra vào. Trả lời sai có hai dạng, và hai dạng sai này khác nhau về bản chất lẫn mức độ nghiêm trọng:

| Kiểu sai | Ý nghĩa | Hậu quả | Ký hiệu |
|---|---|---|---|
| Bỏ sót | Người có trong danh sách nhưng hệ thống không nhận ra | Gây phiền — người dùng phải đứng lại, thử lại | FRR (False Rejection Rate) |
| Cho qua nhầm | Người lạ nhưng hệ thống nhận nhầm thành người trong danh sách | Nguy hiểm — người không được phép lọt vào | FAR (False Acceptance Rate) |

FAR là lỗi an ninh, FRR là lỗi tiện lợi — hai đại lượng này đánh đổi lẫn nhau qua một tham số duy nhất là ngưỡng so khớp (threshold): hạ ngưỡng để giảm bỏ sót (giảm FRR) tất yếu làm tăng nguy cơ cho qua nhầm (tăng FAR), và ngược lại. Vì FAR gắn với hậu quả an ninh trong khi FRR chỉ gây bất tiện, việc chọn điểm cân bằng trong một hệ thống kiểm soát ra vào không thể chỉ tối ưu độ chính xác trung bình (accuracy) — phải xem xét riêng hai tỉ lệ này và ưu tiên giữ FAR thấp ngay cả khi phải chấp nhận FRR cao hơn. Đây là lý do xuyên suốt đề tài, mọi lần báo cáo kết quả nhận dạng đều tách riêng FAR/FRR (hoặc precision/recall) thay vì chỉ nêu một con số accuracy hoặc F1 tổng hợp.

Kết quả đo trên hệ thống hiện tại (Chương 4) cho thấy toàn bộ lỗi quan sát được đều là lỗi bỏ sót — FAR đo được bằng 0 ở mọi cấu hình và mọi điều kiện ảnh đã thử nghiệm, tức hệ thống hỏng theo hướng an toàn (fail-safe). Con số này cần đọc kèm giới hạn của gallery dùng để đo (20 danh tính, §4.9) — số cặp so sánh sai tăng theo cỡ gallery, nên FAR đo được trên gallery nhỏ có xu hướng lạc quan hơn thực tế triển khai.

## 1.2 Pipeline nhận dạng khuôn mặt: bốn bước

Từ khung hình chứa khuôn mặt tới quyết định danh tính, pipeline đi qua đúng bốn bước theo thứ tự cố định:

```
Khung hình → [1] Phát hiện (Detect) → [2] Căn chỉnh (Align) → [3] Trích đặc trưng (Embed) → [4] So khớp (Match) → Quyết định
```

**[1] Phát hiện.** Định vị khuôn mặt bằng bounding box; các detector hiện đại như SCRFD dùng trong hệ thống dự đoán thêm 5 điểm mốc (landmark): hai mắt, mũi, hai khóe miệng.

**[2] Căn chỉnh.** Dùng 5 điểm landmark tính một phép biến đổi hình học (similarity transform — xoay, dịch, co giãn đều) đưa khuôn mặt về khung tham chiếu chuẩn (chính diện, hai mắt nằm ngang, 112×112 pixel), khử phần lớn sai khác do góc nghiêng và khoảng cách chụp trước khi đưa vào mạng trích đặc trưng.

**[3] Trích đặc trưng.** Ảnh mặt đã căn chỉnh qua mạng ArcFace/IResNet-50, cho ra một vector 512 chiều đại diện danh tính.

**[4] So khớp.** So sánh vector vừa trích với các vector đã lưu (5–8 vector/người) bằng cosine similarity, lấy giá trị cao nhất trên toàn bộ embedding của từng người (*max similarity per user*, lý do ở §2.6). Vượt ngưỡng thì kết luận đúng danh tính; không thì "Unknown".

Bốn bước độc lập nhau về kiến trúc phần mềm — bước sau chỉ cần đúng định dạng đầu vào từ bước trước, không cần biết nguồn ảnh (webcam, ESP32-CAM, hay ảnh đăng ký). Quyết định thiết kế này được khai thác trực tiếp ở §2.6(c) và Chương 3.

## 1.3 SCRFD — phát hiện khuôn mặt dưới ràng buộc ngân sách tính toán

Bài toán phát hiện khuôn mặt phải xử lý các khuôn mặt ở nhiều tỉ lệ khác nhau trong cùng khung hình, dưới một ngân sách tính toán cố định cho thời gian thực. SCRFD (Sample and Computation Redistribution for Efficient Face Detection) giải quyết bằng hai kỹ thuật cùng tên: **phân phối lại mẫu huấn luyện** — chủ động tăng tỉ trọng các vùng ảnh chứa mặt nhỏ-trung bình khi tạo dữ liệu, vì tập huấn luyện tiêu chuẩn thường để mặt lớn (dễ, nhiều gradient) chi phối trong khi mặt nhỏ mới là nguồn lỗi chính; và **phân phối lại tính toán** — dùng tìm kiếm kiểu NAS để chia ngân sách FLOPs giữa backbone/neck/head, với kết luận thực nghiệm ngược trực giác cổ điển: nên dồn tính toán vào các stage stride thấp của backbone (gần đầu vào), nơi thông tin mặt nhỏ còn nguyên vẹn nhất.

**Cấu trúc head.** Model `det_10g.onnx` được nhóm tự mổ bằng thư viện `onnx` (nạp file, đọc shape từng tensor, chạy suy luận thử) thay vì tin theo tài liệu công bố. Kết quả xác nhận đúng 9 tensor đầu ra, phân thành 3 stride {8, 16, 32} × 3 nhánh {phân loại, bbox, landmark}:

**[Bảng 1.1] Cấu trúc head SCRFD, đo trực tiếp trên `det_10g.onnx`**

| Stride | Feature map @ 640×640 | Số vị trí × anchor | Kênh cls | Kênh bbox | Kênh kps |
|---|---|---|---|---|---|
| 8  | 80×80 | 12.800 | 1 | 4 | 10 |
| 16 | 40×40 | 3.200  | 1 | 4 | 10 |
| 32 | 20×20 | 800    | 1 | 4 | 10 |

*Nguồn: tự đo, `notebooks/03_model_anatomy.py`, log `data/logs/model_anatomy.txt`.*

Stride nhỏ giữ độ phân giải cao, phù hợp định vị mặt nhỏ; stride lớn cho receptive field rộng, phù hợp mặt lớn — đúng nguyên lý FPN dự đoán đa tỉ lệ trên nhiều mức đặc trưng. Mỗi vị trí mang 2 anchor để tăng khả năng có ít nhất một "giả thuyết khởi điểm" khớp tốt với khuôn mặt thật. Nhánh kps (10 kênh) được học **cùng lúc, trên cùng backbone** với nhánh phát hiện — không phải một model landmark riêng — nên bước align ở §1.2 chỉ phụ thuộc một model duy nhất, không tích lũy sai số qua hai model độc lập như các pipeline kiểu YOLO-face (chỉ xuất bbox, phải align thô hoặc chạy thêm model landmark).

**Quy mô và bài học về quy ước đo FLOPs.** Đo trực tiếp: 4.225.835 tham số (~4,23 triệu), 16,1 MB. Tính FLOPs bằng công thức chuẩn cho mỗi lớp Conv, nhóm đo được 26,68 GFLOPs ở 640×640 — lớn hơn hẳn 10 GFLOPs mà tên "det_10g" ngụ ý. Đối chiếu lại quy ước đo của SCRFD, hai khác biệt lộ ra: đơn vị là GMACs (1 MAC = 1 đơn vị, không phải 2 như FLOPs), và kích thước ảnh chuẩn là VGA 640×480 (3/4 diện tích 640×640). Quy đổi cả hai: 26,68 × 0,5 × 0,75 ≈ 10,006 GMACs — khớp gần đúng "10GF". Truy ra đúng nguyên nhân chênh lệch thay vì bỏ qua là minh chứng cho quá trình tự kiểm chứng, không chép số liệu từ tài liệu ngoài.

## 1.4 ArcFace — Additive Angular Margin Loss trên backbone IResNet-50

**Công thức loss.** ArcFace định nghĩa:

```
L = -log( e^(s·cos(θ_y + m)) / ( e^(s·cos(θ_y + m)) + Σ_(j≠y) e^(s·cos θ_j) ) )
```

`θ_y` là góc giữa đặc trưng và trọng số lớp đúng (đã L2-normalize), `θ_j` tương ứng lớp sai, `m` (mặc định 0,5) là margin cộng vào góc của lớp đúng, `s` (mặc định 64) phóng đại cosine trước softmax. Cộng margin vào góc buộc mô hình kéo đặc trưng gần hơn về trọng số lớp đúng mới đạt cùng loss như không margin — ép cụm cùng danh tính co lại, khác danh tính giãn xa.

**Vì sao margin đặt trên góc.** Ba họ hàm loss margin khác nhau ở vị trí đặt: SphereFace nhân margin vào góc (`cos(m·θ_y)`) — cosine không đơn điệu khi nhân hệ số >1, cần ràng buộc kỹ thuật phụ, nhạy siêu tham số. CosFace trừ trực tiếp trên cosine (`cos θ_y - m`) — ổn định hơn nhưng margin đo trên một trục phi tuyến theo góc, mức phạt không đều tùy vị trí. ArcFace cộng margin vào góc (`cos(θ_y + m)`) — cosine đơn điệu giảm chặt trên `[0, π]` nên vẫn giữ tính đơn điệu mà không cần ràng buộc phụ, và margin có ý nghĩa hình học nhất quán: một khoảng cách trắc địa cố định trên siêu cầu đơn vị, bất kể góc hiện tại lớn hay nhỏ. Đây là lý do ArcFace được xem có nền tảng hình học sạch hơn và phổ biến nhất cho hệ thống production hiện nay.

**L2-normalize và vì sao cosine là độ đo duy nhất có ý nghĩa.** Cả đặc trưng và trọng số lớp đều bị ép lên cùng một siêu cầu bán kính 1. Khi đó khoảng cách Euclid là hàm đơn điệu của góc — sắp xếp theo Euclid và theo cosine cho cùng thứ tự — và độ dài vector không còn mang thông tin phân biệt (đã chuẩn hóa về 1), chỉ còn góc là thông tin phân biệt. Vì vậy cosine similarity là độ đo duy nhất tương thích với không gian mô hình đã học. Đây là lý do `_normalize()` (`backend/app/services/matching.py`) L2-normalize embedding trước khi lưu/so khớp, và `EmbeddingCache.match()` dùng trực tiếp tích vô hướng giữa hai vector đã normalize — chính là cosine similarity.

**IResNet-50 khác ResNet gốc ở đâu.** Backbone của `w600k_r50.onnx`, điều chỉnh riêng cho khuôn mặt ở 112×112 (khác ImageNet 224×224), ở bốn điểm — đối chiếu số liệu tự đo: (1) **stem không downsample sớm** — Conv đầu 3×3 stride 1, không phải 7×7 stride 2 + max-pool như ResNet gốc, vì ở 112×112 với mặt đã crop sát, downsample sớm phá hủy chi tiết trước khi mạng kịp học; (2) **thứ tự BN-Conv-BN-PReLU-Conv-BN** trong mỗi khối residual — số node đo được (26 BN, 25 PReLU trên 53 Conv) khớp đúng tỉ lệ dạng này; (3) **PReLU thay ReLU** trên toàn bộ 25 activation, giảm hiện tượng "neuron chết"; (4) **head BN→Dropout→FC→BN** đưa ra vector 512 chiều, khác ResNet gốc dùng Global Average Pooling rồi FC thẳng ra logits, không có bước chuẩn hóa embedding.

Ba phép đếm độc lập — 24 node `Add`, 25 node `PReLU`, 53 node `Conv` — cùng khớp không dư không thiếu với giả thuyết cấu hình `[3,4,14,3]` = 24 khối residual, xác suất trùng hợp ngẫu nhiên gần như bằng không — xác định được cấu trúc mà không cần tin tên file hay tài liệu công bố. Tổng tham số: 43.590.976 (~43,59 triệu), 166,3 MB, ~12,62 GFLOPs ở 112×112.

**Norm embedding thô mang thông tin chất lượng ảnh.** Output của `w600k_r50.onnx` không được L2-normalize sẵn trong đồ thị — norm đo được với đầu vào ngẫu nhiên là 9,5840 (≠1). Việc chuẩn hóa là một bước hậu xử lý ngoài đồ thị ONNX. Điều này khớp hướng nghiên cứu MagFace/AdaFace: norm thô tương quan với chất lượng ảnh — ảnh rõ nét cho norm lớn hơn, ảnh mờ/thiếu sáng cho norm nhỏ hơn. Đo trên pipeline thật (6 khuôn mặt), norm nằm trong khoảng 21,0–25,9, đi cùng chiều với điểm tin cậy của SCRFD. Đây là tín hiệu gần như miễn phí, là cơ sở lý thuyết trực tiếp cho cải tiến gộp embedding đa khung hình theo trọng số chất lượng ở Chương 4.

## 1.5 Trục tiến hoá của hàm loss trong nhận dạng khuôn mặt và vị trí của đề tài

Ba mạng nhận dạng được so sánh trực tiếp trong đề tài (Chương 4) đại diện cho ba điểm trên cùng một trục tiến hoá của bài toán "học một hàm loss buộc đặc trưng cùng danh tính co cụm, khác danh tính giãn xa": **FaceNet** (2015) mở đầu bằng triplet loss — tối ưu trực tiếp khoảng cách giữa bộ ba (anchor, positive, negative) trong không gian embedding, nhưng phụ thuộc nặng vào chiến lược lấy mẫu bộ ba khó (hard triplet mining), khó huấn luyện ổn định và tốn nhiều dữ liệu. **ArcFace** (2019, xem §1.4) thay triplet loss bằng một hàm softmax có margin góc — chuyển bài toán từ "so từng bộ ba" sang "phân loại có ràng buộc hình học", huấn luyện ổn định hơn và không cần chiến lược lấy mẫu phức tạp. **AdaFace** (2022) đi thêm một bước: thay vì dùng margin cố định `m = 0,5` cho mọi mẫu như ArcFace, AdaFace điều chỉnh margin theo ước lượng chất lượng ảnh của từng mẫu (dựa trên chính norm embedding thô — đúng cơ chế mô tả ở §1.4.5) — mẫu chất lượng thấp được giảm nhẹ yêu cầu margin để tránh ép mô hình học từ nhiễu, mẫu chất lượng cao được giữ margin đầy đủ.

Kết quả đo trực tiếp trên hệ thống (bảng so sánh chi tiết ở §4.9) cho thấy trục tiến hoá về mặt lý thuyết không đồng nghĩa với việc mô hình mới luôn thắng trên dữ liệu suy giảm: ArcFace đạt F1 = 0,9975 trên ảnh sạch và 0,8996 trên điều kiện suy giảm nặng; AdaFace đạt cùng F1 = 0,9975 trên ảnh sạch nhưng chỉ 0,8434 trên suy giảm nặng — thấp hơn ArcFace 5,6 điểm phần trăm; FaceNet đạt 0,9778 trên ảnh sạch và tụt mạnh xuống 0,6106 trên suy giảm nặng. Việc AdaFace — mô hình lý thuyết tân tiến nhất trong ba mô hình — lại thua ArcFace trên đúng chỉ số mà cơ chế margin thích nghi của nó nhắm tới (độ bền dưới suy giảm ảnh) là một kết quả phản trực giác được giữ nguyên trong quyển này (không loại bỏ hay diễn giải lại cho khớp kỳ vọng — xem nguyên tắc giữ kết quả âm ở §4.8) và được phân tích nguyên nhân ở §4.9.

Sản phẩm của đề tài chạy ArcFace (`w600k_r50`), không phải AdaFace — lý do lựa chọn và mối quan hệ giữa mô hình dùng trong sản phẩm với mô hình dùng làm teacher trong phần nghiên cứu kiến trúc (Chương 4) được giải thích ở §4.10.

## 1.6 Chống giả mạo khuôn mặt (liveness / anti-spoofing)

Một hệ thống nhận dạng khuôn mặt dùng cho kiểm soát ra vào phải phân biệt được một khuôn mặt thật, đang hiện diện trực tiếp trước camera, với một khuôn mặt giả mạo — ảnh in trên giấy, ảnh/video phát lại trên màn hình điện thoại, hoặc mặt nạ. Các hướng tiếp cận phổ biến chia làm hai nhóm:

**Chống giả mạo chủ động (challenge–response).** Hệ thống yêu cầu người dùng thực hiện một hành động cụ thể (chớp mắt, quay đầu theo hướng chỉ định, mỉm cười) và xác minh hành động đó xảy ra đúng như yêu cầu. Cách này hiệu quả trước ảnh tĩnh (không thể "chớp mắt" hay "quay đầu" theo lệnh) nhưng đòi hỏi người dùng hợp tác và dừng lại trong vài giây — phù hợp với các bước có tính giao dịch một lần như đăng ký tài khoản, không phù hợp với luồng đi qua liên tục tại một cổng kiểm soát.

**Chống giả mạo thụ động (silent/passive anti-spoofing).** Hệ thống phân tích trực tiếp đặc trưng thị giác của một khung hình duy nhất (hoặc vài khung hình liên tiếp) để phân loại thật/giả mà không cần người dùng thực hiện thao tác gì — dựa trên các tín hiệu như độ phản chiếu ánh sáng khác nhau giữa da thật và giấy/màn hình, hiện tượng moiré khi chụp lại một màn hình, viền/mép của vật mang ảnh giả (mép giấy, khung điện thoại), hoặc sự thiếu vắng các vi chuyển động tự nhiên của da. Cách này không làm gián đoạn luồng người đi qua nhưng đòi hỏi mô hình được huấn luyện trên tập dữ liệu tấn công đa dạng để tổng quát hóa tốt.

Hai nhóm kỹ thuật phù hợp với hai bối cảnh khác nhau trong cùng một hệ thống: chống giả mạo chủ động phù hợp với khâu đăng ký, nơi người dùng đang chủ động hợp tác và ngồi trước một thiết bị có đủ cảm biến/trình duyệt để thực hiện chuỗi thao tác theo hướng dẫn; chống giả mạo thụ động phù hợp với khâu nhận dạng tại cổng, nơi người đi qua không dừng lại và không thể được yêu cầu làm theo hướng dẫn. Lựa chọn thiết kế cụ thể áp dụng hai nhóm kỹ thuật này vào từng khâu của hệ thống được trình bày ở §3.4.

---

# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

## 2.1 Yêu cầu chức năng và phi chức năng

Hệ thống được xây dựng quanh một mục tiêu kỹ thuật xuyên suốt: một pipeline thời gian thực Phát hiện (SCRFD) → Căn chỉnh → Trích đặc trưng (ArcFace) → So khớp (cosine similarity) → máy trạng thái điểm danh, đặt trên kiến trúc client–server tách rời (FastAPI cho backend, React cho frontend), tách riêng luồng WebSocket cho streaming thời gian thực và luồng REST cho các thao tác CRUD/thống kê. Các yêu cầu chức năng cốt lõi (bắt buộc) gồm: đăng ký người dùng bằng 5–8 ảnh khuôn mặt (FR-01), phát hiện khuôn mặt thời gian thực hỗ trợ nhiều mặt/khung hình (FR-02), nhận dạng và so khớp danh tính theo chiến lược *max similarity per user* (FR-03, lý do lựa chọn ở §2.6), ghi nhận sự kiện ra/vào theo mô hình Access Control (FR-04, chi tiết ở §2.4), ghi log các trường hợp không xác định được danh tính (FR-05), giao diện quản lý CRUD người dùng và lịch sử (FR-06), và một module đánh giá — so sánh mô hình phục vụ mục đích học thuật của đề tài (FR-07, FR-08). Bên cạnh nhóm Core, hai nhóm yêu cầu bổ sung — xác thực/phân quyền JWT+RBAC (FR-14) và soft-delete người dùng (FR-15) — đã được hiện thực đầy đủ trong sản phẩm; nhóm nice-to-have (liveness eye-blink, xuất báo cáo, cảnh báo realtime nâng cao, đa camera, tích hợp khóa cửa vật lý) được giữ nguyên trạng ngoài phạm vi bắt buộc theo đúng đặc tả ban đầu, một phần trong số đó (xuất Excel, đa camera qua ESP32-CAM) sau đó vẫn được hiện thực khi phạm vi sản phẩm mở rộng — xem Chương 3.

Về phi chức năng, hai ràng buộc chi phối nhiều quyết định thiết kế nhất là **hiệu năng** (FPS ≥ 15, so khớp trên 150–400 embedding vẫn phải đạt thời gian thực không cần cấu trúc tìm kiếm xấp xỉ ANN) và **độ tin cậy** (ba lớp chống nhiễu — n-frame liên tiếp, presence tracking, cooldown — phải giảm tối đa dương tính giả trong điểm danh, kèm yêu cầu xử lý lỗi hạ tầng: mất kết nối webcam, cơ sở dữ liệu ngừng hoạt động, model không nạp được — không được làm sập toàn bộ backend). Yêu cầu bảo mật đặt trọng tâm vào JWT + refresh token, mật khẩu băm bằng bcrypt, phân quyền hai vai trò (`super_admin`, `staff`), và hạn chế truy cập trực tiếp vào ảnh sinh trắc học (không public URL tới ảnh enrollment/UnknownLog).

## 2.2 Tác nhân và use case

Hệ thống có bốn nhóm tác nhân con người tương tác trực tiếp, tăng từ ba nhóm ở đặc tả ban đầu:

- **Super Admin** — toàn quyền: CRUD người dùng/admin, cấu hình ngưỡng so khớp, xem toàn bộ nhật ký (bao gồm UnknownLog), duyệt hàng đợi đăng ký/khách vãng lai.
- **Staff** — vận hành hàng ngày: CRUD người dùng giới hạn, xem lịch sử/thống kê, tạo và quản lý khách vãng lai, duyệt hàng đợi đăng ký, không được sửa cấu hình hệ thống.
- **Người được điểm danh** (cư dân/nhân viên đã đăng ký) — không truy cập hệ thống trực tiếp, chỉ đứng trước camera để được nhận dạng.
- **Người tự đăng ký và Khách vãng lai** — hai tác nhân mới so với đặc tả ban đầu (xem §0 và §3 của tài liệu bàn giao), phát sinh từ khối sản phẩm tự phục vụ được bổ sung sau giai đoạn phân tích đầu tiên. Người tự đăng ký tương tác qua trang web công khai để gửi yêu cầu tạo tài khoản kèm ảnh khuôn mặt (không cần đăng nhập); khách vãng lai không tự thao tác với hệ thống mà được admin tạo hồ sơ tại quầy tiếp đón.

Các luồng use case chính giữ nguyên từ đặc tả ban đầu (đăng nhập/đăng xuất/đổi-quên mật khẩu, CRUD người dùng có soft-delete, enrollment, xem/lọc lịch sử ra vào, xem thống kê, chạy và xem lại báo cáo so sánh mô hình, cấu hình hệ thống, giám sát camera) được bổ sung ba luồng mới tương ứng với khối sản phẩm mới: (1) gửi yêu cầu đăng ký tự phục vụ kèm xác minh liveness trên trình duyệt, (2) admin duyệt/từ chối yêu cầu trong hàng đợi, tự động tạo người dùng khi duyệt, và (3) tạo/quản lý hồ sơ khách vãng lai có thời hạn hiệu lực. Chi tiết hiện thực của ba luồng này trình bày ở Chương 3 (§3.6, §3.7); vấn đề ràng buộc danh tính phát sinh riêng ở luồng (1) — và hướng khắc phục — trình bày ở §3.6 cuối chương đó.

## 2.3 Kiến trúc tổng thể

Hệ thống theo kiến trúc client–server ba tầng: **tầng giao diện** (React + TypeScript, giao tiếp qua REST cho các thao tác CRUD/thống kê và qua WebSocket cho luồng nhận dạng thời gian thực), **tầng ứng dụng** (FastAPI, chứa toàn bộ logic nghiệp vụ: xác thực/phân quyền, pipeline nhận dạng, ba lớp chống nhiễu, quản lý người dùng/khách/hàng đợi đăng ký), và **tầng dữ liệu** (PostgreSQL với phần mở rộng pgvector cho kiểu dữ liệu vector 512 chiều).

Lõi nhận dạng — bốn bước Phát hiện → Căn chỉnh → Trích đặc trưng → So khớp mô tả ở §1.2 — chạy bằng hai model ONNX (SCRFD `det_10g`, ArcFace `w600k_r50`) thông qua `onnxruntime`, tách biệt hoàn toàn khỏi nguồn cấp ảnh đầu vào: cùng một hàm xử lý nhận ảnh từ webcam qua WebSocket, từ ESP32-CAM qua endpoint upload, hay từ ảnh tải lên khi enrollment/đăng ký tự phục vụ. Quyết định thiết kế này — và hệ quả thực tế của nó — được phân tích ở §2.6(c).

Embedding của toàn bộ người dùng đang hoạt động được nạp vào bộ nhớ (in-memory cache) khi khởi động và chỉ nạp lại khi có thay đổi (enrollment mới, soft-delete, khôi phục) thay vì truy vấn cơ sở dữ liệu ở mỗi khung hình — lý do và đánh đổi được phân tích ở §2.6(a).

![Hình 2.1](../bao-cao/images/hinh_2_1_kientruc.png)

**Hình 2.1** — Kiến trúc tổng thể hệ thống SmartGate: ba tầng (giao diện, ứng dụng, dữ liệu), lõi nhận dạng độc lập nguồn ảnh, ba luồng vào (REST admin, WebSocket webcam, HTTP POST từ ESP32-CAM). *Nguồn: `docs/diagrams/KienTrucTongThe.puml`, render qua plantuml.com.*

## 2.4 Thiết kế cơ sở dữ liệu

Lược đồ hiện tại gồm 13 bảng, mở rộng từ 10 bảng trong đặc tả phân tích ban đầu để phục vụ khối sản phẩm khách vãng lai và đăng ký tự phục vụ bổ sung sau đó. Ba bảng cốt lõi giữ nguyên từ thiết kế ban đầu:

- **`user`** (người được điểm danh — cư dân/nhân viên): `user_id`, `user_code` (duy nhất), `full_name`, `email`, `is_active` (cờ soft-delete), `created_by` (FK `admin`).
- **`face_embedding`**: `embedding_id`, `embedding_vector` (kiểu `VECTOR(512)` của pgvector), `source_image_path`, `is_active`. Quan hệ 1–N với `user` (5–8 bản ghi/người theo FR-01).
- **`access_log`**: mỗi lượt ra/vào là **một bản ghi độc lập, chỉ INSERT, không bao giờ UPDATE**, mang một hướng (`direction ∈ {IN, OUT}`) được xác định bằng cách đảo chiều so với sự kiện gần nhất của cùng người — thay cho mô hình "1 cặp check-in/check-out mỗi ngày" ban đầu, vì bài toán kiểm soát ra vào bằng camera tại một cổng cho phép một người ra/vào nhiều lần trong ngày. Cột `source ∈ {AUTO, MANUAL}` phân biệt sự kiện do pipeline tự động ghi và sự kiện admin hiệu chỉnh thủ công khi chuỗi hướng bị lệch do camera bỏ sót một lượt (đây là điểm yếu cố hữu của mô hình suy luận hướng bằng đảo chiều trên một camera duy nhất, được thừa nhận chủ động thay vì che giấu).

Hai bảng mới phục vụ khối sản phẩm khách vãng lai và tự đăng ký, không có trong đặc tả phân tích ban đầu:

- **`visitor`**: `visitor_id`, `full_name`, `phone`, `host_user_id` (FK `user`, cư dân bảo lãnh), `valid_from`/`valid_until` (thời hạn hiệu lực), `created_by` (FK `admin`). Bảng `face_embedding` được mở rộng thêm cột `visitor_id` (nullable) cùng ràng buộc CHECK bảo đảm mỗi embedding thuộc về đúng một trong hai chủ thể — `user` hoặc `visitor`, không thể cả hai hoặc không chủ thể nào — cho phép một embedding đại diện cho khách vãng lai dùng chung cơ chế so khớp với embedding của cư dân mà không cần một bảng matching riêng.
- **`enrollment_request`** và **`enrollment_request_image`**: hàng đợi các yêu cầu đăng ký tự phục vụ, gồm thông tin do người gửi tự khai (`full_name`, `user_code`, `email`, `phone`, `role`) và trạng thái duyệt (`status ∈ {PENDING, APPROVED, REJECTED}`); mỗi yêu cầu có 1–5 ảnh đính kèm qua bảng con. Thiết kế hiện tại của hai bảng này — cụ thể là việc không có bất kỳ trường nào ràng buộc danh tính người gửi với một hồ sơ đã biết trước — là nguồn gốc trực tiếp của lỗ hổng bảo mật phân tích ở §3.6; giải pháp đã chốt (cơ chế lời mời một lần dùng) bổ sung thêm một bảng thứ ba, `enrollment_invitation`, trình bày cùng chỗ.

Quan hệ `host_user_id` của `visitor` hiện cho phép NULL — tức tạo được một khách vãng lai không có người bảo lãnh — trong khi chính người bảo lãnh mới là neo tin cậy của toàn bộ luồng khách (§3.6 phân tích rõ hai neo tin cậy khác nhau giữa luồng cư dân và luồng khách). Đây là một điểm cần sửa trước khi vận hành thật, đã đưa vào danh sách việc cần hoàn tất ở §3.12.

## 2.5 Thiết kế REST API và kênh WebSocket

Giao diện lập trình chia làm hai lớp theo đúng ranh giới đã đặt ở §2.3: các thao tác không có yêu cầu độ trễ thấp (CRUD người dùng/khách/admin, lịch sử, thống kê, cấu hình, hàng đợi duyệt) đi qua REST, còn luồng nhận dạng thời gian thực (nhận khung hình từ webcam, trả kết quả detect + match từng khung) đi qua một kênh WebSocket riêng theo từng camera (`/ws/recognition/{camera_id}`). Tách hai luồng theo giao thức khác nhau — thay vì dùng REST polling cho cả hai — tránh được chi phí thiết lập kết nối HTTP lặp lại ở tần suất nhiều khung hình/giây, đồng thời cho phép server chủ động đẩy sự kiện (kết quả nhận dạng, cảnh báo) về giao diện mà không cần client hỏi lại.

Toàn bộ endpoint ghi dữ liệu (tạo/sửa/xóa người dùng, duyệt yêu cầu đăng ký, tạo khách vãng lai) yêu cầu JWT hợp lệ qua `Depends`, phân theo vai trò bằng `require_roles(...)` — ngoại trừ một endpoint duy nhất, `POST /enrollment-requests`, được thiết kế cố ý không yêu cầu xác thực vì đây là điểm vào cho người dùng chưa có tài khoản gửi yêu cầu đăng ký. Chính vì không yêu cầu xác thực và nhận toàn bộ thông tin danh tính từ chính người gửi tự khai, endpoint này là nơi phát sinh lỗ hổng ràng buộc danh tính phân tích ở §3.6 — một hệ quả trực tiếp của thiết kế API, không phải lỗi hiện thực.

## 2.6 Ba quyết định thiết kế đáng giải trình

**(a) pgvector lưu trữ, nhưng so khớp chạy trên cache trong bộ nhớ.** Cột `embedding_vector` dùng kiểu `VECTOR(512)` của pgvector — cho phép PostgreSQL lưu trữ và (nếu cần) đánh index tìm kiếm gần đúng trên vector. Tuy nhiên, phép so khớp thời gian thực trong pipeline (FR-03) không truy vấn cơ sở dữ liệu ở mỗi khung hình; toàn bộ embedding đang hoạt động được nạp một lần vào bộ nhớ khi khởi động (`EmbeddingCache`) và chỉ nạp lại khi có thay đổi. Lý do là chi phí round-trip tới cơ sở dữ liệu ở tần suất hàng chục khung hình/giây không chấp nhận được đối với yêu cầu FPS ≥ 15, trong khi quy mô thực tế của bài toán (150–400 vector cho 30–50 người dùng) khiến so khớp vét cạn (brute-force) trong bộ nhớ đã đủ nhanh mà không cần cấu trúc chỉ mục xấp xỉ. pgvector vì vậy đóng vai trò lưu trữ bền vững và là nền tảng để mở rộng lên tìm kiếm gần đúng khi quy mô người dùng lớn hơn nhiều lần, không phải là đường đi trực tiếp của mỗi lượt so khớp hiện tại.

**(b) Hợp đồng JSON cố định cho ESP32-CAM.** Thay vì để firmware và backend chia sẻ giả định ngầm về định dạng ảnh, endpoint `/hardware/upload` (§3.8) định nghĩa một hợp đồng dữ liệu tường minh (kích thước ảnh, định dạng JPEG, các trường metadata bắt buộc) mà firmware phải tuân thủ. Vì lõi nhận dạng không phân biệt nguồn ảnh (xem mục c), hợp đồng này là điểm nối duy nhất cần đồng bộ giữa phần cứng và phần mềm — thay đổi phần cứng (đổi cảm biến, đổi độ phân giải) chỉ cần cập nhật lại hợp đồng và bước tiền xử lý tương ứng, không chạm vào lõi nhận dạng.

**(c) Lõi nhận dạng độc lập với nguồn ảnh.** Bốn bước Phát hiện → Căn chỉnh → Trích đặc trưng → So khớp (§1.2) được hiện thực như một hàm xử lý thuần túy, nhận vào một ảnh và trả về kết quả nhận dạng, không biết và không cần biết ảnh đó đến từ đâu. Đây là lý do kênh webcam (Demo Mode trên Dashboard) có thể thay thế hoàn toàn kênh ESP32-CAM trong mọi buổi trình diễn mà không cần sửa một dòng nào trong lõi nhận dạng — khi thử nghiệm hiện trường với ESP32-CAM gặp trở ngại (§3.8), đây là lý do kỹ thuật cụ thể giải thích vì sao sản phẩm vẫn trình diễn được đầy đủ chức năng nhận dạng qua một nguồn ảnh khác, chứ không phải một cách chống chế tình huống — đây là hệ quả trực tiếp của một quyết định kiến trúc đã đặt ra từ giai đoạn thiết kế ban đầu.

---

# CHƯƠNG 3. XÂY DỰNG HỆ THỐNG

## 3.1 Môi trường và công cụ

Backend hiện thực bằng Python (FastAPI, SQLAlchemy), chạy suy luận hai model ONNX (SCRFD, ArcFace) qua `onnxruntime`. Frontend hiện thực bằng React + TypeScript (Ant Design cho giao diện quản trị). Cơ sở dữ liệu PostgreSQL kèm phần mở rộng pgvector. Môi trường phát triển local dùng conda cho backend, npm cho frontend; huấn luyện/thử nghiệm mô hình (Chương 4) chạy trên Google Colab tận dụng GPU miễn phí, tách biệt khỏi môi trường phục vụ (serving) chạy hoàn toàn tại local — đúng ràng buộc đặt ra từ đặc tả yêu cầu ban đầu (§2.1) nhằm không phụ thuộc runtime Colab lúc trình diễn.

## 3.2 Lõi nhận dạng và cache embedding

Bốn bước Phát hiện → Căn chỉnh → Trích đặc trưng → So khớp (§1.2) được hiện thực trong `backend/app/services/face_pipeline.py` và `matching.py`, đúng theo quyết định thiết kế độc lập-nguồn-ảnh đã đặt ở §2.6(c). Toàn bộ embedding của người dùng và khách vãng lai đang hoạt động được nạp một lần vào một cấu trúc `EmbeddingCache` trong bộ nhớ khi khởi động server, và chỉ nạp lại khi có thay đổi (enrollment mới, duyệt yêu cầu đăng ký, soft-delete) — hiện thực đúng như phân tích đánh đổi hiệu năng ở §2.6(a). Phép so khớp trong `EmbeddingCache.match()` lấy giá trị cosine similarity cao nhất trên toàn bộ embedding còn hoạt động của mỗi chủ thể (người dùng hoặc khách vãng lai — hai loại chủ thể dùng chung một cơ chế so khớp nhờ ràng buộc CHECK ở bảng `face_embedding`, §2.4), đúng chiến lược *max similarity per user* đã chốt từ đặc tả yêu cầu.

## 3.3 Ba lớp chống nhiễu

Cơ chế chống ghi trùng/nhận nhầm (`backend/app/services/access_control.py`) hiện thực đúng ba lớp bảo vệ độc lập đã đặc tả ở §2.1 (Reliability):

**Lớp 1 — n-frame liên tiếp (`FrameAccumulator`).** Sống trong phạm vi một kết nối WebSocket/camera (bộ nhớ tạm thời, không toàn cục). Yêu cầu 3 khung hình liên tiếp cùng khớp một danh tính với similarity trên ngưỡng mới xác nhận (`CONFIRMED`). Đây cũng là nơi cải tiến gộp embedding đa khung hình (§4.9) được cắm vào: thay vì chỉ giữ embedding của khung hình xác nhận cuối cùng và vứt bỏ hai khung trước đó như thiết kế ban đầu, bộ tích luỹ giữ lại embedding và tín hiệu chất lượng của cả ba khung, rồi gọi `fused_embedding()` để tính một vector đại diện có trọng số theo chất lượng ngay khi vừa xác nhận.

**Lớp 2 — theo dõi hiện diện (`PresenceTracker`).** Một sự kiện ra/vào chỉ được phép phát sinh khi bắt đầu một "phiên theo dõi" (track session) mới — tức khuôn mặt phải biến mất khỏi khung hình liên tục ít nhất `T_absence` giây (mặc định 4 giây, cấu hình được qua `SystemConfig`) rồi xuất hiện lại. Cơ chế này (cũng dùng bộ nhớ tạm thời toàn cục, đặt lại khi khởi động lại server) giải quyết đúng ca "một người đứng nói chuyện trước camera nhiều phút" — không phát sinh sự kiện lặp lại chừng nào người đó chưa thực sự rời khỏi khung hình.

**Lớp 3 — cooldown.** So với sự kiện đã lưu bền vững gần nhất trong cơ sở dữ liệu (không phải bộ nhớ tạm thời như hai lớp trên) — tối thiểu 5 phút giữa hai sự kiện liên tiếp của cùng một người. Đây là lớp bảo vệ độc lập, đề phòng trường hợp lớp 2 bị nhiễu (ví dụ camera mất khung hình dài bất thường khiến hệ thống hiểu nhầm là một phiên theo dõi mới).

Cùng một bộ ba lớp bảo vệ này, với một khoá theo dõi theo `camera_id` thay vì theo danh tính, cũng được áp dụng cho việc ghi log các trường hợp không xác định (`UnknownLog`) — một người lạ đứng một phút liên tục trước camera chỉ tạo đúng một bản ghi, kèm cooldown 60 giây/camera giữa hai lần ghi liên tiếp, tránh hiện tượng một track Unknown kéo dài sinh ra hàng trăm bản ghi trùng lặp.

## 3.4 Chống giả mạo (liveness / anti-spoofing)

> *Ghi chú trạng thái: mục này trình bày thiết kế đã chốt cho tầng 2 (chống giả mạo thụ động ở khâu nhận dạng). Tầng 1 đã hiện thực (§3.6.1). Tầng 2 **chưa hiện thực tại thời điểm viết** — bảng số liệu ở §3.4.4 để trống theo đúng khuôn mẫu đo, sẽ điền sau khi hoàn tất code và chạy đo thật trên đúng thiết bị dùng để trình diễn. Không có số nào trong mục này được suy đoán hay ước lượng thay cho số đo thật.*

### 3.4.1 Kiến trúc ba tầng

Hệ thống áp dụng chống giả mạo theo ba tầng độc lập, mỗi tầng khớp với một điểm trong pipeline có đặc điểm khác nhau về mức độ hợp tác của người dùng:

| Tầng | Nội dung | Vị trí | Trạng thái |
|---|---|---|---|
| 1 | Chống giả mạo chủ động (challenge–response 5 bước theo tư thế đầu) | Khâu đăng ký tự phục vụ | Hoàn thành (§3.6.1) |
| 2 | Chống giả mạo thụ động (silent anti-spoofing) | Khâu nhận dạng (webcam/WebSocket) | Thiết kế, chưa hiện thực |
| 3 | Phần cứng chuyên biệt (camera hồng ngoại/độ sâu) | Khâu nhận dạng | Ngoài phạm vi TTTN (Chương 6) |

Lý do đặt hai kỹ thuật ở hai vị trí khác nhau (§1.6): ở khâu đăng ký, người dùng chủ động hợp tác và ngồi cố định trước thiết bị đủ khả năng chạy mô hình ước lượng tư thế đầu — có thể yêu cầu một chuỗi thao tác theo hướng dẫn. Ở khâu nhận dạng tại cổng, người đi qua không dừng lại và không thể bị yêu cầu làm theo hướng dẫn mà không phá vỡ trải nghiệm — chỉ chống giả mạo thụ động, phân tích trực tiếp khung hình không cần thao tác gì thêm, mới phù hợp.

### 3.4.2 Lựa chọn kỹ thuật cho tầng 2

Hướng đã chọn là một mô hình họ **MiniFASNet** (dự án mã nguồn mở `Silent-Face-Anti-Spoofing`): ~2 MB, đầu vào 80×80, phân loại 3 lớp (thật / giả in / giả phát lại màn hình), vài mili-giây trên GPU. Ưu tiên bản ONNX để cắm vào `onnxruntime` đang chạy sẵn hai model khác, tránh thêm runtime PyTorch riêng. Bounding box lấy trực tiếp từ SCRFD đã có trong pipeline (§1.3, §3.2), không cần bước phát hiện riêng.

Điểm cần lưu ý trước khi hiện thực, để tránh mất thời gian gỡ lỗi: vùng ảnh đưa vào MiniFASNet cần **mở rộng ra ngoài bounding box**, khác crop chuẩn của ArcFace (chỉ lấy sát mặt) — vì tín hiệu phân biệt thật/giả nằm phần lớn ở viền quanh khuôn mặt (mép giấy in, khung màn hình, moiré). Cắt sát mặt sẽ xoá mất chính tín hiệu cần dùng, khiến model cho kết quả gần ngẫu nhiên mà không có dấu hiệu lỗi rõ ràng.

### 3.4.3 Chế độ hỏng cần đề phòng

Hậu quả hai loại lỗi không đối xứng, đúng lập luận ở §1.1: bỏ lọt một lần giả mạo là lỗi an ninh nghiêm trọng, nhưng từ chối nhầm người thật (dễ bị đọc nhầm thành "nhận dạng kém" dù lỗi nằm ở tầng khác) là chế độ hỏng thực tế đáng lo hơn — mô hình chống giả mạo thường nhạy với ánh sáng của dữ liệu huấn luyện gốc, chưa chắc khớp ánh sáng phòng trình diễn. Vì vậy kiểm thử bắt buộc thực hiện trực tiếp trong đúng phòng, đúng thiết bị sẽ dùng khi trình diễn.

### 3.4.4 Khuôn mẫu đo thực nghiệm

Theo đúng nguyên tắc đã áp dụng xuyên suốt Chương 4 — mọi thí nghiệm có đối chứng, không con số nào đứng trong báo cáo mà thiếu log gốc — phép đo cho tầng 2 sẽ dùng bốn nhóm mẫu, tự thu trên laptop dự kiến trình diễn, mỗi nhóm khoảng 30 ảnh: (1) người thật, ánh sáng bình thường — kỳ vọng chấp nhận; (2) người thật, ánh sáng yếu — dòng đối chứng cho tỉ lệ từ chối nhầm, kỳ vọng vẫn chấp nhận; (3) ảnh in trên giấy giơ trước camera — kỳ vọng từ chối; (4) ảnh hiển thị trên màn hình điện thoại — kỳ vọng từ chối. Nhóm 2 bắt đúng chế độ hỏng đã nêu ở §3.4.3 (từ chối nhầm người thật) — không có dòng này, một tỉ lệ chấp nhận thấp ở nhóm 1 sẽ không phân biệt được là do model quá khắt khe hay do điều kiện ánh sáng cụ thể của lần đo. Toàn bộ 120 ảnh của bốn nhóm ước tính thu trong dưới một giờ. Bảng kết quả (tỉ lệ chấp nhận/từ chối từng nhóm) sẽ được chèn tại đây sau khi hoàn tất hiện thực và đo thật — không để một bảng rỗng đứng trong quyển.

### 3.4.5 Giới hạn đã biết trước

Tầng 2 theo thiết kế hiện tại chỉ áp dụng cho đường webcam/WebSocket (Demo Mode và các camera kết nối trực tiếp) — kênh ESP32-CAM hiện gửi đúng một ảnh tĩnh mỗi lượt POST (§3.8.1), không phải một luồng khung hình liên tục, nên chưa tận dụng được đầy đủ các tín hiệu mà một số kỹ thuật chống giả mạo thụ động khai thác từ chuyển động giữa nhiều khung hình liên tiếp. Giới hạn này cần nêu tường minh khi trình diễn qua kênh ESP32-CAM (nếu thử nghiệm hiện trường tiếp theo, Chương 6, thành công trước buổi bảo vệ).

## 3.5 Xác thực, phân quyền, quản lý người dùng, đăng ký

Xác thực dùng JWT, mật khẩu băm bằng bcrypt, phân quyền hai vai trò `super_admin` và `staff` qua middleware `require_roles(...)` áp dụng cho toàn bộ endpoint ghi dữ liệu — ngoại trừ endpoint gửi yêu cầu đăng ký tự phục vụ (§3.6), được thiết kế cố ý mở công khai. Quản lý người dùng hỗ trợ soft-delete (đặt `is_active = false` thay vì xoá vật lý), giữ nguyên toàn bộ lịch sử `AccessLog` liên quan và loại người dùng đó khỏi vòng lặp so khớp ngay lập tức nhờ cơ chế nạp lại cache embedding. Enrollment thủ công bởi admin (5–8 ảnh/người) đi qua cùng hàm `detect_and_embed()` dùng chung với toàn bộ pipeline nhận dạng — không có đường dẫn xử lý ảnh riêng cho khâu đăng ký.

## 3.6 Đăng ký tự phục vụ

### 3.6.1 State machine xác minh sự sống 5 bước

Trang tự đăng ký (`frontend/src/pages/SelfServicePage.tsx`) dẫn người dùng qua một máy trạng thái 5 bước, mỗi bước yêu cầu một tư thế đầu cụ thể: nhìn thẳng, quay trái, quay phải, ngước lên, cúi xuống. Góc quay đầu (yaw, pitch) được ước lượng thời gian thực từ webcam bằng MediaPipe Face Landmarker (`useFaceLandmarker.ts`) chạy hoàn toàn trên trình duyệt — không gửi khung hình nào lên server trong quá trình xác minh. Mỗi bước yêu cầu giữ đúng tư thế liên tục trong một khoảng thời gian tối thiểu (1,5 giây cho bước nhìn thẳng, 0,8 giây cho bốn bước còn lại) trước khi tự động chụp và chuyển sang bước kế tiếp; rời tư thế trước khi đủ thời gian đặt lại tiến trình về 0. Hoàn tất 5 bước (5 ảnh) thì điền thông tin cá nhân và gửi yêu cầu.

Đây là chống giả mạo chủ động (challenge–response, §1.6) đặt đúng vào khâu phù hợp nhất: người dùng chủ động hợp tác, ngồi trước thiết bị đủ khả năng chạy mô hình ước lượng tư thế thời gian thực — một ảnh tĩnh hay video phát lại không thể tự thực hiện đúng chuỗi 5 tư thế theo yêu cầu ngẫu nhiên về thời điểm.

![Hình 3.1](../bao-cao/images/hinh_3_tudangky.png)

**Hình 3.1** — Trang tự đăng ký: form thông tin (trái) và khung xác minh sự sống 5 bước với oval hướng dẫn tư thế (phải). *Nguồn: chụp màn hình hệ thống thật, 21/08/2026.*

### 3.6.2 Hàng đợi phê duyệt

Yêu cầu đăng ký lưu ở trạng thái `PENDING` cùng tối đa 5 ảnh. Admin/staff duyệt hoặc từ chối (`POST /enrollment-requests/{id}/review`). Khi duyệt, hệ thống tự động tạo `User` mới và chạy `detect_and_embed()` trên từng ảnh — ảnh không phát hiện đúng một khuôn mặt bị loại và báo cho admin, không hỏng cả lượt duyệt. Cache embedding nạp lại ngay sau đó để người dùng mới được nhận dạng từ lượt quét kế tiếp, không cần khởi động lại server.

### 3.6.3 Lỗ hổng ràng buộc danh tính

Endpoint nhận yêu cầu (`POST /enrollment-requests`) không yêu cầu xác thực — đúng thiết kế, vì là điểm vào cho người chưa có tài khoản. Vấn đề: toàn bộ 6 trường gửi lên (họ tên, mã định danh, email, SĐT, vai trò, ảnh) đều **do người gửi tự khai**, và bước duyệt không có gì để đối chiếu — hệ thống không lưu trước danh sách cư dân/nhân viên hợp lệ nào. Một người biết đường dẫn trang (ví dụ nhìn số căn hộ trên hộp thư) có thể tự khai đúng tên, mã căn hộ đó kèm ảnh mặt mình; admin lúc duyệt không có căn cứ nào phát hiện sai khác.

Lỗ hổng này **chỉ tồn tại ở luồng tự phục vụ của cư dân**, đúng vì đặc trưng "tự phục vụ". Luồng khách vãng lai (§3.7) không có vấn đề này — mọi thao tác bắt buộc qua admin, người trực tiếp nhìn thấy và xác nhận khách tại quầy trước khi tạo hồ sơ — một neo tin cậy khác hẳn.

### 3.6.4 Thiết kế mô hình tin cậy cho luồng tự phục vụ

Giải pháp chốt là chuyển từ "ai cũng khai được mình là ai" sang **đăng ký theo lời mời**: admin tạo trước một lời mời gắn với một cư dân cụ thể (tên, mã căn hộ đã biết trước), hệ thống sinh token ngẫu nhiên dùng một lần, hết hạn sau 72 giờ; trang tự đăng ký mở kèm token hiển thị sẵn tên/căn hộ ở chế độ chỉ đọc, người dùng chỉ còn thực hiện chuỗi 5 bước ở §3.6.1 rồi gửi. Token đánh dấu đã dùng ngay sau khi gửi.

Thay đổi này chuyển câu hỏi admin lúc duyệt từ *"người này có đúng là ai họ tự khai không?"* — không có căn cứ trả lời — sang một câu duy nhất, có căn cứ: *"ảnh gửi lên có đúng là người tôi đã mời không?"*. Tờ giấy in mã QR chứa token khi đó chính là thông tin xác thực — giao tận tay từng người, không in sẵn cả xấp để tại sảnh; thời hạn 72 giờ giới hạn thiệt hại nếu thất lạc. Cơ chế này tổng quát hoá được sang luồng khách vãng lai nhưng ở đó chỉ mang tính tiện lợi, không phải yêu cầu an toàn bắt buộc — vì luồng khách đã có neo tin cậy qua admin xác nhận trực tiếp (§3.7); để lại cho Chương 6.

*(Trạng thái hiện thực: máy trạng thái 5 bước và hàng đợi phê duyệt đã hoạt động; cơ chế lời mời token — bảng dữ liệu mới, hai endpoint mới, sửa lại endpoint gửi yêu cầu để bắt buộc token — chưa hiện thực, xem việc cần làm ở §3.12.)*

## 3.7 Quản lý khách vãng lai

Toàn bộ endpoint quản lý khách vãng lai (`backend/app/routers/visitors.py`) yêu cầu quyền admin. Tạo một khách vãng lai và trích embedding khuôn mặt diễn ra trong cùng một lượt gọi API — admin chụp ảnh khách tại quầy tiếp đón, nhập họ tên, số điện thoại, người bảo lãnh (`host_user_id`, tham chiếu tới một cư dân đã có trong hệ thống), và thời hạn hiệu lực (`valid_from`/`valid_until`, mặc định bắt đầu từ thời điểm tạo). Khi hết hạn hiệu lực, embedding của khách vẫn còn trong cơ sở dữ liệu nhưng bị loại khỏi vòng lặp so khớp thông qua kiểm tra `valid_from <= now <= valid_until` ngay tại thời điểm khớp (`hardware.py`, `realtime_ws.py`) — không cần một tác vụ dọn dẹp định kỳ riêng để "tắt" một khách đã hết hạn.

Trường `host_user_id` hiện cho phép để trống — tạo được một khách vãng lai không gắn với người bảo lãnh nào — trong khi chính người bảo lãnh mới là neo tin cậy của toàn bộ luồng khách. Đây là một điểm cần sửa trước khi vận hành thật (bắt buộc trường này, đồng thời kiểm tra người bảo lãnh còn đang hoạt động), đưa vào việc cần làm ở §3.12.

![Hình 3.2](../bao-cao/images/hinh_3_duyet_khach_ghep.png)

**Hình 3.2** — Nửa trên: hàng đợi phê duyệt yêu cầu đăng ký, 2 yêu cầu ở trạng thái "Chờ duyệt". Nửa dưới: danh sách khách vãng lai, gồm 1 khách còn hiệu lực và 1 khách đã hết hạn. *Nguồn: chụp màn hình hệ thống thật, 21/08/2026.*

## 3.8 Tích hợp phần cứng ESP32-CAM

### 3.8.1 Firmware và endpoint

Firmware (`esp32_firmware/src/main.cpp`) chạy trên board AI-Thinker ESP32-CAM, chụp ảnh ở độ phân giải VGA (640×480, `FRAMESIZE_VGA`) khi nút nhấn được kích hoạt (có cooldown 5 giây giữa hai lần chụp để tránh làm ngập server), gửi ảnh JPEG dạng raw body qua HTTP POST tới endpoint `/upload` của backend. Cảm biến được cấu hình sẵn để tăng độ sáng, độ tương phản, và mức bù phơi sáng tự động nhằm thích ứng phần nào với điều kiện thiếu sáng/ngược sáng — đây là nỗ lực xử lý ở tầng firmware, độc lập với chuỗi tiền xử lý ở tầng backend.

Endpoint `/upload` (`backend/app/routers/hardware.py`) nhận ảnh JPEG thô, chạy một chuỗi tiền xử lý bốn bước trước khi đưa vào pipeline nhận dạng: (1) khử nhiễu giữ cạnh (bilateral filter); (2) hiệu chỉnh gamma nhằm kéo sáng vùng tối; (3) CLAHE (cân bằng histogram thích nghi cục bộ) tăng tương phản; (4) làm nét viền bằng kỹ thuật unsharp masking. Ảnh sau tiền xử lý được đưa qua đúng hàm `detect_and_embed()` dùng chung với mọi nguồn ảnh khác trong hệ thống (§2.6c) — nếu khớp được một danh tính (người dùng hoặc khách vãng lai) đang hoạt động/còn hiệu lực, hệ thống ghi nhận sự kiện ra vào qua đúng cơ chế ba lớp chống nhiễu ở §3.3 và trả về lệnh mở; nếu không khớp, lưu một bản ghi Unknown như mọi nguồn ảnh khác.

### 3.8.2 Thử nghiệm hiện trường lần 1 và bài học

Ngày 19/08/2026, nhóm thực hiện thử nghiệm vật lý thật với thiết bị ESP32-CAM đã lắp ráp. Ảnh gốc và ảnh sau tiền xử lý từ lượt thử nghiệm được backend tự động lưu lại (`data/latest_esp32_raw.jpg`, `data/latest_esp32_enhanced.jpg`), xác nhận thiết bị hoạt động đúng như cấu hình firmware (độ phân giải 640×480 khớp `FRAMESIZE_VGA`). Tuy nhiên, bộ phát hiện khuôn mặt không nhận ra được khuôn mặt nào trên cả ảnh gốc lẫn ảnh đã qua tiền xử lý, kể cả sau khi quét thử 24 tổ hợp biến đổi (kết hợp xoay ảnh và điều chỉnh gamma). Quan sát trực tiếp trên ảnh cho thấy bốn nguyên nhân cộng hưởng: khuôn mặt đặt quá sát ống kính, ảnh nhoè do chuyển động, điều kiện ngược sáng mạnh, và ảnh bị xoay 90 độ do hướng gá camera thực tế khác với giả định lúc lắp firmware.

Kết quả này, dù là một kết quả âm về mặt trình diễn, tái hiện độc lập đúng kết luận đã rút ra ở phần thực nghiệm mô hình (Chương 4): mặt quá nhỏ hoặc điều kiện ánh sáng cực đoan là chế độ hỏng chủ đạo của bộ phát hiện, và một chuỗi tiền xử lý ảnh — dù đúng hướng kỹ thuật (khử nhiễu, hiệu chỉnh gamma, CLAHE, làm nét) — không khắc phục được tình trạng thông tin đã mất thật sự ở mức pixel khi điều kiện chụp đã quá xa lý tưởng (§4.4, D2–D5). Đây là bằng chứng thực địa độc lập cho đúng luận điểm đã rút ra từ phòng thí nghiệm, không phải một thất bại cô lập của riêng thiết bị ESP32-CAM.

## 3.9 Dashboard thời gian thực, thống kê, xuất Excel

Trang Dashboard hiển thị luồng webcam kèm khung nhận dạng theo thời gian thực qua kênh WebSocket (§2.5) — chế độ này (Demo Mode) là kênh trình diễn chính của toàn bộ pipeline nhận dạng, và cũng là kênh thay thế cho ESP32-CAM khi cần trình diễn đầy đủ chức năng nhận dạng (§2.6c, §3.8.2). Trang thống kê tổng hợp số lượt vào trong ngày, số khách vãng lai đang có mặt trong tòa nhà (suy ra từ bản ghi `AccessLog` gần nhất của từng khách có hướng `IN`), và biểu đồ số lượt vào/ra theo từng giờ trong ngày. Trang lịch sử ra vào hỗ trợ lọc theo người dùng, khoảng thời gian, hướng sự kiện, và xuất kết quả đã lọc ra file Excel định dạng sẵn (thư viện `openpyxl`) phục vụ báo cáo ngoài hệ thống.

![Hình 3.3](../bao-cao/images/hinh_3_dashboard.png)

**Hình 3.3** — Dashboard: hai thẻ thống kê (lượt vào hôm nay, khách vãng lai đang trong tòa nhà) và biểu đồ lưu lượng theo giờ, dữ liệu từ một phiên vận hành thật của hệ thống. *Nguồn: chụp màn hình hệ thống thật, 21/08/2026.*

## 3.10 Kênh thông báo Telegram

Thiết kế dự kiến: mỗi sự kiện ra/vào của cư dân gửi kèm một tin nhắn văn bản (tên, thời điểm, hướng, camera ghi nhận) tới một kênh Telegram cấu hình sẵn; ảnh khuôn mặt liên quan **không** gửi kèm trực tiếp trong tin nhắn mà chỉ gửi một đường dẫn dẫn về hệ thống nội bộ (yêu cầu đăng nhập mới xem được ảnh) — giữ đúng nguyên tắc dữ liệu sinh trắc học không rời khỏi hạ tầng nội bộ (§5.4, §5.6). Tại thời điểm viết báo cáo này, kênh thông báo Telegram **chưa được hiện thực** trong mã nguồn — đây là hạng mục còn lại trong việc cần làm trước buổi trình diễn (§3.12).

## 3.11 Triển khai

Phương án triển khai đã chốt: giao diện (frontend) triển khai trên một nền tảng hosting công khai (Vercel); backend và hai model nhận dạng chạy tại hạ tầng nội bộ (on-premise), mở ra ngoài qua một đường hầm (tunnel) khi cần truy cập từ ngoài mạng nội bộ; cơ sở dữ liệu chạy tại chỗ hoặc trên một dịch vụ PostgreSQL có hỗ trợ pgvector. Lựa chọn này không phải một giải pháp tạm thời mà củng cố trực tiếp luận điểm dữ liệu sinh trắc học không rời khỏi hạ tầng nội bộ (§5.4): giao diện là tầng không xử lý dữ liệu sinh trắc học nhạy cảm nên đặt ở đâu cũng không ảnh hưởng tới luận điểm đó, còn backend — nơi duy nhất chạm vào ảnh khuôn mặt và embedding — giữ nguyên tại chỗ. Lý do kỹ thuật cụ thể không chọn triển khai backend lên một dịch vụ hosting miễn phí thông thường: dung lượng bộ nhớ cần thiết để nạp hai model (khoảng 191 MB trọng số gốc, gói đầy đủ có thể tới 326 MB) gần chạm giới hạn của các gói miễn phí phổ biến; chi phí tính toán của SCRFD (26,68 GFLOPs/khung hình ở 640×640, §1.3.3) trên hạ tầng CPU dùng chung không đáp ứng được yêu cầu thời gian thực; và việc lưu ảnh đăng ký/duyệt cần một ổ đĩa lưu trữ bền vững mà nhiều gói hosting miễn phí không cung cấp.

## 3.12 Kiểm thử

Hệ thống có 29 hàm kiểm thử tự động: 12 hàm cho ba lớp chống nhiễu (`test_access_control.py` — bao phủ cả ba lớp độc lập lẫn tương tác giữa chúng), 16 hàm cho các cải tiến so khớp đa khung hình (`test_matching_improvements.py`), và 1 hàm kiểm tra sức khỏe dịch vụ (`test_health.py`). Đây là điểm mạnh về quy trình phát triển nên nêu chủ động: phần lõi nghiệp vụ nhạy cảm nhất của hệ thống — logic quyết định một sự kiện ra/vào có được ghi nhận hay không — có bộ kiểm thử tự động bao phủ, không chỉ dựa vào kiểm thử thủ công qua giao diện.

**[Bảng 3.3] Trạng thái hiện thực từng hạng mục**

| Hạng mục | Trạng thái |
|---|---|
| Lõi nhận dạng (detect → align → embed → match) | Hoàn thành |
| Ba lớp chống nhiễu | Hoàn thành |
| Xác thực JWT + RBAC, CRUD người dùng có soft-delete | Hoàn thành |
| Đăng ký tự phục vụ — máy trạng thái 5 bước + liveness | Hoàn thành |
| Đăng ký tự phục vụ — hàng đợi phê duyệt | Hoàn thành |
| Đăng ký tự phục vụ — cơ chế lời mời token (§3.6.4) | Thiết kế, chưa hiện thực |
| Quản lý khách vãng lai | Hoàn thành (còn 1 lỗi cần sửa — `host_user_id` nullable, §3.7) |
| Chống giả mạo — khâu đăng ký (challenge–response) | Hoàn thành |
| Chống giả mạo — khâu nhận dạng (silent anti-spoofing) | Thiết kế, chưa hiện thực (§3.4) |
| Tích hợp phần cứng ESP32-CAM | Hiện thực một phần — đã thử nghiệm hiện trường, chưa qua được bước phát hiện khuôn mặt (§3.8.2) |
| Dashboard thời gian thực, thống kê, xuất Excel | Hoàn thành |
| Kênh thông báo Telegram | Thiết kế, chưa hiện thực (§3.10) |
| Sinh mã QR cho lời mời đăng ký | Thiết kế, chưa hiện thực |
| Đa camera / IP Camera (RTSP) | Ngoài phạm vi TTTN (Chương 6) |
| Tích hợp khóa cửa vật lý | Ngoài phạm vi TTTN (Chương 6) |

Việc còn lại trước buổi trình diễn, ước lượng theo hạng mục: hiện thực chống giả mạo thụ động kèm bảng đo 4 nhóm mẫu (§3.4, ước lượng 2 ngày); cơ chế lời mời token cho cư dân (§3.6.4, 3–4 giờ); sinh mã QR trong giao diện web và in trực tiếp từ trình duyệt (~45 phút); kênh thông báo Telegram dạng văn bản (§3.10, 1–2 giờ); hoàn tất triển khai theo phương án đã chốt (§3.11, 1–2 giờ); cùng hai việc sửa nhỏ có rủi ro thấp — bắt buộc trường `host_user_id` cho khách vãng lai (§3.7), và tự lưu trữ (self-host) model MediaPipe thay vì tải từ CDN ngoài để giữ đúng luận điểm on-premise.

**Một lỗi bổ sung phát hiện và đã sửa trong quá trình kiểm thử thủ công khi chuẩn bị báo cáo này (21/08/2026):** hai endpoint `POST /visitors` (tạo khách vãng lai, §3.7) và `POST /enrollment-requests/{id}/review` (duyệt yêu cầu đăng ký, §3.6.2) truyền thẳng đường dẫn file ảnh (kiểu chuỗi ký tự) vào hàm `detect_and_embed()` — hàm này chỉ nhận mảng ảnh đã giải mã, không nhận đường dẫn. Hậu quả là cả hai thao tác **luôn báo lỗi máy chủ (500) khi có ảnh thật kèm theo**, dù không có thông báo lỗi nào hiển thị cho người dùng gợi ý nguyên nhân — một lỗi không nhìn thấy được cho tới khi thử với dữ liệu thật. Đã sửa bằng cách đọc ảnh qua `cv2.imread()` trước khi gọi hàm, đúng theo mẫu đã dùng ở luồng admin enroll (`services/enrollment.py`) — xác nhận lại bằng cách gọi trực tiếp cả hai endpoint với ảnh thật sau khi sửa, cả hai đều chạy thành công.

---

# CHƯƠNG 4. HOÀN THIỆN MÔ HÌNH NHẬN DẠNG

## 4.1 Vì sao phải hoàn thiện mô hình

Ghép hai model đã huấn luyện sẵn (SCRFD, ArcFace) thành một pipeline rồi báo cáo lại accuracy/FPS đo được là một công việc kỹ thuật (engineering): bất kỳ ai đọc tài liệu của thư viện gốc cũng làm được, và bản thân độ chính xác đo được là thành quả của tác giả huấn luyện model, không phải của người ghép pipeline. Để phần này của đề tài mang giá trị học thuật thay vì chỉ là tích hợp, nhóm xác định hai việc phải làm, độc lập với việc có huấn luyện lại model hay không: (1) hiểu đúng cấu trúc và cơ chế hoạt động của model đang dùng — đã trình bày ở Chương 1 bằng phương pháp tự mổ model thay vì tin vào tài liệu công bố; và (2) xác định chính xác *khi nào* mô hình sai, sai *vì cơ chế gì*, rồi kiểm chứng bằng thí nghiệm xem có can thiệp nào cải thiện được đúng cơ chế đó hay không — đây là nội dung của chương này.

Chương này không nhằm tạo ra một mô hình mới có độ chính xác cao hơn ArcFace gốc — kết quả cho thấy điều ngược lại phần lớn thời gian (§4.7, §4.8). Giá trị học thuật nằm ở quy trình: xuất phát từ một nghịch lý đo được, chẩn đoán đến tận cơ chế bằng các thí nghiệm có thể tự phủ định, rồi mới đề xuất và kiểm chứng can thiệp — thay vì thử ngẫu nhiên các biến thể kiến trúc và giữ lại cái nào tình cờ có số đẹp.

## 4.2 Phương pháp — bảy nguyên tắc

Toàn bộ quá trình nghiên cứu ở chương này tuân thủ bảy nguyên tắc tự đặt ra làm ranh giới giữa nghiên cứu có phương pháp và dò tìm ngẫu nhiên: (N1) *nghịch lý trước, can thiệp sau* — không thêm/bớt lớp nào trước khi trả lời được "hỏng vì cơ chế gì"; (N2) *ghi dự đoán trước khi chạy thí nghiệm*, có dấu thời gian, không sửa lại sau khi thấy kết quả, để chặn việc hợp lý hoá ngược; (N3) *mỗi can thiệp phải có một dòng đối chứng* — làm cùng khối lượng thay đổi nhưng thiếu đúng cơ chế đang xét; (N4) *kết quả âm được giữ nguyên trong báo cáo*, không loại bỏ hay diễn giải lại cho khớp kỳ vọng ban đầu; (N5) *chống rò rỉ dữ liệu bằng code* — script huấn luyện tự kiểm tra bằng lệnh `assert` rằng tập huấn luyện không giao với tập đánh giá, không dựa vào việc tự nhớ; (N6) *mỗi biến thể kiến trúc dùng ngưỡng so khớp riêng* — vì đổi kiến trúc là đổi thang giá trị cosine similarity, dùng chung một ngưỡng cho nhiều kiến trúc khác nhau là lỗi phương pháp; (N7) *trước khi kết luận, liệt kê mọi cách giải thích khác cho cùng kết quả và loại từng cách bằng số đo*, không chỉ chọn cách giải thích thuận tiện nhất.

## 4.3 Hạ tầng đo và bộ dữ liệu

Toàn bộ thí nghiệm trong chương này dùng chung một bộ hạ tầng đo (`notebooks/eval_common.py`) với ba thành phần thay thế được độc lập (detector, embedder, bộ suy giảm ảnh), cho phép đổi từng thành phần mà không phải viết lại quy trình đo. Bộ dữ liệu là LFW (Labeled Faces in the Wild), gồm một gallery 20 danh tính được đăng ký vào chính hệ thống thật (qua đúng đường API `POST /users` đi qua, không phải một bản sao riêng dựng cho báo cáo) và một tập 50 danh tính không đăng ký (64 ảnh) dùng riêng để đo tỉ lệ chấp nhận nhầm (FAR). Ảnh kiểm thử được suy giảm theo ba mức có kiểm soát mô phỏng điều kiện camera thực tế kém lý tưởng: mờ đều (`blur13`, dùng làm dòng đối chứng vô hại theo N3), mặt thu nhỏ (`small28`), và tổ hợp mặt thu nhỏ kèm mờ (`small24_blur7`, điều kiện suy giảm nặng nhất, gọi tắt `mixed_hard`). Seed cố định (42), danh sách ảnh đầy đủ lưu tại `data/dataset_manifest.json`, đảm bảo tái lập được toàn bộ số liệu.

Một bước kiểm tra sức khỏe bắt buộc chạy tự động trước mỗi lần đo: hàm `sanity_check_embedder()` đo cách biệt giữa khoảng cách nội-danh-tính (intra) và khoảng cách liên-danh-tính (inter) trên vài ảnh enrollment, và dừng hẳn script nếu cách biệt nhỏ hơn 0,30 — cơ chế này từng bắt được một lỗi thật: hai mạng ArcFace và AdaFace nhận ảnh theo thứ tự kênh màu ngược nhau (RGB/BGR), một lỗi không làm chương trình sập mà chỉ âm thầm làm xấu đi kết quả đo.

## 4.4 Chẩn đoán: mô hình sai ở đâu, sai vì sao

Số đo cơ bản cho thấy một nghịch lý cần giải thích: recall giữ nguyên gần như tuyệt đối (0,9943) dưới điều kiện `blur13` nhưng tụt mạnh xuống 0,53 (ArcFace) khi mặt bị thu nhỏ kèm mờ (`mixed_hard`) — hai phép suy giảm này về mặt tín hiệu đều là lọc thông thấp, nhưng gây hậu quả rất khác nhau. Năm thí nghiệm chẩn đoán được thiết kế nối tiếp nhau, mỗi thí nghiệm thu hẹp không gian giả thuyết còn lại cho thí nghiệm sau, đều đăng ký dự đoán trước khi chạy (N2):

**D1 — vai trò thật của lớp fully-connected cuối.** 29,47% tham số của IResNet-50 (12.845.056/43.585.600) nằm trong một lớp `Linear(25088→512)` duy nhất — dòng kiến trúc CNN tổng quát đã bỏ lớp tương đương này từ năm 2015 để thay bằng Global Average Pooling, nhưng dòng nhận dạng khuôn mặt vẫn giữ. Đo trực tiếp trọng số của lớp này (không cần chạy ảnh nào) cho thấy mạng phân bổ trọng số không đều theo vị trí không gian — chênh lệch 2,10 lần giữa ô mạnh nhất và yếu nhất trên lưới 7×7, và bản đồ trọng số khớp với giải phẫu khuôn mặt sau khi align (vùng mũi/miệng mạnh nhất, vùng trán/nền yếu nhất) — một cấu trúc không được lập trình vào mạng mà tự xuất hiện từ dữ liệu, gián tiếp xác nhận chất lượng của bước align 5 điểm landmark. Tuy vậy mức chênh lệch 2,10 lần là quá nhỏ để biện minh cho 12,85 triệu tham số: cùng hiệu ứng có thể tái tạo bằng một lớp tích chập chiều sâu (GDC) chỉ tốn khoảng 26 nghìn tham số — rẻ hơn gần 500 lần — dẫn tới một dự đoán cụ thể được kiểm chứng ở §4.5 (GDC không thua GAP).

**D2 — mặt nhỏ và ảnh mờ hỏng theo hai cơ chế khác nhau?** Đo phân kỳ của activation qua từng tầng mạng giữa ảnh sạch và ảnh suy giảm (đã chuẩn hoá theo mức phân kỳ sẵn có ngay ở đầu vào, để tách phần do mạng khuếch đại khỏi phần đã khác biệt từ mức pixel), có dòng đối chứng `blur13`. Kết quả cho một quan sát không nằm trong dự đoán ban đầu nhưng quan trọng hơn mọi phán định dự kiến: hệ số khuếch đại nhiễu loạn ở tầng cuối gần như bằng nhau cho cả ba điều kiện (khoảng 3,8 lần) — tức mạng không phản ứng đặc biệt với mặt nhỏ, nó khuếch đại mọi nhiễu loạn theo cùng một hệ số; toàn bộ chênh lệch giữa "vô hại" (`blur13`) và "chí mạng" (`mixed_hard`) đã có sẵn ở mức pixel, trước khi mạng chạm vào ảnh.

**D3–D5 — tách "mất thông tin thật" khỏi "chỉ là thống kê lạ".** Ba thí nghiệm tiếp theo (hiệu chỉnh lại BatchNorm cho phù hợp phân bố ảnh suy giảm; so sánh các phương pháp resize ảnh nhỏ về 112×112; và một thí nghiệm làm mượt bằng nội suy kiểu `nearest` để đóng câu hỏi còn để ngỏ ở D4) cùng nhắm vào một câu hỏi: chênh lệch quan sát được ở D2 là do ảnh mặt nhỏ đã *mất thông tin thật sự* (không thể khôi phục bằng bất kỳ phép biến đổi nào), hay chỉ là một *phân bố thống kê lạ* mà mạng chưa từng thấy khi huấn luyện (có thể khắc phục bằng tiền xử lý phù hợp hơn)? Kết quả D5 loại bỏ dứt điểm giả thuyết "chỉ là thống kê lạ" (ký hiệu H_shift) tại điểm vận hành thực tế của hệ thống (mặt 11 px), bằng một thí nghiệm không thể bị lật lại theo hướng "có lẽ phép biến đổi đã vô tình thêm thông tin" — vì phép làm mượt dùng trong thí nghiệm không tạo thêm thông tin về nguyên lý. Kết luận cuối: **mặt nhỏ là chế độ hỏng chủ đạo của mô hình, không phải ảnh mờ** — và phần thông tin bị mất khi mặt quá nhỏ là mất thật, không khắc phục được chỉ bằng đổi cách tiền xử lý ảnh.

Chi tiết đầy đủ của cả năm thí nghiệm — bao gồm toàn bộ bảng đối chiếu dự đoán/kết quả và các cách giải thích khác đã bị loại theo N7 — được lưu tại tài liệu chẩn đoán chuyên biệt, ngoài phạm vi trình bày của quyển này.

## 4.5 Can thiệp cấu trúc — cắt và ghép mạng

Dựa trên chẩn đoán ở §4.4, nhóm định nghĩa và đo đủ 12 biến thể kiến trúc, chia làm ba nhóm, toàn bộ đều chưng cất (distillation) từ cùng một teacher AdaFace IR-50 (MS1MV2) — lý do dùng AdaFace làm teacher thay vì ArcFace ở phần nghiên cứu này (khác với model ArcFace chạy trong sản phẩm) được giải thích ở §4.10.

**[Bảng 4.1] Mười hai biến thể kiến trúc — F1 đo trên `mixed_hard`, so với đối chứng E0**

| Biến thể | Can thiệp | Tham số | Δ tham số | F1 clean | F1 mixed_hard | Δ so E0 (pp) |
|---|---|---|---|---|---|---|
| E0 *(đối chứng — chưng cất, không đổi kiến trúc)* | — | 43.585.600 | — | 0,9975 | 0,6900 | — |
| E1 | GAP thay Flatten+FC | 31.002.688 | −28,9% | 0,9772 | 0,4230 | **−26,70** |
| E2 | GDC (depthwise) thay Flatten+FC | 31.028.800 | −28,8% | 0,9958 | 0,5295 | **−16,05** |
| E3 | Cắt stage3: 14→8 khối | 36.496.960 | −16,3% | 0,9963 | 0,6139 | **−7,61** |
| E4 | IR-26 (giảm đều mọi stage) | 26.679.040 | −38,8% | 0,9941 | 0,5519 | **−13,81** |
| E5 | GDC + cắt stage3 | 23.940.160 | −45,1% | 0,9878 | 0,4866 | **−20,34** |
| E0_aug | E0 + huấn luyện với 50% ảnh suy giảm | 43.585.600 | — | 0,9975 | 0,7655 | **+7,55** |
| E6 | Thêm cổng SE (Squeeze-Excitation) | 43.814.872 | +0,53% | 0,9975 | 0,7125 | **+2,25** |
| E7 | Head hợp nhất đa tầng (tap stage 2+3+4) | 31.200.064 | −28,4% | 0,9219 | 0,3166 | **−37,34** |
| E8 | Thêm 4 khối (đối chứng âm, ngược hướng E3) | 48.311.360 | +10,8% | 0,9975 | 0,6892 | **−0,08** |

*Nguồn: `notebooks/15_eval_variants.py`, kết quả đầy đủ và khoảng tin cậy bootstrap ở tài liệu can thiệp chuyên biệt.*

![Hình 4.1](../bao-cao/images/hinh_4_1_pareto.png)

**Hình 4.1** — Biểu đồ Pareto: F1 (`mixed_hard`) đối chiếu số tham số (trái) và độ trễ suy luận batch=1 (phải), toàn bộ 12 biến thể kiến trúc. *Nguồn: `notebooks/15_eval_variants.py`, `data/eval/figures/distill_pareto.png`.*

Kiểm định bằng khoảng tin cậy bootstrap (2000 lần lặp lại lấy mẫu) xác nhận phần lớn khác biệt giữa các biến thể có ý nghĩa thống kê, với hai ngoại lệ quan trọng cần nêu cùng bảng số liệu thay vì chỉ nêu ở cuối chương: cặp **E4 so với E2 không có ý nghĩa thống kê** (khoảng tin cậy 95% của hiệu số phủ giá trị 0), nên xếp hạng đúng giữa các biến thể nhóm BỚT là E3 > {E4 ≈ E2} > E5 > E1 chứ không phải một chuỗi thứ bậc chặt; và cải thiện của **E6 so với E0 (+2,25 điểm phần trăm) chỉ sát ngưỡng ý nghĩa thống kê** (p ≈ 0,045, khoảng tin cậy [+0,02; +4,67] chạm sát biên 0).

## 4.6 Bốn phát hiện chính

**(1) Cắt độ sâu mạng hiệu quả hơn cắt lớp fully-connected ở cùng mức tiết kiệm tham số** — kết quả đi ngược trực giác thông thường (thường cho rằng lớp FC cuối "chỉ tổng hợp", ít quan trọng hơn các tầng tích chập sâu). E3 (cắt riêng stage3 từ 14 xuống 8 khối, tiết kiệm 16,3% tham số) chỉ mất 7,61 điểm phần trăm F1 so với E0, trong khi E1/E2 (thay Flatten+FC bằng GAP/GDC, tiết kiệm tham số tương đương ~29%) mất tới 26,70/16,05 điểm phần trăm.

**(2) GDC thu hẹp khoảng cách so với GAP nhưng không xoá được hoàn toàn** — đúng như dự đoán từ D1: E2 (GDC) hơn E1 (GAP) 10,64 điểm phần trăm trên `mixed_hard` (khoảng tin cậy [7,62; 13,71], có ý nghĩa thống kê vững chắc), xác nhận lớp FC mã hoá một phần thông tin theo vị trí không gian mà một lớp depthwise rẻ hơn gần 500 lần có thể tái tạo phần lớn, nhưng không toàn bộ.

**(3) Cắt lớp FC (không phải mạng nói chung) đặc biệt nhạy với suy giảm ảnh** — chênh lệch giữa các biến thể nhóm BỚT nới rộng thêm khi điều kiện ảnh xấu đi, thay vì giữ tỉ lệ cố định như trên ảnh sạch: cùng là "cắt tham số ở đâu đó trong mạng", cắt lớp mã hoá vị trí không gian gây thiệt hại tăng dần khi tín hiệu danh tính đã yếu sẵn do ảnh suy giảm, trong khi cắt độ sâu (giảm số khối lặp lại của cùng một loại xử lý) ít nhạy cảm hơn với điều kiện ảnh.

**(4) `final_loss` lúc huấn luyện dự đoán gần như tuyệt đối độ bền dưới suy giảm** — mức độ một biến thể khớp được đầu ra của teacher trên ảnh sạch lúc huấn luyện (đo bằng giá trị loss cuối) dự đoán đúng thứ hạng độ bền dưới suy giảm của chính biến thể đó trên toàn bộ 9 điểm đo (tương quan hạng Spearman ρ = 0,983). Đây là một chỉ số rẻ (không cần chạy qua bộ ảnh suy giảm) có thể dùng để sàng lọc nhanh các biến thể kiến trúc mới trước khi đầu tư đo đầy đủ.

## 4.7 Quên do chưng cất — một phát hiện không nằm trong kế hoạch ban đầu

Dòng đối chứng E0 — chưng cất từ teacher AdaFace IR-50 sang một mạng học sinh **cùng kiến trúc, không cắt bớt gì** — đáng lẽ phải giữ nguyên gần như toàn bộ chất lượng của teacher, vì không có gì trong kiến trúc bị thay đổi. Thực tế đo được: F1 trên `mixed_hard` tụt từ 0,8434 (AdaFace teacher gốc, đo ở §4.9) xuống còn 0,6900 ở E0 — mất 15,3 điểm phần trăm mà không đổi một lớp kiến trúc nào. Phát hiện này buộc phải đổi lại toàn bộ khung so sánh của chương: **mọi Δ ở Bảng 4.1 chỉ có ý nghĩa khi so với E0, không phải so với AdaFace gốc** — bản thân quy trình chưng cất trên một tập ảnh sạch, hẹp đã là một nguồn suy giảm độc lập, tách biệt hoàn toàn khỏi việc cắt/ghép kiến trúc.

Một thí nghiệm bổ sung, E0_aug — chưng cất với cùng kiến trúc như E0 nhưng 50% ảnh huấn luyện được suy giảm chủ động — hồi phục lại một phần đáng kể khoảng cách này: F1 `mixed_hard` tăng từ 0,6900 lên 0,7655 (tương đương hồi phục ~49% khoảng cách 15,3 điểm phần trăm ban đầu), trong khi F1 trên ảnh sạch giữ nguyên tuyệt đối (0,9975, giống hệt E0 ở mọi lần lặp bootstrap). Huấn luyện thêm với số epoch dài hơn (E0_aug_ext) hồi phục thêm 2,61 điểm phần trăm (đạt 0,7916), còn cách teacher gốc 5,18 điểm phần trăm. Đối chiếu văn liệu cho thấy kỹ thuật "chưng cất kèm mô hình suy giảm tổng hợp ảnh độ phân giải thấp" đã được một số công trình công bố trước đó cho bài toán nhận dạng khuôn mặt độ phân giải thấp — đóng góp của phần này trong đề tài không nằm ở việc đề xuất một kỹ thuật mới, mà ở việc **tách bạch và đo riêng được một nguồn suy giảm (quên do chưng cất) mà các thí nghiệm cắt/ghép kiến trúc trước đó đã vô tình gộp chung vào kết quả** — một phân biệt cần thiết cho khung novelty nếu phần này được viết thành bài báo hội nghị (Chương 6).

## 4.8 Kết quả âm được giữ nguyên

Theo nguyên tắc N4, ba kết quả không như kỳ vọng ban đầu được giữ nguyên trong báo cáo thay vì loại bỏ:

- **E7 (head hợp nhất đa tầng) thua đối chứng 37,34 điểm phần trăm** — đây là biến thể duy nhất trong 12 biến thể có kết quả tệ hơn hẳn mọi biến thể khác, kể cả các biến thể cắt tham số mạnh nhất. Giả thuyết ban đầu (D3–D5 gợi ý tầng nông mất thông tin sớm, nên cho head nhìn thấy cả tầng nông lẫn tầng sâu có thể tận dụng được) bị lật ngược bởi một thí nghiệm chẩn đoán bổ sung (E7-D1): tầng nông thực ra *kém bền hơn* tầng sâu dưới suy giảm ảnh, nên hợp nhất thêm tín hiệu từ tầng nông đưa thêm nhiễu vào head thay vì thông tin hữu ích. Huấn luyện dài hơn (E7b, 12 epoch) hội tụ tốt trên ảnh sạch (F1 = 0,9599) nhưng không cải thiện được độ bền dưới suy giảm (F1 `mixed_hard` = 0,3208) — xác nhận đây là vấn đề cơ chế kiến trúc, không phải do huấn luyện chưa đủ.
- **E8 (thêm 4 khối, đối chứng âm) gần như trùng E0** (−0,08 điểm phần trăm, khoảng tin cậy phủ 0 rõ ràng, p = 0,944) — đúng vai trò một đối chứng âm: thêm tham số theo hướng ngược lại E3 (E3 cắt bớt, E8 thêm vào) không tự động cải thiện gì, xác nhận cải thiện của E3 đến từ việc cắt đúng chỗ dư thừa chứ không phải hiệu ứng ngẫu nhiên của việc thay đổi số khối.
- **AdaFace thua ArcFace trên chỉ số mà AdaFace được thiết kế để mạnh hơn** (§1.5, §4.9) — cơ chế margin thích nghi theo chất lượng ảnh của AdaFace không chuyển hoá thành độ bền tốt hơn dưới suy giảm ảnh trong phép đo cụ thể của đề tài này.

## 4.9 So sánh ba mô hình embedding và ablation align

**[Bảng 4.2] So sánh F1 ở hai điều kiện, ba mô hình trích đặc trưng, cùng SCRFD + align 5 điểm**

| Model | F1 (ảnh sạch) | F1 (suy giảm nặng, `mixed_hard`) | Δ (pp) |
|---|---|---|---|
| ArcFace (`w600k_r50`) | 0,9975 | 0,8996 | −9,79 |
| AdaFace (IR-50, MS1MV2) | 0,9975 | 0,8434 | −15,41 |
| FaceNet | 0,9778 | 0,6106 | −36,72 |

Mỗi model dùng ngưỡng so khớp riêng theo N6 — thang giá trị cosine similarity không tương đương giữa các kiến trúc khác nhau, dùng chung một ngưỡng cho cả ba là lỗi phương pháp.

Một thí nghiệm ablation riêng lượng hóa đúng phần đóng góp của bước align (§1.2, §1.3.2): bỏ hẳn phép biến đổi hình học 5 điểm landmark (thay bằng crop thô theo bounding box) làm cách biệt giữa khoảng cách nội-danh-tính và liên-danh-tính tụt 10,47 điểm phần trăm; trong khi đổi hẳn detector (từ SCRFD sang một detector khác) chỉ làm lệch 0,96 điểm phần trăm. Chênh lệch một bậc độ lớn giữa hai con số này cho thấy **cách thực hiện align quan trọng hơn việc chọn detector nào** trong toàn bộ pipeline nhận dạng — một kết luận có giá trị thực hành trực tiếp: đầu tư cải thiện chất lượng align mang lại lợi ích lớn hơn nhiều so với đổi sang một detector "tốt hơn" trên giấy tờ.

Đo chi tiết theo từng chế độ hỏng cụ thể (không gộp chung vào một điều kiện "suy giảm") xác nhận lại đúng kết luận của D2/D5 (§4.4): recall giữ 0,9943 dưới `blur13` nhưng tụt xuống 0,5267 khi mặt còn 24 px — mặt nhỏ là kẻ thù số một của độ chính xác, không phải ảnh mờ.

Cải tiến gộp nhiều embedding từ nhiều khung hình (thay vì chỉ giữ embedding của khung hình cuối như thiết kế guard n-frame ban đầu), có trọng số theo chất lượng ảnh (dựa trên norm embedding thô — cơ sở lý thuyết ở §1.4.5), giảm tỉ lệ từ chối nhầm (FRR) từ 0,0484 xuống 0,0214 khi chỉ gộp đơn thuần, và xuống 0,0089 khi thêm trọng số chất lượng, ở điều kiện ảnh suy giảm nặng. Hệ số tương quan giữa norm embedding thô và giá trị similarity đo được là +0,42 ở điều kiện suy giảm so với chỉ +0,12 ở điều kiện sạch — xác nhận tín hiệu chất lượng từ norm có giá trị phân biệt cao hơn đúng ở điều kiện khó, nơi nó cần thiết nhất.

## 4.10 Cấu hình mô hình chốt cho sản phẩm

Sản phẩm SmartGate (Chương 3, Chương 5) chạy **SCRFD `det_10g` cho phát hiện + căn chỉnh, ArcFace `w600k_r50` (IResNet-50 nguyên bản, không cắt) cho trích đặc trưng, ngưỡng so khớp 0,35, có cơ chế gộp embedding đa khung hình theo trọng số chất lượng (§4.9)**. Không một biến thể nào trong 12 biến thể kiến trúc ở §4.5 được đưa vào production.

Hai điều cần giải thích tường minh, vì cả hai đều là câu hỏi phản biện gần như chắc chắn sẽ được đặt ra:

**Vì sao không dùng một trong các biến thể đã nghiên cứu?** Vì bản thân quy trình chưng cất — bước bắt buộc để có được một checkpoint PyTorch có thể cắt/ghép lớp — đã làm mất 15,3 điểm phần trăm F1 so với teacher gốc ngay ở dòng đối chứng E0, trước khi tính đến bất kỳ thay đổi kiến trúc nào (§4.7). Không biến thể nào trong 12 biến thể vượt qua được chính đối chứng E0 của nó theo nghĩa tiệm cận lại chất lượng của model gốc đang chạy trong sản phẩm — kể cả E6, biến thể duy nhất tốt hơn E0, chỉ đạt 0,7125 trên `mixed_hard`, vẫn thấp hơn ArcFace sản phẩm (0,8996) gần 19 điểm phần trăm. Nghiên cứu ở chương này trả lời câu hỏi khoa học "cắt/ghép ở đâu trong kiến trúc IResNet-50 giữ được độ bền tốt nhất dưới suy giảm ảnh", không nhằm tạo ra một model nhẹ hơn để thay thế model đang chạy tốt trong sản phẩm.

**Vì sao sản phẩm dùng ArcFace còn phần nghiên cứu dùng teacher AdaFace?** Hai lựa chọn phục vụ hai mục đích khác nhau. ArcFace (`w600k_r50`, dạng ONNX từ gói `buffalo_l`) là lựa chọn cho sản phẩm vì đã có sẵn dưới dạng suy luận tối ưu (ONNX Runtime), không cần huấn luyện lại, và đo được ổn định hơn AdaFace dưới điều kiện suy giảm ảnh (§4.9, Bảng 4.2). AdaFace IR-50 (checkpoint MS1MV2, định dạng PyTorch) được chọn làm teacher cho phần nghiên cứu kiến trúc vì đây là điều kiện kỹ thuật bắt buộc: cắt/ghép lớp bên trong mạng đòi hỏi truy cập trực tiếp vào đồ thị tính toán và trọng số ở dạng PyTorch có thể chỉnh sửa — ArcFace chỉ có sẵn dưới dạng ONNX đã đóng băng đồ thị, không phù hợp cho việc thử nghiệm kiến trúc.

## 4.11 Hạn chế của phần nghiên cứu

Bốn giới hạn cần đọc cùng các kết luận ở trên, không tách rời xuống một mục riêng cuối chương: (1) toàn bộ kết luận về độ bền dưới suy giảm dựa trên suy giảm tổng hợp áp lên ảnh LFW (mờ, thu nhỏ mô phỏng bằng phép biến đổi số), không phải ảnh chụp trực tiếp từ camera thực tế trong điều kiện thiếu sáng/nén JPEG thật; (2) ngưỡng so khớp 0,35 dùng cho model sản phẩm được chọn tối ưu trên chính tập dữ liệu dùng để báo cáo (không phải một tập giữ riêng hoàn toàn độc lập), nên mức cải thiện 2,16 điểm phần trăm so với ngưỡng mặc định là giới hạn trên có phần lạc quan; (3) không có phép đo nào về độ trôi (drift) của độ chính xác theo thời gian triển khai thực tế; (4) gallery 20 danh tính dùng để đo FAR trong toàn chương là quy mô nhỏ — số cặp so sánh sai tăng theo cỡ gallery, nên FAR = 0,0000 đo được cần đọc cùng giới hạn này (đã nêu ở §1.1), không tự suy rộng cho quy mô triển khai lớn hơn nhiều lần.

---

# CHƯƠNG 5. KẾT QUẢ ĐẦU RA VÀ ĐÁNH GIÁ TIỀM NĂNG THƯƠNG MẠI HOÁ

## 5.1 Kết quả đầu ra

Đề tài tạo ra ba nhóm sản phẩm cụ thể. **Sản phẩm phần mềm** gồm hệ thống SmartGate hoàn chỉnh: lõi nhận dạng thời gian thực, ba lớp chống nhiễu, xác thực/phân quyền, quản lý người dùng có soft-delete, quản lý khách vãng lai, đăng ký tự phục vụ kèm liveness trên trình duyệt, hàng đợi phê duyệt, dashboard thống kê thời gian thực, xuất báo cáo Excel, và một endpoint tích hợp phần cứng ESP32-CAM (trạng thái hiện thực chi tiết ở Bảng 3.3, Chương 3). **Kết quả nghiên cứu** gồm việc tự kiểm chứng cấu trúc hai mô hình pretrained bằng phương pháp đo trực tiếp thay vì tin vào tài liệu công bố (Chương 1), và một chuỗi thí nghiệm chẩn đoán + can thiệp có phương pháp trên 12 biến thể kiến trúc cùng các phát hiện đi kèm (Chương 4). **Bộ tài liệu kỹ thuật** gồm đặc tả yêu cầu, thiết kế use case, thiết kế cơ sở dữ liệu đã chuẩn hoá tới 3NF, thiết kế API, cùng toàn bộ nhật ký thí nghiệm và log gốc phục vụ tái lập kết quả.

## 5.2 Đánh giá hiệu năng vận hành

Tốc độ xử lý đo được trên pipeline thời gian thực (webcam, đồng thời chạy phát hiện + nhận dạng + truyền WebSocket): **22,4 khung hình/giây trung bình ở trạng thái ổn định, đỉnh 35,6 khung hình/giây** (log gốc `data/logs/fps_bcdk2.txt`, `fps_bcdk2_run2.txt`), vượt tiêu chí tối thiểu FPS ≥ 15 đặt ra từ đặc tả yêu cầu ban đầu (§2.1). Hệ thống có 29 hàm kiểm thử tự động bao phủ ba lớp chống nhiễu (12 hàm), các cải tiến so khớp đa khung hình (16 hàm), và kiểm tra sức khỏe dịch vụ (1 hàm).

**Phạm vi nghiệm thu thực tế cần nêu rõ:** luồng nhận dạng qua webcam (Demo Mode trên Dashboard) đã kiểm chứng đầy đủ, đạt các chỉ tiêu hiệu năng và độ chính xác nêu ở Chương 4. Luồng qua ESP32-CAM đã có thử nghiệm hiện trường thật nhưng chưa đưa được một khuôn mặt nào tới bước nhận dạng thành công do điều kiện chụp thực tế (§3.8) — buổi trình diễn cuối kỳ vì vậy trình diễn đầy đủ pipeline nhận dạng qua kênh webcam, kênh ESP32-CAM trình diễn ở mức gửi ảnh và tiền xử lý, chưa tới bước nhận dạng ra danh tính.

## 5.3 Định vị sản phẩm và ngữ cảnh triển khai

SmartGate được định vị cho quy mô một tòa nhà/khu dân cư đơn lẻ (chung cư, văn phòng vừa và nhỏ) với một hoặc vài điểm ra vào, nơi bài toán chính là kiểm soát danh tính có kèm quản lý khách vãng lai và tự phục vụ đăng ký — khác với các hệ thống chấm công quy mô doanh nghiệp lớn tập trung vào tích hợp nhân sự/bảng lương. Kiến trúc lõi nhận dạng độc lập với nguồn ảnh (§2.6c) và thiết kế dữ liệu tách riêng người dùng thường trú/khách vãng lai (§2.4) là hai đặc điểm hỗ trợ trực tiếp cho định vị này: một điểm ra vào mới (thêm camera, thêm ESP32-CAM) không đòi hỏi thay đổi lõi xử lý, chỉ cần thêm một nguồn ảnh tuân theo cùng hợp đồng dữ liệu.

## 5.4 So sánh với giải pháp thương mại

So sánh giá trực tiếp với các gói dịch vụ chấm công/kiểm soát ra vào thương mại (kiểu ZKTeco, Hikvision) đòi hỏi hai điều kiện tiên quyết mà đề tài chưa đáp ứng được: một mức độ tin cậy phần cứng đã kiểm chứng ở quy mô vận hành thật, và một tập tính năng có thể chứng minh tương đương. Cả hai nền tảng thương mại kể trên trên thực tế đều đã có module quản lý khách vãng lai và một số hình thức tự đăng ký — nên so sánh theo trục "có/không có tính năng" không phản ánh đúng khác biệt thật giữa hai loại giải pháp. Đề tài vì vậy chọn so sánh theo hai trục khác, đo được và có nguồn xác định:

- **Vị trí xử lý dữ liệu sinh trắc học.** SmartGate xử lý và lưu trữ toàn bộ ảnh khuôn mặt, embedding, và log nhận dạng tại hạ tầng nội bộ (on-premise) — không có bước nào trong pipeline nhận dạng gửi dữ liệu sinh trắc học ra một dịch vụ đám mây bên thứ ba. Đây là một đặc điểm có thể kiểm chứng trực tiếp trong mã nguồn, khác với các gói SaaS thương mại thường xử lý nhận dạng trên hạ tầng của nhà cung cấp.
- **Tùy biến nghiệp vụ và tích hợp sẵn luồng khách/tự đăng ký** trong cùng một hệ thống, không cần mua thêm module hoặc tích hợp bên thứ ba.

## 5.5 Chi phí linh kiện thực tế của bản dựng

Đây là dữ kiện mô tả sản phẩm hiện có, không phải một tuyên bố cạnh tranh về giá: chi phí phần cứng của bản dựng thử nghiệm hiện tại gồm một board ESP32-CAM và các linh kiện phụ trợ tối thiểu để cấp nguồn và gắn cố định — không bao gồm chi phí một máy chủ chạy suy luận (hiện dùng máy tính cá nhân của nhóm), vỏ hộp đạt chuẩn độ bền/an toàn theo quy định (chưa có), hay chi phí lắp đặt/bảo trì. Con số này không thể dùng để so sánh trực tiếp với giá một hệ thống thương mại trọn gói, vì hệ thống thương mại đã bao gồm toàn bộ các hạng mục còn thiếu vừa liệt kê.

## 5.6 Tuân thủ pháp lý về dữ liệu sinh trắc học

Ảnh khuôn mặt và vector embedding là dữ liệu cá nhân nhạy cảm theo quy định pháp luật Việt Nam về bảo vệ dữ liệu cá nhân (Nghị định 13/2023/NĐ-CP). Phạm vi đồ án hiện áp dụng một chính sách lưu trữ đơn giản: ảnh đăng ký (`FaceEmbedding`) lưu trong suốt vòng đời sử dụng, gắn với trạng thái hoạt động của người dùng; ảnh của các trường hợp không xác định danh tính (UnknownLog) có chính sách xoá tự động sau một khoảng thời gian cấu hình được (đề xuất 30 ngày) nhằm giảm thiểu việc lưu trữ dữ liệu sinh trắc học không cần thiết của người không xác định. Đây là một giả định/phạm vi có chủ đích của đồ án — một hệ thống triển khai thực tế sẽ cần thêm cơ chế xin sự đồng ý (consent) tường minh của người dùng trước khi thu thập ảnh khuôn mặt, và một chính sách tuân thủ đầy đủ hơn theo đúng các điều khoản cụ thể của Nghị định 13/2023/NĐ-CP — nằm ngoài phạm vi hiện thực của đề tài, được ghi nhận như một điều kiện cần cho thương mại hoá ở §5.7.

## 5.7 Điều kiện cần để thương mại hoá

Đối chiếu giữa trạng thái hiện tại của sản phẩm (Bảng 3.3, Chương 3) và một sản phẩm thương mại thật, năm điều kiện sau đây chưa được đáp ứng, xếp theo mức độ ưu tiên khắc phục:

1. **Độ tin cậy phần cứng** — kênh ESP32-CAM chưa qua được bước phát hiện khuôn mặt trong thử nghiệm hiện trường thật (§3.8); một sản phẩm thương mại cần phần cứng đã kiểm chứng ổn định qua nhiều điều kiện ánh sáng/góc lắp đặt.
2. **Chống giả mạo ở khâu nhận dạng** — hiện chỉ có tại khâu đăng ký (§1.6, §3.4); một hệ thống kiểm soát ra vào thương mại cần chống giả mạo tại đúng điểm ra/vào.
3. **Kiểm thử ở quy mô lớn hơn** — gallery 20 danh tính (§4.9) và tập kiểm thử LFW không phản ánh đầy đủ sự đa dạng của một cộng đồng cư dân thật.
4. **Hỗ trợ vận hành** — chưa có quy trình giám sát lỗi thời gian thực, sao lưu dữ liệu, hay kênh hỗ trợ kỹ thuật cho người vận hành cuối.
5. **Tuân thủ pháp lý đầy đủ** — chính sách đồng ý và lưu trữ dữ liệu sinh trắc học hiện chỉ là một giả định phạm vi đồ án (§5.6), chưa đối chiếu đầy đủ với quy định pháp luật hiện hành.

---

# CHƯƠNG 6. ĐỊNH HƯỚNG MỞ RỘNG CHO ĐỒ ÁN TỐT NGHIỆP

## 6.1 Nguyên tắc phân định phạm vi

Ranh giới giữa những gì đề tài đã hoàn thành và những gì để lại cho đồ án tốt nghiệp (ĐATN) được đặt theo hai tiêu chí: (1) hạng mục đòi hỏi thời gian kiểm thử vượt quá khung thời gian của một học kỳ thực tập (ví dụ kiểm thử phần cứng lặp lại nhiều vòng, thu thập dữ liệu quy mô lớn), và (2) hạng mục mở rộng phạm vi bài toán ra ngoài một tòa nhà/khu dân cư đơn lẻ (ví dụ ứng dụng di động, đa điểm ra vào tập trung). Phần đào sâu mô hình (Chương 4) cũng được xếp một phần vào ĐATN — không phải vì đã hết ý tưởng, mà vì các hướng còn lại (mở rộng bộ dữ liệu kiểm thử, viết bài báo hội nghị) cần một khung thời gian nghiên cứu dài hơn để làm nghiêm túc.

## 6.2 Ưu tiên 1 — Hoàn thiện tích hợp phần cứng ESP32-CAM

Thử nghiệm hiện trường lần 1 (§3.8) đã xác định rõ nguyên nhân thất bại (mặt quá sát ống kính, nhoè chuyển động, ngược sáng, xoay do hướng gá) — đây là các nguyên nhân đã có tiền lệ trong chẩn đoán mô hình (Chương 4: mặt nhỏ là chế độ hỏng chủ đạo), nên hướng khắc phục ưu tiên là điều chỉnh khoảng cách/góc lắp đặt và sửa chuỗi tiền xử lý (bắt đầu từ lỗi gamma ở §3.12) trước khi tính tới đổi cảm biến. *(Lưu ý đọc lại ghi chú của giảng viên hướng dẫn có nhắc tới "camera HIC" — ký hiệu này chỉ phần tích hợp/tương tác phần cứng nói chung của đề tài, tức đúng hạng mục ESP32-CAM này, không phải một thiết bị của hãng Hikvision.)*

## 6.3 Ưu tiên 2 — Ứng dụng di động cho cư dân

Một ứng dụng di động cho phép cư dân xem lịch sử ra/vào của chính mình, nhận thông báo khi có khách đến, và quản lý lời mời khách vãng lai trực tiếp (thay vì phải qua admin tại quầy) là hướng mở rộng tự nhiên của cơ chế lời mời token đã thiết kế cho luồng tự đăng ký (§3.6) — cùng một cơ chế xác thực bằng token một lần có thể tổng quát hoá cho luồng mời khách của chính cư dân.

## 6.4 Ưu tiên 3 — Chống giả mạo chuyên biệt, cơ chế lời mời cho khách, ràng buộc danh tính mức 3

Ba hướng mở rộng cho các cơ chế đã đặt nền móng trong phạm vi đề tài: (1) chống giả mạo bằng phần cứng chuyên biệt hơn (camera hồng ngoại/độ sâu) thay cho silent anti-spoofing thuần thị giác (§1.6, §3.4); (2) tổng quát hoá cơ chế lời mời token một lần (§3.6, hiện chỉ áp dụng cho cư dân) sang luồng khách vãng lai — đây là tiện lợi vận hành, không phải một yêu cầu an toàn bắt buộc như ở luồng cư dân, vì luồng khách vốn đã có neo tin cậy qua người bảo lãnh và admin xác nhận trực tiếp; (3) nâng ràng buộc danh tính lên một mức chặt hơn — xác thực OTP qua số điện thoại, đối chiếu với danh bạ cư dân do ban quản lý cung cấp, và nhật ký kiểm toán đầy đủ cho mọi thao tác duyệt đăng ký.

## 6.5 Đào sâu mô hình cho đồ án tốt nghiệp

Ba luận điểm ứng viên rút ra từ Chương 4 có tiềm năng phát triển thành nội dung nghiên cứu sâu hơn cho ĐATN: (1) mối quan hệ giữa `final_loss` lúc huấn luyện và độ bền dưới suy giảm ảnh (tương quan Spearman ρ = 0,983 trên 9 điểm đo, §4.6) — nếu tổng quát hoá được sang các kiến trúc/tập dữ liệu khác, đây có thể là một chỉ số sàng lọc kiến trúc hữu ích; (2) cơ chế "quên do chưng cất" (§4.7) — tách bạch nguồn suy giảm này khỏi suy giảm do cắt/ghép kiến trúc là một phân biệt phương pháp có thể áp dụng rộng hơn cho các nghiên cứu chưng cất mô hình khác; (3) vai trò của lớp fully-connected cuối trong mã hoá thông tin vị trí không gian (D1, §4.4) — kết quả hiện tại giới hạn ở một kiến trúc (IResNet-50), mở rộng sang các backbone khác sẽ kiểm chứng được tính tổng quát của phát hiện này. Cả ba hướng đều cần mở rộng bộ dữ liệu kiểm thử vượt ra ngoài LFW (ví dụ AgeDB-30, CFP-FP — các bộ dữ liệu chuẩn cho đánh giá độ bền theo tuổi tác và góc nghiêng) trước khi có thể viết thành một bài báo hội nghị đúng chuẩn mực.

## 6.6 Vận hành ở quy mô production

Bốn hạng mục kỹ thuật cần hoàn thiện trước khi hệ thống có thể vận hành ngoài phạm vi trình diễn: đóng gói toàn bộ hệ thống (backend, frontend, cơ sở dữ liệu) bằng Docker cho một quy trình triển khai nhất quán; cấu hình HTTPS/reverse proxy (Nginx) cho giao tiếp an toàn; hỗ trợ nhiều tòa nhà/khách hàng trên cùng một hạ tầng (multi-tenant); và một màn hình hiển thị trạng thái tại chỗ (ví dụ màn OLED gắn cùng ESP32-CAM) để người dùng nhận phản hồi tức thời tại điểm ra vào thay vì chỉ xem trên dashboard từ xa.

## 6.7 Lộ trình dự kiến

Thứ tự ưu tiên đề xuất cho giai đoạn ĐATN: hoàn thiện tích hợp phần cứng (§6.2) trước tiên vì đây là điểm yếu lớn nhất đã xác định (§3.8, rủi ro phản biện hạng cao); song song mở rộng bộ dữ liệu kiểm thử mô hình và chuẩn bị bản thảo bài báo hội nghị (§6.5); sau đó mới tới ứng dụng di động và các cơ chế ràng buộc danh tính mức cao hơn (§6.3, §6.4), vì hai hạng mục này mở rộng phạm vi sản phẩm chứ không sửa một điểm yếu đã biết.

---

# KẾT LUẬN VÀ KIẾN NGHỊ

## Kết luận

Đề tài đã xây dựng hoàn chỉnh một hệ thống điểm danh và kiểm soát ra vào bằng nhận dạng khuôn mặt, gồm lõi nhận dạng thời gian thực đạt 22,4 khung hình/giây trung bình (vượt tiêu chí FPS ≥ 15 đặt ra từ đầu), ba lớp chống nhiễu có kiểm thử tự động, và một khối sản phẩm mở rộng ngoài phạm vi đặc tả ban đầu — quản lý khách vãng lai và đăng ký tự phục vụ kèm xác minh sự sống trên trình duyệt — phát sinh tự nhiên từ nhu cầu vận hành thực tế của ngữ cảnh chung cư/tòa nhà. Song song, đề tài đã trả lời được câu hỏi học thuật đặt ra từ đầu — đóng góp nằm ở đâu khi phần lõi mô hình là pretrained — bằng hai việc cụ thể, có thể kiểm chứng lại từng bước: tự mổ và xác minh cấu trúc hai mô hình đang dùng bằng phép đo trực tiếp trên đồ thị tính toán, không tin vào tài liệu công bố (Chương 1); và một chuỗi năm thí nghiệm chẩn đoán nối tiếp, đăng ký dự đoán trước khi chạy, xác định chính xác mặt nhỏ là chế độ hỏng chủ đạo của mô hình, rồi kiểm chứng bằng mười hai biến thể kiến trúc có đối chứng và kiểm định thống kê xem can thiệp cấu trúc nào cải thiện được đúng chế độ hỏng đó (Chương 4).

Kết quả không phải lúc nào cũng thuận theo kỳ vọng, và những kết quả đó được giữ nguyên thay vì loại bỏ: bản thân quy trình chưng cất kiến trúc — bước kỹ thuật bắt buộc để có thể thử nghiệm cắt/ghép lớp — đã làm mất 15,3 điểm phần trăm F1 mà không đổi một lớp kiến trúc nào; biến thể hợp nhất tín hiệu đa tầng (E7) thua đối chứng hơn 37 điểm phần trăm, đảo ngược đúng giả thuyết ban đầu về việc tận dụng thông tin tầng nông; và mô hình AdaFace — lý thuyết tân tiến hơn ArcFace — lại thua ArcFace trên chính chỉ số mà cơ chế margin thích nghi của nó nhắm tới. Ba kết quả này không làm suy yếu giá trị học thuật của chương — chúng là bằng chứng cho một quy trình nghiên cứu có phương pháp, nơi giả thuyết được kiểm chứng nghiêm túc bằng thực nghiệm chứ không được chọn lọc để khớp với kỳ vọng ban đầu.

Đề tài cũng minh bạch chủ động về các giới hạn còn tồn tại thay vì che giấu: kênh tích hợp phần cứng ESP32-CAM chưa qua được bước phát hiện khuôn mặt trong thử nghiệm hiện trường thật — một điểm yếu thật sự, không xoá được bằng cách diễn đạt lại, nhưng được lý giải bằng đúng cơ chế đã chẩn đoán ở phần nghiên cứu mô hình; khâu nhận dạng tại cổng hiện chưa có cơ chế chống giả mạo (chỉ có ở khâu đăng ký); và luồng đăng ký tự phục vụ ban đầu có một lỗ hổng ràng buộc danh tính đã được phân tích tới tận cơ chế và có giải pháp thiết kế cụ thể (đăng ký theo lời mời), dù chưa kịp hiện thực đầy đủ trong phạm vi báo cáo này.

## Kiến nghị

Đối với việc tiếp tục phát triển hệ thống, ba việc nên ưu tiên ngay sau khi nộp báo cáo, theo đúng thứ tự rủi ro giảm dần: hiện thực chống giả mạo thụ động ở khâu nhận dạng (khoảng trống dễ bị khai thác nhất trong toàn bộ hệ thống — chỉ cần giơ một tấm ảnh trước camera); hoàn tất cơ chế đăng ký theo lời mời để đóng lỗ hổng ràng buộc danh tính đã phân tích ở §3.6; và tiếp tục thử nghiệm hiện trường với ESP32-CAM ở khoảng cách/góc lắp đặt phù hợp hơn, dựa trên đúng nguyên nhân đã xác định thay vì thử lại ngẫu nhiên.

Đối với hướng nghiên cứu mô hình, ba luận điểm rút ra từ Chương 4 — mối quan hệ giữa loss lúc huấn luyện và độ bền dưới suy giảm ảnh, cơ chế quên do chưng cất tách bạch khỏi suy giảm do kiến trúc, và vai trò mã hoá thông tin vị trí của lớp fully-connected cuối — đều có tiềm năng phát triển thành một bài báo hội nghị nếu được kiểm chứng thêm trên các bộ dữ liệu chuẩn khác ngoài LFW. Đối với hội đồng đánh giá và giảng viên hướng dẫn tiếp theo, nhóm kiến nghị xem phần thực nghiệm chẩn đoán và can thiệp có phương pháp ở Chương 4 — chứ không phải bảng so sánh accuracy giữa các model — là đóng góp học thuật chính của đề tài, đúng với định hướng đã thống nhất trong quá trình thực hiện.

---

# TÀI LIỆU THAM KHẢO

## Tiếng Việt

[1] Chính phủ nước Cộng hoà Xã hội Chủ nghĩa Việt Nam, *Nghị định số 13/2023/NĐ-CP về Bảo vệ dữ liệu cá nhân*, 2023.

## Tiếng Anh

[2] S. Chen, Y. Liu, X. Gao, Z. Han, "MobileFaceNets: Efficient CNNs for Accurate Real-Time Face Verification on Mobile Devices," *Chinese Conference on Biometric Recognition (CCBR)*, 2018.

[3] J. Deng, J. Guo, N. Xue, S. Zafeiriou, "ArcFace: Additive Angular Margin Loss for Deep Face Recognition," arXiv:1801.07698, 2019.

[4] J. Guo, J. Deng, A. Lattas, S. Zafeiriou, "Sample and Computation Redistribution for Efficient Face Detection" (SCRFD), arXiv:2105.04714, 2021.

[5] K. He, X. Zhang, S. Ren, J. Sun, "Deep Residual Learning for Image Recognition" (ResNet), *CVPR*, 2016.

[6] G. B. Huang, M. Ramesh, T. Berg, E. Learned-Miller, "Labeled Faces in the Wild: A Database for Studying Face Recognition in Unconstrained Environments" (LFW), Technical Report 07-49, University of Massachusetts, Amherst, 2007.

[7] M. Kim, A. K. Jain, X. Liu, "AdaFace: Quality Adaptive Margin for Face Recognition," arXiv:2204.00964, 2022.

[8] Q. Meng, S. Zhao, Z. Huang, F. Zhou, "MagFace: A Universal Representation for Face Recognition and Quality Assessment," arXiv:2103.06627, 2021.

[9] F. Schroff, D. Kalenichenko, J. Philbin, "FaceNet: A Unified Embedding for Face Recognition and Clustering," *CVPR*, 2015.

[10] W. Liu, Y. Wen, Z. Yu, M. Li, B. Raj, L. Song, "SphereFace: Deep Hypersphere Embedding for Face Recognition," *CVPR*, 2017.

[11] H. Wang, Y. Wang, Z. Zhou, X. Ji, D. Gong, J. Zhou, Z. Li, W. Liu, "CosFace: Large Margin Cosine Loss for Deep Face Recognition," *CVPR*, 2018.

[12] "Low-Resolution Face Recognition via Adaptable Instance-Relation Distillation," *IJCNN*, arXiv:2409.02049, 2024.

[13] "Bridge Distillation for Low-Resolution Face Recognition," *IEEE Transactions on Image Processing*, arXiv:2409.11786, 2020.

## Website

[14] InsightFace, "Model Zoo — buffalo_l (SCRFD det_10g + ArcFace w600k_r50)," https://github.com/deepinsight/insightface, truy cập 2026.

[15] "Silent-Face-Anti-Spoofing," https://github.com/minivision-ai/Silent-Face-Anti-Spoofing, truy cập 2026.

[16] Google, "MediaPipe Face Landmarker," https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker, truy cập 2026.

*[Ghi chú kỹ thuật: danh sách trên gộp lại toàn bộ trích dẫn đã dùng rải rác trong Chương 1 (§1.3–1.6) và Chương 4 (§4.5, Mở đầu §3). Cần đối chiếu lại số thứ tự `[n]` trong thân bài với số thứ tự cuối cùng ở đây khi hoàn thiện — thân bài hiện đang nhắc tên tác giả/năm dạng văn xuôi (không dùng ký hiệu `[n]`) nên không có xung đột số, nhưng nếu chuyển sang trích dẫn kiểu `[n]` trong bản Word cuối cùng thì cần rà lại từng chỗ.]*

---

# PHỤ LỤC

## Phụ lục A — Sơ đồ thực thể quan hệ (ER Diagram)

*(Chèn sơ đồ PlantUML ở `docs/06-Database.md` §5, đã cập nhật thêm ba bảng `visitor`, `enrollment_request`, `enrollment_request_image` theo đúng schema hiện tại ở `db/init/002_visitor.sql`, `db/init/004_enrollment_request.sql` — xem §2.4.)*

## Phụ lục B — Danh sách nguyên tắc nghiên cứu (N1–N7) và bảng dự đoán trước khi chạy thí nghiệm

Bảy nguyên tắc đầy đủ đã trình bày tóm tắt ở §4.2. Phụ lục này giữ bảng gốc kèm lý do, dùng làm bằng chứng phương pháp luận khi hội đồng chất vấn quy trình nghiên cứu (không lặp lại trong thân bài để tránh trùng lặp nội dung):

| # | Nguyên tắc | Vì sao |
|---|---|---|
| N1 | Nghịch lý trước, can thiệp sau | Can thiệp là phép thử cho giả thuyết, không phải mục đích |
| N2 | Ghi dự đoán ra trước khi chạy thí nghiệm, có dấu thời gian, không sửa về sau | Chặn việc hợp lý hoá ngược sau khi thấy kết quả |
| N3 | Mỗi can thiệp phải có một dòng đối chứng | Làm cùng khối lượng việc nhưng thiếu đúng cơ chế đang xét |
| N4 | Kết quả âm được giữ nguyên trong báo cáo | Là điểm mạnh của quy trình, không phải điểm yếu |
| N5 | Chống rò rỉ dữ liệu bằng code, không bằng trí nhớ | Rò rỉ làm hỏng toàn bộ kết quả và không phát hiện được bằng mắt |
| N6 | Mỗi biến thể kiến trúc dùng ngưỡng so khớp riêng | Đổi kiến trúc là đổi thang giá trị similarity |
| N7 | Trước khi kết luận, liệt kê mọi cách giải thích khác và loại từng cách bằng số đo | Đây chính là điều một phản biện độc lập sẽ tìm đầu tiên |

## Phụ lục C — Danh mục endpoint REST chính

*(Bảng tóm tắt các nhóm endpoint theo router: `auth`, `users`, `visitors`, `enrollment-requests`, `access-logs`, `dashboard-stats`, `hardware`, `cameras` — kèm phương thức HTTP, yêu cầu xác thực, mô tả ngắn. Nội dung đầy đủ tham chiếu `docs/07-RestApi.md`, chỉ trích phần đã thay đổi so với đặc tả ban đầu khi đưa vào phụ lục, để giữ đúng ràng buộc phụ lục không dày hơn phần chính.)*
