# HƯỚNG DẪN TRÌNH BÀY TỪ SỐ 0 — ĐỒ ÁN NHẬN DẠNG KHUÔN MẶT

**Tạo:** 31/07/2026 · **Dùng cho:** buổi trình bày với một thầy CHƯA biết gì về đề tài
**Người nghe:** thầy (chính) · 2 bạn cùng nhóm biết code nhưng không nắm AI · người không chuyên (có thể ngồi nghe)
**Thay thế:** `presentation/01_kich_ban_nhom.md` và `02_kich_ban_gvhd.md` (viết 24/07, đã lỗi thời — trước bước ngoặt 25/07 và trước toàn bộ số liệu 31/07)

> **Quy tắc số liệu của tài liệu này:** mỗi con số đều kèm nguồn `file` hoặc `file:dòng`. Chỗ nào repo không có số thì ghi thẳng `⚠️ CHƯA CÓ SỐ`. Chỗ nào repo mâu thuẫn với chính nó thì ghi rõ ở **Phụ lục Z** và chỉ ra con số nào được phép nói ra miệng.

---

# PHẦN A — BẢN ĐỒ 1 TRANG

Đọc xong phần này là nắm bộ khung. Mọi phần sau chỉ là đào sâu.

### A.1 Vấn đề

Điểm danh và kiểm soát ra vào bằng thẻ từ / vân tay có ba điểm yếu: thẻ cho mượn được, vân tay phải chạm (bẩn, chậm, ngại), và cả hai đều cần người xếp hàng. Khuôn mặt thì không cần chạm, không cho mượn được, và camera đã có sẵn ở hầu hết cửa ra vào.

### A.2 Giải pháp — hệ thống nhóm đã xây

Một hệ thống chạy hoàn chỉnh, không phải bản demo rời rạc:

```
Webcam → [SCRFD tìm mặt] → [căn chỉnh 5 điểm] → [ArcFace biến mặt thành 512 số]
       → [so với kho người đã đăng ký] → [3 lớp lọc nhiễu] → ghi sổ IN/OUT → Dashboard realtime
```

Backend FastAPI (Python), frontend React, database PostgreSQL + pgvector, đăng nhập JWT + phân quyền 2 vai. Nguồn: `docs/00-Overview.md:70-80`.

Đã xong Giai đoạn 1→6; Giai đoạn 7 (chạy liên tục ≥30 phút + viết quyển) đang làm — `docs/08-ExecutionPlan.md`.

### A.3 Bước ngoặt — ngày 25/07/2026

GVHD xem bản báo cáo "pipeline chạy được, accuracy cao, 36 FPS" rồi nói nguyên văn:

> *"Hai mô hình này cũ rồi, một là phải có cải tiến mô hình, hai là phải hiểu rõ cấu trúc mô hình này."*
> *"Độ chính xác không quan trọng trong học thuật, nếu bạn hiểu rõ cấu trúc mô hình, cách vận hành nó thì việc cải thiện rất dễ."*
> — `docs/09-DinhHuongGVHD.md:19-21`

Ý nghĩa: ghép hai model pretrained rồi báo accuracy là **công việc kỹ thuật**, không phải công việc học thuật — vì con số accuracy đó là công của tác giả ArcFace, không phải của nhóm (`docs/09-DinhHuongGVHD.md:29`).

**Nhóm đổi vai trò của accuracy: từ *kết quả cuối cùng* thành *công cụ đo*.** Không bỏ đi — vẫn là yêu cầu chức năng FR-07/FR-08 — nhưng không còn là luận điểm chính.

### A.4 Ba đóng góp của nhóm sau bước ngoặt

| # | Đóng góp | Bằng chứng |
|---|---|---|
| 1 | **Tự mổ model thay vì chép số từ paper** — load thẳng file ONNX, đếm node, chạy inference, xác minh kiến trúc | `docs/10-KienTrucMoHinh.md`, log gốc `data/logs/model_anatomy.txt` |
| 2 | **Cải tiến B1** — hợp nhất embedding nhiều frame theo trọng số chất lượng, thay vì vứt bỏ 2/3 thông tin như code cũ | Bảng ablation `docs/12-KetQuaThucNghiem.md:97-128`, code `backend/app/services/matching.py:81` |
| 3 | **Phân tích hành vi** — model sai *ở đâu* và *vì sao*, không phải sai *bao nhiêu* | `docs/12-KetQuaThucNghiem.md:163-224` |

### A.5 Sáu con số phải thuộc

| Con số | Ý nghĩa | Nguồn |
|---|---|---|
| **AUC 0.999236** | Khả năng phân biệt, **không phụ thuộc ngưỡng** — con số trung thực nhất | `data/eval/arcface_scrfd_landmark/metrics_summary.json` |
| **Ngưỡng 0.35** | F1 cực đại trên cả dải [0.23, 0.47], lấy điểm giữa | cùng file · `db/init/001_schema.sql:165` |
| **FRR 0.0484 → 0.0089** | Cải tiến B1 ở điều kiện khó: bỏ sót người thật giảm ~5.4 lần | `data/eval/arcface_scrfd_landmark_mixed_hard/ablation.csv` |
| **10.47 pp** | Bỏ căn chỉnh 5 điểm làm cách biệt tụt 10.47 pp; đổi hẳn detector chỉ lệch 0.96 pp | `data/eval/model_comparison.csv` |
| **87.10% vs 38.25%** | Tỉ lệ tìm thấy mặt ở điều kiện xấu: SCRFD vs YOLOv11n-face | `data/eval/model_comparison_mixed_hard.csv` |
| **22.4 FPS** | Tốc độ trung bình steady-state (RTX 3050) | `data/logs/fps_bcdk2.txt` |

### A.6 Bốn điều nhóm chủ động thừa nhận

Đây là phần **nằm trong kịch bản chính**, không giấu xuống phụ lục:

1. **Cải tiến B2 (chuẩn hoá cohort) không cải thiện gì** trên tập dữ liệu hiện có.
2. **AdaFace 2022 không thắng ArcFace 2019** — đi ngược kỳ vọng ban đầu của nhóm.
3. **Siêu tham số p = 4 chọn trên chính tập báo cáo** → con số +2.16 pp là *giới hạn trên lạc quan*.
4. **FAR = 0.0000 không phải điểm mạnh** — nó phản ánh gallery chỉ có 20 danh tính.

### A.7 Câu chốt 30 giây (học thuộc)

> "Nhóm em làm hệ thống điểm danh bằng khuôn mặt chạy được đầy đủ. Nhưng sau góp ý của thầy hướng dẫn ngày 25/07, trọng tâm học thuật của đồ án không còn là con số accuracy mà là ba thứ: em tự mổ model để hiểu nó hoạt động thế nào, em đề xuất một cải tiến của riêng nhóm và chứng minh bằng bảng ablation, và em phân tích model sai ở đâu chứ không phải sai bao nhiêu. Trong đó có cả những kết quả đi ngược kỳ vọng mà em vẫn báo cáo nguyên trạng."

---

# PHẦN B — KỊCH BẢN NÓI, BA PHIÊN BẢN

Ký hiệu ưu tiên: 🔴 bắt buộc nói · 🟡 nói nếu còn giờ · ⚪ chỉ nói khi được hỏi

## B1 — BẢN 5 PHÚT (thầy vội)

**Bỏ hoàn toàn:** kiến trúc chi tiết, FLOPs/GMACs, bảng so sánh model, demo, phần hệ thống (DB/API/WebSocket).

| Phút | Nội dung | Câu mở đầu nói nguyên văn |
|---|---|---|
| 0:00–0:45 🔴 | Đề tài + hệ thống làm gì | "Thưa thầy, đề tài của nhóm em là hệ thống điểm danh và kiểm soát ra vào bằng nhận dạng khuôn mặt. Camera nhìn thấy mặt, hệ thống nhận ra là ai, rồi tự ghi sổ người đó vào hay ra." |
| 0:45–2:00 🔴 | Bước ngoặt 25/07 | "Điểm quan trọng nhất em muốn trình bày không phải hệ thống, mà là một góp ý của thầy hướng dẫn đã đổi hẳn hướng đồ án. Thầy nói hai mô hình em dùng đã cũ, và độ chính xác không quan trọng trong học thuật." |
| 2:00–3:30 🔴 | Cải tiến B1 + con số | "Nhóm em tìm được một chỗ mà code cũ đang lãng phí. Hệ thống bắt buộc thấy cùng một người trong ba khung hình liên tiếp mới ghi nhận, nhưng nó chỉ dùng vector của khung hình cuối, tức là vứt đi hai phần ba thông tin đã tính xong." |
| 3:30–4:30 🔴 | Một kết quả bất lợi | "Em cũng xin báo một kết quả đi ngược kỳ vọng: model AdaFace năm 2022 mà em đưa vào để so sánh lại không thắng được ArcFace 2019." |
| 4:30–5:00 🔴 | Hạn chế lớn nhất | "Hạn chế em phải nói rõ: toàn bộ số liệu đo trên bộ LFW — ảnh web, không phải ảnh camera cửa thật." |

## B2 — BẢN 20 PHÚT (MẶC ĐỊNH)

### 0:00–1:30 · Mở đầu và định vị 🔴

> **Nói nguyên văn:** "Thưa thầy, em xin trình bày đồ án tốt nghiệp: hệ thống điểm danh và kiểm soát ra vào bằng nhận dạng khuôn mặt. Em xin nói trước bố cục: khoảng 3 phút về bài toán và hệ thống, sau đó phần chính khoảng 12 phút về nội dung học thuật — kiến trúc mô hình, cải tiến của nhóm, và phân tích hành vi mô hình — cuối cùng là hạn chế. Em sẽ chủ động nêu cả những kết quả không thuận lợi."

Câu cuối là câu đắt giá nhất — nói ngay từ đầu để thầy biết đây là báo cáo trung thực.

### 1:30–4:00 · Bài toán và hệ thống 🔴

> **Nói nguyên văn:** "Bài toán là điểm danh và kiểm soát ra vào. Cách làm hiện nay là thẻ từ hoặc vân tay — thẻ thì cho mượn được, vân tay thì phải chạm. Khuôn mặt không cần chạm và không cho mượn được."

Vẽ hoặc chiếu chuỗi 5 bước, nói bằng lời thường trước, thuật ngữ sau:

1. **Tìm mặt trong khung hình** (thuật ngữ: face detection) — model SCRFD.
2. **Xoay và cắt mặt về khung chuẩn** (align) — dùng 5 điểm mắt/mũi/miệng.
3. **Biến khuôn mặt thành 512 con số** (embedding) — model ArcFace.
4. **So dãy số đó với kho người đã đăng ký** (matching) — cosine similarity.
5. **Ba lớp lọc nhiễu rồi mới ghi sổ.**

🟡 Nhắc nhanh phần hệ thống: FastAPI + React + PostgreSQL/pgvector, JWT + phân quyền, WebSocket đẩy sự kiện realtime, ghi `AccessLog` chỉ-thêm-không-sửa. Nguồn `docs/00-Overview.md:70-80`.

> **Câu chuyển:** "Đến đây thì hệ thống chạy được rồi. Nhưng chính chỗ này thầy hướng dẫn của em đã dừng lại và nói một câu đổi hẳn hướng đồ án."

### 4:00–6:30 · Bước ngoặt 25/07 🔴 — *phần quan trọng nhất*

Đọc nguyên văn hai câu của GVHD (`docs/09-DinhHuongGVHD.md:19-21`), rồi:

> **Nói nguyên văn:** "Em hiểu ý thầy như sau. Nếu em chỉ tải hai model có sẵn về ghép lại rồi báo accuracy 99%, thì con số 99% đó là công của nhóm tác giả ArcFace chứ không phải công của em. Bất kỳ ai đọc tài liệu InsightFace cũng làm được đúng như vậy. Cho nên từ ngày đó, accuracy trong đồ án của em đổi vai trò: nó không còn là kết quả cuối cùng nữa, mà thành công cụ đo để trả lời câu hỏi *model sai ở đâu và vì sao*."

Nêu ba khối việc phái sinh: (A) hiểu kiến trúc · (B) cải tiến của nhóm · (C) phân tích hành vi.

### 6:30–9:30 · Khối A — tự mổ model 🔴

> **Nói nguyên văn:** "Để không rơi vào cảnh chép số từ paper, em viết một script load thẳng file ONNX đang chạy trong hệ thống, đọc đồ thị tính toán, đếm từng loại node, và chạy inference thật để kiểm chứng."

Ba kết quả — nói theo thứ tự này:

**(1) Xác định kiến trúc bằng ba phép đếm độc lập** 🔴
> "Em giả thuyết backbone là IResNet-50 cấu hình [3,4,14,3], tức 24 khối residual. Giả thuyết đó kéo theo ba con số phải đúng đồng thời: 24 node Add, 25 node PReLU, và 53 node Conv. Em đếm ra đúng cả ba, không dư không thiếu. Ba phép đếm này đếm ba loại phép toán khác hẳn nhau nên xác suất trùng hợp ngẫu nhiên gần như bằng không." — `docs/10-KienTrucMoHinh.md:107-119`

**(2) Nghịch lý tên gọi "det_10g"** 🔴
> "Model detect tên là det_10g, ngụ ý 10 GFLOPs. Em tự tính ra 26.68 GFLOPs — lệch 2.6 lần. Em không chỉnh số cho khớp mà đi truy nguyên nhân, và tìm ra là do khác quy ước đo: paper báo theo GMACs, tức một phép nhân-cộng tính là một đơn vị chứ không phải hai, và đo ở độ phân giải VGA 640×480 chứ không phải 640×640. Quy đổi lại ra 10.006 GMACs, khớp đúng tên gọi." — `docs/10-KienTrucMoHinh.md:155-164`

**(3) Phát hiện dẫn thẳng tới cải tiến** 🔴
> "Em phát hiện đầu ra của ArcFace không được chuẩn hoá sẵn trong đồ thị ONNX — norm đo được là 9.58 chứ không phải 1. Việc chuẩn hoá do thư viện Python làm ở bước hậu xử lý. Nghĩa là hệ thống đang vứt bỏ độ dài của vector, mà theo hai bài MagFace 2021 và AdaFace 2022 thì chính độ dài đó mang thông tin về chất lượng ảnh." — `docs/10-KienTrucMoHinh.md:123-129`

> **Câu chuyển:** "Phát hiện thứ ba này chính là chỗ nhóm em bám vào để làm cải tiến."

### 9:30–13:30 · Khối B — cải tiến B1 và bảng ablation 🔴

> **Nói nguyên văn:** "Hệ thống em có một cơ chế chống nhiễu: phải thấy cùng một người trong ba khung hình liên tiếp mới ghi nhận. Nhưng khi em đọc lại code của chính mình thì thấy hai khung hình đầu chỉ dùng để bỏ phiếu, còn vector 512 chiều đã tính xong thì bị vứt đi — chỉ vector của khung hình thứ ba được dùng để quyết định. Tức là em đang lãng phí hai phần ba thông tin đã tính."

Cải tiến: giữ lại cả ba vector, gộp có trọng số chất lượng. Trọng số = `det_score × norm embedding thô`, nâng luỹ thừa p = 4 (`backend/app/services/matching.py:42`).

🔴 **Nhấn hai điều về phương pháp:**

> "Điều thứ nhất về phương pháp: em bắt buộc phải có một dòng đối chứng là 'gộp trung bình đều'. Nếu không có dòng đó thì em sẽ nhận nhầm công của phép trung bình thành công của trọng số chất lượng."

> "Điều thứ hai: đo trên LFW nguyên bản thì mọi biến thể đều chạm trần F1 = 1.0000, bảng ablation trở nên vô nghĩa. Đó không phải bằng chứng cải tiến vô dụng, mà là bằng chứng phép đo quá dễ so với bài toán thật. Nên em phải tự sinh bản suy giảm có kiểm soát."

**Chiếu bảng này** (điều kiện suy giảm nặng — `data/eval/arcface_scrfd_landmark_mixed_hard/ablation.csv`):

| Cấu hình | Ngưỡng | F1 macro | FRR (bỏ sót) | Ca tệ nhất |
|---|---|---|---|---|
| Baseline — chỉ frame cuối | 0.25 | 0.9737 | 0.0484 | 0.0932 |
| +B1 gộp **đều** (đối chứng) | 0.26 | 0.9882 | 0.0214 | 0.2181 |
| **+B1 gộp có trọng số (p=4)** | 0.25 | **0.9953** | **0.0089** | **0.2534** |
| +B1+B2 thêm chuẩn hoá cohort | 0.25 | 0.9953 | 0.0089 | — |

> **Diễn giải bằng lời cho người không chuyên:** "Ba dòng này đọc thế này ạ. Cứ 100 lần người thật đi qua camera, bản gốc bỏ sót khoảng 5 lần. Chỉ riêng việc gộp ba khung hình lại đã kéo xuống còn khoảng 2 lần. Thêm trọng số chất lượng thì còn khoảng 1 lần."

🔴 **Ngay sau bảng, nói phần bất lợi — đừng để thầy phải hỏi:**

> "Em xin báo hai kết quả không thuận lợi trong chính bảng này. Thứ nhất, ở mức suy giảm vừa thì trọng số chất lượng lại **kém hơn** gộp đều — 0.9929 so với 1.0000. Cải tiến của em không phải luôn tốt hơn; nó đổi một chút hiệu năng ở điều kiện dễ để lấy lại nhiều hơn ở điều kiện khó. Với bài toán kiểm soát ra vào thì đánh đổi đó hợp lý, vì lỗi chỉ xảy ra ở điều kiện khó. Thứ hai, cải tiến B2 chuẩn hoá cohort **không cải thiện gì** trên tập này. Mức z tối ưu tìm được là 0.00, tức luật quyết định thoái hoá về đúng B1. Lý do rõ ràng: ngưỡng tuyệt đối đã đạt FAR bằng 0 nên không còn ca nhận nhầm nào để nó loại. Em vẫn giữ B2 trong code, có test, và tắt mặc định — em cho rằng ghi nhận một cải tiến không có tác dụng thì đúng hơn là im lặng bỏ nó khỏi báo cáo."

🟡 Nếu còn giờ, thêm phần kiểm chứng tiền đề:
> "Em cũng kiểm chứng luôn giả thuyết mà cải tiến đứng trên. Tương quan giữa norm embedding và điểm khớp đúng người là +0.42 ở tập suy giảm nhưng chỉ +0.12 ở tập sạch. Nghĩa là tín hiệu chất lượng chỉ tồn tại khi chất lượng thật sự dao động — và điều này giải thích chính xác vì sao trọng số chỉ giúp ở điều kiện khó. Hai phần của báo cáo khớp nhau, không phải hai quan sát rời rạc." — `data/eval/*/behavior_report.json`

### 13:30–17:00 · Khối C — phân tích hành vi 🔴

> **Nói nguyên văn:** "Thầy hướng dẫn yêu cầu phân tích kỹ để thấy khả năng dự đoán của model. Em hiểu là phải trả lời model sai ở đâu, chứ không phải sai bao nhiêu. Em có ba kết luận."

**(1) Kẻ thù là mặt nhỏ, không phải nhoè** 🔴 — `data/eval/arcface_scrfd_landmark_mixed_hard/behavior_report.json`

| Điều kiện | n | Recall | Detect sót |
|---|---|---|---|
| Nhoè mạnh (`blur13`) | 174 | **0.9943** | 0 |
| Thu nhỏ (`small28`) | 166 | 0.8072 | 1 |
| Thiếu sáng còn 15% (`dark15`) | 143 | 0.8322 | 22 |
| Nhỏ + nhoè (`small24_blur7`) | 150 | **0.5267** | 0 |
| Tối + nén JPEG q15 (`dark25_jpeg15`) | 171 | **0.4795** | **79** |

> "Giải thích bằng kiến trúc: ArcFace nhận ảnh 112×112 đã cắt. Làm nhoè một ảnh 250 pixel rồi thu về 112 pixel thì phần lớn thông tin tần số cao vốn dĩ đã bị bước thu nhỏ loại bỏ rồi — mạng gần như không thấy khác biệt. Ngược lại khi khuôn mặt chỉ còn vài chục pixel thật, phóng ngược lên 112 không tạo lại được thông tin đã mất."

**(2) Hai kiểu hỏng phải tách bạch** 🔴
> "Hai dòng cuối bảng có recall gần bằng nhau nhưng hỏng ở hai khâu khác hẳn nhau. Mặt nhỏ cộng nhoè: detector vẫn tìm ra mặt, không sót ảnh nào, nhưng vector sinh ra nghèo — hỏng ở khâu **nhận dạng**. Tối cộng nén: 79 trên 171 ảnh detector không tìm thấy mặt nào — hỏng ở khâu **phát hiện**. Ngoài đời hai cái này cần hai cách chữa khác nhau: một bên phải đặt camera gần hơn, một bên phải cải thiện ánh sáng."

**(3) Mổ từng ca sai** 🔴
> "Trên LFW nguyên bản chỉ còn 2 ca sai trên 868 ảnh. Em mở cả hai ảnh ra xem, và không ca nào là lỗi nhận dạng. Một ca là ảnh nhiều người, detector trả về khuôn mặt lớn nhất — người đứng trước ống kính chứ không phải người được gán nhãn đứng phía sau. Ca còn lại là nhiễu nhãn của chính bộ LFW: người trong ảnh không phải người trong 5 ảnh đăng ký, model cho điểm thấp là hành vi đúng." — `data/eval/arcface_scrfd_landmark/error_gallery.csv`

> "Kết luận em rút ra đắt hơn một con số accuracy: ở điều kiện tốt, phần nhận dạng thực tế không còn lỗi nào; giới hạn còn lại nằm ở khâu chọn chủ thể khi khung hình có nhiều người, và ở chất lượng nhãn của dataset."

🟡 **(4) Chọn ngưỡng**
> "Ngưỡng em chọn là 0.35. Cách chọn: F1 đạt cực đại trên cả một dải từ 0.23 đến 0.47, em lấy điểm giữa dải chứ không lấy hàm max. Nếu lấy max thì rơi vào mép trái 0.23 — điểm vận hành tệ nhất trong số các điểm tối ưu, vì chỉ cần đổi camera hay đổi ánh sáng là tụt khỏi vùng an toàn. Đường F1 phẳng hoàn toàn: lệch ngưỡng ±0.10 thì F1 thay đổi đúng 0.0000."

### 17:00–19:00 · So sánh model — trả lời câu "cũ rồi" 🔴

> **Nói nguyên văn:** "Thầy hướng dẫn nói mô hình cũ rồi. Em nhận ra kế hoạch so sánh cũ của em có lỗi phương pháp: cả hai model đối chứng em định dùng đều **cũ hơn** baseline, nên chỉ chứng minh được điều thế giới đã biết từ 2019. Em sửa bằng cách thêm một mốc mới hơn."

**Cặp 2 — trục tiến hoá hàm loss** (`data/eval/model_comparison.csv`):

| Model (năm · hàm loss) | F1 macro | Similarity cùng người | Similarity khác người | **Cách biệt** |
|---|---|---|---|---|
| FaceNet 2015 · triplet | 0.9778 | 0.8341 | **0.7326** | 0.6862 |
| **ArcFace 2019 · additive angular margin** | 0.9975 | 0.7383 | 0.2351 | **0.6967** |
| AdaFace 2022 · adaptive margin | 0.9975 | 0.7385 | 0.2693 | 0.6957 |

> "Bảng này có một bài học đọc số. Nhìn cột 'cùng người' thì FaceNet cao nhất — 0.83, tưởng là tốt nhất. Nhưng cột 'khác người' của nó cũng tới 0.73: hai người **khác nhau** vẫn đạt 0.73. Toàn bộ không gian bị dồn vào một chỏm hẹp. Cho nên không bao giờ đánh giá một model bằng similarity cùng người — phải đọc **cách biệt**."

🔴 **Kết quả đi ngược kỳ vọng — nói thẳng:**
> "Và đây là kết quả em không mong đợi: AdaFace 2022 **không** tốt hơn ArcFace 2019. Ngang nhau trên ảnh sạch, và kém hơn ở điều kiện suy giảm — 0.8434 so với 0.8996. Em chọn AdaFace chính vì margin của nó thích ứng theo chất lượng ảnh, tưởng sẽ thắng ở ảnh xấu. Em đã loại trừ hai nguyên nhân kỹ thuật trước khi kết luận: không phải lỗi tiền xử lý, vì chốt chặn cách biệt của AdaFace ra 0.6538, xấp xỉ ArcFace 0.6659; và không phải lỗi căn chỉnh, cùng lý lẽ đó. Nguyên nhân còn lại hợp lý nhất là tập huấn luyện: ArcFace train trên 600 nghìn danh tính, checkpoint AdaFace có sẵn train trên 85 nghìn — chênh gần 7 lần. Nên em **không** được kết luận 'ArcFace loss tốt hơn AdaFace loss'; em chỉ kết luận được 'cấu hình ArcFace đang có tốt hơn cấu hình AdaFace đang có'."

🟡 **Cặp 1 và ablation align:**
> "Ở khâu detect, trên ảnh sạch hai detector không phân biệt được: cùng tìm thấy 100% mặt, cùng F1 0.9930. Khác biệt chỉ lộ ra ở điều kiện xấu — SCRFD tìm được 87.10% còn YOLO chỉ 38.25%. Điều đáng chú ý là chất lượng vector trên phần YOLO tìm được lại ngang SCRFD, nghĩa là vấn đề của YOLO không phải định vị kém mà là **không tìm thấy mặt**. Và kết luận bất ngờ nhất của em: bỏ căn chỉnh bằng 5 điểm làm cách biệt tụt 10.47 điểm phần trăm, trong khi đổi hẳn detector chỉ lệch 0.96. Tức **cách căn chỉnh quan trọng hơn chọn detector khoảng một bậc độ lớn** — điều không hiển nhiên trước khi đo."

### 19:00–20:00 · Hạn chế và kết 🔴

> **Nói nguyên văn:** "Em xin kết bằng phần hạn chế, vì em cho rằng nó quan trọng ngang phần kết quả.
> Một, toàn bộ số liệu đo trên LFW — ảnh web, đã căn giữa, đa số chính diện. Không đại diện cho camera cửa thật. Bản suy giảm em tự sinh chỉ là suy giảm tổng hợp: blur Gauss không giống nhoè chuyển động. Kết luận rút ra là về xu hướng và thứ hạng, không phải con số tuyệt đối. Ngưỡng 0.35 phải hiệu chuẩn lại tại chỗ khi triển khai thật.
> Hai, gallery chỉ 20 danh tính. Cho nên FAR bằng 0 mà em đo được **không phải điểm đáng khoe** — nó lạc quan hơn thực tế, vì số cặp so sánh sai tăng theo cỡ gallery. Đây cũng đúng là lý do cải tiến B2 chưa chứng minh được giá trị.
> Ba, siêu tham số p = 4 em chọn trên chính tập dùng để báo cáo, tức có thiên vị siêu tham số. Con số cải thiện 2.16 điểm phần trăm nên đọc là giới hạn trên lạc quan, không phải kỳ vọng khi triển khai. Cách khắc phục đúng là tách một tập validation riêng, nhưng chỉ có 20 danh tính nên chia thêm sẽ mất ý nghĩa thống kê.
> Bốn, hệ thống chưa có chống giả mạo — ảnh in ra hoặc màn hình điện thoại vẫn qua được.
> Em xin hết ạ."

## B3 — BẢN 40 PHÚT + DEMO

Dùng nguyên bản 20 phút làm xương sống, chèn thêm các khối sau.

### Khối đào sâu D1 (+5') — Vì sao margin đặt trên GÓC 🟡
Chèn vào sau mục 6:30–9:30. Nội dung: xem **C-06** và **E-01**.

### Khối đào sâu D2 (+4') — SCRFD hai phép tái phân bổ 🟡
Chèn vào cùng chỗ. Nội dung: xem **C-09**. Điểm chốt: *lý thuyết kiến trúc dự đoán trước kết quả thực nghiệm* — sample redistribution giải thích đúng vì sao SCRFD tìm được 87.10% còn YOLO 38.25%.

### Khối đào sâu D3 (+4') — Macro vs micro 🟡
Chèn vào trước bảng kết quả đầu tiên. Ví dụ nói ra miệng, số thật từ `data/eval/arcface_scrfd_landmark/per_identity.csv`:

> "Tập test của em lệch rất nặng: từ 10 đến 190 ảnh một người, riêng một người chiếm 23.6%. Em lấy ví dụ cụ thể. Michael Schumacher có 11 ảnh test, sai 1 → F1 của riêng ông ấy là 0.9524. Colin Powell có 190 ảnh, cũng sai đúng 1 → F1 là 0.9974. Cùng một lỗi, nhưng nếu em gộp chung 804 ảnh rồi chia thì lỗi của Schumacher gần như biến mất. Cho nên em tính chỉ số cho từng người rồi lấy trung bình 20 giá trị."

### Khối đào sâu D4 (+3') — Hệ thống 🟡
3 lớp chống nhiễu, đảo chiều IN/OUT, FR-16 hiệu chỉnh thủ công, pgvector, JWT/RBAC, WebSocket. Xem **C-19 → C-23** và **F2**.

### Khối demo (+8') 🔴

**Trước buổi — bắt buộc làm (xem Phần H):**

```bash
docker compose up -d
```

```bash
conda run -n tttn python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend
```

```bash
npm --prefix frontend run dev
```

**Thứ tự demo:**

| # | Thao tác | Nói gì | Rủi ro |
|---|---|---|---|
| 1 | Mở Dashboard đã đăng nhập sẵn | "Đây là màn hình quản trị, phân quyền hai vai super_admin và staff." | Thấp |
| 2 | Mở form Enrollment, đăng ký chính mình 5 ảnh webcam | "Ràng buộc tối thiểu 5 ảnh hợp lệ qua detect mới tạo được user." | **Cao** — làm trước, đừng làm live |
| 3 | Chạy `notebooks/01_webcam_pipeline_demo.py`, đứng trước camera | "Khung xanh là detect, tên hiện lên là match." | Trung bình — ánh sáng |
| 4 | Chỉ vào Dashboard: sự kiện IN vừa xuất hiện | "Ba lớp lọc nhiễu đã chạy trước khi ghi: 3 khung hình liên tiếp, presence 4 giây, cooldown 5 phút." | Thấp |
| 5 | Nhờ một người **chưa đăng ký** đi qua | "Đây là nhánh Unknown — hệ thống lưu ảnh cắt và ghi log, không gán bừa danh tính." | Trung bình |
| 6 | Mở lịch sử ra/vào | "Bản ghi chỉ-thêm-không-sửa, direction suy ra bằng đảo chiều so với sự kiện gần nhất." | Thấp |

⚠️ **Cooldown 5 phút sẽ chặn lần thứ hai của cùng một người.** Nếu muốn demo cả IN và OUT liên tiếp, phải hạ `cooldown_minutes` trong `system_config` xuống trước, rồi **nói thẳng là đã hạ để demo** — đừng để thầy phát hiện.

**Phương án dự phòng theo thứ tự:**
1. Webcam lỗi → video quay sẵn (⚠️ CHƯA CÓ — Giai đoạn 7 chưa làm, `docs/08-ExecutionPlan.md`; **phải quay trước buổi**).
2. Backend lỗi → ảnh chụp màn hình đã có trong BCĐK2 (`bao-cao/NguyenMinhTuan_E23_BCDK2.docx`, Hình 3.1–3.3).
3. Toàn bộ lỗi → chuyển sang bảng số, nói: "Phần demo em có video dự phòng, nhưng em xin ưu tiên thời gian cho phần số liệu vì đó mới là trọng tâm học thuật."

