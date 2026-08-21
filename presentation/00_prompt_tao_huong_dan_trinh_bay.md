# PROMPT — TẠO HƯỚNG DẪN TRÌNH BÀY (dán nguyên khối bên dưới vào một session Claude Code mới, mở tại `C:\Programming\TTTN`)

> File này KHÔNG phải hướng dẫn trình bày. Nó là **prompt** để sinh ra hướng dẫn đó.
> Cách dùng: mở session mới trong repo → dán toàn bộ phần trong khung `---` bên dưới → chạy.

---

## PROMPT (copy từ đây)

Bạn là người hướng dẫn tôi chuẩn bị một buổi trình bày về đồ án tốt nghiệp của tôi. Hãy đọc repo trước, rồi viết ra một tài liệu hướng dẫn duy nhất.

### 0. Bối cảnh buổi trình bày

- Người nghe chính: **một thầy CHƯA từng biết gì về đề tài này** — không phải GVHD hiện tại, không dự các buổi trước, không đọc báo cáo nào. Phải giới thiệu **từ số 0**: đề tài là gì, giải quyết vấn đề gì, làm tới đâu, đóng góp học thuật là gì.
- Người nghe phụ: **2 bạn cùng nhóm** (biết code nhưng không nắm phần AI/thực nghiệm) và **người không chuyên kỹ thuật** (có thể ngồi nghe). Mọi khái niệm phải có bản giải thích không cần nền tảng.
- Người trình bày là **tôi** — tôi nắm phần hệ thống, nhưng **CÓ NHIỀU CHỖ TRONG CHÍNH ĐỒ ÁN MÌNH TÔI CHƯA HIỂU RÕ**. Đây là yêu cầu quan trọng nhất: tài liệu phải chủ động phát hiện và lấp những chỗ đó, chứ không giả định tôi đã hiểu.
- Ngôn ngữ đầu ra: **tiếng Việt**. Thuật ngữ tiếng Anh giữ nguyên nhưng lần đầu xuất hiện phải kèm giải thích một câu.

### 1. Đọc các nguồn sau trước khi viết (bắt buộc, đọc đủ, không đoán)

| Nguồn | Lấy gì |
|---|---|
| `docs/00-Overview.md` | Kiến trúc tổng thể, tech stack, 9 quyết định lớn, roadmap 7 giai đoạn |
| `docs/01-Requirement.md` | Mục tiêu, FR/NFR, Business Rules, Acceptance Criteria |
| `docs/08-ExecutionPlan.md` | Đã làm tới đâu, số liệu FPS, còn lại gì |
| `docs/09-DinhHuongGVHD.md` | **Bước ngoặt 25/07/2026** — GVHD đổi định hướng sang học thuật; giải thích vì sao accuracy bị hạ cấp |
| `docs/10-KienTrucMoHinh.md` | Kiến trúc SCRFD & ArcFace/IResNet-50, số liệu tự đo từ ONNX |
| `docs/11-DeXuatGapGVHD.md` | Bản đề xuất 2 trang đã trình GVHD |
| `docs/12-KetQuaThucNghiem.md` | **Toàn bộ kết quả thực nghiệm** — ngưỡng 0.35, ablation B1/B2, phân tích hành vi, so sánh model |
| `presentation/01_kich_ban_nhom.md`, `presentation/02_kich_ban_gvhd.md` | Kịch bản cũ (24/07) — tham khảo cách diễn đạt, nhưng **đã lỗi thời**, viết mới |
| `models/README.md` | Inventory model, bẫy BGR/RGB |
| `backend/app/services/matching.py`, `access_control.py`, `face_pipeline.py` | Cải tiến B1/B2 nằm ở đâu trong code production |
| `notebooks/02..09_*.py`, `eval_common.py`, `degradations.py` | Các script sinh ra số liệu |

### 2. Quy tắc về số liệu (nghiêm ngặt — vi phạm là hỏng buổi trình bày)

1. **Chỉ dùng số có trong repo.** Mỗi con số trong tài liệu phải kèm nguồn dạng `file:dòng` hoặc tên file dữ liệu.
2. **Tuyệt đối không làm tròn cho đẹp, không suy diễn, không lấy số từ paper gốc rồi trình bày như số của nhóm.**
3. Nếu một chỗ **không có số trong repo**, ghi thẳng `⚠️ CHƯA CÓ SỐ — muốn có phải chạy <lệnh cụ thể>`. Không được lấp bằng ước lượng.
4. Nếu phát hiện **hai chỗ trong repo mâu thuẫn nhau** (ví dụ FPS 18.2 vs 22.4 vs 35.6), phải nêu rõ mâu thuẫn, chỉ ra con số nào là con số đúng để nói ra miệng, và giải thích cách nói sao cho không bị bắt bẻ.

### 3. Cấu trúc tài liệu cần viết

Ghi ra file `presentation/04_huong_dan_trinh_bay_tu_dau.md`, gồm đúng các phần sau:

**Phần A — Bản đồ 1 trang.** Toàn bộ đồ án gói trong 1 trang: vấn đề → giải pháp → hệ thống → bước ngoặt học thuật → đóng góp của nhóm → kết quả. Đọc phần này xong là nắm được bộ khung, các phần sau chỉ là đào sâu.

**Phần B — Kịch bản nói, 3 phiên bản độ dài.**
- B1: bản **5 phút** (nếu thầy chỉ có ít thời gian) — nói gì, bỏ gì.
- B2: bản **20 phút** (mặc định) — có mốc thời gian từng mục, ghi rõ *câu mở đầu nên nói nguyên văn* cho mỗi mục.
- B3: bản **40 phút + demo** — thêm phần đào sâu và checklist demo (chạy lệnh gì, mở màn hình nào, thứ tự ra sao, phương án dự phòng nếu demo lỗi).

Mỗi mục trong kịch bản đánh dấu độ ưu tiên: 🔴 bắt buộc nói / 🟡 nói nếu còn giờ / ⚪ chỉ nói khi được hỏi.

**Phần C — Từ điển khái niệm 3 tầng.** Với MỌI khái niệm buộc phải dùng trong buổi trình bày, viết 3 mức:
- **Tầng 1 (người không chuyên):** một câu đời thường, có ví dụ/hình so sánh, KHÔNG chứa thuật ngữ.
- **Tầng 2 (bạn cùng nhóm biết code):** cơ chế hoạt động, dữ liệu vào/ra, nằm ở file nào trong repo.
- **Tầng 3 (thầy):** chính xác về mặt kỹ thuật — công thức, kiến trúc, tên paper, năm.

Danh sách khái niệm tối thiểu phải có (bổ sung thêm nếu đọc repo thấy thiếu):
embedding · vector 512 chiều · cosine similarity · siêu cầu đơn vị (unit hypersphere) · vì sao margin đặt trên GÓC (ArcFace) · face detection vs face recognition (khác nhau chỗ nào) · 5 landmark & similarity transform (align) · SCRFD sample redistribution & computation redistribution · IResNet-50 · gallery / probe · enrollment · threshold · FAR / FRR / precision / recall / F1 · macro-average vs micro-average (và vì sao đồ án bắt buộc dùng macro) · ROC & AUC · EER · intra-class vs inter-class · ablation study · t-SNE · norm của embedding thô và vì sao nó mang thông tin chất lượng ảnh · T-norm / cohort normalization · triplet loss vs additive angular margin vs adaptive margin · n-frame guard / presence tracking / cooldown · pgvector · JWT/RBAC · WebSocket · FPS.

**Phần D — Ba câu chuyện phải kể được trôi chảy.** Đây là phần "chất học thuật" của buổi trình bày. Mỗi câu chuyện viết theo mạch: *tình huống → nhóm phát hiện gì → làm gì → số liệu chứng minh → bài học rút ra*:
1. **Bước ngoặt 25/07:** GVHD nói "hai mô hình này cũ rồi" → nhóm hiểu lại đề bài như thế nào → accuracy từ *kết quả* thành *công cụ đo*.
2. **Cải tiến B1 (hợp nhất embedding đa frame theo chất lượng):** guard n-frame cũ vứt bỏ 2/3 thông tin → phát hiện norm embedding thô mang tín hiệu chất lượng → bảng ablation → **và phải kể cả phần bất lợi**: B1 có trọng số *kém hơn* gộp đều ở điều kiện suy giảm vừa, B2 không cải thiện gì trên tập hiện có.
3. **Kết quả đi ngược kỳ vọng:** AdaFace 2022 KHÔNG thắng ArcFace 2019 → nhóm loại trừ nguyên nhân nào, kết luận nguyên nhân nào, và vì sao *không* được kết luận "ArcFace loss tốt hơn AdaFace loss".

**Phần E — CHỖ TÔI CHƯA NẮM (phần quan trọng nhất).** Rà toàn bộ repo và liệt kê những điểm mà một người trình bày **rất dễ không giải thích nổi nếu bị hỏi ngược**. Với mỗi điểm, viết theo mẫu:

```
### E-xx. <Tên điểm> — Mức rủi ro: cao / trung bình / thấp
- Nó là gì (giải thích đủ để tôi hiểu thật, không phải học vẹt):
- Vì sao đây là chỗ dễ hụt:
- Nếu bị hỏi thì trả lời thế nào (câu trả lời mẫu, 3–5 câu):
- Nếu bị truy tiếp một tầng nữa:
- Ranh giới trung thực — chỗ nào phải nói thẳng "em chưa kiểm chứng được":
```