---

# PHẦN C — TỪ ĐIỂN KHÁI NIỆM 3 TẦNG

Tầng 1 = người không chuyên (không thuật ngữ) · Tầng 2 = bạn cùng nhóm biết code · Tầng 3 = thầy

### C-01. Face detection vs Face recognition
- **T1:** Detection là *"trong ảnh này có mặt người, nằm ở chỗ nào"* — như khoanh tròn bằng bút. Recognition là *"khuôn mặt đó là ai"*. Hai việc khác nhau, hai model khác nhau. Máy ảnh điện thoại khoanh ô vuông quanh mặt để lấy nét — đó là detection, nó không biết bạn là ai.
- **T2:** Detection: ảnh BGR bất kỳ → danh sách bbox + det_score + 5 landmark. Recognition: ảnh 112×112 đã align → vector 512-d. Trong repo: `backend/app/services/face_pipeline.py:71` gọi cả hai qua `insightface.FaceAnalysis.get()`.
- **T3:** Detection là bài toán localization đa tỉ lệ (SCRFD, anchor-based, FPN 3 stride). Recognition là bài toán metric learning — học một ánh xạ vào không gian mà khoảng cách phản ánh danh tính (ArcFace). Chúng có thể hỏng độc lập: `dark25_jpeg15` hỏng ở detection (79/171 sót), `small24_blur7` hỏng ở recognition (0 sót nhưng intra 0.3482).

### C-02. Embedding
- **T1:** Máy không hiểu "khuôn mặt". Nó biến mỗi khuôn mặt thành một dãy 512 con số, giống như biến một bài hát thành một mã vạch. Hai ảnh của cùng một người cho hai dãy số gần giống nhau; hai người khác nhau cho hai dãy khác hẳn.
- **T2:** `np.ndarray` shape (512,), dtype float32. Trong repo lưu ở `FaceResult.embedding` (`face_pipeline.py:42`), đã L2-normalize sẵn. Bản chưa normalize giữ độ dài ở `FaceResult.embedding_norm` (`face_pipeline.py:48`).
- **T3:** Đầu ra của backbone IResNet-50 qua head BN→Dropout→FC(512)→BN. Không gian này được huấn luyện bằng ArcFace loss để tối thiểu phương sai intra-class và tối đa biên inter-class trên siêu cầu đơn vị.

### C-03. Vector 512 chiều
- **T1:** Một điểm trong không gian 512 chiều — không hình dung được, nhưng cứ nghĩ như toạ độ GPS có 512 số thay vì 2 số. Người giống nhau thì "ở gần nhau".
- **T2:** 512 là kích thước output cố định của `w600k_r50.onnx`. Tại sao 512 chứ không phải 128 hay 1024: là lựa chọn của tác giả ArcFace, nhóm không tự đo. AdaFace và FaceNet cũng ra 512 nên thay model không phải sửa schema DB.
- **T3:** Chiều embedding đánh đổi giữa khả năng biểu diễn và nguy cơ overfit / chi phí lưu trữ. 512-d là mặc định của họ ArcFace. Trong DB lưu bằng kiểu `vector(512)` của pgvector (`db/init/001_schema.sql`).

### C-04. Cosine similarity
- **T1:** Cách đo hai dãy số giống nhau đến đâu, cho ra một số từ -1 đến 1. Bằng 1 là trùng khít, bằng 0 là chẳng liên quan gì. Hình dung như đo **góc** giữa hai mũi tên: cùng hướng thì góc bằng 0, điểm bằng 1.
- **T2:** `np.dot(a, b)` khi cả hai đã L2-normalize — chính là cosine, không cần chia norm nữa. Repo: `backend/app/services/matching.py:164`.
- **T3:** `cos θ = (a·b)/(‖a‖‖b‖)`. Khi ‖a‖=‖b‖=1 thì `‖a−b‖² = 2 − 2cos θ`, tức sắp xếp theo khoảng cách Euclid và theo cosine cho **cùng một thứ tự** — nên hai metric tương đương về mặt xếp hạng. `docs/10-KienTrucMoHinh.md:86-90`.

### C-05. Siêu cầu đơn vị (unit hypersphere)
- **T1:** Tưởng tượng mọi khuôn mặt đều bị đẩy lên bề mặt một quả bóng. Không ai được nằm trong ruột hay ngoài không gian — tất cả trên bề mặt. Khi đó thứ duy nhất phân biệt hai người là họ đứng cách nhau bao xa **trên bề mặt** đó.
- **T2:** L2-normalize (`matching.py:57`) chính là phép đẩy lên mặt cầu: chia vector cho độ dài của nó. Sau bước này mọi vector đều có norm = 1.
- **T3:** ArcFace L2-normalize cả feature lẫn weight của lớp phân loại, nên bài toán trở thành phân loại trên `S^511`. Hệ quả: độ dài không còn mang thông tin danh tính, chỉ góc mang. Đây cũng là lý do độ dài **trước** normalize được tự do mang thông tin khác — chất lượng ảnh (xem C-15).

### C-06. Vì sao margin đặt trên GÓC (ArcFace)
- **T1:** Để phân biệt người tốt hơn, ta cố ý "làm khó" model lúc học: bắt nó phải đẩy ảnh của cùng một người gần nhau hơn mức cần thiết. Khoảng "làm khó" thêm đó gọi là margin. ArcFace đặt margin trên **góc** — như bảo model "phải quay đúng hướng hơn 30 độ nữa mới được tính là đúng".
- **T2:** Trong loss huấn luyện, logit của lớp đúng là `s·cos(θ_y + m)` thay vì `s·cos θ_y`. Nhóm **không train lại** nên không đụng vào loss — nhưng chính vì loss này mà lúc inference phải dùng dot product trên vector đã normalize (`matching.py:164`), không dùng khoảng cách Euclid thô.
- **T3:** Ba họ khác nhau ở vị trí đặt margin — SphereFace `cos(m·θ)` (nhân vào góc, mất đơn điệu, cần piecewise), CosFace `cos θ − m` (trừ trên cosine, phi tuyến theo góc), ArcFace `cos(θ + m)` (cộng vào góc, giữ đơn điệu trên `[0,π]`, margin là khoảng cách trắc địa hằng số trên mặt cầu). Paper gốc `s=64, m=0.5`. `docs/10-KienTrucMoHinh.md:78-84`. **Lưu ý trung thực:** `s` và `m` là số **lấy từ paper**, không phải nhóm tự đo (`docs/10-KienTrucMoHinh.md:149`).

### C-07. 5 landmark & similarity transform (align)
- **T1:** Trước khi so sánh hai khuôn mặt, phải xoay và cắt chúng về cùng một tư thế — như xếp ảnh thẻ cho ngay ngắn trước khi dán. Máy dùng 5 điểm mốc: hai mắt, mũi, hai khoé miệng.
- **T2:** SCRFD trả `kps` shape (5,2). `insightface.utils.face_align.norm_crop()` tính một phép biến đổi affine (xoay + dịch + co giãn **đều**, không bóp méo) đưa 5 điểm về template chuẩn, output 112×112. Repo: `notebooks/eval_common.py:174`. Bản "nghèo" để đối chứng: `align_bbox` (`eval_common.py:182`) chỉ crop vuông + resize, **không xoay được**.
- **T3:** Similarity transform = 4 bậc tự do (scale, rotation, tx, ty), ước lượng bằng least-squares từ 5 cặp điểm. Đóng góp đo được: cách biệt intra/inter 0.6967 (landmark) so với 0.5919 (bbox) — tụt **10.47 pp**. `data/eval/model_comparison.csv`.

### C-08. Gallery / probe / enrollment
- **T1:** Gallery là "sổ hộ khẩu" — ảnh của những người đã đăng ký. Probe là khuôn mặt vừa xuất hiện trước camera, cần tra xem có trong sổ không. Enrollment là thủ tục ghi tên vào sổ.
- **T2:** Gallery = bảng `face_embedding` (is_active = true), nạp vào RAM qua `EmbeddingCache.reload()` (`matching.py:137`). Trong thực nghiệm: 20 danh tính × 5 ảnh = 100 vector (`data/dataset_manifest.json`). Probe = 804 ảnh test + 64 ảnh người lạ.
- **T3:** Đây là bài toán **identification** (1:N), không phải verification (1:1). Chiến lược đã chốt: max-similarity trên các ảnh enrollment của từng user, **không** dùng embedding trung bình (`matching.py:161-166`, `docs/00-Overview.md:75`).

### C-09. SCRFD — sample redistribution & computation redistribution
- **T1:** Hai mẹo huấn luyện. Mẹo một: lúc dạy, cố tình cho model xem nhiều mặt nhỏ hơn bình thường, vì mặt nhỏ mới là ca khó. Mẹo hai: với cùng một "ngân sách" tính toán cho trước, dồn phần lớn tính toán vào giai đoạn đầu — nơi mặt nhỏ còn nhìn thấy được.
- **T2:** SR = chiến lược crop/resize khi augment, lệch về dải kích thước nhỏ-trung bình. CR = tìm kiếm kiểu NAS cách chia FLOPs giữa backbone/neck/head dưới ngân sách cố định. Kết luận của paper: dồn vào backbone ở stride thấp — **trái trực giác** thiết kế cổ điển.
- **T3:** `docs/10-KienTrucMoHinh.md:28-36`. Bằng chứng thực nghiệm của nhóm ủng hộ SR: ở điều kiện suy giảm nặng, SCRFD tìm được 87.10% mặt còn YOLOv11n-face chỉ 38.25% (`data/eval/model_comparison_mixed_hard.csv`) — **lý thuyết kiến trúc dự đoán trước kết quả đo**.

### C-10. Cấu trúc head của SCRFD — 3 stride × 3 nhánh × 2 anchor
- **T1:** Model quét ảnh ở ba mức "độ mịn" khác nhau: mức mịn để bắt mặt nhỏ ở xa, mức thô để bắt mặt to ở gần. Ở mỗi mức nó trả ba thứ: có phải mặt không, mặt nằm ở đâu, và 5 điểm mốc ở đâu.
- **T2:** 9 output tensor = stride {8,16,32} × {cls 1 kênh, bbox 4 kênh, kps 10 kênh}. Ở input 640×640: stride 8 → 80×80×2 = 12800 dòng; stride 16 → 3200; stride 32 → 800. Số 2 là 2 anchor mỗi vị trí.
- **T3:** Đây là số **tự đo** từ ONNX graph, không chép paper — `docs/10-KienTrucMoHinh.md:40-50`, log gốc `data/logs/model_anatomy.txt`. Phát hiện "2 anchor/vị trí" nằm **ngoài** giả thuyết ban đầu của nhóm.

### C-11. IResNet-50
- **T1:** Bộ não trích đặc trưng. Là bản ResNet-50 quen thuộc nhưng được sửa lại cho ảnh khuôn mặt nhỏ 112×112.
- **T2:** Ba khác biệt so với ResNet gốc: (1) stem là Conv 3×3 stride 1 thay vì 7×7 stride 2 — không giảm độ phân giải sớm; (2) thứ tự trong block là BN-Conv-BN-PReLU-Conv-BN; (3) PReLU thay ReLU. Head: BN → Dropout → FC(512) → BN.
- **T3:** Nhóm xác định cấu hình `[3,4,14,3]` = 24 block bằng **ba phép đếm độc lập cùng khớp**: 24 node `Add`, 25 `PReLU` (24 block + 1 stem), 53 `Conv` (48 + 1 stem + 4 downsample). Đối chứng thứ tư: checkpoint AdaFace IR-50 từ repo khác có đúng `body.0`…`body.23`. Tổng 43,590,976 tham số. `docs/10-KienTrucMoHinh.md:107-121`.

### C-12. Threshold (ngưỡng)
- **T1:** Ranh giới quyết định. Điểm giống nhau trên ngưỡng thì kết luận "đúng người này", dưới ngưỡng thì "không nhận ra". Đặt thấp quá thì nhận nhầm người lạ; đặt cao quá thì người thật cũng bị từ chối.
- **T2:** Đọc từ `SystemConfig.matching_threshold`, **không hardcode** (`matching.py:144-146`). Giá trị hiện tại 0.35, seed trong `db/init/001_schema.sql:165`.
- **T3:** Chọn bằng quét lưới 0.20→0.80 bước 0.01, tiêu chí: F1 macro cực đại trong vùng FAR ≤ 1%, lấy **điểm giữa** dải cực đại (`notebooks/06_threshold_metrics.py:64-65`). Dải cực đại đo được: [0.23, 0.47].

### C-13. FAR / FRR / Precision / Recall / F1
- **T1:** FAR = tỉ lệ **người lạ bị nhận nhầm thành người quen** (nguy hiểm — cho người ngoài vào). FRR = tỉ lệ **người quen bị từ chối** (phiền — phải đứng lại thử lại). Precision = trong những lần hệ thống nói "đây là anh A", bao nhiêu phần trăm đúng. Recall = trong tất cả những lần anh A đi qua, hệ thống nhận ra được bao nhiêu phần trăm. F1 = trung bình điều hoà của hai cái, một con số gộp.
- **T2:** Tính trong `eval_common.evaluate_predictions()` (`notebooks/eval_common.py:435`). Repo tách riêng thêm một cột **`misid_rate`** = nhận **sai danh tính** A→B, không gộp vào FN.
- **T3:** Tại ngưỡng 0.35: P 1.0000 / R 0.9952 / F1 0.9975 ±0.0104 / FAR 0.0000 / FRR 0.0048 / misid 0.0000 (`data/eval/arcface_scrfd_landmark/metrics_summary.json`). Lý do tách `misid`: hệ quả nghiệp vụ khác hẳn — từ chối nhầm gây phiền, nhận sai danh tính ghi sai lịch sử của **hai** người cùng lúc.

### C-14. Macro-average vs micro-average
- **T1:** Micro = gộp tất cả rồi chia — người có nhiều ảnh sẽ lấn át. Macro = tính điểm cho từng người rồi lấy trung bình — mỗi người một phiếu, ai cũng như ai.
- **T2:** Cài trong `eval_common.evaluate_predictions()`; mọi bảng đều macro + độ lệch chuẩn giữa 20 danh tính, micro chỉ để cột phụ đối chiếu.
- **T3:** **Vì sao bắt buộc:** tập test lệch 10–190 ảnh/người, trung bình 40.2; Colin Powell chiếm **23.63%**, ba người đông nhất chiếm **50.62%** (tính từ `data/dataset_manifest.json`). Ví dụ cụ thể từ `per_identity.csv`: Michael Schumacher 11 ảnh sai 1 → F1 0.9524; Colin Powell 190 ảnh cũng sai 1 → F1 0.9974. Cùng một lỗi, đóng góp khác nhau 40 lần vào micro.

### C-15. Norm của embedding thô — vì sao mang thông tin chất lượng
- **T1:** Ngoài "hướng" của dãy số (cho biết là ai), còn có "độ dài" của nó. Độ dài này bình thường bị vứt đi. Nhưng hoá ra ảnh rõ nét cho độ dài lớn, ảnh mờ tối cho độ dài nhỏ — nó là một thước đo chất lượng miễn phí.
- **T2:** `w600k_r50.onnx` trả vector **chưa** normalize; insightface normalize ở postprocess. Nhóm giữ lại độ dài đó ở `FaceResult.embedding_norm` (`face_pipeline.py:48`). Đo thật trên 6 khuôn mặt: **21.0–25.9**, đi cùng chiều `det_score`.
- **T3:** Insight từ MagFace (CVPR 2021) và AdaFace (CVPR 2022). Norm với input ngẫu nhiên = **9.5840** ≠ 1, xác nhận graph không normalize sẵn (`docs/10-KienTrucMoHinh.md:125`). **Nhóm đã kiểm chứng lại giả thuyết chứ không tin suông:** r(norm, similarity đúng người) = **+0.4191** ở tập suy giảm nhưng chỉ **+0.1163** ở tập sạch (`data/eval/*/behavior_report.json`) → tín hiệu chỉ tồn tại khi chất lượng dao động.

### C-16. Intra-class vs inter-class
- **T1:** Intra = khoảng cách giữa hai ảnh của **cùng một người**. Inter = giữa hai người **khác nhau**. Model tốt là model kéo intra sát nhau và đẩy inter xa ra. Nhìn hai cái này là biết model phân biệt tốt đến đâu, **không cần chọn ngưỡng**.
- **T2:** Repo tính ở `separation_stats()` (`notebooks/07_ablation.py:82`) và `genuine_impostor()` (`eval_common.py:487`).
- **T3:** 804 cặp cùng người: trung bình **0.7383**, std 0.0695, thấp nhất 0.0630. 16 556 cặp khác người: trung bình **0.0416**, std 0.0516, cao nhất 0.2351. Vùng chồng lấn [0.0630, 0.2351]. **Chú ý con số ít ai để ý:** chỉ 0.25% cặp cùng người rơi vào vùng đó, **nhưng 32.89% cặp khác người cũng nằm trong đó** (`overlap_impostor_ratio` trong `metrics_summary.json`) — xem **E-14** để biết cách trả lời nếu bị hỏi.

### C-17. ROC & AUC
- **T1:** Một biểu đồ vẽ hết mọi ngưỡng có thể đặt, cho thấy đánh đổi giữa "bắt đúng người quen" và "cho lọt người lạ". AUC là diện tích dưới đường đó — càng gần 1 càng tốt. Ưu điểm: nó không phụ thuộc việc mình chọn ngưỡng nào.
- **T2:** `eval_common.roc_auc()` (`eval_common.py:517`). Hình: `data/eval/figures/arcface_scrfd_landmark_roc.png` (có phóng to vùng FPR ≤ 2%).
- **T3:** AUC = 0.999236 với ArcFace + SCRFD + landmark trên LFW nguyên bản. AdaFace nhỉnh hơn ở AUC (0.999851) dù F1 bằng nhau — nghĩa là AdaFace xếp hạng tốt hơn một chút nhưng không đổi kết quả ở điểm vận hành đã chọn.

### C-18. EER (Equal Error Rate)
- **T1:** Điểm mà tỉ lệ nhận nhầm người lạ đúng bằng tỉ lệ từ chối nhầm người quen. Một con số tóm tắt duy nhất để so hai model.
- **T2:** Đo trong `06_threshold_metrics.py`, ghi vào `metrics_summary.json`.
- **T3:** EER = 0.0024 tại ngưỡng 0.23. **Nhóm không vận hành ở EER** mà ở 0.35 — vì với kiểm soát ra vào, FAR và FRR không có giá trị ngang nhau; cho lọt người lạ nguy hiểm hơn từ chối nhầm.

### C-19. Ablation study
- **T1:** Cách chứng minh một cải tiến thật sự có tác dụng: bật/tắt từng phần một, mỗi lần chỉ một thứ, rồi xem số thay đổi thế nào. Như đầu bếp thử món bằng cách bỏ đúng một gia vị.
- **T2:** `notebooks/07_ablation.py`, 4 dòng cộng dồn: baseline → +B1 gộp đều → +B1 có trọng số → +B1+B2. Script gọi **thẳng hàm production** `app.services.matching.fuse_embeddings` (`07_ablation.py:38`) — bảng đo đúng đoạn code đang chạy, không phải bản cài lại cho báo cáo.
- **T3:** Dòng "gộp đều" là **nhóm đối chứng bắt buộc**: không có nó thì không tách được phần lợi do *có nhiều frame hơn* với phần lợi do *biết chọn frame tốt* — mà đóng góp thật của nhóm nằm ở vế thứ hai.

### C-20. t-SNE
- **T1:** Kỹ thuật ép không gian 512 chiều xuống mặt phẳng 2 chiều để **nhìn** được. Mỗi người thành một cụm chấm; cụm nào dính vào nhau là hai người dễ bị lẫn.
- **T2:** Hình: `data/eval/figures/arcface_scrfd_landmark_tsne.png` và bản `_mixed_hard_`.
- **T3:** ⚠️ **Cảnh báo khi trình bày:** t-SNE **không bảo toàn khoảng cách toàn cục** — khoảng cách giữa hai cụm trên hình không có ý nghĩa định lượng. Chỉ dùng nó để *minh hoạ*, mọi kết luận định lượng phải dựa vào histogram intra/inter và AUC. Nếu thầy hỏi "hai cụm cách nhau bao nhiêu" thì phải trả lời bằng số cách biệt 0.6967, không đọc từ hình.

### C-21. T-norm / cohort normalization (cải tiến B2)
- **T1:** Thay vì hỏi "điểm giống nhau có cao không", hỏi "điểm này có **nổi bật hơn hẳn** so với điểm của tất cả những người còn lại không". Ưu điểm: nếu ảnh thiếu sáng làm *mọi* điểm tụt, thì cái nổi bật vẫn nổi bật.
- **T2:** `matching.py:105 cohort_normalize()` — với mỗi danh tính, tính z = (điểm của nó − mean điểm các danh tính **khác**) / std các danh tính khác. Bỏ qua nếu gallery < 5 người (`MIN_COHORT_SIZE`, `matching.py:46`). Bật/tắt qua `SystemConfig.cohort_norm_enabled`, **mặc định tắt**.
- **T3:** Kỹ thuật kinh điển trong speaker verification. **Kết quả trung thực: không cải thiện gì** trên tập này — mức z tối ưu tìm được là 0.00, luật quyết định thoái hoá về đúng B1. Lý do: FAR đã bằng 0 ở mọi cấu hình nên không còn ca nhận nhầm nào để loại. Vẫn giữ trong code, có test.

### C-22. Triplet loss vs additive angular margin vs adaptive margin
- **T1:** Ba thế hệ cách dạy model. 2015: đưa ba ảnh một lúc (một cặp cùng người + một người khác) và bảo "kéo cặp này gần, đẩy cái kia xa". 2019: bỏ cách ba ảnh, thay bằng ép một khoảng an toàn cố định lên **góc**. 2022: khoảng an toàn đó **tự co giãn** theo chất lượng ảnh — ảnh mờ thì nới lỏng.
- **T2:** FaceNet (2015) dùng triplet; ArcFace (2019) `cos(θ+m)` với m cố định; AdaFace (2022) điều tiết m theo norm của feature.
- **T3:** Vì sao đây là **một trục tiến hoá** chứ không phải ba model ngẫu nhiên: triplet phụ thuộc nặng vào chiến lược chọn triplet khó (hard mining), tốn kém và bất ổn định; margin-based loại bỏ được điều đó bằng cách áp margin trực tiếp trong softmax; adaptive margin xử lý tiếp vấn đề margin cố định phạt oan ảnh chất lượng thấp. Số đo của nhóm chứng minh bước 1→2 rất rõ (inter_max 0.7326 → 0.2351) nhưng bước 2→3 **không** thấy được — xem **D-03**.

### C-23. Guard n-frame / presence tracking / cooldown
- **T1:** Ba lớp chống ghi nhầm. Một: phải thấy cùng một người ba khung hình liên tiếp mới tin. Hai: người đó phải rời khỏi khung hình ít nhất 4 giây thì lần xuất hiện sau mới tính là lượt mới — tránh việc đứng nói chuyện trước camera bị ghi 100 lần. Ba: hai lần ghi của cùng một người phải cách nhau ít nhất 5 phút.
- **T2:** Lớp 1 = `FrameAccumulator` (`access_control.py:74`), ephemeral trong scope 1 kết nối WebSocket. Lớp 2 = `PresenceTracker.is_new_track_session()` (`access_control.py:58`), global in-memory. Lớp 3 = so với bản ghi **đã persist** trong DB (`access_control.py:41`). Tham số đọc từ `SystemConfig`: `t_absence_seconds` = 4, `cooldown_minutes` = 5.
- **T3:** Lớp 1 chính là chỗ cải tiến B1 gắn vào: `FrameAccumulator` nay giữ lại embedding + tín hiệu chất lượng cả chuỗi thay vì chỉ đếm (`access_control.py:92-93`), và khi CONFIRMED thì gọi `consume_fused()` (`access_control.py:138`). Luồng thật nối ở `realtime_ws.py:205-223`.

### C-24. pgvector
- **T1:** Một tiện ích cắm thêm vào cơ sở dữ liệu PostgreSQL, cho phép lưu thẳng dãy 512 số và tìm kiếm "ai giống nhất" ngay trong database.
- **T2:** Kiểu cột `vector(512)` trong `db/init/001_schema.sql`, chạy qua image Docker `pgvector/pgvector:pg16`.
- **T3:** **Vì sao chọn pgvector chứ không phải FAISS/Milvus:** quy mô của đồ án là 150–400 vector, brute-force là đủ (`docs/00-Overview.md:78`); thêm một hệ vector DB riêng là chi phí vận hành không đổi lấy được gì. Và trên hot-path thì hệ thống **không** truy vấn DB — nó dùng `EmbeddingCache` in-memory (`matching.py:127`), pgvector chỉ là nguồn dữ liệu bền vững.

### C-25. JWT / RBAC
- **T1:** JWT là "vé vào cửa" có thời hạn mà server phát cho trình duyệt sau khi đăng nhập đúng. RBAC là phân quyền theo vai: người này được xoá user, người kia chỉ được xem.
- **T2:** access token 30–60 phút + refresh token 7 ngày, mật khẩu băm bcrypt, hai vai `super_admin` / `staff` (`docs/00-Overview.md:79`). WebSocket xác thực qua query param `?token=` vì trình duyệt không gửi header Bearer tiện lợi trên WS (`backend/app/routers/realtime_ws.py`).
- **T3:** ⚠️ Điểm yếu phải biết: token trong query string có thể lọt vào access log của reverse proxy. Trong phạm vi đồ án chạy local nên chấp nhận được, nhưng nếu thầy hỏi thì **thừa nhận** và nêu hướng đúng: dùng subprotocol header hoặc ticket một-lần.

### C-26. WebSocket
- **T1:** HTTP thông thường là "hỏi rồi mới trả lời". WebSocket là đường dây mở liên tục hai chiều — camera đẩy khung hình lên, server đẩy sự kiện xuống Dashboard ngay lập tức, không cần trình duyệt hỏi lại.
- **T2:** Hai kênh: `/ws/recognition/{camera_id}` nhận frame JPEG nhị phân; `/ws/dashboard/events` server push `{access.created, unknown.detected}`. `backend/app/routers/realtime_ws.py`.
- **T3:** Lý do phải là WS chứ không REST: luồng frame liên tục ~22 lần/giây, mỗi lần bắt tay HTTP mới là chi phí không chấp nhận được; và Dashboard cần server-push, REST polling sẽ hoặc trễ hoặc tốn.

### C-27. FPS
- **T1:** Số khung hình xử lý được mỗi giây. Càng cao càng mượt. Dưới 15 thì người đi qua nhanh sẽ bị lỡ.
- **T2:** Đo bằng `notebooks/01_webcam_pipeline_demo.py --duration 25 --headless --warmup 5 --log`, log từng frame lưu ở `data/logs/fps_bcdk2.txt`.
- **T3:** Steady-state (bỏ 5 frame warm-up, còn 213 frame): trung bình **22.4 FPS** (44.7 ms), trung vị **25.6 FPS**, p90 15.2 FPS, nhanh nhất **35.6 FPS**. Frame đầu tiên tốn **8909.4 ms** vì nạp model. 90.1% khung hình đạt ≥ 15 FPS. Máy: Ryzen 5 5600H + RTX 3050. **Xem E-12 về việc nói con số nào.**

### C-28. Suy giảm tổng hợp (synthetic degradation)
- **T1:** Vì bộ ảnh có sẵn quá "đẹp", nhóm phải tự làm xấu ảnh đi một cách có kiểm soát — làm mờ, thu nhỏ, giảm sáng, nén — để xem model chịu được đến đâu.
- **T2:** `notebooks/degradations.py`: `blur` (Gauss), `downscale` (thu nhỏ rồi phóng ngược), `low_light` (nhân gain + cộng nhiễu Gauss), `jpeg` (nén q thấp). Thứ tự áp dụng cố định: thu nhỏ → nhoè → thiếu sáng → nén, mô phỏng đúng chuỗi vật lý khoảng cách → quang học → phơi sáng → mã hoá (`degradations.py:106-118`). Mức suy giảm của mỗi ảnh bốc theo **seed suy từ tên file** (`degradations.py:121`) nên tái lập được.
- **T3:** Hai bộ mức: `mixed` (nhẹ) và `mixed_hard` (nặng, `degradations.py:80-86`). **Hạn chế phải nói:** blur Gauss ≠ nhoè chuyển động; hạ gamma + nhiễu ≠ nhiễu cảm biến ISO cao; thu nhỏ ảnh ≠ mất chi tiết quang học ở xa. Kết luận rút ra là về **xu hướng và thứ hạng**, không phải con số tuyệt đối.

---

# PHẦN D — BA CÂU CHUYỆN PHẢI KỂ TRÔI CHẢY

Mỗi câu chuyện theo mạch: *tình huống → phát hiện → hành động → số liệu → bài học*.
Đây là phần mang "chất học thuật" của buổi trình bày. Nếu chỉ nhớ được ba thứ trong tài liệu này, hãy nhớ ba câu chuyện này.

## D-01. BƯỚC NGOẶT 25/07 — accuracy từ *kết quả* thành *công cụ đo*

### Tình huống
Ngày 25/07/2026 nhóm báo cáo tiến độ với ba ý (`docs/09-DinhHuongGVHD.md:13`): (a) đang dùng SCRFD-10GF + ArcFace R50 w600k, (b) pipeline detect→align→embed→match đã chạy realtime, (c) ngưỡng đang để tạm 0.55, sẽ chọn bằng ROC/FAR-FRR sau khi có dataset.

Nhóm chờ đợi phản hồi về mặt kỹ thuật. GVHD phản hồi **từng ý một**, và cả ba đều không nói về kỹ thuật:

| Nhóm báo cáo | GVHD phản hồi (nguyên văn) |
|---|---|
| Dùng SCRFD + ArcFace | *"Hai mô hình này cũ rồi, một là phải có cải tiến mô hình, hai là phải hiểu rõ cấu trúc mô hình này."* |
| Pipeline chạy realtime | *"Có thể so sánh được các mô hình khác thì tốt, không được thì cứ chạy chính nó và phân tích kĩ để thấy được khả năng dự đoán của nó."* |
| Ngưỡng tạm 0.55, sẽ chọn bằng ROC | *"Độ chính xác không quan trọng trong học thuật, nếu bạn hiểu rõ cấu trúc mô hình, cách vận hành nó thì việc cải thiện rất dễ."* |

### Nhóm phát hiện gì
Ba câu trên **không phải ba góp ý rời rạc mà là một thông điệp**: ghép các model pretrained lại rồi báo cáo "accuracy 95%, 36 FPS" là **công việc kỹ thuật, không phải công việc học thuật**. Lý do rất cụ thể: bất kỳ ai đọc tài liệu InsightFace cũng làm được, và con số accuracy đó là **công của tác giả ArcFace**, không phải đóng góp của nhóm (`docs/09-DinhHuongGVHD.md:29`).

Chi tiết nhóm cho là quan trọng nhất khi diễn giải: câu *"hiểu rõ cấu trúc thì việc cải thiện rất dễ"* cho thấy GVHD coi **hiểu kiến trúc là con đường dẫn tới cải tiến**, chứ không phải hai lựa chọn thay thế nhau. Nên nhóm quyết định **làm cả hai**, lấy hiểu kiến trúc làm nền cho cải tiến.

### Nhóm làm gì
Viết một tài liệu định hướng (`docs/09-DinhHuongGVHD.md`) và đặt nó làm **tài liệu đọc-trước bắt buộc** cho mọi kế hoạch sau đó, kèm một checklist 5 câu tự kiểm (`docs/09-DinhHuongGVHD.md:131-139`):

1. Việc này trả lời được câu "đóng góp học thuật của nhóm là gì" hay chỉ làm hệ thống chạy tốt hơn?
2. Có giải thích được bằng kiến trúc / hàm loss, hay chỉ là "thử thấy tốt hơn"?
3. Kết quả trình bày được dạng ablation hoặc phân tích hành vi, hay chỉ là một con số?
4. Có mốc so sánh **mới hơn** baseline chưa?
5. Nếu model sai, có giải thích được **vì sao** sai không?

Rồi phân loại lại toàn bộ hạng mục thành **bị hạ cấp** và **được nâng cấp** (`docs/09-DinhHuongGVHD.md:40-53`):

| Bị hạ cấp (vẫn làm, nhưng không là điểm nhấn) | Được nâng cấp thành trọng tâm |
|---|---|
| Accuracy / Precision / Recall / F1 / FAR như kết quả cuối | Kiến trúc, hàm loss, cơ chế — giải thích được, vẽ được, tự kiểm chứng được |
| FPS như một thành tích | Đóng góp cải tiến của riêng nhóm + bảng ablation |
| Chọn threshold như một đóng góp | Phân tích hành vi và giới hạn: sai ở đâu, sai vì sao |
| "Hệ thống chạy đầy đủ, không crash" như luận điểm học thuật | |

Giai đoạn 6 được tách làm đôi: **6A** (hiểu kiến trúc — không cần dataset, làm ngay) và **6B** (thực nghiệm — cần dataset).

### Số liệu chứng minh nhóm đã thực sự đổi hướng
Không phải đổi trên giấy. Bằng chứng cụ thể:

- Ma trận so sánh **bị sửa lại** vì phát hiện lỗi phương pháp: cả hai model đối chứng cũ (YOLO-face, FaceNet 2015) đều **cũ hơn** baseline, nên chỉ chứng minh được điều thế giới đã biết từ 2019. Đã thêm AdaFace 2022 (`docs/09-DinhHuongGVHD.md:97`).
- Một lỗi phương pháp **tự phát hiện và tự sửa** khi làm: bản đầu của script đo loại ảnh detect trượt ra khỏi mẫu số → detector càng kém thì chỉ số càng **đẹp**, vì đúng những ca khó nhất tự biến mất. Đã sửa: ảnh detect trượt nhận điểm −1 nên luôn tính là bị từ chối (`docs/12-KetQuaThucNghiem.md:37`). Chính nhờ sửa cái này mà chênh lệch thật giữa SCRFD và YOLO mới lộ ra.
- Ngưỡng 0.55 tạm bợ đã được thay bằng 0.35 chọn bằng quét ROC/F1 có phương pháp, ghi vào `SystemConfig` (`db/init/001_schema.sql:165`).

### Bài học rút ra — nói nguyên văn
> "Bài học lớn nhất em rút ra từ chuyện này không phải về kỹ thuật. Trước ngày 25/07 em đang đo **mức độ hoàn thành** của mình — hệ thống chạy chưa, số đẹp chưa. Sau ngày đó em phải đo **mức độ hiểu** của mình — em có giải thích được vì sao nó hoạt động không, và em có biết nó hỏng ở đâu không. Hai câu hỏi đó dẫn tới hai loại công việc hoàn toàn khác nhau."

---

## D-02. CẢI TIẾN B1 — từ một dòng code lãng phí tới một đóng góp có số liệu

### Tình huống
Hệ thống có ba lớp chống nhiễu. Lớp đầu tiên là **guard n-frame**: phải thấy cùng một danh tính trong 3 khung hình liên tiếp mới ghi nhận sự kiện. Cơ chế này có từ Giai đoạn 4 và chạy đúng chức năng của nó — chống nhận nhầm tức thời.

### Nhóm phát hiện gì
Khi đọc lại code của chính mình dưới lăng kính "đóng góp học thuật ở đâu", nhóm thấy một chỗ lãng phí:

> Guard đếm đủ 3 frame rồi **dùng embedding của frame cuối**. Hai frame trước chỉ để bỏ phiếu, còn hai vector 512 chiều đã tính xong thì **bị vứt đi**.

Tức là hệ thống trả đủ chi phí tính toán cho 3 lần suy luận mạng nhưng chỉ dùng 1/3 kết quả. Và tệ hơn: nếu frame thứ 3 tình cờ là frame xấu nhất trong chuỗi (người vừa quay đầu, vừa bị loá), thì nó **vẫn là frame quyết định**.

Phát hiện thứ hai đến từ khối A (tự mổ model), và đây mới là chỗ biến một ý tưởng kỹ thuật thành một đóng góp có cơ sở lý thuyết:

> Output của `w600k_r50.onnx` **không được L2-normalize sẵn trong graph** — norm đo được với input ngẫu nhiên là **9.5840**, khác 1 rõ rệt (`docs/10-KienTrucMoHinh.md:125`). Việc normalize do code Python của insightface làm ở postprocess. Nghĩa là hệ thống đang giữ `normed_embedding` và **vứt đúng cái đại lượng** mà MagFace (2021) và AdaFace (2022) chỉ ra là mang thông tin **chất lượng ảnh**.

### Nhóm làm gì

**Bước 1 — giữ lại tín hiệu.** Thêm `FaceResult.embedding_norm` vào pipeline (`backend/app/services/face_pipeline.py:48`). Đo thật trên 6 khuôn mặt: norm dao động **21.0–25.9**, đi cùng chiều `det_score` (det 0.920 → norm 25.92; det 0.879 → norm 21.02).

**Bước 2 — sửa bộ tích luỹ.** `FrameAccumulator` nay giữ lại embedding + tín hiệu chất lượng của cả chuỗi thay vì chỉ đếm (`access_control.py:92-93`); khi CONFIRMED thì gọi `consume_fused()` (`access_control.py:138`).

**Bước 3 — phép hợp nhất.** `fuse_embeddings()` (`matching.py:81`) — tổng có trọng số rồi L2-normalize lại. Trọng số = `det_score × norm`, chuẩn hoá theo giá trị lớn nhất trong chuỗi rồi nâng luỹ thừa `p` (`quality_weights()`, `matching.py:62`).

*Cơ sở kiến trúc nói ra miệng:* "ArcFace ép feature lên siêu cầu đơn vị nên **hướng** mang danh tính, còn **độ dài** vector thô tương quan với chất lượng. Trung bình có trọng số nhiều quan sát của cùng một danh tính là phép **giảm phương sai** trực tiếp trên mặt cầu đó — frame mờ đóng góp ít hơn, thay vì có nguy cơ trở thành frame quyết định như trước."

**Bước 4 — nối vào luồng thật.** `realtime_ws.py:208` tính `quality = det_score × embedding_norm`; `:215-223` khi CONFIRMED thì match lại bằng vector hợp nhất. Có một chi tiết an toàn đáng nêu: nếu vector hợp nhất lại **rớt dưới ngưỡng** thì không ghi log — thà bỏ sót còn hơn ghi sai danh tính (`realtime_ws.py:220-223`).

**Bước 5 — thiết kế phép đo cho tử tế.** Đây là chỗ tốn công nhất và cũng là chỗ đáng kể nhất:

- Đo trên LFW nguyên bản thì **mọi biến thể đều chạm trần F1 = 1.0000** → bảng ablation vô nghĩa. Nhóm **không** kết luận "cải tiến vô dụng" mà kết luận "**phép đo quá dễ so với bài toán thật**" → tự sinh bộ suy giảm có kiểm soát (`notebooks/degradations.py`).
- Bắt buộc có dòng **đối chứng "gộp trung bình đều"**. Không có nó thì nhận nhầm công của phép trung bình thành công của trọng số chất lượng.
- Script ablation gọi **thẳng hàm production** (`07_ablation.py:38`), không cài lại riêng cho báo cáo.
- Gallery enrollment **không bao giờ bị suy giảm** — ngoài đời ảnh đăng ký được chụp có kiểm soát.

### Số liệu chứng minh

**Suy giảm nặng (`mixed_hard`)** — `data/eval/arcface_scrfd_landmark_mixed_hard/ablation.csv`:

| Cấu hình | Ngưỡng | F1 macro | ±std | FRR | intra | intra_min | Δ F1 |
|---|---|---|---|---|---|---|---|
| Baseline (frame cuối) | 0.25 | 0.9737 | 0.0394 | 0.0484 | 0.5117 | 0.0932 | — |
| +B1 gộp **đều** | 0.26 | 0.9882 | 0.0335 | 0.0214 | 0.6077 | 0.2181 | +1.445 pp |
| **+B1 có trọng số (p=4)** | 0.25 | **0.9953** | **0.0149** | **0.0089** | 0.6085 | **0.2534** | **+2.159 pp** |
| +B1+B2 | 0.25 | 0.9953 | 0.0149 | 0.0089 | *(thang z)* | — | +2.159 pp |

Ba điều đọc ra từ bảng, nói theo đúng thứ tự này:

**(1) Phần lớn cái lợi đến từ VIỆC GỘP, không phải từ trọng số.** Chỉ riêng gộp đều đã kéo FRR từ 0.0484 xuống 0.0214 — giảm hơn một nửa. Trọng số chất lượng đóng góp phần còn lại: 0.0214 → 0.0089.

**(2) Trọng số bảo vệ CA TỆ NHẤT.** Cột `intra_min` (similarity thấp nhất với đúng danh tính) đi từ 0.0932 → 0.2181 (gộp đều) → **0.2534** (có trọng số). Với hệ kiểm soát ra vào, ca tệ nhất mới là con số quan trọng, không phải trung bình.

**(3) Độ lệch chuẩn giữa các danh tính cũng giảm** (0.0394 → 0.0149): cải tiến không chỉ nâng trung bình mà còn làm hệ thống **đều tay hơn** giữa 20 người.

**Kiểm chứng tiền đề — phần nhóm cho là đắt nhất.** Cải tiến đứng trên giả thuyết mượn từ MagFace/AdaFace. Nếu giả thuyết sai thì trọng số vô nghĩa. Phép kiểm **đúng** không phải "norm có tương quan với det_score" (hai mạng khác nhau) mà là "**norm có dự báo được ảnh đó sẽ khớp tốt hay không**":

| Tương quan Pearson | LFW nguyên bản | LFW suy giảm nặng |
|---|---|---|
| r(norm, similarity đúng người) | +0.1163 | **+0.4191** |
| r(det_score, similarity đúng người) | +0.0667 | +0.1375 |
| r(det_score × norm, similarity) — *đại lượng B1 dùng* | +0.1557 | +0.3480 |
| r(det_score, norm) | **−0.3071** | +0.1868 |

*(`data/eval/*/behavior_report.json`)*

Giả thuyết được ủng hộ **nhưng có điều kiện**: tín hiệu chỉ mạnh khi chất lượng thật sự dao động (+0.42) và gần như biến mất trên ảnh sạch (+0.12). Điều này **giải thích trực tiếp** vì sao trọng số chỉ giúp ở điều kiện khó — hai phần của báo cáo khớp nhau, không phải hai quan sát rời rạc.

Dòng cuối bảng cũng đáng nói: r(det_score, norm) **âm** trên ảnh sạch (−0.31) → hai tín hiệu này **không đo cùng một thứ**, càng củng cố việc dùng **tích** của chúng thay vì chỉ một.

**Chi phí tính toán = 0.** Hai tín hiệu đều đã có sẵn sau bước detect/embed; phép hợp nhất là một tổng có trọng số trên 3 vector 512 chiều, chạy **một lần mỗi lần CONFIRMED** chứ không phải mỗi frame. Không thêm một lần suy luận mạng nào.

### PHẦN BẤT LỢI — bắt buộc nằm trong kịch bản chính

**Bất lợi 1 — ở mức suy giảm VỪA, trọng số KÉM HƠN gộp đều.**
`data/eval/arcface_scrfd_landmark_mixed/ablation.csv`: gộp đều đạt F1 **1.0000** / FRR 0.0000, gộp có trọng số chỉ **0.9929** / FRR 0.0125.

> **Cách nói:** "Ở mức suy giảm vừa, cải tiến của em **kém hơn** phương án đối chứng đơn giản. Em không giấu con số này. Cách đọc đúng là: cải tiến của em **đổi một chút hiệu năng ở điều kiện dễ để lấy lại nhiều hơn ở điều kiện khó**. Với bài toán kiểm soát ra vào thì đánh đổi đó hợp lý, vì lỗi chỉ xảy ra ở điều kiện khó — ở điều kiện dễ thì cả hai phương án đều gần như không sai. Nhưng nếu bài toán khác, ví dụ hệ thống chỉ chạy trong phòng đủ sáng, thì phương án đơn giản hơn mới là lựa chọn đúng."

**Bất lợi 2 — B2 không cải thiện gì.** Mức z tối ưu tìm được là **0.00**, luật quyết định thoái hoá về đúng B1. Lý do rõ ràng: FAR đã bằng 0 ở mọi cấu hình nên không còn ca nhận nhầm nào để cohort loại.

> **Cách nói:** "Em vẫn cài đặt đầy đủ B2, có test, và tắt mặc định qua `SystemConfig`. Nó chỉ có đất dụng võ khi gallery lớn hơn nhiều, vì số cặp so sánh sai tăng theo cỡ gallery. Em cho rằng ghi nhận một cải tiến **không có tác dụng trên dữ liệu hiện có** thì đúng hơn là im lặng bỏ nó khỏi báo cáo — và nó cũng chỉ ra đúng chỗ mà phép đo của em còn yếu."

**Bất lợi 3 — thiên vị siêu tham số.** `p = 4` được chọn trên **chính các tập dùng để báo cáo**.

Cách chọn p, để thầy thấy nó không tuỳ tiện (`docs/12-KetQuaThucNghiem.md:138-157`): quét p ∈ {0, 0.5, 1, 2, 4, 8, 16} × 3 nguồn tín hiệu. Đọc theo intra trung bình thì `norm` đơn thuần thắng (0.6112 tại p=4) — nhưng nhìn cột ca tệ nhất thì ngược lại: với `norm`, p tăng làm `intra_min` **tụt** 0.2181 → 0.1857; với `det_score × norm`, p=4 lại **nâng** `intra_min` lên 0.2534. Giải thích: `det_score` thấp báo hiệu **chính detector cũng thấy khuôn mặt mơ hồ** — đúng những frame mà embedding dễ là rác nhất. Chọn cuối cùng theo **tiêu chí minimax**: F1 trung bình của p=2 và p=4 bằng nhau (0.9961), nên lấy trường hợp **tệ nhất** trong ba mức — p=2 → 0.9882, p=4 → 0.9929 → chọn p=4.

> **Cách nói:** "Cách khắc phục đúng là chọn p trên một tập validation riêng. Em chưa làm được vì tổng số danh tính chỉ có 20, chia thêm thì mọi con số mất ý nghĩa thống kê. Nên con số cải thiện 2.16 điểm phần trăm phải đọc là **giới hạn trên lạc quan**, không phải kỳ vọng khi triển khai thật."

⚠️ **CHƯA CÓ SỐ trên đĩa:** bảng quét p ở `docs/12` §3.5 chỉ được **in ra màn hình**, không ghi file (`notebooks/07_ablation.py:206-223`). Muốn có lại phải chạy:

```bash
conda run -n tttn python notebooks/07_ablation.py --tag arcface_scrfd_landmark_mixed_hard --power-sweep
```

### Bài học rút ra — nói nguyên văn
> "Bài học của em ở đây có hai vế. Vế thứ nhất: đóng góp học thuật không nhất thiết phải là train lại một model mới — cải tiến ở khâu tổng hợp và quyết định vẫn là đóng góp hợp lệ, miễn là giải thích được bằng kiến trúc và chứng minh được bằng ablation. Vế thứ hai, và em nghĩ vế này quan trọng hơn: **thiết kế phép đo khó hơn thiết kế cải tiến**. Đoạn code cải tiến của em chỉ khoảng 40 dòng. Nhưng để bảng ablation nói lên được điều gì, em phải thêm dòng đối chứng, phải tự sinh dữ liệu suy giảm vì phép đo cũ chạm trần, phải quét siêu tham số theo tiêu chí minimax thay vì lấy max, và phải tự thừa nhận là mình đang thiên vị siêu tham số."

---

## D-03. KẾT QUẢ ĐI NGƯỢC KỲ VỌNG — AdaFace 2022 không thắng ArcFace 2019

### Tình huống
GVHD nói *"hai mô hình này cũ rồi"*. Nhóm nhận ra kế hoạch so sánh cũ có **lỗi phương pháp**: cả hai model đối chứng (YOLO-face, FaceNet 2015) đều **cũ hơn** baseline. So như vậy chỉ chứng minh được "ArcFace hơn đồ 2015" — điều thế giới đã biết từ 2019, và chính là cái GVHD phê (`docs/09-DinhHuongGVHD.md:97`).

Nên bắt buộc phải thêm một mốc **mới hơn** baseline. Nhóm chọn **AdaFace (CVPR 2022)** và kỳ vọng rất rõ ràng: margin của AdaFace **thích ứng theo chất lượng ảnh**, dùng norm của feature làm proxy cho độ mờ/nhoè — nghe như được thiết kế riêng cho bài toán camera cửa (thiếu sáng, mặt xa 2–3 m).

### Nhóm phát hiện gì
Kết quả đo ngược lại kỳ vọng (`data/eval/model_comparison.csv` + `_mixed_hard.csv`):

| Model | Điều kiện | Ngưỡng | F1 macro | intra | inter max | Cách biệt | AUC |
|---|---|---|---|---|---|---|---|
| **ArcFace 2019** | nguyên bản | 0.35 | **0.9975** | 0.7383 | 0.2351 | **0.6967** | 0.999236 |
| AdaFace 2022 | nguyên bản | 0.37 | **0.9975** | 0.7385 | 0.2693 | 0.6957 | **0.999851** |
| **ArcFace 2019** | suy giảm nặng | 0.24 | **0.8996** | 0.5075 | 0.2365 | **0.4658** | **0.998960** |
| AdaFace 2022 | suy giảm nặng | 0.24 | **0.8434** | 0.4640 | 0.2945 | 0.4222 | 0.997282 |

Ngang nhau trên ảnh sạch (AdaFace nhỉnh hơn ở AUC), và **kém hơn rõ** ở đúng điều kiện mà nhóm kỳ vọng nó sẽ thắng.

### Nhóm làm gì — loại trừ nguyên nhân trước khi kết luận
Đây là phần đáng kể nhất của câu chuyện. Kết luận "model mới hơn thua model cũ hơn" là kết luận **rất dễ sai** vì nó thường là triệu chứng của lỗi tiền xử lý. Nhóm đã dựng chốt chặn **trước khi** chạy, chứ không đi tìm lý do sau khi thấy số xấu.

**Cái bẫy cụ thể:** mạng ArcFace thực sự ăn **RGB** (API insightface nhận BGR nhưng tự `swapRB=True` bên trong), còn mạng AdaFace ăn **BGR** — **ngược nhau** (`models/README.md` §1 và §3). Dùng nhầm thứ tự kênh **không làm model sập hẳn** nên rất dễ lọt. Nhóm đã đo thật tác động khi cố tình làm sai:

| Thứ tự kênh | Cùng người | Khác người | Cách biệt |
|---|---|---|---|
| RGB (đúng) | 0.5830 | 0.0519 | **0.5311** |
| BGR (sai) | 0.5752 | 0.0956 | 0.4796 |

Điểm *cùng người* vẫn 0.575 nên **lỗi không lộ ra**, nhưng similarity *khác người* **tăng gần gấp đôi** — FAR xấu hẳn. Đúng kiểu lỗi âm thầm làm hỏng cả bảng so sánh mà vẫn ra số "trông hợp lý".

**Chốt chặn tự động, không dựa vào trí nhớ người code:** `sanity_check_embedder()` (`notebooks/eval_common.py:314`) chạy **trước mỗi lần trích embedding**, đo cách biệt intra/inter trên vài ảnh enrollment và **dừng hẳn script** nếu cách biệt < 0.30. Mỗi embedder có hàm tiền xử lý **riêng** trong class của nó nên không có đường nào dùng nhầm chung.

Kết quả chốt chặn thực tế: ArcFace **0.6659** · AdaFace **0.6538** · FaceNet **0.7159** — cả ba lành mạnh.

Hai nguyên nhân bị loại trừ nhờ đó:
- **Không phải lỗi tiền xử lý** — nếu sai thứ tự kênh thì cách biệt AdaFace đã tụt hẳn.
- **Không phải lỗi align** — cách biệt AdaFace xấp xỉ ArcFace cũng là bằng chứng gián tiếp rằng template align 5 điểm của hai bên **tương thích**; nếu lệch template thì điểm AdaFace đã tụt rõ ngay ở chốt chặn.

### Kết luận nhóm rút ra — và ranh giới của nó
Nguyên nhân còn lại hợp lý nhất là **tập huấn luyện**: ArcFace `w600k_r50` train trên **WebFace600K** (~600 nghìn danh tính); checkpoint AdaFace có sẵn là IR-50 train trên **MS1MV2** (~85 nghìn danh tính). Chênh gần **7 lần** về số danh tính — đủ để lấn át lợi thế của hàm loss mới hơn.

🔴 **Câu phải nói nguyên văn, không được rút gọn:**
> "Phép so này **không phải** là 'ArcFace loss tốt hơn AdaFace loss'. Nó là 'cấu hình ArcFace-w600k đang có tốt hơn cấu hình AdaFace-MS1MV2 đang có'. Muốn kết luận về hàm loss thì phải so hai model train trên **cùng** một tập dữ liệu — điều nằm ngoài khả năng của đồ án vì phải train lại từ đầu. Đây là hạn chế em phải nêu, không được lờ đi để lấy một kết luận gọn hơn."

### Bài học rút ra — nói nguyên văn
> "Em rút ra ba điều. Một, khi một model mới hơn thua model cũ hơn, phản xạ đầu tiên phải là **nghi ngờ phép đo của mình**, không phải nghi ngờ model — và cách kiểm chứng phải được dựng **trước** khi chạy, dưới dạng một chốt chặn tự động dừng script, chứ không phải đi tìm lý do sau khi thấy số xấu. Hai, so sánh model chỉ có nghĩa khi kiểm soát được biến — ở đây em kiểm soát được backbone (43.62 triệu so với 43.59 triệu tham số, cùng bậc) nhưng **không** kiểm soát được tập train, nên phạm vi kết luận của em hẹp lại tương ứng. Ba, và đây là điều em cho là đúng tinh thần thầy hướng dẫn yêu cầu: giá trị của thí nghiệm này không nằm ở chỗ model nào thắng, mà ở chỗ em biết **vì sao**, biết **cách kiểm chứng**, và biết **giới hạn của kết luận**."

---

## D-04. VÌ SAO CHỌN ĐÚNG NHỮNG MODEL NÀY ĐỂ SO SÁNH — không phải model khác

*(Phần này trả lời trực tiếp câu hỏi "mình lấy ở đâu để chọn được cái này". Nếu bị hỏi mà trả lời "vì nó phổ biến" thì lộ ra là chưa có tiêu chí.)*

### D-04.1 Nguyên tắc bao trùm: mỗi phép so chỉ đổi ĐÚNG MỘT thành phần

Pipeline được viết thành ba thành phần thay thế độc lập (`notebooks/eval_common.py`):

```
detector (SCRFD | YOLOv11n-face) → aligner (5-landmark | bbox) → embedder (ArcFace | AdaFace | FaceNet)
```

Nhờ vậy: ablation align đổi mỗi aligner, Cặp 1 đổi mỗi detector, Cặp 2 đổi mỗi embedder. Đây không phải chi tiết kỹ thuật vụn — nó là **điều kiện để bảng so sánh có nghĩa**. Nếu đổi hai thứ cùng lúc thì chênh lệch đo được không quy về nguyên nhân nào được.

### D-04.2 Cặp 2 (embedder) — vì sao FaceNet → ArcFace → AdaFace

**Tiêu chí chọn, theo thứ tự áp dụng:**

| Tiêu chí | Nội dung | Nguồn |
|---|---|---|
| 1. Phải có **một mốc mới hơn** baseline | Yêu cầu trực tiếp từ câu "mô hình cũ rồi". Kế hoạch cũ sai vì cả hai đối chứng đều cũ hơn | `docs/09-DinhHuongGVHD.md:97` |
| 2. Phải kể được **một câu chuyện**, không phải ba điểm rời | Ba mốc phải nằm trên **một trục tiến hoá của hàm loss** | `docs/09-DinhHuongGVHD.md:104` |
| 3. Phải **thay được gần như một dòng** | Cùng input 112×112 → output 512-d ⇒ không phải sửa schema DB, không phải sửa pipeline | `docs/09-DinhHuongGVHD.md:102` |
| 4. Backbone phải **cùng bậc** thì mới công bằng | AdaFace IR-50: 43,623,694 tham số vs ArcFace R50: 43,590,976 ⇒ chỉ khác hàm loss | `models/README.md` §3, `docs/11-DeXuatGapGVHD.md:47` |
| 5. Phải có **checkpoint pretrained tải được** | Không train lại được trong thời gian còn lại | `docs/09-DinhHuongGVHD.md:71` |

**Trục tiến hoá — đây là câu trả lời cho "tại sao ba cái này":**

> "Ba model này không phải em bốc ngẫu nhiên, chúng là **ba mốc liên tiếp của cùng một dòng ý tưởng**: làm sao dạy mạng tổ chức không gian đặc trưng cho tốt.
> **FaceNet 2015 — triplet loss:** đưa ba ảnh một lúc, kéo cặp cùng người gần và đẩy người khác xa. Nhược điểm đã biết: phụ thuộc nặng vào việc chọn được bộ ba khó, tốn kém và bất ổn định.
> **ArcFace 2019 — additive angular margin:** bỏ hẳn cách ba ảnh, áp margin trực tiếp trong softmax, và đặt margin trên **góc** để nó có ý nghĩa hình học nhất quán.
> **AdaFace 2022 — adaptive margin:** giải quyết tiếp một vấn đề của ArcFace — margin cố định phạt oan ảnh chất lượng thấp — bằng cách cho margin co giãn theo norm của feature.
> Em đo được bước 1→2 rất rõ: similarity *khác người* từ 0.7326 xuống 0.2351. Nhưng bước 2→3 thì em **không** đo thấy, và em đã giải thích ở phần trước là vì sao."

**Vì sao AdaFace mà không phải MagFace (CVPR 2021)?** Repo có ghi cả hai là ứng viên; AdaFace được đánh dấu *"ưu tiên chọn"* với lý do: margin thích ứng theo **chất lượng ảnh**, dùng norm của feature làm proxy cho độ mờ/nhoè — *"đặc biệt hợp bài toán này vì ảnh webcam thiếu sáng / xa 2–3 m có chất lượng thấp"* (`docs/09-DinhHuongGVHD.md:99-100`). Thêm hai lý do thực tế: AdaFace mới hơn 1 năm (2022 vs 2021), nên trả lời câu "cũ rồi" mạnh hơn; và MagFace ép norm tỉ lệ với chất lượng ngay trong loss, tức nó thay đổi cả ý nghĩa của norm — mà norm chính là tín hiệu cải tiến B1 của nhóm dựa vào, nên đưa MagFace vào sẽ làm hai phần của báo cáo lẫn vào nhau.

⚠️ **Ranh giới trung thực:** lý do thứ hai (về MagFace làm lẫn tín hiệu norm) là **suy luận, không có trong repo**. Repo chỉ ghi MagFace là phương án thay thế, không ghi lý do loại. Nếu bị hỏi kỹ, nói: *"Repo của em chỉ ghi AdaFace là ưu tiên chọn vì mới hơn và vì margin thích ứng theo chất lượng đúng với bài toán. Lý do em vừa nêu về MagFace là suy luận thêm của em, em chưa kiểm chứng bằng thực nghiệm."*

**Vì sao FaceNet 2015 mà không phải CosFace/SphereFace?** SphereFace và CosFace nằm **giữa** FaceNet và ArcFace trên cùng trục, và chênh lệch giữa chúng với ArcFace nhỏ — chúng làm câu chuyện rối mà không thêm kết luận. FaceNet ở đầu trục cho **biên độ lớn nhất**, đủ để thấy rõ hàm loss margin đã giải quyết vấn đề gì. ⚠️ Đây cũng là **suy luận, không có trong repo** — repo chỉ ghi FaceNet là *"baseline lịch sử, dùng triplet loss thay vì angular margin"* (`models/README.md` §4).

### D-04.3 Cặp 1 (detector) — vì sao YOLOv11n-face

**Lý do có trong repo:** cặp này giữ nguyên từ kế hoạch trước 25/07 (`docs/09-DinhHuongGVHD.md:106`), với hạn chế đã biết là YOLO-face không có 5 landmark. Lý do kỹ thuật đứng vững được:

1. **Đại diện cho một triết lý thiết kế khác.** SCRFD được thiết kế **riêng cho khuôn mặt** (sample redistribution lệch về mặt nhỏ). YOLO là detector **đa dụng** được fine-tune sang khuôn mặt. So hai cái này trả lời được câu hỏi có ý nghĩa: *chuyên dụng có hơn đa dụng không, và hơn ở đâu?*
2. **Cùng bậc chi phí.** YOLOv11n-face 5.46 MB, SCRFD 16.1 MB — cùng phân khúc "nhẹ, chạy realtime", không phải so một model nhẹ với một model nặng.
3. **Có checkpoint fine-tune trên WIDER FACE tải được** — cùng tập train với SCRFD, nên tập huấn luyện không phải biến gây nhiễu (khác hẳn Cặp 2, nơi tập train chính là nguyên nhân).

**Một sai lầm nhóm tự phát hiện và phải kể:** file `models/detection/yolo11n.pt` mà plan Giai đoạn 1 ghi là "YOLOv11n-face" thực ra là **YOLO11n gốc train trên COCO, 80 class** (`person`, `bicycle`, `car`…) — hoàn toàn không phải model khuôn mặt. Nhóm tự xác minh bằng `YOLO(...).names` → `len == 80`, rồi tải đúng bản `yolov11n-face.pt` (1 class `face`, xác minh detect được 6 mặt trên ảnh test). File cũ **giữ lại làm bằng chứng** (`models/README.md` §2.1). Nếu không phát hiện, cả Cặp 1 sẽ vô nghĩa mà bảng vẫn ra số trông hợp lý.

⚠️ **Chưa có trong repo:** không có ghi chép nào giải thích vì sao **không** so với RetinaFace, MTCNN, hay BlazeFace. Nếu bị hỏi, trả lời trung thực: *"Em không có ghi chép về việc cân nhắc các detector đó. Lý do thực tế là YOLO là dòng detector phổ biến nhất hiện nay nên so với nó có giá trị tham khảo cao nhất, và có checkpoint fine-tune WIDER FACE tải được. RetinaFace thì cùng nhóm tác giả với SCRFD nên so sẽ ít thông tin hơn."*

### D-04.4 Ablation align — thí nghiệm rẻ nhất, kết luận bất ngờ nhất