Bắt buộc phải bao gồm ít nhất các điểm sau (tự bổ sung nếu tìm thấy thêm):
- Vì sao margin đặt trên **góc** chứ không phải khoảng cách Euclid, và vì sao điều đó khiến code dùng dot product trên vector đã normalize.
- Quy ước FLOPs vs GMACs — nghịch lý tên `det_10g` (26.68 GFLOPs tự đo vs "10GF").
- Vì sao **macro-average** là bắt buộc với tập test lệch (một người chiếm 23.6%).
- Vì sao chọn ngưỡng ở **giữa dải** [0.23, 0.47] thay vì lấy `max()` của F1.
- Siêu tham số `p = 4` chọn trên chính tập báo cáo → **thiên vị siêu tham số**; vì sao +2.16 pp phải đọc là "giới hạn trên lạc quan".
- Vì sao **FAR = 0.0000** không phải là điều đáng khoe mà là dấu hiệu gallery quá nhỏ (20 danh tính).
- Suy giảm **tổng hợp** khác suy giảm thật ở chỗ nào (blur Gauss ≠ nhoè chuyển động…).
- Chuỗi n-frame trong thực nghiệm là **mô phỏng** ghép từ 3 ảnh khác nhau, không phải 3 frame liên tiếp.
- Bẫy **BGR/RGB** giữa ArcFace và AdaFace, và vì sao lỗi này không lộ ra nếu không có chốt chặn.
- Heuristic **"lấy mặt lớn nhất / det_score cao nhất"** sai khi khung hình nhiều người (ca `Colin_Powell_0048`).
- Hệ thống **không có anti-spoofing** — ảnh in / màn hình điện thoại vẫn qua được.
- Mâu thuẫn/lịch sử con số **FPS** (18.2 / 22.4 / 35.6) — nói con số nào và nói thế nào.
- Vì sao dùng **LFW** thay vì tự chụp dữ liệu, và hệ quả của lựa chọn đó lên mọi kết luận.

**Phần F — Ngân hàng câu hỏi.** Chia 4 nhóm, mỗi câu có câu trả lời mẫu ngắn (3–6 câu) + số liệu/đường dẫn file để dẫn chứng:
- F1: câu hỏi của **người không chuyên** ("nó có nhận nhầm không?", "đeo khẩu trang thì sao?", "khác gì FaceID iPhone?", "có xâm phạm riêng tư không?").
- F2: câu hỏi **kỹ thuật hệ thống** (DB, API, realtime, bảo mật, xử lý lỗi hạ tầng, tại sao pgvector).
- F3: câu hỏi **học thuật** (đóng góp mới là gì, sao không train lại model, so sánh có công bằng không, sao không dùng model mới hơn nữa).
- F4: **câu hỏi khó / bẫy** — những câu mà nếu trả lời sai thì lộ ra là chưa hiểu. Với nhóm này, ghi rõ *cái bẫy nằm ở đâu*.

Với mỗi câu, gắn nhãn: ✅ trả lời được bằng dữ liệu đã có / ⚠️ trả lời được nhưng phải kèm hạn chế / ❌ chưa trả lời được — và nếu ❌ thì ghi câu nói trung thực nên dùng thay vì bịa.

**Phần G — Slide đề xuất.** Danh sách 12–18 slide: tiêu đề, 3–5 bullet, hình/bảng nào lấy từ đâu (`data/eval/figures/*.png`, `docs/diagrams/*.puml`), và một câu "slide này tồn tại để chứng minh điều gì". Không viết code sinh pptx, chỉ đặc tả nội dung.

**Phần H — Checklist 24 giờ trước buổi trình bày.** Việc cần làm, lệnh cần chạy trước để chắc demo không lỗi, file cần in ra giấy, thứ tự mở cửa sổ.

### 4. Yêu cầu về cách viết

- Viết cho người **sẽ nói ra miệng**, không phải cho người đọc thầm: câu ngắn, ưu tiên câu mẫu nói nguyên văn hơn là gạch đầu dòng trừu tượng.
- Mỗi khi nêu một con số quan trọng, viết luôn **cách diễn giải bằng lời** cho người không chuyên ngay bên cạnh.
- **Trung thực hơn là ấn tượng.** Mọi kết quả bất lợi (B2 vô tác dụng, AdaFace thua, thiên vị siêu tham số, gallery nhỏ) đều phải nằm trong kịch bản chính, không giấu xuống phần phụ lục. Chỉ dẫn rõ *cách nói* để phần bất lợi trở thành điểm cộng về phương pháp.
- Không dùng lời khen đồ án, không marketing, không tính từ cảm thán.
- Độ dài tự quyết theo nội dung, nhưng Phần E và Phần F là hai phần được phép dài nhất.

### 5. Trước khi viết file, hỏi tôi nếu (và chỉ nếu) có điều thực sự chặn

Nếu mọi thứ đã rõ từ repo thì viết luôn, không hỏi. Sau khi viết xong, báo cáo ngắn gọn: đã tạo file gì, **những chỗ nào trong repo bị thiếu số liệu**, và **những mâu thuẫn dữ liệu nào đã phát hiện**.

## (hết prompt)