Đây không phải "so model" mà là so **một thành phần bên trong pipeline**: cùng SCRFD, cùng ArcFace, chỉ đổi cách đưa mặt về 112×112.

| Cách align | Điều kiện | intra | inter max | Cách biệt | F1 macro |
|---|---|---|---|---|---|
| Similarity transform 5 điểm | nguyên bản | 0.7383 | 0.2351 | **0.6967** | 0.9975 |
| Crop theo bbox (không xoay được) | nguyên bản | 0.6538 | 0.2904 | 0.5919 | 0.9930 |
| Similarity transform 5 điểm | suy giảm nặng | 0.5075 | 0.2365 | **0.4658** | 0.8996 |
| Crop theo bbox | suy giảm nặng | 0.4903 | 0.2892 | 0.4345 | 0.8790 |

**Một thí nghiệm, hai kết luận** — đây là lý do nó được thiết kế (`docs/09-DinhHuongGVHD.md:89`):

1. **Lượng hoá đóng góp của nhánh landmark trong SCRFD**: bỏ nó làm cách biệt tụt **10.47 pp**. Đổi hẳn detector chỉ lệch **0.96 pp**. Tức **cách align quan trọng hơn chọn detector khoảng một bậc độ lớn** — kết luận không hiển nhiên trước khi đo.
2. **Cho biết phần thiệt mà YOLOv11n-face phải chịu** → nên chênh lệch ở Cặp 1 khi dùng pipeline đầy đủ **không được diễn giải là chênh lệch chất lượng detect thuần tuý**.

**Và đây là lý do phải ép SCRFD cũng align bằng bbox trong Cặp 1:** nếu để SCRFD dùng landmark còn YOLO dùng bbox thì chênh lệch đo được lẫn cả hai nguyên nhân, không quy về đâu được (`notebooks/09_model_comparison.py:6-8`).

### D-04.5 Vì sao dùng LFW mà không tự chụp dữ liệu

Quyết định đổi ngày 30/07/2026, ba lý do có ghi chép (`docs/08-ExecutionPlan.md`, mục A):

1. Chi phí tổ chức + xin consent cao mà **không đóng góp gì cho trọng tâm học thuật mới** — vốn cần *nhiều danh tính có ground truth sạch*, không cần *người thật quen biết*.
2. Cỡ mẫu 10–15 người **vẫn quá nhỏ** để ngưỡng có ý nghĩa thống kê → tốn công mà kết luận vẫn phải kèm cảnh báo.
3. Dataset chuẩn cho phép **so sánh được với số liệu công bố** của SCRFD/ArcFace/AdaFace — điều tập tự chụp không làm được.

Hệ quả của lựa chọn này lên **mọi** kết luận: xem **E-13**.

---

# PHẦN E — CHỖ TÔI CHƯA NẮM (PHẦN QUAN TRỌNG NHẤT)

Đây là danh sách những điểm mà người trình bày **rất dễ không giải thích nổi nếu bị hỏi ngược**. Mỗi điểm viết đủ để **hiểu thật**, không phải học vẹt.

**Cách dùng:** đọc mục "Nó là gì" cho tới khi tự giải thích lại được bằng lời của mình mà không nhìn giấy. Câu trả lời mẫu chỉ là phương án dự phòng, đừng học thuộc — nếu học thuộc thì khi bị truy tiếp một tầng nữa sẽ hụt ngay.

**Bảng ưu tiên ôn:** nếu chỉ có 1 giờ, ôn E-01, E-03, E-05, E-06, E-10, E-12, E-13.

---

### E-01. Vì sao margin đặt trên GÓC chứ không phải khoảng cách Euclid — và vì sao code dùng dot product — Mức rủi ro: **CAO**

**Nó là gì:**
Có hai câu hỏi lồng nhau ở đây, và phải tách bạch mới trả lời được.

*Câu hỏi thứ nhất — vì sao margin trên góc.* Khi huấn luyện, ArcFace L2-normalize **cả** vector đặc trưng của mẫu **và** vector trọng số đại diện cho mỗi lớp danh tính. Sau bước đó, mọi thứ nằm trên bề mặt một siêu cầu bán kính 1. Trên bề mặt cầu, đại lượng tự nhiên để đo "cách nhau bao xa" là **góc** — vì đó là khoảng cách trắc địa (geodesic), tức là đường ngắn nhất *đi trên bề mặt*. Margin đặt trên góc, `cos(θ_y + m)`, có nghĩa hình học tường minh: cùng một giá trị `m` tạo ra cùng một mức "phải tiến gần thêm bao nhiêu" **bất kể góc hiện tại lớn hay nhỏ**. So sánh với hai họ khác: CosFace trừ margin trên **cosine** (`cos θ − m`) — mà cosine là hàm phi tuyến theo góc, đạo hàm biến thiên mạnh gần 0° và gần 90°, nên cùng một `m` tạo mức phạt góc không đều. SphereFace **nhân** margin vào góc (`cos(m·θ)`) — làm mất tính đơn điệu của cosine trên `[0, π]`, phải chắp vá bằng hàm piecewise, huấn luyện nhạy siêu tham số.

*Câu hỏi thứ hai — vì sao code dùng dot product.* Đây là hệ quả **lúc suy luận**, không phải lúc huấn luyện. Khi hai vector đều đã L2-normalize, `a · b = cos θ` theo định nghĩa. Nên `np.dot(embedding, v)` (`matching.py:164`) **chính là** cosine similarity, không cần chia cho norm nữa vì norm đã bằng 1.

*Chỗ tinh tế mà ít người nắm:* thực ra khi cả hai vector đã trên mặt cầu đơn vị thì `‖a − b‖² = 2 − 2cos θ` — nghĩa là **khoảng cách Euclid và cosine cho cùng một thứ tự xếp hạng**. Dùng cái nào cũng ra cùng kết quả nhận dạng. Vậy nên nói cosine là "duy nhất có nghĩa" là nói **hơi mạnh**. Cách nói chính xác: sau khi normalize, **độ dài không còn mang thông tin phân biệt danh tính**, nên góc là đại lượng duy nhất còn lại — và cosine là cách rẻ nhất để lấy nó (một phép nhân vô hướng, không cần căn bậc hai).

**Vì sao đây là chỗ dễ hụt:**
Vì rất dễ trả lời nửa vời kiểu "vì ArcFace dùng cosine nên em dùng cosine" — đó là trả lời vòng tròn. Và nếu thầy hỏi ngược "thế dùng khoảng cách Euclid có sai không" mà trả lời "sai" thì **sai** — nó không sai, nó tương đương.

**Nếu bị hỏi thì trả lời thế nào:**
> "Thưa thầy, ArcFace L2-normalize cả feature lẫn weight nên mọi vector nằm trên siêu cầu đơn vị. Trên mặt cầu thì góc là khoảng cách trắc địa, nên margin đặt trên góc có ý nghĩa hình học nhất quán — cùng một m tạo cùng một mức phạt bất kể góc hiện tại. CosFace đặt margin trên cosine thì mức phạt không đều vì cosine phi tuyến theo góc. Còn trong code của em, vì hai vector đã normalize nên tích vô hướng chính bằng cosine, không cần chia norm nữa. Em xin nói thêm một điểm: sau khi normalize thì khoảng cách Euclid và cosine cho cùng thứ tự xếp hạng, nên hai metric tương đương — em chọn cosine vì rẻ hơn về tính toán, không phải vì Euclid sai."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "vậy hệ số s = 64 để làm gì?")*:
> "s là hệ số scale, nó không đổi hình học của bài toán mà đổi độ sắc của phân bố softmax. Vì cos θ chỉ nằm trong [−1, 1], nếu không nhân lên thì chênh lệch giữa logit đúng và logit sai quá nhỏ, softmax cross-entropy không tạo được gradient đủ mạnh, huấn luyện hội tụ rất chậm. s = 64 khuếch đại chênh lệch đó."

**Ranh giới trung thực:**
> "Hai giá trị s = 64 và m = 0.5 là em lấy từ paper gốc, không phải em tự đo — vì nhóm em không train lại model. Em cũng chưa tự chạy thí nghiệm nào để kiểm chứng ảnh hưởng của hai siêu tham số này." *(ghi rõ ở `docs/10-KienTrucMoHinh.md:149`)*

---

### E-02. Quy ước FLOPs vs GMACs — nghịch lý tên `det_10g` — Mức rủi ro: **trung bình**

**Nó là gì:**
Nhóm tự tính FLOPs của SCRFD bằng công thức chuẩn cho mỗi lớp Conv: `2 × k_h × k_w × C_in × C_out × H_out × W_out`. Số 2 là vì mỗi phép **nhân-cộng** (MAC) được đếm là 2 FLOPs — một phép nhân và một phép cộng. Kết quả: **26.68 GFLOPs** ở input 640×640. Nhưng model tên là `det_10g`, ngụ ý 10 GFLOPs — lệch 2.6 lần.

Nhóm truy ra hai khác biệt về **quy ước**, không phải sai số:
1. **Đơn vị:** paper báo theo **GMACs**, trong đó 1 MAC = 1 đơn vị chứ không phải 2 → hệ số 0.5.
2. **Kích thước ảnh chuẩn:** paper đo ở **VGA 640×480** (chuẩn benchmark của cộng đồng face detection), không phải 640×640. Với mạng fully-convolutional, FLOPs tỉ lệ thuận với diện tích ảnh → hệ số `(640×480)/(640×640) = 0.75`.

Quy đổi: `26.68 × 0.5 × 0.75 = 10.006 GMACs` — khớp gần như chính xác "10GF".

**Vì sao đây là chỗ dễ hụt:**
Vì rất dễ nhớ nhầm chiều nhân/chia. Nếu nói ngược ("nhân 2") thì lộ ra là đọc thuộc chứ không hiểu. Và nếu thầy hỏi "sao em không dùng thư viện đếm FLOPs có sẵn" thì phải giải thích được.

**Nếu bị hỏi thì trả lời thế nào:**
> "Em tự tính ra 26.68 GFLOPs mà model tên là det_10g, lệch 2.6 lần. Em không chỉnh số cho khớp mà đi truy nguyên nhân. Hoá ra là khác quy ước đo, hai chỗ. Thứ nhất, paper báo theo GMACs — một phép nhân-cộng tính là một đơn vị, còn em tính là hai FLOPs — nên phải chia đôi. Thứ hai, paper đo ở độ phân giải VGA 640×480 còn em chạy ở 640×640, mà mạng này fully-convolutional nên FLOPs tỉ lệ với diện tích ảnh, phải nhân 0.75. Nhân cả hai lại ra 10.006 GMACs, khớp đúng tên gọi."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "vậy con số nào là con số đúng?")*:
> "Cả hai đều đúng, chúng chỉ là hai cách đo khác nhau của cùng một lượng tính toán — giống như nói một quãng đường là 1 km hay 1000 m. Bài học em đưa vào quyển là: **so sánh FLOPs giữa các paper phải thống nhất cả độ phân giải lẫn quy ước MAC/FLOP**, nếu không lệch 2–3 lần là chuyện bình thường và người ta dễ kết luận sai rằng một model nặng hơn model kia."

**Ranh giới trung thực:**
> "Cách tính của em chỉ đếm Conv, Gemm và MatMul, bỏ qua chi phí của BatchNorm và activation. Nên con số 26.68 là con số **xấp xỉ dưới**, không phải chi phí tính toán thật của cả mạng." *(nêu rõ ở `docs/10-KienTrucMoHinh.md:144`)*

---

### E-03. Vì sao MACRO-average là bắt buộc — Mức rủi ro: **CAO**

**Nó là gì:**
Tập test có 804 ảnh của 20 người, nhưng chia **rất không đều**: từ 10 đến 190 ảnh một người, trung bình 40.2. Riêng Colin Powell chiếm **190 ảnh = 23.63%**, ba người đông nhất chiếm **50.62%** *(tính trực tiếp từ `data/dataset_manifest.json`)*.

- **Micro-average** = gộp hết 804 ảnh, đếm đúng/sai, rồi chia. Hệ quả: "accuracy toàn hệ thống" thực chất **phần lớn là accuracy trên Colin Powell**.
- **Macro-average** = tính chỉ số cho **từng người** rồi lấy trung bình 20 giá trị. Mỗi người một phiếu.

Ví dụ số thật, lấy từ `data/eval/arcface_scrfd_landmark/per_identity.csv`:

| Người | Số ảnh test | Số ca sai | F1 của riêng người đó |
|---|---|---|---|
| Michael Schumacher | 11 | 1 | **0.9524** |
| Colin Powell | 190 | 1 | **0.9974** |

Cùng đúng **một** lỗi. Nhưng đóng góp vào micro chênh nhau gần 20 lần. Kết quả cuối: macro F1 = 0.9975, micro = 0.9977 — ở đây chênh lệch nhỏ vì hệ thống gần như không sai, nhưng **cơ chế thì vẫn nguy hiểm** và sẽ lộ ra ngay khi có nhiều lỗi hơn (ở tập suy giảm nặng, macro 0.8996 so với micro thấp hơn hẳn).

**Vì sao đây là chỗ dễ hụt:**
Vì "macro-average" nghe như một chi tiết kỹ thuật vụn, dễ bị nói qua loa. Nhưng nó là **ràng buộc phương pháp bắt buộc** của đồ án, và nếu không giải thích được thì mọi con số phía sau mất giá trị. Thầy hỏi "sao em không dùng accuracy bình thường?" là câu hỏi hoàn toàn tự nhiên.

**Nếu bị hỏi thì trả lời thế nào:**
> "Vì tập test của em lệch rất nặng, thưa thầy. Từ 10 đến 190 ảnh một người, riêng một người chiếm 23.6% và ba người đông nhất chiếm hơn một nửa. Nếu em gộp chung 804 ảnh rồi chia thì con số em báo cáo thực chất là độ chính xác trên vài người đông nhất, không phải trên hệ thống. Em lấy ví dụ cụ thể: Michael Schumacher có 11 ảnh, sai 1 ảnh thì F1 của ông ấy là 0.9524. Colin Powell có 190 ảnh, cũng sai đúng 1 ảnh thì F1 là 0.9974. Cùng một lỗi nhưng nếu gộp chung thì lỗi của người ít ảnh gần như biến mất. Nên em tính chỉ số cho từng người rồi lấy trung bình 20 giá trị, và báo kèm độ lệch chuẩn giữa 20 người đó."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "độ lệch chuẩn giữa các danh tính nói lên điều gì?")*:
> "Nó nói lên tính **ổn định** — hệ thống có đều tay giữa các người hay không. Ví dụ trong bảng ablation ở điều kiện suy giảm nặng, độ lệch chuẩn đi từ 0.0394 xuống 0.0149 sau cải tiến. Nghĩa là cải tiến của em không chỉ nâng trung bình mà còn làm khoảng cách giữa người dễ nhận nhất và người khó nhận nhất thu hẹp lại."

**Ranh giới trung thực:**
> "Với 20 danh tính thì trung bình macro vẫn có phương sai lớn — một người bị sai là kéo được cả con số. Đó là lý do em luôn báo kèm độ lệch chuẩn thay vì chỉ báo một số."

---

### E-04. Vì sao chọn ngưỡng ở GIỮA dải [0.23, 0.47] thay vì lấy `max()` — Mức rủi ro: **trung bình**

**Nó là gì:**
Nhóm quét ngưỡng từ 0.20 đến 0.80, bước 0.01, tiêu chí là **F1 macro lớn nhất trong vùng FAR ≤ 1%**. Trên dữ liệu này, F1 không có một đỉnh nhọn mà **đạt cực đại trên cả một dải liên tục** từ 0.23 đến 0.47 — gọi là plateau (cao nguyên).

Nếu viết `max()` trong code thì Python trả về **phần tử đầu tiên** đạt giá trị lớn nhất, tức 0.23 — **mép trái** của dải. Đó là điểm vận hành **tệ nhất trong số các điểm tối ưu**: chỉ cần phân bố điểm dịch nhẹ sang trái (đổi camera, đổi ánh sáng, người đeo kính) là tụt ra khỏi vùng tối ưu ngay. Nhóm lấy **điểm giữa dải** → 0.35 (`notebooks/06_threshold_metrics.py:64-65`).

Kiểm chứng thêm: độ nhạy đo được là F1 thay đổi **đúng 0.0000** khi ngưỡng lệch ±0.05 và ±0.10 → đường F1 **phẳng**, tức kết quả không phải nhờ dò trúng một ngưỡng may mắn.

**Vì sao đây là chỗ dễ hụt:**
Vì đây đúng là loại chi tiết mà một người "chạy script rồi lấy số" sẽ không để ý. Nếu trả lời "em lấy ngưỡng cho F1 cao nhất" thì đúng nhưng **hời hợt** — và nếu thầy hỏi tiếp "cao nhất tại đúng một điểm hay cả một dải?" mà không biết thì lộ ngay.

**Nếu bị hỏi thì trả lời thế nào:**
> "Tiêu chí của em là F1 macro cực đại trong vùng FAR không quá 1%. Nhưng trên dữ liệu này F1 không có một đỉnh nhọn mà đạt cực đại trên cả một dải từ 0.23 đến 0.47. Nếu em viết hàm max thì nó trả về mép trái, tức 0.23 — mà đó lại là điểm vận hành tệ nhất trong số các điểm tối ưu, vì chỉ cần phân bố điểm dịch nhẹ là tụt khỏi vùng an toàn ngay. Nên em lấy điểm giữa dải, ra 0.35. Em cũng đo độ nhạy: lệch ngưỡng cộng trừ 0.10 thì F1 thay đổi đúng 0.0000, đường F1 phẳng hoàn toàn."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "đường F1 phẳng thì tốt hay xấu?")*:
> "Phẳng là tốt — nó nghĩa là kết quả bền vững, không phụ thuộc vào việc dò trúng một ngưỡng may mắn. Nếu đường F1 dốc thì con số đẹp chỉ là ăn may, đổi điều kiện một chút là hỏng. Nhưng em phải nói thêm: đường phẳng ở đây **cũng là dấu hiệu phép đo dễ**. Trên dữ liệu khó hơn thì dải cực đại sẽ hẹp lại và việc chọn ngưỡng sẽ khó hơn nhiều."

**Ranh giới trung thực:**
> "Ngưỡng 0.35 này chỉ hợp lý trên phân bố điểm của bộ LFW. Khi triển khai thật với camera thật thì **phải hiệu chuẩn lại tại chỗ** — em không dám khẳng định 0.35 dùng được ngay ngoài đời."

---

### E-05. Siêu tham số `p = 4` chọn trên chính tập báo cáo — thiên vị siêu tham số — Mức rủi ro: **CAO**

**Nó là gì:**
`p` là "độ nhọn" của trọng số chất lượng trong cải tiến B1. Sau khi chuẩn hoá trọng số thô theo giá trị lớn nhất trong chuỗi, nâng lên luỹ thừa `p` để giãn khoảng cách giữa frame tốt và frame xấu. `p = 0` chính là trung bình đều; `p → ∞` là "chỉ lấy frame tốt nhất".

Nhóm quét p ∈ {0, 0.5, 1, 2, 4, 8, 16} rồi chọn p = 4 (`matching.py:42`). **Vấn đề phương pháp:** phép quét đó chạy trên **chính các tập được dùng để báo cáo kết quả**. Nghĩa là con số cải thiện +2.16 pp đã được "chọn cho khớp" với đúng tập dữ liệu đem đi khoe.

Đây gọi là **thiên vị siêu tham số** (hyperparameter selection bias). Cách khắc phục chuẩn: chia ba tập — train / **validation** (để chọn siêu tham số) / test (để báo cáo). Nhóm không làm được vì tổng số danh tính chỉ có **20**; chia thêm thì mỗi tập còn quá ít người để con số có ý nghĩa thống kê.

**Vì sao đây là chỗ dễ hụt:**
Vì đây là **cái bẫy học thuật kinh điển nhất** và thầy gần như chắc chắn sẽ hỏi. Nếu trình bày +2.16 pp như một thành tích rồi bị vặn "em chọn p trên tập nào?" mà lúng túng thì mất hết uy tín của cả bảng ablation. **Cách duy nhất an toàn là tự nêu trước khi bị hỏi.**

**Nếu bị hỏi thì trả lời thế nào:**
> "Đây là hạn chế phương pháp mà em phải nêu rõ, thưa thầy. Em chọn p trên chính các tập em dùng để báo cáo, tức là có thiên vị siêu tham số. Cách khắc phục đúng là tách một tập validation riêng để chọn p, rồi báo cáo trên tập test chưa từng đụng tới. Em chưa làm được vì chỉ có 20 danh tính, chia thêm thì mọi con số mất ý nghĩa thống kê. Nên con số 2.16 điểm phần trăm phải đọc là **giới hạn trên lạc quan**, không phải kỳ vọng khi triển khai thật."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "vậy có gì cho thấy p = 4 không phải là ăn may?")*:
> "Có hai điều làm em yên tâm hơn một chút, dù không thay thế được validation riêng. Thứ nhất, em không chọn p theo giá trị trung bình mà theo **tiêu chí minimax** — F1 trung bình của p = 2 và p = 4 bằng nhau, nên em lấy trường hợp tệ nhất trong ba mức điều kiện: p = 2 ra 0.9882, p = 4 ra 0.9929, nên chọn p = 4. Với hệ kiểm soát ra vào thì kịch bản xấu nhất mới đáng quan tâm. Thứ hai, đường cong theo p có dạng hợp lý về mặt lý thuyết chứ không nhảy loạn xạ: p tăng thì tốt dần tới p = 4 rồi tụt lại ở p = 8 và 16 — đúng như dự đoán, vì quá nhọn thì phép gộp thoái hoá thành 'chỉ lấy một frame', mất đúng cái lợi giảm phương sai mà B1 nhắm tới."

**Ranh giới trung thực:**
> "Em không có cách nào chứng minh p = 4 sẽ tốt trên dữ liệu khác. Nếu triển khai thật thì phải quét lại p trên dữ liệu của hiện trường đó."
> Và: ⚠️ **bảng quét p không được ghi ra file** — chỉ in ra màn hình (`notebooks/07_ablation.py:206-223`). Muốn dựng lại phải chạy lại lệnh có cờ `--power-sweep`.

---

### E-06. Vì sao FAR = 0.0000 KHÔNG phải điều đáng khoe — Mức rủi ro: **CAO**

**Nó là gì:**
FAR (False Acceptance Rate) = tỉ lệ người lạ bị nhận nhầm thành người đã đăng ký. Nhóm đo được **0.0000** ở ngưỡng 0.35, và ở mọi cấu hình trong bảng ablation.

Nghe như một kết quả tuyệt vời. Thực tế nó là **dấu hiệu phép đo còn yếu**, vì hai lý do:

1. **Gallery chỉ có 20 danh tính.** Số cặp so sánh sai tăng theo cỡ gallery. Với 20 người thì mỗi khuôn mặt lạ chỉ có 20 cơ hội để bị nhận nhầm. Với 1000 người thì có 1000 cơ hội — và FAR đo được sẽ khác hẳn. FAR trên gallery nhỏ **luôn lạc quan hơn thực tế**.
2. **Tập người lạ chỉ có 64 ảnh** của 50 danh tính. Để đo được FAR ở mức 0.1% một cách có ý nghĩa thống kê thì cần cỡ mẫu lớn hơn nhiều bậc.

Và có một hệ quả liên đới quan trọng: **chính vì FAR đã bằng 0 nên cải tiến B2 không có gì để cải thiện** — không còn ca nhận nhầm nào để cohort normalization loại bỏ. Hai điều này là **một** vấn đề, không phải hai.

**Vì sao đây là chỗ dễ hụt:**
Vì bản năng là khoe con số 0. Nếu khoe rồi bị thầy hỏi "gallery của em bao nhiêu người?" thì toàn bộ phần kết quả bị nghi ngờ. Ngược lại, nếu **tự nêu** hạn chế này thì nó trở thành điểm cộng về phương pháp.

**Nếu bị hỏi thì trả lời thế nào:**
> "Em xin nói rõ là em **không** coi FAR bằng 0 là điểm mạnh, thưa thầy. Gallery của em chỉ có 20 danh tính và tập người lạ chỉ 64 ảnh. Số cặp so sánh sai tăng theo cỡ gallery, nên FAR đo trên gallery nhỏ luôn lạc quan hơn thực tế — với gallery 1000 người thì con số này chắc chắn khác. Và đây cũng chính là lý do cải tiến B2 của em chưa chứng minh được giá trị: nó được thiết kế để loại ca nhận nhầm, mà trên tập này không còn ca nhận nhầm nào để loại."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "vậy con số nào của em đáng tin hơn?")*:
> "Con số em tin hơn cả là **AUC 0.999236** và **cách biệt intra/inter 0.6967** — hai đại lượng này độc lập với việc chọn ngưỡng và ít nhạy với cỡ gallery hơn. Và con số em cho là có giá trị nhất về mặt vận hành là **similarity thấp nhất với đúng danh tính**, tức ca tệ nhất, vì với hệ kiểm soát ra vào thì ca tệ nhất mới quyết định người dùng có bực hay không."

**Ranh giới trung thực:**
> "Em không có cách nào ước lượng FAR thật sẽ là bao nhiêu ở quy mô 500 hay 1000 người. Muốn biết thì phải mở rộng gallery và đo lại — đây là việc đầu tiên em sẽ làm nếu có thêm thời gian."

---

### E-07. Suy giảm TỔNG HỢP khác suy giảm thật ở chỗ nào — Mức rủi ro: **trung bình**

**Nó là gì:**
Vì LFW quá "đẹp" (F1 chạm trần 1.0000, bảng ablation vô nghĩa), nhóm tự sinh phiên bản suy giảm bằng bốn phép biến đổi (`notebooks/degradations.py`): làm mờ Gauss, thu nhỏ rồi phóng ngược, giảm sáng + cộng nhiễu Gauss, nén JPEG chất lượng thấp.

Ba chỗ **không** khớp với thực tế, phải thuộc:

| Nhóm mô phỏng bằng | Ngoài đời thật là | Khác nhau ở đâu |
|---|---|---|
| Blur Gauss (đối xứng mọi hướng) | Nhoè **chuyển động** | Nhoè chuyển động có **hướng** — nó là tích chập với một đoạn thẳng theo hướng di chuyển, không phải một đốm tròn |
| Hạ gamma + nhiễu Gauss | Nhiễu **cảm biến** ISO cao | Nhiễu cảm biến thật là nhiễu Poisson (phụ thuộc cường độ sáng) + nhiễu đọc, không phải Gauss đều; còn có hiện tượng mất màu ở vùng tối |
| Thu nhỏ ảnh rồi phóng ngược | Mất chi tiết **quang học** ở khoảng cách xa | Ống kính thật có hàm truyền điều biến (MTF) riêng, mất nét không đều theo tần số và theo vị trí trong khung hình; còn có nhiễu khí quyển, rung camera |

Ưu điểm bù lại — và đây là lý do vẫn làm: nhóm biết **chính xác biến nào thay đổi và thay đổi bao nhiêu**, nên kết luận "model sập vì mặt nhỏ" là kết luận **nhân quả** chứ không phải tương quan. Với dữ liệu thật thì mọi biến trộn lẫn, không tách được nguyên nhân.

**Vì sao đây là chỗ dễ hụt:**
Vì đây là chỗ dễ bị vặn nhất trong toàn bộ phần thực nghiệm: "số của em đo trên ảnh em tự làm hỏng, thì nó nói lên điều gì về hệ thống thật?" Nếu không có câu trả lời chuẩn bị sẵn thì rất lúng túng.

**Nếu bị hỏi thì trả lời thế nào:**
> "Đây là suy giảm tổng hợp, không thay thế được dữ liệu thật, và em nêu rõ điều đó trong quyển. Cụ thể: blur Gauss không giống nhoè chuyển động vì nhoè chuyển động có hướng; hạ gamma cộng nhiễu Gauss không tái tạo đúng nhiễu cảm biến trong tối; thu nhỏ ảnh không giống mất chi tiết quang học ở xa. Nên kết luận em rút ra là về **xu hướng và thứ hạng** — điều kiện nào hại nhất, cấu hình nào chịu được suy giảm tốt hơn — chứ không phải con số tuyệt đối cho một hiện trường cụ thể. Đổi lại, cách này cho em một thứ mà dữ liệu thật không cho: em biết chính xác biến nào thay đổi và thay đổi bao nhiêu, nên em kết luận được về **nhân quả** chứ không chỉ tương quan."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "sao không dùng bộ dữ liệu có sẵn điều kiện thật?")*:
> "Đúng là nên. Em có nêu trong phần 'nếu có thêm thời gian': hai bộ **CFP-FP** và **AgeDB-30** có sẵn nhãn về tư thế và tuổi, thay được phần suy giảm tổng hợp bằng biến thiên thật. Đó là việc ưu tiên số một trong danh sách của em."

**Ranh giới trung thực:**
> "Em chưa chạy trên bộ dữ liệu nào có điều kiện suy giảm thật. Mọi kết luận về hành vi model ở điều kiện xấu của em đều dựa trên ảnh em tự làm hỏng."

---

### E-08. Chuỗi n-frame trong thực nghiệm là MÔ PHỎNG, ghép từ 3 ảnh khác nhau — Mức rủi ro: **CAO**

**Nó là gì:**
Ngoài đời, guard n-frame gom **3 khung hình liên tiếp** của cùng một người, cách nhau khoảng 40 ms từ một webcam. Nhưng LFW là **ảnh tĩnh** — không có khung hình liên tiếp. Nên script gom **3 ảnh khác nhau** của cùng danh tính thành một "chuỗi" (`notebooks/07_ablation.py:53`), sắp xếp theo tên file, không chồng lấn. Kết quả: 324 chuỗi, trung bình 2.68 ảnh/chuỗi (một số danh tính không chia hết cho 3).

**Chiều sai lệch nằm về phía nào?** Về phía **khắt khe hơn thực tế**. Ba ảnh LFW của cùng một người được chụp ở ba bối cảnh, ba thời điểm, có khi cách nhau nhiều năm — biến thiên **lớn hơn nhiều** so với ba frame cách nhau 40 ms từ một webcam (gần như giống hệt nhau, chỉ khác nhiễu cảm biến và vi chuyển động). Nên nếu phép hợp nhất có lợi trong điều kiện khắt khe này, thì ngoài đời còn lợi hơn.

**Nhưng có một mặt trái phải thấy:** vì ba frame thật gần như giống hệt nhau, **lợi ích giảm phương sai của việc gộp cũng nhỏ hơn nhiều** so với gộp ba ảnh khác nhau. Nói cách khác, phép mô phỏng này vừa khắt khe hơn ở vế "khó nhận" vừa **hào phóng hơn** ở vế "lợi ích của việc gộp". Đây là điểm mà tài liệu `docs/12` chỉ nêu một chiều.

**Vì sao đây là chỗ dễ hụt:**
Vì đây là nền tảng của toàn bộ bảng ablation. Nếu thầy hỏi "chuỗi 3 frame của em lấy ở đâu ra khi dataset là ảnh tĩnh?" mà không trả lời được, thì bảng ablation — đóng góp chính của nhóm — bị treo lơ lửng.

**Nếu bị hỏi thì trả lời thế nào:**
> "LFW là ảnh tĩnh nên em không có khung hình liên tiếp thật. Em ghép 3 ảnh khác nhau của cùng một danh tính thành một chuỗi mô phỏng, sắp theo tên file để lần chạy nào cũng ra đúng cùng cách gom. Em cho rằng chiều sai lệch nằm về phía an toàn: ba ảnh LFW ở ba bối cảnh khác nhau biến thiên lớn hơn nhiều so với ba frame cách nhau 40 mili giây từ một webcam, nên đây là phép thử khắt khe hơn thực tế."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "thế lợi ích em đo được có bị thổi phồng không?")* — **đây là câu hỏi khó nhất, phải thừa nhận:**
> "Thưa thầy, có, ở một vế. Ba frame webcam liên tiếp gần như giống hệt nhau, nên phép gộp giảm phương sai được ít hơn so với gộp ba ảnh khác bối cảnh. Nghĩa là phép mô phỏng của em khắt khe hơn ở vế 'khó nhận' nhưng **hào phóng hơn** ở vế 'lợi ích của việc gộp'. Em chưa đo được lợi ích thật trên chuỗi frame webcam liên tiếp. Muốn đo đúng thì phải thu một tập video ngắn của nhiều người rồi chạy lại toàn bộ ablation trên đó — em ghi việc này vào phần hướng phát triển."

**Ranh giới trung thực:**
> "Toàn bộ con số về cải tiến B1 của em đo trên chuỗi mô phỏng, chưa có con số nào đo trên chuỗi frame video thật."

---

### E-09. Bẫy BGR/RGB giữa ArcFace và AdaFace — Mức rủi ro: **trung bình**

**Nó là gì:**
Hai mạng yêu cầu **thứ tự kênh màu ngược nhau**:
- Mạng **ArcFace** thực sự ăn **RGB**. Điểm gây nhầm: API `insightface` **nhận** ảnh BGR theo quy ước OpenCV, nhưng bên trong `ArcFaceONNX.get_feat()` gọi `cv2.dnn.blobFromImages(..., swapRB=True)` → mạng nhận RGB. Nói "ArcFace dùng BGR" là đúng ở mức API nhưng **sai ở mức mạng**.
- Mạng **AdaFace** ăn **BGR**. Code gốc đọc ảnh bằng PIL (RGB) rồi đảo `[:, :, ::-1]` thành BGR trước khi đưa vào mạng.

**Vì sao lỗi này không lộ ra:** nhóm cố tình làm sai để đo (`models/README.md` §3):

| Thứ tự kênh | Cùng người | Khác người | Cách biệt |
|---|---|---|---|
| RGB (đúng) | 0.5830 | 0.0519 | **0.5311** |
| BGR (sai) | 0.5752 | 0.0956 | 0.4796 |

Điểm cùng người **vẫn 0.575** — model không sập, vẫn nhận ra người quen. Nhưng similarity *khác người* **tăng gần gấp đôi**, tức FAR xấu hẳn, và cách biệt mất ~10%. Đúng kiểu lỗi âm thầm: bảng so sánh vẫn ra số "trông hợp lý" nhưng kết luận sai.

**Chốt chặn nhóm dựng:** `sanity_check_embedder()` (`notebooks/eval_common.py:314`) chạy tự động trước mỗi lần trích embedding, **dừng hẳn script** nếu cách biệt intra/inter < 0.30. Kết quả thực tế: ArcFace 0.6659 · AdaFace 0.6538 · FaceNet 0.7159.

**Vì sao đây là chỗ dễ hụt:**
Vì cực dễ nói ngược ("ArcFace ăn BGR, AdaFace ăn RGB"). Và vì phải giải thích được **vì sao chốt chặn là cách đúng** chứ không phải chỉ "em cẩn thận".

**Nếu bị hỏi thì trả lời thế nào:**
> "Mạng ArcFace ăn RGB, mạng AdaFace ăn BGR — ngược nhau. Chỗ dễ nhầm là API insightface nhận ảnh BGR nhưng tự đảo kênh bên trong, nên nói ArcFace dùng BGR là đúng ở mức API mà sai ở mức mạng. Em đã đo thật tác động khi làm sai: điểm cùng người vẫn 0.575, model không sập, nên lỗi **không lộ ra** — nhưng điểm khác người tăng gần gấp đôi, tức FAR xấu hẳn. Vì lỗi không lộ ra nên em không dựa vào việc nhớ đúng, mà dựng một chốt chặn tự động: trước mỗi lần trích embedding, script đo cách biệt intra/inter trên vài ảnh và dừng hẳn nếu thấp bất thường."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "sao ngưỡng chốt chặn lại là 0.30?")*:
> "Đó là ngưỡng em đặt theo kinh nghiệm từ phép đo ở trên: cấu hình đúng cho cách biệt khoảng 0.53 trên mẫu thử nhỏ, cấu hình sai cho 0.48. Em đặt 0.30 làm mức 'chắc chắn có gì đó hỏng nặng', đủ thấp để không báo động giả. Thực tế cả ba model đều ra trên 0.65 nên khoảng an toàn rất rộng. Em thừa nhận con số 0.30 là chọn theo phán đoán chứ không phải suy ra từ lý thuyết."

**Ranh giới trung thực:**
> "Chốt chặn của em bắt được lỗi **nặng**. Nếu template align lệch một chút hoặc thứ tự kênh sai theo cách tinh vi hơn thì có thể vẫn lọt — em chỉ có thể nói là em đã loại được nguyên nhân rõ ràng nhất, không nói là đã loại hết mọi khả năng."

---

### E-10. Heuristic "lấy mặt lớn nhất / det_score cao nhất" — Mức rủi ro: **CAO**

**Nó là gì:**
Khi trong khung hình có nhiều khuôn mặt, pipeline chỉ chọn **một**:
- Trong hệ thống thật: chọn khuôn mặt có **det_score cao nhất** (`realtime_ws.py:178`).
- Trong script đo: chọn khuôn mặt có **diện tích lớn nhất** (`notebooks/eval_common.py:163`).

⚠️ **Chú ý: hai chỗ dùng hai tiêu chí KHÁC NHAU.** Đây là điểm không nhất quán trong repo — phải biết trước khi bị hỏi.

Giả định ngầm phía sau: **mỗi lượt chỉ có một người trước camera**. Với camera cửa ra vào thì thường đúng. Nhưng nó **sai** ngay khi khung hình có nhiều người — và nhóm có bằng chứng cụ thể.

**Ca `LFW018/Colin_Powell_0048.jpg`** (`data/eval/arcface_scrfd_landmark/error_gallery.csv`): ảnh có nhiều người. SCRFD trả về một khuôn mặt — khuôn mặt lớn nhất, bbox `(−47, 45, 75, 239)`, **tràn khỏi mép trái khung hình** (toạ độ x âm), tức người đứng sát ống kính chứ không phải Colin Powell (người được gán nhãn, đứng phía sau). Điểm cao nhất chỉ 0.1955, dưới ngưỡng 0.35 → bị từ chối. det_score của khuôn mặt chọn nhầm là 0.5162.

**Vì sao đây là chỗ dễ hụt:**
Vì đây là một **giới hạn kiến trúc**, không phải một bug — và người trình bày dễ nhầm hai thứ đó. Thầy hỏi "nếu hai người cùng đi vào một lúc thì sao?" là câu hỏi hoàn toàn tự nhiên với hệ kiểm soát ra vào.

**Nếu bị hỏi thì trả lời thế nào:**
> "Hệ thống của em chỉ theo dõi một khuôn mặt mỗi lượt — nó chọn khuôn mặt có điểm tin cậy phát hiện cao nhất. Đây là giả định thiết kế, đúng với camera cửa ra vào một người một lượt, nhưng **sai khi khung hình có nhiều người**. Em có bằng chứng cụ thể từ chính dữ liệu của em: một ảnh của Colin Powell có nhiều người, pipeline chọn khuôn mặt lớn nhất là người đứng trước ống kính — bounding box còn tràn khỏi mép trái khung hình, toạ độ x bằng âm 47 — chứ không phải người được gán nhãn đứng phía sau. Kết quả là bị từ chối với điểm 0.1955. Em ghi việc này vào phần hạn chế, và hướng khắc phục là thay heuristic bằng theo vết đa khuôn mặt."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "vậy hai người đi cùng nhau thì một người không được ghi nhận?")*:
> "Đúng ạ. Trong phạm vi hiện tại thì người còn lại sẽ không được ghi nhận ở lượt đó. Nhưng ba lớp chống nhiễu làm hệ quả nhẹ đi: người đó chỉ cần xuất hiện đủ 3 khung hình liên tiếp ở lượt sau là được ghi. Hướng khắc phục đúng là chạy matching cho **tất cả** khuôn mặt trong khung hình và duy trì một bộ theo vết riêng cho từng người — chi phí thêm chỉ là một lượt ArcFace cho mỗi mặt, mà bước detect đắt tiền vẫn chỉ chạy một lần, nên gần như không ảnh hưởng FPS."

**Ranh giới trung thực:**
> "Em phải nói thêm một điểm không nhất quán trong code của em: hệ thống thật chọn theo det_score cao nhất, còn script đo chọn theo diện tích lớn nhất. Hai tiêu chí này thường cho cùng kết quả nhưng không phải luôn luôn. Em chưa đo được sự khác biệt giữa hai tiêu chí này ảnh hưởng bao nhiêu tới kết quả."

---

### E-11. Hệ thống KHÔNG có anti-spoofing — Mức rủi ro: **CAO**

**Nó là gì:**
Anti-spoofing (hay liveness detection) = phát hiện xem trước camera là **người thật** hay là ảnh in / màn hình điện thoại / video phát lại. Hệ thống hiện tại **không có** cơ chế này. Đưa một tấm ảnh in của người đã đăng ký ra trước camera là hệ thống nhận và **ghi log bình thường**.

Đây được ghi nhận là **FR-09 — nice-to-have, ngoài phạm vi Core** (`docs/01-Requirement.md:133`), với hướng đề xuất là eye-blink detection.

**Vì sao đây là chỗ dễ hụt:**
Vì đây là câu hỏi mà **gần như chắc chắn sẽ có ai đó hỏi** — nó là câu hỏi đầu tiên mà người không chuyên nghĩ ra khi nghe "kiểm soát ra vào bằng khuôn mặt". Nếu trả lời né tránh hoặc nói "em có nghĩ tới" thì rất yếu.

**Nếu bị hỏi thì trả lời thế nào:**
> "Không có ạ, và em xin thừa nhận thẳng: hiện tại đưa một tấm ảnh in ra trước camera là hệ thống vẫn nhận. Đây là hạn chế em ghi rõ trong quyển. Trong tài liệu phân tích yêu cầu, em xếp liveness detection vào nhóm nice-to-have, ngoài phạm vi bắt buộc — lý do là nó là một bài toán con độc lập, cần model riêng và dữ liệu riêng, làm được tử tế thì bằng một đồ án khác."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "nếu phải làm thì em làm thế nào?")*:
> "Có ba mức, tăng dần theo chi phí. Rẻ nhất là **phát hiện nháy mắt** — yêu cầu người dùng nháy mắt, dùng landmark mắt để kiểm; chống được ảnh in tĩnh nhưng không chống được video phát lại. Mức giữa là dùng một **model phân loại real/spoof** chuyên dụng trên chính ảnh mặt đã cắt — có checkpoint pretrained sẵn, chi phí thêm khoảng một lượt suy luận nhẹ mỗi lần CONFIRMED, và có thể gắn ngay vào chỗ B1 đang gắn. Tốn nhất nhưng chắc chắn nhất là **camera có cảm biến độ sâu hoặc hồng ngoại**, kiểu như Face ID của iPhone — nhưng đó là thay đổi phần cứng, ngoài phạm vi đồ án của em."

**Ranh giới trung thực:**
> "Em chưa thử bất kỳ phương án nào trong ba phương án trên. Em cũng chưa đo xem hệ thống của em bị đánh lừa dễ đến mức nào — em chỉ suy ra từ nguyên lý là nó sẽ bị đánh lừa, chứ chưa chạy thử nghiệm tấn công."

---

### E-12. Mâu thuẫn số FPS: 18.2 / 22.4 / 35.6 — nói con số nào — Mức rủi ro: **CAO**

**Nó là gì:**
Repo có ba con số FPS khác nhau, và cả ba đều **đúng** — chúng đo ba thứ khác nhau:

| Con số | Là gì | Nguồn |
|---|---|---|
| **18.2 FPS** | Lần đo 24/07: 213 frame / 20.5 s, trung bình **gồm cả khung hình đầu tiên** — mà khung hình đó gánh chi phí **nạp model** | `docs/08-ExecutionPlan.md:66` |
| **35–36 FPS** | Con số nhóm báo GVHD hôm 25/07 — hoá ra là **giá trị tức thời tốt nhất**, không phải trung bình | `docs/09-DinhHuongGVHD.md:114` |
| **22.4 FPS** | Lần đo lại 28/07 có `--warmup 5`: 218 frame / 25.6 s, bỏ 5 frame warm-up còn 213 frame → **trung bình steady-state** | `data/logs/fps_bcdk2.txt` |

Bộ số đầy đủ của lần đo 28/07 (kiểm chứng lại được từ log từng frame):
- Trung bình steady-state: **22.4 FPS** (44.7 ms/frame)
- Trung vị: **25.6 FPS** (39.1 ms)
- p90: 15.2 FPS (65.9 ms)
- Nhanh nhất: **35.6 FPS** (28.1 ms)
- **Khung hình đầu tiên: 8909.4 ms** — nạp model
- **90.1%** khung hình đạt ≥ 15 FPS
- Máy: Ryzen 5 5600H + RTX 3050

Nguyên nhân chênh lệch 18.2 vs 22.4 đã rõ: một frame tốn 8.9 giây đủ để kéo trung bình của phép đo 20 giây xuống gần nửa.

**Con số phải nói ra miệng: 22.4 FPS** (trung bình steady-state). Và **luôn nói kèm** hai thứ: cấu hình máy, và việc đã bỏ warm-up.

**Vì sao đây là chỗ dễ hụt:**
Vì nếu thầy đọc BCĐK2 (ghi 18.2) rồi nghe nói 22.4 thì sẽ hỏi ngay. Và vì con số 35–36 đã từng được báo miệng cho GVHD — nếu bây giờ nói 22.4 mà không giải thích thì trông như giảm số cho an toàn.

**Nếu bị hỏi thì trả lời thế nào:**
> "Con số em báo là **22.4 FPS trung bình**, trên máy Ryzen 5 5600H với card RTX 3050, đo trên 213 khung hình sau khi bỏ 5 khung warm-up, có log từng frame lưu lại. Em xin giải thích luôn vì sao trong tài liệu có mấy con số khác nhau. Lần đo đầu ra 18.2 vì em tính trung bình gồm cả khung hình đầu tiên, mà khung đó tốn 8.9 giây để nạp model — đủ để kéo trung bình của một phép đo 20 giây xuống gần nửa. Còn con số 35–36 mà em từng báo là giá trị tức thời tốt nhất, đúng nhưng không phải trung bình. Em đã chạy lại có warm-up và lưu log từng frame để không còn số nào không có bằng chứng."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "bỏ warm-up có phải là làm đẹp số không?")*:
> "Em nghĩ là không, vì lý do này: chi phí nạp model chỉ xảy ra **một lần duy nhất** khi khởi động server, không lặp lại trong suốt phiên chạy. Báo cáo nó gộp vào trung bình của một phép đo 20 giây thì con số không phản ánh hiệu năng vận hành thật. Nhưng em vẫn báo cả hai: em ghi rõ khung hình đầu tiên tốn 8.9 giây, và ghi cả con số toàn phiên là 11.0 FPS. Em không giấu, em chỉ nói rõ con số nào đo cái gì."

**Ranh giới trung thực:**
> "Con số này đo với **một người** trong khung hình. Nếu nhiều người thì chậm hơn — nhưng chậm ít, vì bước detect tốn tiền nhất chỉ chạy một lần cho cả khung hình, thêm một mặt chỉ tốn thêm một lượt ArcFace rẻ (4.5 ms). Em chưa đo FPS với nhiều người trong khung hình một cách có hệ thống."

---

### E-13. Vì sao dùng LFW thay vì tự chụp — và hệ quả lên MỌI kết luận — Mức rủi ro: **CAO**

**Nó là gì:**
Ban đầu kế hoạch là chụp 30–50 tình nguyện viên. Ngày 30/07 nhóm bỏ phương án đó, chuyển sang **LFW** (Labeled Faces in the Wild) — bộ dữ liệu công khai 5749 danh tính, bản `lfw-funneled`. Ba lý do (`docs/08-ExecutionPlan.md`, mục A): (1) chi phí tổ chức + xin consent cao mà không đóng góp cho trọng tâm học thuật mới; (2) 10–15 người vẫn quá nhỏ để ngưỡng có ý nghĩa thống kê; (3) dataset chuẩn cho phép **so sánh được với số liệu công bố**.

**Hệ quả — và đây là phần phải thuộc, vì nó chạm vào mọi kết luận:**

| Đặc điểm LFW | Hệ quả lên kết luận |
|---|---|
| Ảnh web, đã **funneled** (căn giữa tự động) | Bước align của nhóm được "cho không" một phần — mặt đã ở gần giữa khung sẵn. Ngoài đời camera cửa không có ưu thế đó |
| Đa số **chính diện**, sáng đều | Không đo được hành vi ở tư thế nghiêng nhiều, ngược sáng — đúng những điều kiện camera cửa hay gặp |
| Người nổi tiếng, ảnh báo chí | Chất lượng ảnh cao hơn webcam trung bình rõ rệt |
| Có **nhiễu nhãn** | Nhóm gặp thật: `Michael_Schumacher_0008.jpg` có người trong ảnh không phải người trong 5 ảnh đăng ký |
| Ảnh **tĩnh**, không phải video | Chuỗi n-frame phải mô phỏng (xem E-08) |
| Nhóm chỉ lấy 20 danh tính | Gallery nhỏ → FAR lạc quan (xem E-06), B2 không có đất dụng võ |

**Vì sao đây là chỗ dễ hụt:**
Vì có hai câu hỏi ngược rất khó: "sao không tự chụp?" (nghe như lười) và "vậy số của em có ý nghĩa gì với hệ thống thật?" (chạm vào tính hợp lệ của cả đồ án).

**Nếu bị hỏi thì trả lời thế nào:**
> "Em đổi phương án ngày 30/07, có ba lý do. Thứ nhất, sau khi hướng đồ án chuyển sang học thuật thì cái em cần là **nhiều danh tính có nhãn sạch**, không phải người thật quen biết — mà chụp tình nguyện viên thì tốn công tổ chức và xin consent dữ liệu sinh trắc học. Thứ hai, 10 đến 15 người vẫn quá nhỏ để ngưỡng có ý nghĩa thống kê, tức là tốn công mà kết luận vẫn phải kèm cảnh báo. Thứ ba, và đây là lý do em cho là mạnh nhất: dùng dataset chuẩn thì kết quả của em **so sánh được với số liệu công bố** của SCRFD, ArcFace, AdaFace — điều mà tập tự chụp không làm được."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "vậy số của em nói lên điều gì về hệ thống thật?")* — **câu quan trọng nhất trong mục này:**
> "Em xin trả lời thẳng: số của em nói lên **thứ hạng và xu hướng**, không nói lên hiệu năng tuyệt đối ngoài đời. Cụ thể em tin những kết luận này chuyển được sang thực tế: cách align quan trọng hơn chọn detector; mặt nhỏ hại hơn nhoè; hai kiểu hỏng detect và nhận dạng phải tách bạch; gộp nhiều frame tốt hơn lấy frame cuối. Còn những con số này thì **không** chuyển được: F1 0.9975, FAR 0.0000, và ngưỡng 0.35 — ba cái này phải hiệu chuẩn lại tại chỗ khi triển khai thật. Em cũng phải nói rõ là LFW đã được căn giữa sẵn, tức bước align của em được cho không một phần lợi thế mà camera cửa thật không có."

**Ranh giới trung thực:**
> "Em chưa có một con số nào đo trên camera thật ngoài phần đo tốc độ. Toàn bộ phần chất lượng nhận dạng đo trên LFW."
> Và một điểm về nguồn: domain gốc của LFW (`vis-www.cs.umass.edu`) không truy cập được từ mạng của máy này, nên tải qua mirror figshare mà chính `sklearn` dùng, **có kiểm SHA256**. Trong quyển phải ghi **cả hai** — bộ dữ liệu gốc của UMass Amherst và mirror thực tế đã dùng.

---

### E-14. Vùng chồng lấn chứa 0.25% cặp cùng người — nhưng cũng chứa 32.89% cặp KHÁC người — Mức rủi ro: **trung bình**

**Nó là gì:**
Tài liệu kết quả nêu: vùng chồng lấn giữa hai phân bố là `[0.0630, 0.2351]`, và **chỉ 0.25%** cặp cùng người rơi vào đó. Nghe rất tốt.

Nhưng cùng file `metrics_summary.json` còn một con số **không được nêu ở đâu cả**: `overlap_impostor_ratio = 0.328884` — tức **32.89% cặp khác người** cũng nằm trong vùng đó.

Con số này nghe đáng báo động nhưng thực ra **không phải vấn đề**, và phải hiểu vì sao mới trả lời được: vùng chồng lấn được định nghĩa là `[min(genuine), max(impostor)]` = `[0.0630, 0.2351]`. Ngưỡng vận hành là **0.35**, tức **cao hơn toàn bộ vùng chồng lấn**. Nghĩa là mọi cặp khác người nằm trong vùng đó đều **ở dưới ngưỡng** → bị từ chối đúng. Vùng chồng lấn chỉ nguy hiểm nếu ngưỡng rơi *vào trong* nó.

**Vì sao đây là chỗ dễ hụt:**
Vì nếu chỉ khoe "0.25%" mà thầy nhìn vào histogram thấy phần lớn phân bố impostor nằm trong dải đó thì rất khó đỡ. Đây là loại số mà biết trước thì thành điểm cộng, không biết thì thành điểm trừ.

**Nếu bị hỏi thì trả lời thế nào:**
> "Vùng chồng lấn của em là từ 0.0630 đến 0.2351. Trong đó có 0.25% cặp cùng người và khoảng 32.9% cặp khác người. Nhưng con số 32.9% đó không phải vấn đề, vì ngưỡng vận hành của em là 0.35 — **cao hơn toàn bộ vùng chồng lấn**. Mọi cặp khác người trong vùng đó đều nằm dưới ngưỡng nên bị từ chối đúng. Vùng chồng lấn chỉ nguy hiểm khi ngưỡng rơi vào trong nó."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "thế cặp cùng người có điểm 0.063 thì sao?")*:
> "Đó chính là ca tệ nhất của em — và em đã mổ nó ra. Nó là ảnh `Colin_Powell_0048.jpg`, ảnh nhiều người mà pipeline chọn nhầm chủ thể. Nói cách khác, điểm 0.063 đó **không phải** thất bại của model nhận dạng mà là thất bại của heuristic chọn khuôn mặt. Đây cũng là lý do em cho rằng con số intra_min quan trọng: nó chỉ thẳng vào ca cần đi mổ."

**Ranh giới trung thực:**
> "Cách định nghĩa vùng chồng lấn của em dựa trên giá trị min và max, tức là rất nhạy với ngoại lai — chỉ cần một cặp cùng người có điểm thấp bất thường là vùng chồng lấn rộng ra ngay. Đó là một cách đo thô."

---

### E-15. B2 "mức z tối ưu là 0.00" nghĩa là gì — Mức rủi ro: **trung bình**

**Nó là gì:**
Cải tiến B2 thêm một điều kiện vào luật quyết định: ngoài việc điểm phải vượt ngưỡng tuyệt đối, nó còn phải **nổi bật hơn cohort** ít nhất `z` độ lệch chuẩn. Script quét `z` từ 0.00 đến 10.00 bước 0.25 và chọn giá trị cho F1 cao nhất trong ràng buộc FAR ≤ 1%.

Kết quả: `z = 0.00` (`data/eval/*/ablation.json`, trường `b2_z_threshold`). Nghĩa là điều kiện "phải nổi bật hơn cohort ít nhất 0 độ lệch chuẩn" — mà điểm cao nhất **luôn** lớn hơn trung bình của phần còn lại, nên điều kiện đó **luôn đúng**, tức nó **không ràng buộc gì cả**. Luật quyết định thoái hoá về đúng B1.

Cách nói ngắn gọn: **phép tối ưu đã tự chọn phương án tắt B2**.

**Vì sao đây là chỗ dễ hụt:**
Vì "z tối ưu = 0.00" nghe như một con số kết quả, dễ bị đọc nhầm thành "z = 0 là giá trị tốt". Thực ra nó là cách phép tối ưu **nói rằng cải tiến này vô dụng ở đây**.

**Nếu bị hỏi thì trả lời thế nào:**
> "Em quét mức z từ 0 đến 10 và giá trị tối ưu tìm được là 0.00. Điều đó không có nghĩa 'z bằng 0 là tốt' mà có nghĩa **phép tối ưu đã tự chọn cách tắt B2 đi**: điều kiện 'phải nổi bật hơn cohort ít nhất 0 độ lệch chuẩn' thì luôn đúng, nên nó không ràng buộc gì, luật quyết định quay về đúng B1. Lý do rõ ràng: FAR đã bằng 0 nên không còn ca nhận nhầm nào để cohort loại — thêm một điều kiện lọc chỉ có thể làm hỏng, không thể cải thiện."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "vậy sao vẫn giữ B2 trong code?")*:
> "Vì em cho rằng nó sẽ có tác dụng ở điều kiện khác, và em muốn có sẵn để bật lên mà không phải sửa code. Cụ thể là khi gallery lớn hơn nhiều — số cặp so sánh sai tăng theo cỡ gallery nên sẽ có ca nhận nhầm để loại; hoặc khi điều kiện chụp lệch hẳn giữa các user. Em để nó tắt mặc định qua SystemConfig, có 5 test đơn vị kiểm tính bất biến của nó — bất biến với dịch chuyển toàn cục và với co giãn thang điểm. Em nghĩ ghi nhận một cải tiến không có tác dụng trên dữ liệu hiện có thì đúng hơn là im lặng bỏ nó khỏi báo cáo."

**Ranh giới trung thực:**
> "Em chưa chứng minh được B2 sẽ có ích ở gallery lớn — đó là suy luận từ lý thuyết, không phải kết quả đo. Em chỉ dám nói là trên dữ liệu hiện có nó vô tác dụng, và em biết vì sao."
> *(Lưu ý: `docs/12-KetQuaThucNghiem.md:136` ghi "có 6 test"; đếm thực tế trong `backend/tests/test_matching_improvements.py` là **5 test** cho `cohort_normalize` — tổng cả file là 16 test. Nói "có test đơn vị" là an toàn.)*

---

### E-16. Vì sao similarity thấp nhất là 0.0630 mà F1 vẫn 0.9975 — Mức rủi ro: **thấp**

**Nó là gì:**
Bảng số ghi: similarity cùng người trung bình 0.7383 nhưng **thấp nhất 0.0630** — thấp hơn ngưỡng 0.35 rất nhiều. Nhìn qua thì mâu thuẫn: nếu có ảnh cùng người mà chỉ được 0.063 thì sao F1 lại tới 0.9975?

Không mâu thuẫn: **0.0630 là một ca duy nhất trong 804**. Chỉ 0.25% cặp cùng người rơi vào vùng dưới ngưỡng. Trung bình 0.7383 với độ lệch chuẩn 0.0695 nghĩa là tuyệt đại đa số nằm quanh 0.74, rất xa ngưỡng 0.35 — khoảng cách gần 6 độ lệch chuẩn.

**Nếu bị hỏi thì trả lời thế nào:**
> "0.0630 là ca tệ nhất trong 804 cặp, không phải giá trị điển hình. Trung bình là 0.7383 với độ lệch chuẩn 0.0695, tức đa số cách ngưỡng 0.35 khoảng gần 6 độ lệch chuẩn. Chỉ 0.25% cặp cùng người rơi xuống dưới. Và em đã mổ chính ca 0.0630 đó ra: nó là ảnh nhiều người, pipeline chọn nhầm chủ thể — không phải lỗi của model nhận dạng."

**Ranh giới trung thực:** không có gì phải giấu ở mục này — đây là chỗ mà nếu nắm chắc thì trả lời rất gọn.

---

### E-17. Bảng ablation mức "suy giảm vừa" trên đĩa KHÔNG khớp số trong tài liệu — Mức rủi ro: **trung bình** ⚠️ *phát hiện khi rà repo*

**Nó là gì:**
`docs/12-KetQuaThucNghiem.md:116` ghi dòng "+B1 có trọng số (p = 4)" ở mức suy giảm vừa với `intra = 0.7331`, `intra_min = 0.2612`.

File thật trên đĩa `data/eval/arcface_scrfd_landmark_mixed/ablation.csv` ghi `intra = 0.7268`, `intra_min = 0.1024`.

Nguyên nhân đã truy ra: file trên đĩa được ghi lại lúc **09:07:43** với `b1_power = 8.0` (xem trường `b1_power` trong `ablation.json`), trong khi hai file kia (`clean` và `mixed_hard`) ghi lúc 00:28 với `b1_power = 4.0`. Tức **lần chạy cuối cùng trên tag `mixed` dùng p = 8, ghi đè lên kết quả p = 4** mà tài liệu đã trích.

Các cột F1 (0.9929), std (0.0311) và FRR (0.0125) thì **khớp** — nên kết luận trong tài liệu ("ở mức vừa, có trọng số kém hơn gộp đều") **vẫn đúng**. Chỉ hai cột intra bị lệch.

**Vì sao đây là chỗ dễ hụt:**
Vì nếu thầy yêu cầu mở file ra đối chiếu tại chỗ thì con số không khớp — và đó là loại lỗi làm mất niềm tin vào toàn bộ bảng số, dù bản chất chỉ là ghi đè file.

**Việc phải làm TRƯỚC buổi trình bày** (khoảng 1 phút chạy):

```bash
conda run -n tttn python notebooks/07_ablation.py --tag arcface_scrfd_landmark_mixed
```

*(không truyền `--power` nên dùng mặc định p = 4)* — rồi đối chiếu lại hai con số trong `docs/12`.

**Nếu chưa kịp chạy mà bị hỏi:**
> "Em xin thừa nhận: hai cột intra ở dòng đó trong tài liệu là số của lần chạy với p = 4, nhưng file trên đĩa hiện là kết quả của một lần chạy sau với p = 8 ghi đè lên. Các cột F1 và FRR thì khớp, nên kết luận không đổi. Em sẽ chạy lại và cập nhật."

**Ranh giới trung thực:** đừng cố giải thích vòng vo — đây là lỗi quản lý file, thừa nhận gọn rồi chạy lại là xong.

---

### E-18. "FAR = 0 và nhận sai danh tính = 0 ở MỌI cấu hình" là phát biểu QUÁ RỘNG — Mức rủi ro: **trung bình** ⚠️ *phát hiện khi rà repo*

**Nó là gì:**
`docs/12-KetQuaThucNghiem.md:297` (kết luận số 6) viết: *"Ở mọi cấu hình và mọi điều kiện: FAR = 0.0000 và tỉ lệ nhận sai danh tính = 0.0000."*

Phát biểu này **đúng với bảng ablation** (cấu hình ArcFace + SCRFD + landmark, cả ba mức điều kiện) nhưng **sai với bảng so sánh model**. Số thật từ `data/eval/model_comparison_mixed_hard.csv`:

| Cấu hình | macro_far | misid_rate |
|---|---|---|
| ArcFace + SCRFD + landmark | 0.0000 | 0.0000 |
| ArcFace + SCRFD + bbox | **0.0067** | **0.0004** |
| ArcFace + YOLO + bbox | **0.0067** | 0.0000 |
| AdaFace + SCRFD + landmark | 0.0000 | **0.0006** |
| FaceNet + SCRFD + landmark | **0.0067** | **0.0173** |

Trên tập nguyên bản, FaceNet cũng có `macro_far = 0.0067`.

**Phát biểu đúng phải là:** *"Với cấu hình pipeline của hệ thống (ArcFace + SCRFD + align 5 landmark), ở cả ba mức điều kiện: FAR = 0.0000 và nhận sai danh tính = 0.0000. Các cấu hình đối chứng khác thì không — FaceNet ở điều kiện suy giảm nặng có tỉ lệ nhận sai danh tính 1.73%."*

**Vì sao đây là chỗ dễ hụt:**
Vì nếu nói câu quá rộng rồi thầy mở bảng so sánh ra thấy `misid_rate = 0.0173` thì mất uy tín. Ngược lại, phiên bản đúng **mạnh hơn** — nó cho thấy chính cấu hình nhóm chọn là cấu hình an toàn nhất.

**Nếu bị hỏi thì trả lời thế nào:**
> "Em xin phát biểu chính xác lại: với đúng cấu hình mà hệ thống của em đang chạy — ArcFace, SCRFD, align 5 điểm — thì ở cả ba mức điều kiện, FAR bằng 0 và nhận sai danh tính bằng 0. Toàn bộ lỗi đều là bỏ sót, không có lỗi cho qua nhầm, tức hệ thống hỏng theo hướng an toàn. Còn các cấu hình đối chứng thì không được như vậy: FaceNet ở điều kiện suy giảm nặng có 1.73% ca nhận sai danh tính, và align bằng bbox cũng bắt đầu xuất hiện ca nhận sai. Đó thực ra là một lý lẽ nữa ủng hộ lựa chọn cấu hình của em."

**Ranh giới trung thực:** nếu chưa kịp sửa `docs/12` thì nói rõ: *"Câu kết luận số 6 trong tài liệu của em viết quá rộng, em sẽ sửa lại phạm vi."*

---

### E-19. "`small28` — mặt thu về 28 px" là cách nói KHÔNG chính xác — Mức rủi ro: **thấp** ⚠️ *phát hiện khi rà repo*

**Nó là gì:**
`docs/12-KetQuaThucNghiem.md:174` ghi điều kiện `small28` là *"mặt thu về 28 px"*. Nhưng hàm `downscale(img, target_width)` (`notebooks/degradations.py:38`) thu nhỏ **toàn bộ ảnh** về chiều rộng 28 px, không phải khuôn mặt về 28 px. Ảnh LFW funneled là 250×250, trong đó khuôn mặt chỉ chiếm một phần vùng trung tâm — nên khuôn mặt thực tế còn **nhỏ hơn** 28 px.

Tương tự với `small24_blur7`: ảnh về 24 px, mặt nhỏ hơn nữa.

**Hệ quả lên kết luận:** không đổi chiều — kết luận "mặt nhỏ mới là kẻ thù" vẫn đúng, thậm chí còn mạnh hơn vì mức suy giảm thực tế **nặng hơn** cách mô tả. Nhưng cách nói phải sửa.

**Nếu bị hỏi thì trả lời thế nào:**
> "Em xin nói chính xác lại: `small28` nghĩa là em thu **toàn bộ ảnh** về chiều rộng 28 pixel rồi phóng ngược lại, chứ không phải khuôn mặt còn đúng 28 pixel. Ảnh LFW gốc là 250×250 và khuôn mặt chỉ chiếm một phần vùng giữa, nên khuôn mặt thực tế còn nhỏ hơn 28 pixel. Điều này không đổi chiều kết luận — mức suy giảm thật còn nặng hơn cách em mô tả."

**Ranh giới trung thực:**
> "Em chưa đo chính xác khuôn mặt còn bao nhiêu pixel sau khi thu nhỏ. Muốn có con số đó thì phải lấy kích thước bbox trung bình rồi nhân với hệ số thu nhỏ."

---

### E-20. FaceNet bị ép dùng template align của ArcFace — có công bằng không — Mức rủi ro: **trung bình** ⚠️ *phát hiện khi đọc code*

**Nó là gì:**
Trong bảng so sánh Cặp 2, cả ba model đều nhận ảnh đã align **bằng cùng một template 5 điểm** — template chuẩn của ArcFace/insightface (`notebooks/eval_common.py:174`). Với FaceNet, ảnh 112×112 đó còn bị resize tiếp lên 160×160 vì FaceNet ăn 160×160 (`eval_common.py:285`).

Vấn đề: FaceNet gốc được huấn luyện với pipeline align riêng (dựa trên MTCNN), có template khác. Dùng template của ArcFace cho FaceNet có thể làm điểm FaceNet **thấp một cách giả tạo**.

**Điều làm giảm lo ngại:** chốt chặn intra/inter của FaceNet ra **0.7159** — cao nhất trong ba model (ArcFace 0.6659, AdaFace 0.6538). Nếu template lệch nặng thì con số này đã tụt hẳn. Nên có bằng chứng gián tiếp là template tương thích ở mức chấp nhận được.

**Nếu bị hỏi thì trả lời thế nào:**
> "Đúng là cả ba model đều dùng chung template align 5 điểm của ArcFace, và FaceNet gốc thì huấn luyện với pipeline align riêng. Đây là một điểm có thể gây bất lợi cho FaceNet. Điều làm em yên tâm phần nào là chốt chặn intra/inter của FaceNet ra 0.7159, cao nhất trong ba model — nếu template lệch nặng thì con số đó đã tụt. Nhưng em phải thừa nhận là em chưa chạy đối chứng với template riêng của FaceNet để loại trừ hẳn khả năng này."

**Nếu bị truy tiếp một tầng nữa:**
> "Kết luận của em về FaceNet không dựa vào chênh lệch nhỏ mà dựa vào một khác biệt rất lớn: similarity **khác người** của FaceNet là 0.7326 so với 0.2351 của ArcFace. Một khác biệt cỡ đó không thể giải thích bằng lệch template align — nó phản ánh đúng bản chất của không gian embedding mà triplet loss tạo ra."

**Ranh giới trung thực:**
> "Em chưa chạy FaceNet với template align gốc của nó. Nên với FaceNet, con số của em là **cận dưới**, model thật có thể tốt hơn một chút."

---

### E-21. F1 ở ngưỡng vận hành thật (0.35) trên tập suy giảm chỉ 0.7927, không phải 0.8996 — Mức rủi ro: **trung bình** ⚠️ *phát hiện khi đọc file kết quả*

**Nó là gì:**
Bảng so sánh model ghi ArcFace ở điều kiện suy giảm nặng đạt F1 macro **0.8996** — nhưng ở **ngưỡng riêng 0.24** đã tối ưu cho chính điều kiện đó.

Ngưỡng mà hệ thống thật đang chạy là **0.35** (ghi trong `SystemConfig`). Tại ngưỡng đó, trên cùng tập suy giảm nặng, F1 macro đo được là **0.7927** (`data/eval/arcface_scrfd_landmark_mixed_hard/behavior_report.json`, trường `macro_f1_at_threshold`).

Chênh lệch gần **11 điểm phần trăm**. Cả hai con số đều đúng, chúng trả lời hai câu hỏi khác nhau: 0.8996 = "model tốt đến đâu nếu hiệu chuẩn ngưỡng cho đúng điều kiện", 0.7927 = "hệ thống hiện tại sẽ chạy ra sao nếu điều kiện xấu đi mà không hiệu chuẩn lại".

**Vì sao đây là chỗ dễ hụt:**
Vì nếu chỉ khoe 0.8996 rồi thầy hỏi "đó là ở ngưỡng nào?" thì phải giải thích. Và câu hỏi tiếp theo — "vậy hệ thống đang chạy ở 0.35 thì sao?" — nếu không biết số thì hụt hẳn.

**Nếu bị hỏi thì trả lời thế nào:**
> "Con số 0.8996 là ở ngưỡng 0.24, tức ngưỡng đã hiệu chuẩn riêng cho điều kiện suy giảm nặng. Còn hệ thống của em đang chạy ở ngưỡng 0.35, và tại ngưỡng đó trên cùng tập suy giảm thì F1 là 0.7927. Hai con số trả lời hai câu khác nhau: cái đầu là 'model tốt đến đâu nếu hiệu chuẩn đúng', cái sau là 'hệ thống hiện tại chịu được đến đâu nếu điều kiện xấu đi mà không hiệu chuẩn lại'. Chênh lệch 11 điểm phần trăm này chính là lý do em nói ngưỡng phải hiệu chuẩn lại tại chỗ khi triển khai thật."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "sao mỗi cấu hình lại có ngưỡng riêng, thế có gian lận không?")*:
> "Không, và đây là điểm phương pháp quan trọng: các model khác nhau có **thang similarity khác nhau**. FaceNet chẳng hạn, similarity khác người của nó đã tới 0.73 — dùng chung ngưỡng 0.35 với ArcFace thì FaceNet sẽ nhận nhầm mọi người, và đó mới là so sánh không công bằng. Nguyên tắc đúng là mỗi model được hiệu chuẩn ngưỡng tốt nhất của riêng nó rồi mới so — như vậy mới đo được năng lực của model chứ không đo may rủi của việc chọn ngưỡng."

**Ranh giới trung thực:**
> "Con số 0.7927 không xuất hiện trong tài liệu kết quả của em, em lấy trực tiếp từ file `behavior_report.json`. Em nên bổ sung nó vào quyển vì nó phản ánh đúng hành vi của hệ thống đang chạy."

---

### E-22. Ba phép đếm ONNX — sao biết chắc là `[3,4,14,3]` chứ không phải cấu hình khác — Mức rủi ro: **thấp**

**Nó là gì:**
Nhóm khẳng định backbone là IResNet-50 cấu hình `[3, 4, 14, 3]` = 24 residual block, dựa trên ba phép đếm từ ONNX graph cùng khớp:

| Đại lượng | Suy ra từ `[3,4,14,3]` | Đo được |
|---|---|---|
| Node `Add` | 24 (mỗi block 1 skip connection) | **24** ✓ |
| Node `PReLU` | 24 (mỗi block 1) + 1 của stem = 25 | **25** ✓ |
| Node `Conv` | 48 (24 block × 2) + 1 stem + 4 downsample đầu mỗi stage = 53 | **53** ✓ |

Lập luận: ba phép đếm này đếm **ba loại phép toán khác hẳn nhau**, và cùng khớp không dư không thiếu. Đối chứng thứ tư từ một repo hoàn toàn khác: checkpoint AdaFace IR-50 có đúng `body.0` … `body.23` = 24 block.

**Điểm yếu của lập luận, phải biết:** ba phép đếm này xác nhận **tổng 24 block và 4 stage**, nhưng **không** xác định duy nhất cách chia `[3,4,14,3]` — cấu hình `[4,4,12,4]` cũng cho 24 block, 25 PReLU, 53 Conv. Cái xác định cách chia là **kích thước feature map ở từng đoạn**, không phải số node.

**Nếu bị hỏi thì trả lời thế nào:**
> "Ba phép đếm của em xác nhận chắc chắn là **24 block chia làm 4 stage** — vì có đúng 4 lớp Conv downsample. Còn cách chia cụ thể thành 3-4-14-3 thì em đối chiếu với cấu hình chuẩn của IResNet-50 và với checkpoint AdaFace IR-50 từ repo khác cũng có đúng 24 block. Em phải thừa nhận là số node không xác định duy nhất cách chia — một cấu hình khác cùng tổng 24 block cũng cho ra đúng các con số đó. Muốn xác định chắc chắn thì phải đọc kích thước feature map ở từng đoạn của graph, việc này em chưa làm."

**Ranh giới trung thực:** đây là chỗ tài liệu `docs/10` phát biểu hơi mạnh (*"xác định được chính xác cấu hình [3,4,14,3]"*). Phát biểu an toàn: *"xác định được 24 block chia làm 4 stage, và khớp với cấu hình chuẩn [3,4,14,3] của IResNet-50."*

---

### E-23. `det_score` là gì — nó có phải xác suất không — Mức rủi ro: **thấp**

**Nó là gì:**
`det_score` là điểm đầu ra của nhánh classification trong SCRFD, sau sigmoid, nằm trong `[0, 1]`. Nó được nhóm dùng làm một nửa của tín hiệu chất lượng trong B1 (`quality = det_score × norm`).

**Nó KHÔNG phải xác suất được hiệu chuẩn.** Mạng nơ-ron nói chung cho ra điểm tin cậy **quá tự tin** (overconfident) và chưa được hiệu chuẩn — `det_score = 0.9` không có nghĩa "90% khả năng đây là mặt". Nó chỉ là một thang xếp hạng: điểm cao hơn thì mạng tin hơn.

Với mục đích của B1 thì **chỉ cần thứ tự** là đủ — trọng số còn được chuẩn hoá theo giá trị lớn nhất trong chuỗi (`matching.py:66-78`), nên thang tuyệt đối không quan trọng, chỉ tỉ lệ giữa các frame mới có nghĩa.

**Nếu bị hỏi thì trả lời thế nào:**
> "det_score là điểm của nhánh phân loại trong SCRFD sau sigmoid, nằm trong khoảng 0 đến 1. Em không coi nó là xác suất — mạng nơ-ron nói chung cho điểm chưa hiệu chuẩn và thường quá tự tin. Nhưng với mục đích của em thì chỉ cần **thứ tự** là đủ: em dùng nó để xếp hạng frame nào tin cậy hơn frame nào trong cùng một chuỗi, và trọng số còn được chia cho giá trị lớn nhất trong chuỗi nên thang tuyệt đối bị triệt tiêu."

**Ranh giới trung thực:**
> "Em chưa hiệu chuẩn det_score và cũng chưa kiểm tra xem nó có phản ánh đúng xác suất hay không."

---

### E-24. Vì sao trọng số phải chia cho max trước khi nâng luỹ thừa — Mức rủi ro: **thấp**

**Nó là gì:**
Trong `quality_weights()` (`matching.py:62-78`), trọng số thô `det_score × norm` được **chia cho giá trị lớn nhất trong chuỗi** trước rồi mới nâng luỹ thừa `p`. Hai lý do, và lý do thứ hai là một bug thật đã gặp:

1. **Về ngữ nghĩa:** chỉ **tỉ lệ** giữa các frame mới có nghĩa, thang tuyệt đối thì không.
2. **Về số học — đã gặp thật:** norm embedding thô cỡ ~20. Nâng thẳng `20^16` thì vượt dải float32 → trọng số thành `inf` → vector hợp nhất thành `NaN` → **AUC tụt về 0.497**, tức mất sạch khả năng phân biệt (chỉ còn ngang đoán ngẫu nhiên). Bug này gặp khi quét p = 16 và được ghi lại ngay trong docstring của hàm.

**Nếu bị hỏi thì trả lời thế nào:**
> "Hai lý do. Thứ nhất về ngữ nghĩa: chỉ tỉ lệ giữa các frame trong cùng chuỗi mới có nghĩa, thang tuyệt đối thì không. Thứ hai là một lỗi số học em gặp thật: norm embedding thô cỡ 20, nâng thẳng lên luỹ thừa 16 thì vượt dải float32, trọng số thành vô cực, vector hợp nhất thành NaN, và AUC tụt về 0.497 — tức mất sạch khả năng phân biệt, chỉ còn ngang đoán ngẫu nhiên. Em ghi lại lỗi này ngay trong docstring của hàm để người sau không lặp lại."

**Ranh giới trung thực:** không có gì phải giấu — đây là loại chi tiết cho thấy code đã thực sự được chạy và debug.

---

### E-25. Vì sao dùng max-similarity chứ không dùng embedding trung bình của mỗi user — Mức rủi ro: **trung bình**

**Nó là gì:**
Mỗi user có 5 ảnh đăng ký → 5 vector. Khi so khớp, hệ thống lấy **similarity cao nhất** trong 5 vector đó làm điểm của user (`matching.py:161-166`), chứ **không** gộp 5 vector thành một vector trung bình rồi so.

Đây là quyết định đã chốt từ đầu (`docs/00-Overview.md:75`).

**Lý do đứng vững được:** 5 ảnh đăng ký thường ở 5 tư thế / điều kiện khác nhau. Trung bình chúng lại sẽ tạo ra một vector "trung dung" **không giống ảnh nào cả** — nhất là khi các tư thế lệch nhau nhiều, phép trung bình trên mặt cầu kéo vector về phía tâm rồi normalize lại, làm mất đặc trưng của từng tư thế. Max-similarity giữ được tính đa dạng: người đi vào ở tư thế nào thì khớp với ảnh đăng ký ở tư thế gần nhất.

**Điểm cần cẩn thận — đây là chỗ có vẻ mâu thuẫn:** cải tiến B1 của nhóm lại **gộp** nhiều embedding. Sao chỗ này gộp mà chỗ kia không?

**Nếu bị hỏi thì trả lời thế nào:**
> "Em dùng similarity cao nhất trong các ảnh đăng ký chứ không dùng vector trung bình. Lý do: 5 ảnh đăng ký thường ở 5 tư thế khác nhau, trung bình chúng lại sẽ ra một vector không giống ảnh nào cả. Max-similarity giữ được tính đa dạng của gallery."

**Nếu bị truy tiếp một tầng nữa** *(ví dụ: "thế sao cải tiến B1 của em lại gộp?")* — **đây là câu bẫy, phải phân biệt được:**
> "Hai chỗ đó gộp hai thứ khác nhau, thưa thầy. B1 gộp **nhiều quan sát của cùng một lần xuất hiện** — ba khung hình cách nhau 40 mili giây, cùng tư thế, cùng ánh sáng, khác nhau chủ yếu ở nhiễu. Gộp chúng lại là **giảm phương sai nhiễu**, đúng bài. Còn gallery là **nhiều tư thế khác nhau của cùng một người** — gộp lại là làm mất thông tin về từng tư thế, không phải giảm nhiễu. Nói ngắn gọn: gộp cái giống nhau thì có lợi, gộp cái khác nhau thì có hại."

**Ranh giới trung thực:**
> "Em chưa chạy thí nghiệm đối chứng giữa max-similarity và embedding trung bình cho gallery. Đây là quyết định thiết kế dựa trên lý lẽ, chưa có số của em chứng minh."

---

# PHẦN F — NGÂN HÀNG CÂU HỎI

Nhãn: ✅ trả lời được bằng dữ liệu đã có · ⚠️ trả lời được nhưng phải kèm hạn chế · ❌ chưa trả lời được (dùng câu trung thực đã soạn sẵn, **không bịa**)

---

## F1 — CÂU HỎI CỦA NGƯỜI KHÔNG CHUYÊN

### F1-01. "Nó có nhận nhầm người không?" ⚠️
> "Trong phép đo của em thì không có ca nào nhận nhầm người này thành người kia — tỉ lệ đó bằng 0. Nhưng em phải nói ngay là con số đó lạc quan, vì kho người đăng ký của em chỉ có 20 người. Càng nhiều người trong kho thì càng nhiều cơ hội để nhầm. Điều em tin chắc hơn là **hướng** hỏng của hệ thống: khi nó sai thì nó sai theo kiểu **không nhận ra người quen**, chứ không phải kiểu **cho người lạ đi qua**. Với hệ thống kiểm soát cửa thì hướng hỏng đó là hướng an toàn."
>
> *Dẫn chứng: `data/eval/arcface_scrfd_landmark/metrics_summary.json` (misid_rate 0.0), `docs/12-KetQuaThucNghiem.md:213`.*

### F1-02. "Đeo khẩu trang thì sao?" ❌
> "Em chưa đo trường hợp đeo khẩu trang, thưa thầy — bộ dữ liệu em dùng không có ảnh đeo khẩu trang. Nên em không có số để trả lời. Về mặt nguyên lý thì em dự đoán là sẽ hỏng nặng, vì hai lý do: khẩu trang che mất hai trong năm điểm mốc mà bước căn chỉnh dựa vào — hai khoé miệng — nên ảnh sẽ bị căn lệch; và nó che phần dưới khuôn mặt, tức mất một phần lớn thông tin nhận dạng. Nhưng đây là **dự đoán**, em chưa kiểm chứng."

Nếu bị hỏi tiếp "làm sao khắc phục":
> "Hướng thông thường là fine-tune model trên dữ liệu có khẩu trang, hoặc dùng một model chuyên cho vùng mắt và trán. Cả hai đều nằm ngoài phạm vi đồ án của em."

### F1-03. "Khác gì Face ID của iPhone?" ⚠️
> "Khác ở ba chỗ. Thứ nhất là **phần cứng**: iPhone chiếu hơn ba mươi nghìn chấm hồng ngoại lên mặt để dựng bản đồ **độ sâu** ba chiều, còn em chỉ có webcam thường, chỉ thấy ảnh phẳng. Thứ hai là **bài toán**: Face ID chỉ cần trả lời 'có phải chủ máy không' — một người, một câu hỏi có/không. Hệ thống của em phải trả lời 'đây là ai trong số 20 người' — bài toán khó hơn về bản chất, và càng nhiều người càng khó. Thứ ba, và đây là điểm quan trọng nhất: **iPhone có chống giả mạo, hệ thống của em không có**. Đưa ảnh in ra trước camera của em thì nó vẫn nhận."

### F1-04. "Có xâm phạm quyền riêng tư không?" ⚠️
> "Đây là câu hỏi đúng chỗ và em xin trả lời nghiêm túc. Dữ liệu khuôn mặt là **dữ liệu sinh trắc học**, thuộc loại nhạy cảm nhất. Trong đồ án em có mấy điểm: dữ liệu đo là bộ LFW công khai của trường Đại học Massachusetts, dùng cho mục đích nghiên cứu, em không tự chụp ai; hệ thống chạy hoàn toàn trên máy local, không gửi ảnh đi đâu; ảnh người lạ chụp được có cơ chế **tự động xoá sau 30 ngày**; và khi xoá một người khỏi hệ thống thì embedding của họ bị vô hiệu hoá cùng lúc trong một giao dịch.
> Nhưng em cũng phải thừa nhận những chỗ chưa đủ: nếu triển khai thật thì bắt buộc phải có **văn bản đồng ý** của người được đăng ký, phải nói rõ dữ liệu lưu bao lâu và dùng làm gì, và phải có cách để người ta yêu cầu xoá. Đó là yêu cầu pháp lý, không phải yêu cầu kỹ thuật, và nó nằm ngoài phạm vi đồ án của em."
>
> *Dẫn chứng: `unknown_retention_days = 30` (`db/init/001_schema.sql`), soft-delete FR-15 (`docs/01-Requirement.md:153`).*

### F1-05. "Sinh đôi giống hệt nhau thì sao?" ❌
> "Em chưa có dữ liệu sinh đôi nên không đo được. Theo tài liệu chung của ngành thì đây là ca khó nhất của nhận dạng khuôn mặt hai chiều, và các hệ thống chỉ dùng camera thường thường không phân biệt được. Nhưng em không có số của riêng em để khẳng định."

### F1-06. "Trẻ em lớn lên, hoặc để râu, cắt tóc thì sao?" ❌
> "Em **không đo được** cái này, và em xin nêu nó như một hạn chế rõ ràng. Bộ dữ liệu của em không có nhãn thời gian, nên em không tách được cặp ảnh chụp cách nhau nhiều năm để đo độ trôi. Về nguyên lý thì tóc và râu ảnh hưởng ít hơn ta tưởng, vì bước căn chỉnh cắt sát khuôn mặt và mạng học chủ yếu từ cấu trúc mắt-mũi-miệng. Nhưng thay đổi theo tuổi thì chắc chắn ảnh hưởng. Cách xử lý thông thường là cho đăng ký lại định kỳ, hoặc cập nhật dần gallery. Em ghi việc đo độ trôi theo thời gian vào phần hướng phát triển."

### F1-07. "Hệ thống này chạy được bao nhiêu người?" ⚠️
> "Em đo trên 20 người. Về mặt tốc độ thì mở rộng không phải vấn đề: hệ thống giữ toàn bộ vector trong bộ nhớ và so sánh trực tiếp, với vài trăm người thì thời gian so khớp không đáng kể so với thời gian chạy model. Nhưng về mặt **độ chính xác** thì em không dám khẳng định — càng nhiều người thì càng nhiều cơ hội nhận nhầm, nên tỉ lệ nhận nhầm người lạ đo được của em sẽ xấu đi. Muốn biết con số thật thì phải mở rộng kho lên vài trăm người rồi đo lại."

### F1-08. "Trời tối thì có nhận được không?" ✅
> "Em có đo cụ thể cái này. Ở mức sáng còn 15% và có nhiễu, hệ thống nhận đúng khoảng 83% số lượt. Nhưng có một điều thú vị em phát hiện: khi tối **cộng thêm** ảnh bị nén mạnh thì tụt xuống còn 48% — và quan trọng là nó hỏng ở **khâu khác**. Trong 171 ảnh thì 79 ảnh hệ thống **không tìm thấy khuôn mặt nào cả** — tức hỏng ở bước tìm mặt chứ không phải bước nhận ra ai. Hai kiểu hỏng này cần hai cách chữa khác nhau: cái này phải thêm đèn hoặc giảm mức nén, không phải đổi model nhận dạng."

### F1-09. "Nếu camera hỏng hoặc mất điện giữa chừng?" ✅
> "Hệ thống có xử lý ba tình huống hạ tầng. Nếu không nhận được khung hình nào trong 10 giây thì camera bị đánh dấu là mất kết nối và hiện lên Dashboard, nhưng kết nối không bị đóng — camera gửi lại là chạy tiếp. Nếu mất kết nối database thì trạng thái đó cũng được đẩy lên Dashboard thay vì để hệ thống chết âm thầm. Và nếu model không nạp được thì server **dừng khởi động luôn** thay vì chạy ở trạng thái rỗng — thà không chạy còn hơn chạy sai."
>
> *Dẫn chứng: `FRAME_IDLE_TIMEOUT_SECONDS = 10.0` (`backend/app/routers/realtime_ws.py:49`), fail-fast model load (`docs/08-ExecutionPlan.md:100`).*

---

## F2 — CÂU HỎI KỸ THUẬT HỆ THỐNG

### F2-01. "Tại sao dùng pgvector mà không dùng FAISS hay Milvus?" ✅
> "Vì quy mô của đồ án là 150 đến 400 vector, brute-force là đủ — thêm một hệ vector database riêng là chi phí vận hành không đổi lấy được gì. Và có một điểm nữa: trên đường đi nóng, hệ thống của em **không** truy vấn database. Nó giữ toàn bộ embedding trong bộ nhớ qua một cache và chỉ nạp lại khi có người đăng ký mới hoặc bị xoá. pgvector đóng vai trò lưu trữ bền vững và cho phép truy vấn tương tự khi cần, chứ không nằm trên đường đi nóng. Nếu quy mô lên hàng chục nghìn người thì lúc đó mới cần đến chỉ mục xấp xỉ."
>
> *Dẫn chứng: `docs/00-Overview.md:78`, `EmbeddingCache` (`matching.py:127`).*

### F2-02. "Vì sao dùng WebSocket chứ không phải REST?" ✅
> "Hai lý do. Thứ nhất là luồng khung hình: camera gửi khoảng 22 khung mỗi giây, nếu mỗi khung là một request HTTP mới thì chi phí bắt tay là không chấp nhận được. Thứ hai là chiều ngược lại: Dashboard cần nhận sự kiện **ngay khi có**, mà REST thì client phải hỏi liên tục — hoặc trễ hoặc tốn. Em tách làm hai kênh: một kênh nhận khung hình từ camera, một kênh đẩy sự kiện xuống Dashboard."

### F2-03. "Xác thực WebSocket thế nào?" ⚠️
> "Qua query parameter `?token=`, dùng chung cơ chế giải mã JWT với REST. Lý do là trình duyệt không cho gửi header Bearer tiện lợi trên kết nối WebSocket. Em phải thừa nhận đây **không phải cách tốt nhất**: token nằm trong URL nên có thể lọt vào access log của reverse proxy hoặc lịch sử trình duyệt. Trong phạm vi đồ án chạy local thì em chấp nhận, nhưng cách đúng khi triển khai thật là dùng subprotocol header, hoặc phát một vé dùng một lần qua REST rồi mới mở WebSocket bằng vé đó."

### F2-04. "Direction IN/OUT xác định thế nào? Nếu camera bỏ sót một lượt?" ✅
> "Em suy ra bằng **đảo chiều so với sự kiện gần nhất** của chính người đó — lần trước IN thì lần này OUT. Trạng thái không được lưu, mà suy ra lúc chạy từ bản ghi mới nhất, nên chỉ có một nguồn sự thật duy nhất.
> Điểm yếu thì em biết và đã chuẩn bị: nếu camera bỏ sót một lượt thì **toàn bộ chuỗi sau đó lệch ngược vĩnh viễn** và hệ thống không tự phục hồi được. Đây là điểm yếu cố hữu của mô hình một camera một cổng. Em có ba lớp giảm thiểu: ba lớp chống nhiễu giảm tỉ lệ bỏ sót; chức năng **hiệu chỉnh thủ công** cho phép super admin sửa, bản ghi đó có đánh dấu nguồn MANUAL và ghi lại người thao tác để kiểm toán; và một API trạng thái hiện tại giúp phát hiện lệch sớm. Hướng khắc phục triệt để là hai camera tách luồng vào/ra."
>
> *Dẫn chứng: FR-16 (`docs/01-Requirement.md:165-167`), `log_access_event()` (`access_control.py:162-173`).*

### F2-05. "Ba lớp chống nhiễu cụ thể là gì, tại sao cần ba?" ✅
> "Ba lớp chống ba loại nhiễu khác nhau. Lớp một, n-frame: phải thấy cùng một danh tính ba khung hình liên tiếp mới tin — chống nhận nhầm tức thời do một khung hình xấu. Lớp hai, presence tracking: người đó phải rời khỏi khung hình ít nhất bốn giây thì lần xuất hiện sau mới tính là lượt mới — chống việc đứng nói chuyện trước camera bị ghi hàng trăm lần. Lớp ba, cooldown: hai bản ghi của cùng một người phải cách nhau ít nhất năm phút — chống trùng lặp ở mức bền vững.
> Điểm khác biệt quan trọng giữa lớp hai và lớp ba: lớp hai so với bộ nhớ trong RAM, mất khi khởi động lại server; lớp ba so với **bản ghi đã lưu trong database**, nên sống sót qua khởi động lại. Nếu chỉ có lớp hai thì khởi động lại server là mất tác dụng chống trùng."

### F2-06. "Cải tiến B1 gắn vào chỗ nào trong code chạy thật?" ✅
> "Ba chỗ. Một, `face_pipeline.py` giữ lại độ dài vector thô — trước đây bị vứt. Hai, `FrameAccumulator` trong `access_control.py` nay lưu cả embedding và tín hiệu chất lượng của từng khung hình trong chuỗi, thay vì chỉ đếm. Ba, trong `realtime_ws.py`, khi chuỗi được xác nhận thì hệ thống gọi hàm hợp nhất rồi so khớp lại bằng vector hợp nhất. Có một chi tiết an toàn: nếu vector hợp nhất lại rớt dưới ngưỡng thì **không ghi log** — thà bỏ sót còn hơn ghi sai danh tính.
> Và một điểm về phương pháp: script chạy bảng ablation gọi **thẳng hàm production** này, không cài lại một bản riêng cho báo cáo. Nên bảng số đo đúng đoạn code đang chạy."

### F2-07. "Xoá một người thì lịch sử ra vào của họ có mất không?" ✅
> "Không. Em dùng soft-delete: người dùng bị đánh dấu không hoạt động và embedding của họ bị vô hiệu hoá **trong cùng một giao dịch**, nên họ không còn được nhận diện nữa. Nhưng toàn bộ bản ghi ra vào trước đó giữ nguyên để tra cứu và thống kê. Bảng AccessLog là bảng chỉ-thêm, không sửa không xoá."

### F2-08. "Hệ thống có test không?" ⚠️
> "Có, nhưng ở mức khiêm tốn. Em có test cho ba lớp chống nhiễu và test cho hai cải tiến B1/B2 — riêng file test cho phần cải tiến có 16 test, kiểm các tính chất như vector kết quả phải là vector đơn vị, phải thoái lui về trung bình đều khi mọi trọng số bằng 0, phải xoá bộ đệm khi đổi danh tính, và các tính bất biến của chuẩn hoá cohort. Em chưa có test tích hợp đầu-cuối cho toàn bộ luồng WebSocket, và chưa có test cho phần frontend."
>
> *Dẫn chứng: `backend/tests/test_access_control.py`, `test_matching_improvements.py`.*

### F2-09. "Thời gian xử lý một khung hình phân bổ thế nào?" ✅
> "Tìm mặt tốn 22.4 mili giây, trích đặc trưng tốn 4.5 mili giây — đo trên RTX 3050. Tức bước tìm mặt chiếm khoảng 5 lần bước nhận dạng. Điều này có một hệ quả kiến trúc đáng nói: **chi phí mỗi khung hình gần như không đổi theo số người trong khung**, vì bước tìm mặt đắt tiền chỉ chạy một lần cho cả khung hình, thêm một người chỉ tốn thêm một lượt trích đặc trưng rẻ. Và nó giải thích một nghịch lý trong số liệu của em: model tìm mặt nhẹ hơn model nhận dạng hơn 10 lần về số tham số — 4.23 triệu so với 43.59 triệu — nhưng lại tốn nhiều phép tính hơn gấp đôi, vì nó phải quét cả khung hình 640×480 còn model kia chỉ xử lý ảnh mặt đã cắt 112×112."
>
> *Dẫn chứng: `data/eval/model_comparison.csv` (detect_ms, embed_ms), `docs/10-KienTrucMoHinh.md:153`.*

### F2-10. "Model chạy trên GPU hay CPU?" ✅
> "GPU — RTX 3050, qua onnxruntime với CUDA execution provider. Có một chi tiết kỹ thuật em phải xử lý: trên Windows, onnxruntime không tự tìm được thư viện CUDA và cuDNN mà torch mang theo, nên em phải đăng ký thêm đường dẫn thư viện của torch vào search path trước khi khởi tạo. Nếu không thì nó âm thầm rơi về CPU và FPS tụt xuống khoảng 1.5."
>
> *Dẫn chứng: `_register_cuda_dll_dirs()` (`face_pipeline.py:21`), FPS CPU 1.5 (`docs/08-ExecutionPlan.md:65`).*

### F2-11. "Vì sao chỉ enroll 5 ảnh, không phải 1 ảnh hay 20 ảnh?" ⚠️
> "Quy định của em là 5 đến 8 ảnh, tối thiểu 5 ảnh **qua được bước detect** thì mới tạo được người dùng. Lý do lấy nhiều hơn 1: hệ thống so khớp bằng similarity cao nhất trong các ảnh đăng ký, nên nhiều ảnh ở nhiều tư thế thì phủ được nhiều trường hợp hơn. Lý do không lấy quá nhiều: mỗi ảnh thêm là một vector phải so khớp mỗi khung hình, và trải nghiệm đăng ký dài quá thì người dùng ngại.
> Em phải thừa nhận là con số 5 em **chưa chạy thí nghiệm** để tối ưu — em chưa đo xem 3 ảnh hay 8 ảnh thì khác nhau bao nhiêu. Đó là một thí nghiệm rẻ mà em nên làm."

### F2-12. "Nếu hai người cùng đi vào một lúc?" ⚠️
> Xem **E-10**. Tóm tắt: hệ thống chỉ theo một khuôn mặt mỗi lượt (chọn theo det_score cao nhất), người còn lại không được ghi nhận ở lượt đó. Có bằng chứng cụ thể từ ca `Colin_Powell_0048`. Hướng khắc phục: matching cho tất cả khuôn mặt + theo vết đa khuôn mặt, chi phí thêm nhỏ vì bước detect vẫn chỉ chạy một lần.

---

## F3 — CÂU HỎI HỌC THUẬT

### F3-01. "Đóng góp mới của nhóm là gì?" ✅
> "Ba đóng góp, và em xin xếp theo mức độ em tự tin.
> Thứ nhất, **cải tiến B1** — hợp nhất embedding đa khung hình theo trọng số chất lượng. Nó có cơ sở kiến trúc rõ ràng: ArcFace ép vector lên siêu cầu đơn vị nên hướng mang danh tính còn độ dài mang chất lượng, mà bước chuẩn hoá của thư viện lại vứt đúng độ dài đó đi. Nó có bảng ablation với nhóm đối chứng đầy đủ, và nó đã vào code production chứ không phải bản thử nghiệm riêng.
> Thứ hai, **phần tự kiểm chứng kiến trúc** — em xác định cấu trúc model bằng ba phép đếm độc lập từ file ONNX thay vì tin tên file, và giải được nghịch lý tên gọi det_10g bằng cách truy ra khác biệt quy ước đo.
> Thứ ba, **phân tích hành vi** — em trả lời được model hỏng ở đâu và giải thích được bằng kiến trúc, ví dụ mặt nhỏ hại hơn nhoè vì bước resize về 112×112 vốn đã loại phần lớn tần số cao.
> Em xin nói rõ những gì **không phải** đóng góp của em: kiến trúc model, hàm loss, và con số accuracy của bản thân model — đó là công của các tác giả gốc."

### F3-02. "Sao không train lại model?" ✅
> "Ba lý do. Về nguyên tắc: thầy hướng dẫn của em nêu rõ là **không cần train lại model mới được coi là cải tiến** — cải tiến ở khâu tổng hợp và quyết định vẫn là đóng góp hợp lệ. Về thực tế: ArcFace w600k train trên 600 nghìn danh tính, em không có dữ liệu cỡ đó và cũng không có tài nguyên tính toán; train lại trên dữ liệu nhỏ hơn thì gần như chắc chắn ra model tệ hơn. Về giá trị học thuật: nếu em fine-tune trên 20 danh tính LFW thì kết quả chỉ nói lên là em overfit được 20 người đó, không nói lên điều gì có ích.
> Em nghĩ cải tiến ở khâu quyết định còn có một ưu điểm mà train lại không có: nó **áp dụng được cho bất kỳ model nào**. Nếu mai có model tốt hơn ArcFace thì cải tiến B1 của em vẫn dùng được nguyên, vì nó không phụ thuộc vào model cụ thể."

### F3-03. "So sánh của em có công bằng không?" ⚠️
> "Em kiểm soát được một số biến và **không** kiểm soát được một số biến, em xin nói rõ cả hai.
> Kiểm soát được: cùng tập dữ liệu, cùng máy, cùng script, mỗi lần chỉ đổi đúng một thành phần — điều này được bảo đảm bằng kiến trúc code chứ không bằng sự cẩn thận. Với cặp so sánh model nhận dạng thì backbone cùng bậc: AdaFace 43.62 triệu tham số, ArcFace 43.59 triệu. Mỗi model được hiệu chuẩn ngưỡng riêng vì thang similarity khác nhau — dùng chung ngưỡng mới là không công bằng. Và với cặp detector thì em **ép SCRFD cũng dùng cách căn chỉnh nghèo bằng bbox**, vì YOLO không có landmark; nếu để SCRFD dùng landmark thì chênh lệch đo được lẫn hai nguyên nhân.
> Không kiểm soát được — và đây là hạn chế lớn nhất: **tập huấn luyện**. ArcFace train trên 600 nghìn danh tính, AdaFace trên 85 nghìn. Nên em không kết luận được về hàm loss, chỉ kết luận được về hai cấu hình cụ thể đang có."

### F3-04. "Sao không dùng model mới hơn nữa? 2024, 2025 có gì rồi?" ⚠️
> "Em chọn AdaFace 2022 vì ba tiêu chí: nó mới hơn baseline, nó nằm đúng trên trục tiến hoá của hàm loss mà em muốn kể — từ triplet sang margin cố định sang margin thích ứng — và nó có checkpoint pretrained cùng backbone R50 tải được, nên so sánh chỉ khác đúng hàm loss.
> Em thừa nhận là em chưa khảo sát các công trình 2023 trở đi. Nhưng em xin nêu một điều em học được từ chính kết quả của mình: em đưa AdaFace 2022 vào và nó **không thắng** ArcFace 2019 — và nguyên nhân hợp lý nhất là chênh lệch tập huấn luyện gần 7 lần, chứ không phải chênh lệch hàm loss. Nghĩa là thêm một model mới hơn nữa cũng chưa chắc trả lời được câu hỏi 'model nào tốt hơn', nếu vẫn không kiểm soát được tập huấn luyện. Em nghĩ bài học đó có giá trị hơn là thêm một dòng vào bảng."

### F3-05. "Vì sao chọn đúng ba model đó để so, không phải model khác?" ✅
> Xem **D-04** đầy đủ. Tóm tắt nói ra miệng: *"Ba tiêu chí — phải có một mốc mới hơn baseline để trả lời câu 'mô hình cũ rồi'; ba mốc phải nằm trên một trục tiến hoá của hàm loss để kể được câu chuyện chứ không phải ba điểm rời; và phải cùng đầu vào 112×112 ra 512 chiều để thay được gần như một dòng, không phải sửa cả pipeline."*
> ⚠️ Nếu bị hỏi tại sao không phải MagFace / CosFace / RetinaFace: xem ranh giới trung thực ở **D-04.2** và **D-04.3** — repo **không** ghi lý do loại, phải nói rõ đó là suy luận thêm.

### F3-06. "Bảng ablation của em có nhóm đối chứng không?" ✅
> "Có, và em cho rằng đó là dòng quan trọng nhất trong bảng. Dòng đối chứng là 'gộp trung bình đều' — gộp cả chuỗi nhưng không dùng trọng số chất lượng. Không có dòng đó thì em sẽ nhận nhầm công của phép trung bình thành công của trọng số. Số liệu cho thấy điều đó rất rõ: ở điều kiện suy giảm nặng, chỉ riêng gộp đều đã kéo tỉ lệ bỏ sót từ 4.84% xuống 2.14% — hơn một nửa cái lợi. Trọng số chất lượng đóng góp phần còn lại, xuống 0.89%. Nếu em không có dòng đối chứng thì em đã báo cáo toàn bộ cái lợi là công của cải tiến, mà thực ra phần lớn là công của phép trung bình."

### F3-07. "Em có kiểm chứng giả thuyết mà cải tiến dựa vào không?" ✅
> "Có, và em cho rằng đó là phần đáng giá nhất. Cải tiến của em dựa trên giả thuyết mượn từ MagFace và AdaFace: độ dài của vector thô mang thông tin chất lượng ảnh. Nếu giả thuyết sai thì trọng số vô nghĩa.
> Em chọn phép kiểm này: **độ dài vector có dự báo được ảnh đó sẽ khớp tốt hay không**. Kết quả: tương quan +0.42 trên tập suy giảm nhưng chỉ +0.12 trên tập sạch. Giả thuyết được ủng hộ nhưng **có điều kiện** — tín hiệu chỉ tồn tại khi chất lượng thật sự dao động. Và điều này giải thích chính xác kết quả ở bảng ablation: trọng số chỉ giúp ở điều kiện khó, đúng nơi tín hiệu của nó tồn tại. Hai phần khớp nhau chứ không phải hai quan sát rời rạc."

### F3-08. "Kết quả của em so với số công bố của paper thì thế nào?" ❌
> "Em **không** so trực tiếp được, và em xin nói rõ vì sao. Paper ArcFace báo accuracy trên LFW theo giao thức chuẩn của LFW — 6000 cặp ảnh, bài toán xác minh một-một, có chia fold. Còn em làm bài toán nhận dạng một-nhiều trên 20 danh tính do em tự chia, theo cách chia riêng của em. Hai con số không cùng đơn vị nên đặt cạnh nhau là sai.
> Muốn so được thì em phải chạy đúng giao thức chuẩn của LFW. Em chưa làm, và em ghi nhận đó là một thiếu sót — vì đó chính là điểm mạnh mà em nêu ra khi chọn dùng dataset chuẩn."

### F3-09. "Nếu có thêm thời gian em làm gì?" ✅
> "Bốn việc, theo thứ tự giá trị. Một, bổ sung **CFP-FP và AgeDB-30** — hai bộ có sẵn nhãn tư thế và tuổi, thay được phần suy giảm tổng hợp của em bằng biến thiên thật, và cho phép đo độ trôi theo thời gian mà hiện em không đo được. Hai, mở rộng kho lên trên 100 danh tính để tỉ lệ nhận nhầm và cải tiến B2 có ý nghĩa. Ba, thay heuristic 'lấy mặt lớn nhất' bằng theo vết đa khuôn mặt. Bốn, thêm chống giả mạo. Nếu chỉ được chọn một thì em chọn việc thứ nhất, vì nó chạm vào hạn chế lớn nhất của em."

### F3-10. "Em đã đọc paper gốc chưa hay chỉ dùng thư viện?" ⚠️
> "Em có đọc và có trích dẫn — bảy tài liệu tham khảo trong chương kiến trúc, gồm SCRFD, ArcFace, MagFace, AdaFace, ResNet, SphereFace, CosFace. Nhưng em xin nói thẳng cách em làm việc: em **không** chỉ đọc rồi chép số. Với mỗi khẳng định về kiến trúc, em cố kiểm chứng lại từ chính file model đang chạy. Ví dụ giả thuyết SCRFD có ba stride ba nhánh — em load ONNX ra đếm, và phát hiện thêm một thứ **ngoài** giả thuyết là mỗi vị trí có 2 anchor. Hay con số FLOPs — em tính ra lệch 2.6 lần so với tên model rồi đi truy nguyên nhân.
> Chỗ em **không** kiểm chứng được thì em ghi rõ là lấy từ paper: ví dụ hai siêu tham số s bằng 64 và m bằng 0.5, em không train lại nên không đo được ảnh hưởng của chúng."

---

## F4 — CÂU HỎI KHÓ / BẪY

*Với nhóm này, phần **"cái bẫy nằm ở đâu"** quan trọng hơn câu trả lời — hiểu được bẫy thì tự trả lời đúng.*

### F4-01. "F1 của em 0.9975, gần như hoàn hảo. Vậy đồ án xong rồi phải không?" ⚠️
**Bẫy nằm ở đâu:** đây là bẫy khen. Nếu nhận lời khen thì lộ ra là **vẫn coi accuracy là kết quả cuối** — đúng cái mà GVHD đã bác bỏ. Nếu phủ nhận vụng về thì trông như thiếu tự tin.

> "Thưa thầy, con số đó em **không** coi là kết quả của đồ án. Nó là kết quả của model ArcFace mà nhóm tác giả InsightFace đã train — em chỉ ghép nó vào pipeline. Đây đúng là điều thầy hướng dẫn của em đã chỉ ra ngày 25/07, và nó đã đổi hẳn hướng đồ án của em. Với em, con số 0.9975 giờ là **công cụ đo**: nó cho biết phép đo của em quá dễ so với bài toán thật, và đó chính là lý do em phải tự sinh dữ liệu suy giảm để bảng ablation có dư địa nói lên điều gì. Cái em coi là kết quả của mình là bảng ablation, phần phân tích model hỏng ở đâu, và những chỗ em chứng minh được là mình **chưa** làm được."

### F4-02. "Cải tiến của em nâng F1 từ 0.9737 lên 0.9953. Có đáng gọi là đóng góp không, hay chỉ là nhiễu?" ⚠️
**Bẫy nằm ở đâu:** nếu chỉ nói "2.16 điểm phần trăm" thì đúng là nghe nhỏ và dễ bị coi là nhiễu. Bẫy là ở chỗ **đọc sai đơn vị** — phải đổi sang tỉ lệ lỗi, và phải nói được vì sao không phải nhiễu.

> "Em xin đọc con số đó theo cách khác. Tính theo **tỉ lệ bỏ sót** thì nó đi từ 4.84% xuống 0.89% — giảm hơn năm lần, chứ không phải cải thiện 2%. Với hệ thống cửa ra vào thì đó là khác biệt giữa cứ 20 lượt bị chặn nhầm 1 lần và cứ 110 lượt mới bị 1 lần.
> Về câu hỏi nhiễu: em có ba căn cứ cho rằng không phải nhiễu. Thứ nhất, độ lệch chuẩn giữa 20 danh tính cũng **giảm** từ 0.0394 xuống 0.0149 — nếu là nhiễu thì nó không có lý do gì để giảm cùng chiều. Thứ hai, ca tệ nhất được nâng từ 0.0932 lên 0.2534, đó là một khoảng cách lớn. Thứ ba, và em nghĩ đây là căn cứ mạnh nhất: hiệu ứng này **tăng đơn điệu theo mức suy giảm** — gần như bằng 0 trên ảnh sạch, âm nhẹ ở suy giảm vừa, dương rõ ở suy giảm nặng — và em có một phép đo độc lập giải thích đúng quy luật đó: tương quan giữa độ dài vector và điểm khớp là +0.42 ở tập suy giảm so với +0.12 ở tập sạch. Nhiễu ngẫu nhiên thì không tạo ra một quy luật khớp với một phép đo độc lập khác."

### F4-03. "Em nói ArcFace tốt hơn AdaFace. Nhưng AdaFace mới hơn 3 năm. Em có chắc không phải em cài sai?" ⚠️
**Bẫy nằm ở đâu:** bẫy kép. Nếu khẳng định "chắc chắn không sai" thì quá tự tin và không kiểm chứng được. Nếu lung lay thì mất cả kết luận. Và có một bẫy ngôn từ: câu hỏi nói "ArcFace tốt hơn AdaFace" — **không được nhận cách phát biểu đó**.

> "Thưa thầy, trước hết em xin sửa lại cách phát biểu: em **không** kết luận ArcFace tốt hơn AdaFace. Em kết luận là **cấu hình ArcFace-w600k đang có tốt hơn cấu hình AdaFace-MS1MV2 đang có** trên phép đo này. Đó là hai phát biểu khác nhau.
> Về khả năng cài sai: em đã lường trước đúng cái nguy cơ đó nên dựng chốt chặn **trước khi** chạy, không phải đi tìm lý do sau khi thấy số xấu. Cái bẫy cụ thể là hai mạng ăn thứ tự kênh màu ngược nhau — ArcFace ăn RGB, AdaFace ăn BGR — và em đã đo được rằng lỗi này không làm model sập nên rất dễ lọt. Chốt chặn của em đo cách biệt intra/inter cho từng model và dừng hẳn script nếu thấp bất thường. AdaFace ra 0.6538, xấp xỉ ArcFace 0.6659 — nếu sai kênh hoặc lệch template align thì con số đó đã tụt hẳn.
> Nguyên nhân còn lại hợp lý nhất là tập huấn luyện chênh gần 7 lần. Nhưng em không loại trừ được hết mọi khả năng — em chỉ loại được hai nguyên nhân rõ ràng nhất."

### F4-04. "Em chọn p bằng 4 vì nó cho kết quả tốt nhất trên tập test. Thế có phải là gian lận không?" ⚠️
**Bẫy nằm ở đâu:** đây là bẫy nặng nhất. Câu hỏi dùng từ "gian lận" để ép vào thế phòng thủ. Cách đúng: **không chống chế, thừa nhận thẳng vấn đề phương pháp**, rồi giải thích ràng buộc và cách đọc số cho đúng.

> "Thưa thầy, em không gọi là gian lận nhưng em thừa nhận đó là một **thiên vị siêu tham số** và nó làm con số của em lạc quan. Em chọn p trên chính các tập em dùng để báo cáo. Cách khắc phục đúng là tách một tập validation riêng, và em không làm được vì chỉ có 20 danh tính — chia thêm thì mọi con số mất ý nghĩa thống kê.
> Nên em phát biểu con số theo cách này: 2.16 điểm phần trăm là **giới hạn trên lạc quan**, không phải kỳ vọng khi triển khai. Em cũng cố giảm bớt bằng hai cách: chọn p theo tiêu chí trường hợp tệ nhất thay vì theo trung bình, và kiểm tra rằng đường cong theo p có dạng hợp lý về lý thuyết — tốt dần tới p bằng 4 rồi tụt lại ở 8 và 16, đúng như dự đoán là quá nhọn thì phép gộp thoái hoá thành chỉ lấy một frame. Nhưng cả hai cách đó **không thay thế được** một tập validation riêng."

### F4-05. "Cải tiến của em ở mức suy giảm vừa lại kém hơn phương án đơn giản. Vậy nó có ích ở đâu?" ⚠️
**Bẫy nằm ở đâu:** đây là câu hỏi đúng và khó. Nếu chối hoặc nói lảng thì hỏng. Nếu nhận mà không giải thích được thì cải tiến trông vô giá trị.

> "Thầy nói đúng, và em có nêu con số đó trong báo cáo chính chứ không giấu xuống phụ lục. Cách em đọc kết quả này là: cải tiến của em **không phải luôn tốt hơn** — nó **đổi một chút hiệu năng ở điều kiện dễ để lấy lại nhiều hơn ở điều kiện khó**. Cụ thể: ở suy giảm vừa nó kém hơn khoảng 0.7 điểm phần trăm, ở suy giảm nặng nó hơn khoảng 0.7 điểm phần trăm so với gộp đều — nhưng ở mức nặng thì nó còn nâng ca tệ nhất từ 0.2181 lên 0.2534, mà ca tệ nhất mới là thứ quyết định trải nghiệm người dùng.
> Với bài toán kiểm soát ra vào thì đánh đổi đó hợp lý, vì lỗi chỉ xảy ra ở điều kiện khó — ở điều kiện dễ thì cả hai phương án đều gần như không sai. Nhưng em phải nói rõ: nếu bài toán khác, ví dụ camera luôn trong phòng đủ sáng, thì **phương án đơn giản mới là lựa chọn đúng**, và cải tiến của em chỉ tốn thêm phức tạp."

### F4-06. "Em bảo FAR bằng 0. Sao có thể bằng 0 tuyệt đối được?" ⚠️
**Bẫy nằm ở đâu:** bẫy này kiểm tra xem có hiểu rằng **0 quan sát được ≠ 0 xác suất** hay không.

> "Nó bằng 0 **trên mẫu của em**, không phải bằng 0 về mặt xác suất. Mẫu của em là 64 ảnh của 50 người lạ so với kho 20 người — số phép so sánh đủ ít để 0 ca nhận nhầm là hoàn toàn bình thường, không có gì đặc biệt. Nói chính xác thì em chỉ có thể kết luận tỉ lệ nhận nhầm **nhỏ hơn một ngưỡng nào đó**, và với cỡ mẫu này thì ngưỡng đó còn khá lỏng.
> Em xin nói thêm là em **không** coi con số này là điểm mạnh. Nó là dấu hiệu kho người của em quá nhỏ. Và nó chính là lý do cải tiến B2 của em không chứng minh được giá trị: không còn ca nhận nhầm nào để nó loại."

### F4-07. "Em nói đã tự kiểm chứng kiến trúc. Nhưng em chỉ đếm số node — thế thì biết gì về cách nó hoạt động?" ⚠️
**Bẫy nằm ở đâu:** câu này tấn công vào việc **đếm node không đồng nghĩa với hiểu**. Đó là một phê bình đúng ở một mức nào đó, phải thừa nhận phần đúng rồi chỉ ra phần đếm node **đã** trả lời được.

> "Thầy nói đúng là đếm node không phải là hiểu cơ chế. Em xin phân biệt hai thứ. Phần đếm node trả lời câu hỏi **'nó là cái gì'** — và nó trả lời được những câu mà đọc paper không chắc chắn bằng: file này có đúng là IResNet-50 không, nó có bao nhiêu block, đầu ra có được chuẩn hoá sẵn không. Câu cuối cùng đó chính là thứ dẫn tới cải tiến của em, và nó là thứ **chỉ biết được bằng cách mở file ra xem** — paper không nói.
> Còn câu hỏi **'nó hoạt động thế nào'** thì em trả lời bằng phần khác: vì sao margin đặt trên góc chứ không trên cosine, vì sao stem là Conv 3×3 stride 1 thay vì 7×7 stride 2 — vì ở ảnh 112×112 đã cắt sát thì giảm độ phân giải sớm sẽ phá chi tiết trước khi mạng học được gì. Và em kiểm chứng phần hiểu đó bằng **dự đoán**: lý thuyết sample redistribution của SCRFD dự đoán nó sẽ bền hơn với mặt nhỏ, và phép đo của em xác nhận — 87% so với 38% ở điều kiện xấu. Em nghĩ dự đoán đúng trước khi đo mới là bằng chứng của việc hiểu."

### F4-08. "Em đo trên ảnh em tự làm hỏng. Thế có khác gì tự ra đề tự chấm không?" ⚠️
**Bẫy nằm ở đâu:** đây là phê bình mạnh nhất với toàn bộ phần thực nghiệm. Không được chống chế — phải thừa nhận và chỉ ra **cái mà cách làm này cho được mà dữ liệu thật không cho**.

> "Em thừa nhận đây là hạn chế thật, và em nêu nó trong quyển. Nhưng em xin nói hai điều.
> Thứ nhất, em không tự chọn mức suy giảm cho có lợi: mức suy giảm của mỗi ảnh được bốc theo một seed suy ra **từ tên file**, cố định, nên em không can thiệp được, và chạy lại bao nhiêu lần cũng ra đúng như vậy. Kho ảnh đăng ký thì **không bao giờ** bị suy giảm — chỉ ảnh probe bị, đúng như ngoài đời ảnh đăng ký được chụp có kiểm soát.
> Thứ hai, và đây là lý do em vẫn làm: cách này cho em một thứ mà dữ liệu thật không cho — em biết **chính xác biến nào thay đổi và thay đổi bao nhiêu**. Nhờ vậy em kết luận được 'model hỏng **vì** mặt nhỏ' chứ không chỉ 'model hỏng ở ảnh xấu'. Với dữ liệu thật thì mọi biến trộn lẫn, không tách được nguyên nhân.
> Nhưng em vẫn nói rõ: kết luận của em là về **xu hướng và thứ hạng**, không phải con số tuyệt đối cho một hiện trường cụ thể."

### F4-09. "Cosine similarity với khoảng cách Euclid khác nhau thế nào? Em dùng cái nào và vì sao?" ⚠️
**Bẫy nằm ở đâu:** câu này bẫy ở chỗ nhiều người sẽ trả lời "Euclid sai, phải dùng cosine" — mà **sai**. Sau khi normalize thì hai cái tương đương về xếp hạng. Trả lời "Euclid sai" là lộ ra học vẹt.

> "Em dùng tích vô hướng trên vector đã chuẩn hoá, tức chính là cosine. Nhưng em xin nói rõ một điểm: sau khi cả hai vector đã L2-normalize thì **khoảng cách Euclid và cosine cho cùng một thứ tự xếp hạng** — cụ thể `‖a − b‖² = 2 − 2cos θ`. Nên dùng Euclid **không sai**, nó chỉ tốn hơn một phép căn bậc hai mà không đổi kết quả nhận dạng.
> Cái đúng phải nói là: sau khi normalize thì **độ dài không còn mang thông tin phân biệt danh tính**, chỉ góc mang. Và cosine là cách rẻ nhất để lấy góc. Đó mới là lý do em chọn, không phải vì Euclid sai."

### F4-10. "Nếu em bỏ hết phần cải tiến đi thì hệ thống có chạy được không? Vậy cải tiến của em có cần thiết không?" ⚠️
**Bẫy nằm ở đâu:** bẫy đánh đồng **"chạy được"** với **"đủ tốt"**. Nếu nhận là "vẫn chạy được" mà không nói tiếp thì tự phủ nhận đóng góp.

> "Chạy được ạ — hệ thống chạy đầy đủ từ Giai đoạn 4, trước khi có cải tiến. Nhưng em nghĩ câu hỏi 'có chạy được không' và 'có đủ tốt không' là hai câu khác nhau. Ở điều kiện suy giảm nặng, bản không có cải tiến bỏ sót 4.84% số lượt, bản có cải tiến bỏ sót 0.89%. Với một cái cửa mà mỗi ngày vài trăm lượt qua thì đó là khác biệt giữa hàng chục lần bị chặn nhầm mỗi ngày và vài lần.
> Và em xin nói thêm về mặt học thuật: **chính vì hệ thống đã chạy được** nên phần cải tiến mới là đóng góp. Nếu đồ án của em dừng ở chỗ hệ thống chạy được thì đó là công việc kỹ thuật — đúng cái mà thầy hướng dẫn của em đã chỉ ra là chưa đủ."

### F4-11. "Em có biết `insightface` đã làm sẵn phần lớn việc cho em không?" ⚠️
**Bẫy nằm ở đâu:** câu này ép thừa nhận là đồ án chỉ là gọi thư viện. Không được chống chế, phải phân định rõ ranh giới.

> "Có ạ, và em xin phân định rõ. `insightface` làm cho em ba việc: chạy SCRFD, căn chỉnh bằng 5 điểm, và chạy ArcFace. Ba việc đó em **không** nhận là đóng góp của mình.
> Phần em làm nằm ở chỗ khác. Về hệ thống: toàn bộ ba lớp chống nhiễu, logic đảo chiều IN/OUT, kho embedding, phần realtime và dashboard — `insightface` không có gì trong đó. Về học thuật: cải tiến hợp nhất đa khung hình, và nó dựa đúng vào một thứ mà `insightface` **vứt đi** — độ dài vector thô. Chính vì `insightface` chỉ trả `normed_embedding` nên em phải mở file ONNX ra mới phát hiện được rằng đầu ra chưa chuẩn hoá và tín hiệu chất lượng đang bị mất. Đó là ví dụ cụ thể của việc dùng thư viện mà vẫn phải hiểu bên trong nó làm gì."

### F4-12. "Em bảo hệ thống hỏng theo hướng an toàn. Nhưng bảng so sánh model của em có dòng nhận sai danh tính khác 0. Giải thích?" ⚠️
**Bẫy nằm ở đâu:** đây là **mâu thuẫn thật trong tài liệu** (xem **E-18**). Nếu không biết trước thì rất khó đỡ.

> "Thầy chỉ đúng chỗ. Em xin phát biểu lại cho chính xác: với **đúng cấu hình mà hệ thống của em đang chạy** — ArcFace, SCRFD, căn chỉnh 5 điểm — thì ở cả ba mức điều kiện, tỉ lệ nhận nhầm người lạ và tỉ lệ nhận sai danh tính đều bằng 0. Các cấu hình **đối chứng** thì không: FaceNet ở điều kiện suy giảm nặng có 1.73% ca nhận sai danh tính, và cách căn chỉnh bằng bbox cũng bắt đầu xuất hiện ca nhận sai. Câu kết luận trong tài liệu của em viết quá rộng, em sẽ sửa lại phạm vi. Thực ra phiên bản chính xác **mạnh hơn**, vì nó cho thấy chính cấu hình em chọn là cấu hình an toàn nhất trong số các cấu hình em đã đo."

### F4-13. "Ngưỡng 0.35 của em có ý nghĩa vật lý gì? Sao không phải 0.5?" ⚠️
**Bẫy nằm ở đâu:** bẫy ở chỗ có người sẽ nghĩ 0.35 là một hằng số có ý nghĩa nội tại. Nó **không**.

> "Nó không có ý nghĩa vật lý nào cả, thưa thầy, và em nghĩ đó là điều quan trọng phải nói rõ. Nó là một điểm cắt trên thang similarity **riêng của model này**, chọn bằng thực nghiệm trên **phân bố điểm của bộ dữ liệu này**. Đổi model là thang đổi — AdaFace ngưỡng tối ưu là 0.37, FaceNet là 0.64. Đổi dữ liệu cũng đổi: chính ArcFace trên tập suy giảm nặng thì ngưỡng tối ưu tụt xuống 0.24.
> Con số 0.55 mà em dùng ban đầu là con số mặc định em lấy đại, không có căn cứ — đó cũng chính là điều thầy hướng dẫn phê. Bây giờ 0.35 có căn cứ, nhưng căn cứ đó gắn với bộ LFW. Triển khai thật thì phải hiệu chuẩn lại tại chỗ."

### F4-14. "Trong ba khối việc — hiểu kiến trúc, cải tiến, phân tích hành vi — khối nào em tự tin nhất và khối nào yếu nhất?" ⚠️
**Bẫy nằm ở đâu:** đây là câu hỏi kiểm tra **năng lực tự đánh giá**. Trả lời "cả ba đều tốt" là hỏng. Trả lời quá tự hạ cũng hỏng.

> "Em tự tin nhất ở **khối phân tích hành vi**, vì mỗi kết luận em rút ra đều gắn được với một cơ chế kiến trúc cụ thể và đều có số liệu — ví dụ mặt nhỏ hại hơn nhoè, và lý do là bước resize về 112×112 vốn đã loại phần lớn tần số cao nên làm nhoè thêm gần như không đổi gì.
> Em yếu nhất ở **khối cải tiến**, vì ba lý do em đã nêu: siêu tham số chọn trên chính tập báo cáo; chuỗi n-frame là mô phỏng chứ không phải frame video thật; và cải tiến thứ hai thì hoàn toàn không có tác dụng trên dữ liệu hiện có. Cải tiến của em có cơ sở lý thuyết vững và có số liệu, nhưng phạm vi mà số liệu đó chứng minh được thì hẹp hơn em muốn."

### F4-15. "Nếu thầy bảo em chạy lại toàn bộ số liệu ngay bây giờ, em chạy được không?" ✅ / ⚠️
**Bẫy nằm ở đâu:** kiểm tra **tính tái lập**. Nếu ấp úng thì mọi con số bị nghi ngờ.

> "Được ạ. Toàn bộ có 8 lệnh, em có ghi lại thành một danh sách trong tài liệu kết quả. Cách chia dữ liệu dùng seed cố định 42 và có file manifest ghi rõ từng ảnh thuộc tập nào, nên chạy lại ra đúng cùng cách chia. Mức suy giảm của mỗi ảnh bốc theo seed suy từ tên file nên cũng cố định. Mỗi script ghi kèm một file metadata có ngày giờ, cấu hình và kết quả chốt chặn tiền xử lý.
> Em xin nói trước một điểm: có **một** bảng mà file trên đĩa hiện không khớp với số trong tài liệu — bảng ablation ở mức suy giảm vừa, do một lần chạy sau với siêu tham số khác đã ghi đè. Các cột F1 thì khớp, chỉ hai cột similarity lệch. Em cần chạy lại một lệnh khoảng một phút để đồng bộ."
>
> ⚠️ **Việc phải làm trước buổi trình bày** — xem **E-17** và Phần H.

---

# PHẦN G — SLIDE ĐỀ XUẤT

16 slide. Cột cuối — *"slide này tồn tại để chứng minh điều gì"* — là cột quan trọng nhất: nếu không trả lời được thì bỏ slide đó đi.

Ký hiệu: 🔴 bắt buộc · 🟡 bỏ được nếu bản 20 phút quá giờ

---

### S-01 🔴 · Bìa
- Tên đề tài: Hệ thống điểm danh & kiểm soát ra vào bằng nhận dạng khuôn mặt
- Tên 3 thành viên *(⚠️ CHƯA ĐIỀN — `docs/11-DeXuatGapGVHD.md:4` vẫn để trống)*
- GVHD, đơn vị thực tập, ngày
- **Hình:** không cần
- **Tồn tại để:** định danh. Đừng để trống tên thành viên như bản đề xuất hiện tại.

### S-02 🔴 · Bố cục buổi nói
- 5 mục: bài toán & hệ thống → bước ngoặt học thuật → hiểu kiến trúc → cải tiến & ablation → phân tích hành vi & hạn chế
- Một dòng đặt ở cuối: *"Báo cáo có nêu cả các kết quả đi ngược kỳ vọng."*
- **Tồn tại để:** báo trước với thầy rằng đây là báo cáo trung thực. Dòng cuối đắt hơn cả bốn dòng trên.

### S-03 🔴 · Bài toán
- Thẻ từ cho mượn được · vân tay phải chạm · cả hai cần xếp hàng
- Khuôn mặt: không chạm, không cho mượn, camera đã có sẵn
- Phạm vi: 1 camera, 1 cổng, ghi sổ IN/OUT theo số lần
- **Hình:** không cần, hoặc một ảnh cửa có camera
- **Tồn tại để:** người chưa biết gì hiểu được đề tài trong 30 giây.

### S-04 🔴 · Kiến trúc hệ thống
- Sơ đồ 5 bước: Webcam → tìm mặt → căn chỉnh → 512 số → so khớp → 3 lớp lọc → ghi sổ
- Tech stack một dòng: FastAPI · React · PostgreSQL+pgvector · JWT/RBAC · WebSocket
- **Hình:** sơ đồ PlantUML trong `docs/00-Overview.md:28-68` (render lại)
- **Tồn tại để:** chứng minh đây là hệ thống hoàn chỉnh, không phải script demo.

### S-05 🔴 · BƯỚC NGOẶT 25/07 — *slide quan trọng nhất*
- Trích **nguyên văn** hai câu của GVHD, để trong khung, cỡ chữ lớn
- Một dòng diễn giải: *accuracy là công của tác giả ArcFace, không phải của nhóm*
- Bảng 2 cột: **bị hạ cấp** ↔ **được nâng cấp**
- **Hình:** không có hình — chỉ chữ, để câu trích nổi bật
- **Tồn tại để:** giải thích vì sao cả phần còn lại của buổi nói không xoay quanh accuracy. Nếu thiếu slide này thì mọi slide sau bị hiểu sai.

### S-06 🔴 · Tự mổ model — ba phép đếm độc lập
- Bảng 3 dòng: `Add` 24↔24 · `PReLU` 25↔25 · `Conv` 53↔53
- Đối chứng thứ tư: checkpoint AdaFace từ repo khác có `body.0`…`body.23`
- Một dòng: *xác định kiến trúc mà không cần tin tên file hay tin paper*
- **Hình:** `docs/diagrams/ArcFace_Architecture.png` (nhóm tự vẽ)
- **Nguồn số:** `docs/10-KienTrucMoHinh.md:107-119`
- **Tồn tại để:** chứng minh nhóm **tự kiểm chứng**, không chép số.

### S-07 🔴 · Nghịch lý "det_10g" — bài học quy ước đo
- 26.68 GFLOPs tự tính vs "10GF" trong tên model → lệch 2.6×
- Hai nguyên nhân: GMACs (÷2) + VGA 640×480 (×0.75)
- `26.68 × 0.5 × 0.75 = 10.006 GMACs` ✓
- Bài học in đậm: *so FLOPs giữa các paper phải thống nhất cả độ phân giải lẫn quy ước MAC/FLOP*
- **Hình:** `docs/diagrams/SCRFD_Architecture.png`
- **Tồn tại để:** chứng minh nhóm truy nguyên nhân khi số không khớp, thay vì chỉnh số cho khớp.

### S-08 🔴 · Phát hiện dẫn tới cải tiến
- Norm đầu ra ArcFace = **9.5840** ≠ 1 → graph **không** chuẩn hoá sẵn
- Norm trên mặt thật: **21.0–25.9**, đi cùng chiều `det_score`
- Một dòng: *hệ thống đang vứt bỏ một tín hiệu chất lượng miễn phí*
- **Tồn tại để:** nối khối "hiểu kiến trúc" sang khối "cải tiến" — cho thấy hai khối không rời rạc.

### S-09 🔴 · Cải tiến B1 — vấn đề và giải pháp
- Sơ đồ trước/sau: 3 frame → *(cũ)* dùng frame cuối, vứt 2 vector · *(mới)* gộp có trọng số
- Trọng số = `det_score × norm`, chuẩn hoá theo max, luỹ thừa p = 4
- **Chi phí tính toán thêm: 0**
- **Tồn tại để:** trình bày đóng góp chính, và cho thấy nó có cơ sở kiến trúc chứ không phải thử mò.

### S-10 🔴 · BẢNG ABLATION — *slide số liệu quan trọng nhất*
- Bảng 4 dòng ở điều kiện suy giảm nặng, cột: ngưỡng · F1 · ±std · FRR · intra_min
- **Tô đậm dòng "gộp đều"** và ghi chú: *nhóm đối chứng bắt buộc*
- Một dòng dưới bảng: FRR 4.84% → 2.14% → **0.89%**
- **Nguồn:** `data/eval/arcface_scrfd_landmark_mixed_hard/ablation.csv`
- **Tồn tại để:** chứng minh cải tiến có tác dụng **và** tách bạch được phần nào do gộp, phần nào do trọng số.

### S-11 🔴 · Ba điều bất lợi — *slide phải có*
- B1 **kém hơn** gộp đều ở suy giảm vừa (0.9929 vs 1.0000)
- B2 **không cải thiện gì** — z tối ưu = 0.00, thoái hoá về B1
- p = 4 chọn trên chính tập báo cáo → +2.16 pp là **giới hạn trên lạc quan**
- **Tồn tại để:** đây là slide biến điểm yếu thành điểm cộng về phương pháp. Đặt **ngay sau** S-10, không đẩy xuống cuối.

### S-12 🔴 · Kiểm chứng tiền đề của cải tiến
- Bảng tương quan: r(norm, similarity) = **+0.42** (suy giảm) vs **+0.12** (sạch)
- Một dòng: *tín hiệu chất lượng chỉ tồn tại khi chất lượng dao động — giải thích chính xác vì sao trọng số chỉ giúp ở điều kiện khó*
- **Hình:** `data/eval/figures/arcface_scrfd_landmark_mixed_hard_quality_signal.png`
- **Tồn tại để:** chứng minh hai phần của báo cáo khớp nhau, không phải hai quan sát rời rạc. Đây là slide "chất học thuật" nhất.

### S-13 🔴 · Model sập ở ĐÂU
- Bảng 5 điều kiện: điều kiện · n · recall · detect sót
- Hai kết luận in đậm: *mặt nhỏ hại hơn nhoè* · *hai kiểu hỏng phải tách bạch*
- **Hình:** `data/eval/figures/arcface_scrfd_landmark_distribution.png` hoặc `..._threshold.png`
- **Nguồn:** `data/eval/arcface_scrfd_landmark_mixed_hard/behavior_report.json`
- **Tồn tại để:** trả lời trực tiếp yêu cầu *"phân tích kĩ để thấy khả năng dự đoán"* của GVHD.

### S-14 🟡 · Mổ hai ca sai
- Ảnh `Colin_Powell_0048` — nhiều người, bbox tràn mép trái (x1 = −47), chọn nhầm chủ thể
- Ảnh `Michael_Schumacher_0008` — nhiễu nhãn LFW, model cho điểm thấp là **đúng**
- Một dòng: *2 ca sai / 868 ảnh, không ca nào là lỗi nhận dạng*
- **Hình:** hai ảnh thật, cắt từ `data/test/LFW018/` và `data/test/LFW007/`
- **Tồn tại để:** cho thấy nhóm **mở ảnh ra xem** chứ không chỉ đọc bảng số. Slide dễ gây ấn tượng nhất.

### S-15 🔴 · So sánh model — trục tiến hoá hàm loss
- Bảng 3 model × cột: năm · hàm loss · F1 · intra · **inter max** · cách biệt
- Tô đỏ ô `inter max = 0.7326` của FaceNet
- Bài học in đậm: *không đánh giá embedder bằng similarity cùng người — phải đọc cách biệt*
- Dòng riêng: **AdaFace 2022 không thắng ArcFace 2019** — nguyên nhân: chênh tập train ~7 lần, **không kết luận được về hàm loss**
- **Hình:** `data/eval/figures/model_comparison.png`
- **Tồn tại để:** trả lời câu "mô hình cũ rồi" + trình bày kết quả đi ngược kỳ vọng.

### S-16 🟡 · Align quan trọng hơn detector
- 10.47 pp (bỏ align 5 điểm) vs 0.96 pp (đổi hẳn detector)
- SCRFD 87.10% vs YOLO 38.25% ở điều kiện xấu — *lý thuyết kiến trúc dự đoán trước kết quả*
- **Hình:** `data/eval/figures/model_comparison_mixed_hard.png`
- **Tồn tại để:** một kết luận không hiển nhiên trước khi đo — loại kết luận mà chỉ thực nghiệm mới cho được.

### S-17 🔴 · Hạn chế
- LFW không đại diện camera cửa · suy giảm **tổng hợp** · ngưỡng phải hiệu chuẩn lại
- Gallery 20 người → FAR = 0 **lạc quan**, và đó là lý do B2 chưa chứng minh được
- Chuỗi n-frame là **mô phỏng**
- Không có **chống giả mạo** · không đo được độ trôi theo thời gian
- Heuristic "mặt lớn nhất" sai khi nhiều người
- **Tồn tại để:** đây là slide mà một hội đồng đánh giá cao nhất. Đừng rút gọn.

### S-18 🟡 · Nếu có thêm thời gian
- (1) CFP-FP / AgeDB-30 — thay suy giảm tổng hợp bằng biến thiên thật
- (2) Gallery 100+ danh tính → FAR và B2 có ý nghĩa
- (3) Theo vết đa khuôn mặt thay heuristic
- (4) Chống giả mạo
- **Tồn tại để:** cho thấy nhóm biết hạn chế của mình dẫn tới việc gì tiếp theo, không chỉ liệt kê cho đủ.

**Hình có sẵn dùng được ngay** *(đã render, `data/eval/figures/`)*: `arcface_scrfd_landmark_{distribution,roc,threshold,tsne}.png`, `arcface_scrfd_landmark_mixed_hard_{distribution,roc,threshold,tsne,quality_signal}.png`, `model_comparison.png`, `model_comparison_mixed_hard.png`.
**Sơ đồ tự vẽ** *(`docs/diagrams/`)*: `SCRFD_Architecture.png`, `ArcFace_Architecture.png` (+ file `.puml` nguồn).
⚠️ **Không có hình** cho: sơ đồ kiến trúc hệ thống tổng thể (chỉ có PlantUML dạng code fence trong `docs/00-Overview.md`, chưa render PNG).

---

# PHẦN H — CHECKLIST 24 GIỜ TRƯỚC BUỔI TRÌNH BÀY

## H.1 — Việc phải làm NGAY (có thể chặn buổi nói)

- [ ] **Chạy lại ablation mức `mixed` với p = 4** để file trên đĩa khớp tài liệu (xem **E-17**, ~1 phút):

```bash
conda run -n tttn python notebooks/07_ablation.py --tag arcface_scrfd_landmark_mixed
```

  Rồi mở `data/eval/arcface_scrfd_landmark_mixed/ablation.csv` đối chiếu hai cột `intra_mean` / `intra_min` với `docs/12-KetQuaThucNghiem.md:116`. Nếu vẫn lệch thì **sửa số trong tài liệu theo file**, không sửa ngược lại.

- [ ] **Sửa câu kết luận số 6** ở `docs/12-KetQuaThucNghiem.md:297` — thu hẹp phạm vi về đúng cấu hình ArcFace+SCRFD+landmark (xem **E-18**).

- [ ] **Điền tên 3 thành viên** vào `docs/11-DeXuatGapGVHD.md:4` và slide bìa.

- [ ] **Enroll chính mình qua UI** (5–8 ảnh webcam). Hiện DB chỉ có 20 user LFW, **không có người thật nào** → không demo live được. Đây là việc [BẠN LÀM] còn treo trong `docs/08-ExecutionPlan.md` mục A2.

- [ ] *(nên có)* Rủ **1–2 bạn trong nhóm** enroll — để demo cho thấy hệ thống **phân biệt được nhiều người**, không phải "ai cũng thành một người".

- [ ] **Quay video demo dự phòng.** ⚠️ Hiện **CHƯA CÓ** (`docs/08-ExecutionPlan.md`, Giai đoạn 7). Cách rẻ nhất: bật quay màn hình trong lúc chạy thử demo, là có luôn.

## H.2 — Chạy thử toàn bộ demo ít nhất MỘT lần

Thứ tự chính xác, đúng thứ tự sẽ mở trong buổi:

```bash
docker compose up -d
```

```bash
conda run -n tttn python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend
```

```bash
npm --prefix frontend run dev
```

- [ ] Backend khởi động **không lỗi** — model nạp được. Nếu model nạp fail thì server **dừng luôn** (fail-fast), sẽ thấy ngay.
- [ ] Kiểm tra log dòng `active providers` — phải có **`CUDAExecutionProvider`**. Nếu chỉ có CPU thì FPS tụt về ~1.5 và demo sẽ giật thảm hại.
- [ ] Đăng nhập được (`superadmin` / mật khẩu seed — **đổi trước khi demo trước hội đồng**).
- [ ] Enrollment tạo được user.
- [ ] Webcam nhận diện được — chạy `notebooks/01_webcam_pipeline_demo.py`.
- [ ] Sự kiện IN xuất hiện realtime trên Dashboard.
- [ ] Nhánh Unknown hoạt động (nhờ người chưa đăng ký đi qua).
- [ ] Trang lịch sử ra/vào hiển thị đúng.

⚠️ **Quyết định trước về cooldown.** Cooldown 5 phút sẽ chặn lần thứ hai của cùng một người. Nếu muốn demo cả IN và OUT liên tiếp thì hạ `cooldown_minutes` trong bảng `system_config` xuống trước — **và nói thẳng trong buổi là đã hạ để demo**, đừng để thầy tự phát hiện.

## H.3 — Kiểm tra môi trường vật lý

- [ ] **Ánh sáng phòng demo.** Số liệu của chính nhóm cho thấy thiếu sáng là kẻ thù: ở mức sáng 15% recall tụt còn 0.83, và tối + nén thì 79/171 ảnh **không tìm thấy mặt**. Nếu phòng tối thì mang thêm đèn.
- [ ] Webcam hoạt động, không bị app khác chiếm.
- [ ] Xác nhận **dùng máy nào để demo**. Nếu không phải laptop này (Ryzen 5 5600H + RTX 3050) thì mọi con số FPS không áp dụng — phải nói rõ (việc [BẠN LÀM] còn treo trong `docs/08-ExecutionPlan.md` mục B).
- [ ] Nếu có máy chiếu: thử độ phân giải trước, bảng số nhiều cột dễ bị vỡ.

## H.4 — In ra giấy

Nếu chỉ in được vài tờ, in theo thứ tự ưu tiên này:

1. **Phần A** của tài liệu này — bản đồ 1 trang. Đây là phao cứu sinh nếu mất mạch.
2. **Phần E** — danh sách chỗ dễ hụt. Đọc lại 30 phút trước khi vào.
3. `docs/11-DeXuatGapGVHD.md` (2 trang) — bản đề xuất đã trình GVHD, đưa được cho thầy cầm.
4. Hai sơ đồ tự vẽ: `docs/diagrams/SCRFD_Architecture.png`, `ArcFace_Architecture.png`.
5. Ba bảng số chính: ablation `mixed_hard` · `model_comparison.csv` · bảng `by_condition`.

## H.5 — Thứ tự mở cửa sổ trước khi bắt đầu

Sắp sẵn, **không mở giữa buổi**:

1. Slide (toàn màn hình, sẵn ở slide 1)
2. Trình duyệt tab 1: Dashboard **đã đăng nhập sẵn**
3. Trình duyệt tab 2: trang Lịch sử ra/vào
4. Terminal 1: backend đang chạy (thu nhỏ, chỉ để xem log khi cần)
5. Terminal 2: sẵn sàng gõ lệnh chạy demo webcam
6. Thư mục ảnh: `data/eval/figures/` mở sẵn Explorer, phòng khi cần chiếu hình gốc
7. Video demo dự phòng — mở sẵn ở trình phát, tạm dừng ở frame đầu

## H.6 — Ôn 30 phút cuối

- [ ] Đọc lại **Phần A.7** — câu chốt 30 giây, nói to một lần.
- [ ] Đọc lại **Phần E**, ưu tiên: E-01 (margin trên góc), E-03 (macro), E-05 (thiên vị siêu tham số), E-06 (FAR=0), E-10 (mặt lớn nhất), E-12 (FPS), E-13 (LFW).
- [ ] Đọc lại **F4** — 15 câu bẫy. Đây là phần dễ mất điểm nhất.
- [ ] Nhẩm thuộc 6 con số ở **Phần A.5** và 4 điều thừa nhận ở **A.6**.

## H.7 — Ba nguyên tắc khi nói

1. **Không bao giờ bịa số.** Nếu không nhớ, nói: *"Con số cụ thể em phải mở file kiểm tra lại, nhưng thứ tự độ lớn là..."*
2. **Nêu hạn chế trước khi bị hỏi.** Mọi kết quả bất lợi đều đã có chỗ trong kịch bản chính — nói ra chủ động thì nó là điểm cộng về phương pháp, bị hỏi mới nói thì nó là điểm trừ.
3. **Không nhận công không phải của mình.** Accuracy của model là công của tác giả ArcFace. Nói rõ điều đó ngay từ đầu là cách nhanh nhất để thầy tin phần còn lại.

---

# PHỤ LỤC Z — MÂU THUẪN DỮ LIỆU & CHỖ THIẾU SỐ

*Kết quả rà toàn bộ repo ngày 31/07/2026. Đây là danh sách để sửa, không phải để mang đi nói — nhưng phải **biết** trước khi vào phòng.*

## Z.1 — Mâu thuẫn giữa tài liệu và file dữ liệu

| # | Chỗ mâu thuẫn | Tài liệu ghi | File thật ghi | Xử lý |
|---|---|---|---|---|
| Z1 | Ablation mức `mixed`, dòng `b1_quality` | intra **0.7331** / intra_min **0.2612** (`docs/12:116`) | intra **0.7268** / intra_min **0.1024** | File trên đĩa là lần chạy **p = 8** (09:07:43) ghi đè lần p = 4. Cột F1/FRR **khớp** → kết luận không đổi. **Chạy lại** (xem H.1) |
| Z2 | Kết luận 6: *"mọi cấu hình… FAR = 0 và misid = 0"* (`docs/12:297`) | FAR = 0, misid = 0 ở **mọi** cấu hình | `model_comparison_mixed_hard.csv`: arcface+bbox far **0.0067** misid **0.0004** · adaface misid **0.0006** · facenet far **0.0067** misid **0.0173** | **Thu hẹp phạm vi** về đúng cấu hình ArcFace+SCRFD+landmark. Xem **E-18** |
| Z3 | Số test cho B2 | *"có 6 test"* (`docs/12:136`) | 5 test cho `cohort_normalize`; tổng file 16 test | Sửa thành "có test đơn vị" hoặc ghi đúng số |
| Z4 | Mô tả điều kiện `small28` | *"mặt thu về 28 px"* (`docs/12:174`) | `downscale(target_width=28)` thu **toàn ảnh** về 28 px; mặt còn nhỏ hơn | Sửa cách diễn đạt. Xem **E-19** |
| Z5 | `n_detect_missed` mixed_hard | Doc nói 102 ca detect trượt | `behavior_report.json`: `n_detect_missed = 112`, nhưng `error_breakdown.DETECT_TRUOT = 102` | Không mâu thuẫn — 112 gồm cả ảnh người lạ, 102 là trong 804 ảnh test. Nên chú thích rõ |
| Z6 | Tech stack ở `docs/00-Overview.md:75` | *"ArcFace vs FaceNet (so sánh)"* | Đã thêm AdaFace 2022 từ 25/07 | Tài liệu 00 chưa cập nhật sau bước ngoặt — không nói tới trong buổi trình bày |
| Z7 | FaceNet trong inventory | `models/README.md` §4: *"KHÔNG có file checkpoint nào trong `models/`"* | FaceNet **đã chạy** và có kết quả trong bảng so sánh (tải qua cache của `facenet-pytorch`) | Không phải lỗi — chỉ là README chưa cập nhật. Nếu bị hỏi "file model đâu" thì giải thích cơ chế cache |

## Z.2 — Lịch sử con số FPS (đã giải quyết, ghi lại để không nói sai)

| Con số | Đo cái gì | Có nói được không |
|---|---|---|
| 18.2 FPS | Lần đo 24/07, trung bình **gồm** frame nạp model (8.9 s) | Chỉ nói kèm giải thích |
| 35–36 FPS | Giá trị **tức thời tốt nhất** — con số từng báo GVHD 25/07 | Chỉ nói là "đỉnh", không nói là trung bình |
| **22.4 FPS** | Trung bình **steady-state** (bỏ 5 frame warm-up, 213 frame) | ✅ **Đây là con số phải nói** |
| 25.6 FPS | Trung vị steady-state | Nói kèm được |
| 11.0 FPS | Toàn phiên kể cả warm-up | Chỉ nói khi bị vặn về việc bỏ warm-up |

Xem **E-12** để biết cách nói đầy đủ.

## Z.3 — Chỗ CHƯA CÓ SỐ trong repo

| # | Thiếu gì | Muốn có phải làm gì |
|---|---|---|
| ⚠️1 | Bảng quét siêu tham số p (`docs/12` §3.5) — chỉ in ra màn hình, **không lưu file** | `conda run -n tttn python notebooks/07_ablation.py --tag arcface_scrfd_landmark_mixed_hard --power-sweep` |
| ⚠️2 | **Video demo dự phòng** | Quay màn hình lúc chạy `notebooks/01_webcam_pipeline_demo.py` |
| ⚠️3 | **Chạy end-to-end liên tục ≥ 30 phút** (Giai đoạn 7) | Chưa làm — cũng là chỗ để tinh chỉnh `T_absence` bằng thực nghiệm |
| ⚠️4 | **Không có người thật nào trong DB** — chỉ 20 user LFW | Enroll qua UI, xem H.1 |
| ⚠️5 | FPS với **nhiều người** trong khung hình | Chạy lại script đo với 2–3 người trước camera |
| ⚠️6 | Hiệu quả B1 trên **chuỗi frame video thật** (hiện chỉ có chuỗi mô phỏng) | Thu một tập video ngắn nhiều người rồi chạy lại ablation |
| ⚠️7 | Ảnh hưởng của **số ảnh enrollment** (3 vs 5 vs 8) | Chưa có thí nghiệm — thí nghiệm rẻ, nên làm |
| ⚠️8 | FaceNet với **template align gốc** của nó | Chưa chạy đối chứng — xem **E-20** |
| ⚠️9 | Đo trên **CFP-FP / AgeDB-30** (điều kiện thật thay suy giảm tổng hợp) | Chưa tải, chưa chạy |
| ⚠️10 | **Độ trôi theo thời gian** (cùng người, ảnh cách nhau nhiều tháng) | LFW không có nhãn thời gian → cần bộ khác |
| ⚠️11 | **Khẩu trang / kính / tư thế nghiêng nhiều** | LFW đa số chính diện → không đo được |
| ⚠️12 | Kích thước **khuôn mặt thật** (px) sau khi thu nhỏ | Cần nhân bbox trung bình với hệ số thu nhỏ |
| ⚠️13 | So sánh với **số công bố** theo giao thức chuẩn LFW | Chưa chạy giao thức 6000 cặp — xem **F3-08** |
| ⚠️14 | Sơ đồ kiến trúc **hệ thống tổng thể** dạng PNG | Chỉ có PlantUML trong code fence `docs/00-Overview.md:28-68`, chưa render |
| ⚠️15 | Ảnh hưởng của việc script đo dùng **diện tích lớn nhất** còn hệ thống dùng **det_score cao nhất** | Chưa đo — xem **E-10** |

## Z.4 — Số ĐÃ kiểm chứng lại được từ file gốc trong lần rà này

Những con số dưới đây đã được tính lại trực tiếp từ dữ liệu thô và **khớp** với tài liệu — nói ra miệng an toàn:

- Phân bố tập test: Colin Powell **190 ảnh = 23.63%**, top 3 = **50.62%**, min 10 (Winona Ryder), mean **40.2** — tính từ `data/dataset_manifest.json`
- FPS steady-state: **22.4** trung bình / **25.6** trung vị / **35.6** đỉnh / frame đầu **8909.4 ms** / **90.1%** ≥ 15 FPS — tính lại từ 218 dòng của `data/logs/fps_bcdk2.txt`
- Toàn bộ `model_comparison.csv` và `model_comparison_mixed_hard.csv` khớp với `docs/12` §5.1 và §5.3
- Ablation `clean` và `mixed_hard` khớp hoàn toàn với `docs/12` §3.3(a) và §3.3(c)
- `metrics_summary.json` khớp với `docs/12` §2 (AUC 0.999236, EER 0.0024, plateau [0.23, 0.47], F1 0.9975 ±0.0104)
- `behavior_report.json` khớp với `docs/12` §4.1 và §4.2 (bảng 5 điều kiện + 4 hệ số tương quan)
- `error_gallery.csv` khớp với `docs/12` §4.3 (2 ca sai, điểm 0.1918 và 0.1955)
- Ngưỡng 0.35 đã thực sự nằm trong `db/init/001_schema.sql:165`; `QUALITY_POWER = 4.0` tại `matching.py:42`

**Số bổ sung tìm được trong file nhưng KHÔNG có trong tài liệu** — nên biết vì có thể bị hỏi:

- `overlap_impostor_ratio = 0.328884` — 32.89% cặp khác người nằm trong vùng chồng lấn (xem **E-14**)
- `macro_f1_at_threshold = 0.7927` — F1 trên tập suy giảm nặng tại **ngưỡng vận hành 0.35** (xem **E-21**)
- Thời gian suy luận: detect **22.366 ms** / embed **4.479 ms** (`model_comparison.csv`)
- Dataset gốc: **5749** danh tính LFW; **233** ảnh bị loại khi lọc; **26** danh tính ứng viên bị bỏ vì sau lọc còn < 15 ảnh

---

*Hết. Tài liệu này dựa hoàn toàn vào nội dung repo tại thời điểm 31/07/2026. Mọi con số đều truy ngược được về file nguồn ghi kèm; chỗ nào không có số đều được đánh dấu ⚠️ thay vì ước lượng.*
