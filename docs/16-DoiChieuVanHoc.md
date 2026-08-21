# ĐỐI CHIẾU VỚI TÀI LIỆU LIÊN QUAN — chuẩn bị cho bài báo (Giai đoạn 7, `docs/13` §4)

**Ngày viết:** 2026-08-01. **Mục đích:** neo các phát hiện ở 6C/6D (`docs/14`, `docs/15`) vào
literature đã công bố — vừa để viết mục "Related Work" của bài báo, vừa để tự kiểm tra xem có
phát hiện nào của nhóm thật ra đã có người làm trước (tránh bị reviewer bắt lỗi "không mới").
Đây KHÔNG phải khảo sát đầy đủ — chỉ đủ để định vị 3 luận điểm chính trước khi viết.

---

## 1. GDC thay GAP (E1 vs E2) — TRÙNG với thiết kế MobileFaceNet, nhưng nhóm tự suy ra bằng
   chẩn đoán riêng, không copy

**Đối chiếu:** MobileFaceNets (Chen et al., 2018) đưa ra chính xác cùng ý tưởng — thay Global
Average Pooling bằng **Global Depth-wise Convolution (GDC)** ở lớp cuối, vì lập luận rằng các
vị trí không gian khác nhau trên feature map cuối MANG THÔNG TIN KHÔNG ĐỀU nên GAP (trung bình
đều) làm mất thông tin theo vị trí mà GDC giữ được. Trên LFW, MobileFaceNet (dựa trên
MobileNetV2) đạt 99.7% với chưa tới 1M tham số.

**Điểm khác biệt đáng nêu trong bài báo:** MobileFaceNet đề xuất GDC như một lựa chọn thiết kế
(không có bằng chứng định lượng TẠI SAO vị trí lại quan trọng, ngoài trực giác). Nhóm đi theo
hướng NGƯỢC LẠI: đo trước bằng D1 (`docs/14` §1 — bản đồ năng lượng không gian của chính lớp FC
gốc, tỉ lệ max/min 2.10×, đỉnh ở hàng mũi/miệng) rồi MỚI dự đoán "E2 (GDC) ≥ E1 (GAP)" và xác
nhận bằng thực nghiệm (`docs/15` §1, bootstrap §12: khoảng cách nới rộng theo mức suy giảm, CI
không chạm 0). Tức là: **kết quả trùng với MobileFaceNet, nhưng đường đi tới kết quả là một
phép đo nhân quả có đăng ký trước, không phải trực giác thiết kế** — đây là điểm khác biệt
đáng nói, không phải phát hiện mới về kiến trúc.

---

## 2. Mặt nhỏ là chế độ hỏng chủ đạo — KHỚP với ngưỡng đã biết trong literature nhận dạng
   khuôn mặt độ phân giải thấp

**Đối chiếu:** literature LR-FR (low-resolution face recognition) ghi nhận hiệu năng nhận dạng
"giảm mượt theo độ phân giải nhưng SẬP MẠNH quanh khoảng cách đồng tử (IPD) ~12 pixel". Đây là
một ngưỡng độc lập, đo trên dữ liệu/kiến trúc khác hẳn của nhóm khác.

**Khớp với phát hiện của nhóm:** `docs/12` §4.1 đã đo trực tiếp trên hệ thống này — recall sập
từ 0.9943 (nhoè `blur13`) xuống 0.53 (`small28`) và 0.16 (`small24_blur7`); D2-D5 (`docs/14`)
xác nhận cơ chế là MẤT THÔNG TIN (H_info) chứ không phải lệch thống kê (H_shift). Việc ngưỡng
sập của hệ thống này rơi đúng vùng đã biết trong literature (không lệch hẳn ra ngoài) là một
**bằng chứng gián tiếp cho tính hợp lệ của phương pháp đo** (methodology validity) — nên nêu
trong bài báo như một điểm đối chiếu, không phải một phát hiện.

---

## 3. ⚠️ E0_aug (chưng cất với ảnh suy giảm) KHÔNG PHẢI Ý TƯỞNG MỚI — literature LR-FR
   distillation đã làm việc này nhiều năm nay, cần đổi khung novelty trước khi viết bài báo

**Phát hiện quan trọng nhất của buổi rà này.** Có ít nhất 4-5 công trình đã công bố dùng đúng
sơ đồ "degradation model tạo ảnh LR tổng hợp từ ảnh HR + chưng cất teacher(HR)/target →
student(LR)" cho bài toán LR-FR — ví dụ "Degradation model and attention guided distillation
approach for low resolution face recognition" (ScienceDirect), "Resolution Invariant Face
Recognition Using a Distillation Approach", "Low-Resolution Face Recognition in the Wild via
Selective Knowledge Distillation", "Teaching Where to Look: Attention Similarity KD for LR FR".
Một số còn đi xa hơn E0_aug (chưng cất ở NHIỀU tầng trung gian qua attention map, không chỉ ở
embedding cuối).

**Hệ quả bắt buộc phải sửa cách trình bày trong quyển/bài báo:** KHÔNG được viết E0_aug như một
"cải tiến do nhóm nghĩ ra" — reviewer biết literature này sẽ bác ngay. Cách viết đúng:

> "Kỹ thuật chưng cất với ảnh suy giảm (degradation-aware distillation) đã được nghiên cứu trong
> bối cảnh LR-FR kinh điển (teacher HR → student LR, ví dụ [cite]). Đóng góp của phần này không
> phải kỹ thuật, mà là NGỮ CẢNH ÁP DỤNG MỚI: chúng tôi cho thấy kỹ thuật này cũng chữa được một
> vấn đề khác — 'quên do chưng cất' (distillation forgetting) phát sinh khi chưng cất để NÉN
> KIẾN TRÚC (không đổi độ phân giải đầu vào, chỉ đổi số block/head) — một nguồn mất mát độ bền
> (15.3pp, đo bằng đối chứng E0 tách bạch kiến trúc khỏi quy trình chưng cất) mà literature nén
> kiến trúc (pruning/distillation) nói chung KHÔNG đo tách riêng ra."

Đây vẫn là một luận điểm hợp lệ và có giá trị (vai trò đối chứng của E0 — điều literature nén
mô hình nói chung không làm, theo đúng tinh thần N3 của nhóm) — chỉ là phải đổi khung từ "kỹ
thuật mới" sang "kỹ thuật đã biết, áp vào một nguồn lỗi mới được tách bạch và đo riêng".

**Đã đọc thêm (2026-08-01, sau khi ScienceDirect/IEEE/ResearchGate đều chặn full-text —
403 Forbidden với công cụ đang có, không có quyền truy cập trả phí):** thay vào đó tìm được 2
bài **mở, đọc full được qua arXiv**, cùng chủ đề, giúp định vị E0_aug chính xác hơn:

1. **"Low-Resolution Face Recognition via Adaptable Instance-Relation Distillation"**
   (IJCNN 2024, [arXiv:2409.02049](https://arxiv.org/abs/2409.02049)) — chưng cất HAI tầng
   (instance-level + relation-level, không chỉ embedding cuối như E0_aug), CỘNG THÊM một pha
   thích nghi riêng sau train: "adaptive batch normalization in inference" để sửa lệch phân bố
   giữa lúc train và lúc test trên ảnh LR thật.
2. **"Bridge Distillation for Low-Resolution Face Recognition"** (IEEE TIP 2020,
   [arXiv](https://arxiv.org/abs/2409.11786) — bài cũ hơn, bản tóm tắt tìm lại được qua arXiv) —
   chưng cất HAI GIAI ĐOẠN (cross-dataset rồi mới resolution-adapted, multi-task) ra một student
   cực nhỏ (0.21M tham số, 14,705 ảnh/giây trên GPU) — hướng đích tới thiết bị di động, khác hẳn
   quy mô các biến thể E0-E8 (23-48M tham số, nén có kế thừa từ IR-50).

**Kết luận sau khi đọc:** E0_aug là phiên bản ĐƠN GIẢN NHẤT có thể của ý tưởng này — chỉ chưng
cất ở embedding cuối (không có instance-relation hay attention-map trung gian), không có pha
thích nghi BN riêng sau train, không multi-task. Cả hai bài trên đều đi XA HƠN E0_aug về mặt kỹ
thuật chưng cất. Điều này càng củng cố khung trình bày đã chốt ở trên: **không nêu E0_aug là kỹ
thuật mới**, mà nêu là "phiên bản tối giản của một họ kỹ thuật đã có, dùng làm công cụ ĐO (không
phải kỹ thuật cần tối ưu) cho câu hỏi tách bạch: bao nhiêu phần mất mát khi nén kiến trúc bằng
chưng cất là do bản thân quy trình chưng cất (distillation forgetting), đo bằng đối chứng E0".
Nếu muốn cải thiện thêm F1 mixed_hard, hướng rẻ nhất mượn từ 2 bài trên là "adaptive BN sau
train" (paper 1) — rẻ hơn nhiều so với relation-level distillation, có thể thử nếu còn thời gian
sau khi viết quyển (đã có tiền lệ hiệu chỉnh BN ở D3, `docs/14`, tuy D3 làm trên teacher chứ
chưa thử trên student đã chưng cất).

---

## 4. Giới hạn phương pháp: suy giảm TỔNG HỢP (synthetic) vs dữ liệu THẬT — literature đã có tên
   riêng cho khoảng cách này, nên trích dẫn thay vì tự mô tả suông

**Đối chiếu:** **QMUL-SurvFace** (Cheng et al.) tự giới thiệu là benchmark LR-FR **DUY NHẤT**
dùng ảnh độ phân giải thấp THẬT từ camera giám sát (không phải hạ độ phân giải nhân tạo từ ảnh
HR) — 463,507 ảnh/15,573 danh tính. Các benchmark khác (SCface, COXface, PaSC) và phần lớn
literature LR-FR (kể cả 4-5 bài ở mục 3) đều dùng suy giảm tổng hợp giống cách tiếp cận của
`degradations.py`.

**Cách dùng cho quyển/bài báo:** phần "Hạn chế" hiện tại của `docs/12`/`docs/15` đã tự viết
đúng ý này ("suy giảm tổng hợp không thay thế được dữ liệu thật") nhưng viết suông, không có
điểm neo. Nên sửa thành: *"như phần lớn literature LR-FR (SCface, COXface, PaSC-style), nghiên
cứu này dùng suy giảm tổng hợp; benchmark duy nhất dùng ảnh thật là QMUL-SurvFace [cite], nằm
ngoài phạm vi thời gian của đồ án — hướng phát triển tự nhiên là kiểm định lại các kết luận
(đặc biệt là 'mặt nhỏ > nhoè') trên một tập ảnh giám sát thật."* Vừa trung thực, vừa cho thấy
nhóm biết rõ vị trí phương pháp của mình trong bức tranh chung, không phải tự nhận yếu điểm
suông.

---

## 5. Vấn đề quy mô — so sánh trực tiếp với MobileFaceNet/GhostFaceNet là SO SÁNH KHÔNG CÔNG
   BẰNG, cần nói rõ trong bài báo

**Số liệu đối chiếu (từ tìm kiếm 2026-08-01):**

| Kiến trúc | Params | FLOPs | LFW |
|---|---|---|---|
| MobileFaceNet | ~1M | 439.7 MFLOPs | 99.7% |
| GhostFaceNet | tương đương/nhỏ hơn | 51-275 MFLOPs | 99.73% |
| ShuffleFaceNet | 2.6M | 557.5 MFLOPs | 99.67% |
| E0 (đối chứng, IR-50 cỡ đầy đủ) | 43.6M | — (chưa đo FLOPs, chỉ có latency) | 99.75% (clean) |
| E4 (biến thể nhẹ nhất còn tốt, IR-26) | 26.7M | — | 99.41% (clean) |

**Nhận xét bắt buộc phải nêu:** mọi biến thể E0-E8 vẫn nặng hơn MobileFaceNet/GhostFaceNet
**20-40 lần** về tham số — vì xuất phát điểm là NÉN một backbone IR-50 cỡ đầy đủ bằng chưng cất
có kế thừa trọng số (mục tiêu là hiểu CƠ CHẾ nén ở đâu hiệu quả, không phải tạo ra một mạng nhỏ
nhất có thể). Không nên so sánh trực tiếp accuracy/params với MobileFaceNet-family như thể
cùng một cuộc đua — đó là hai bài toán khác nhau (nén có kế thừa từ backbone lớn, vs thiết kế
nhỏ-gọn từ đầu). Hướng phát triển hợp lý: kiểm tra xem các phát hiện cơ chế ở đây (cắt sâu >
cắt head, GDC > GAP tái xác nhận độc lập) có CHUYỂN GIAO được sang việc chưng cất/nén một
target nhỏ hơn hẳn (cỡ MobileFaceNet) hay không — đó là câu hỏi nghiên cứu tiếp theo, chưa trả
lời được trong phạm vi đồ án này.

---

## Việc còn treo (quyết định của user trước khi làm tiếp)

- ~~Đọc kỹ 1-2 bài LR-FR distillation gần nhất (mục 3)~~ — **XONG** (bài ScienceDirect gốc bị
  chặn 403, đã thay bằng 2 bài arXiv mở cùng chủ đề, xem mục 3 đã cập nhật).
- Cân nhắc thêm dataset thứ 2 (AgeDB-30/CFP-FP) để kiểm tra tổng quát hoá ngoài LFW — cả hai
  đều **miễn phí cho mục đích nghiên cứu phi thương mại**, có trang chính thức
  (`https://complexity.cecs.ucf.edu/agedb/`, `http://www.cfpw.io/`) — khả thi về mặt license,
  nhưng **CHƯA TẢI** (cần user xác nhận trước khi tải file từ nguồn ngoài, đúng quy tắc "explicit
  permission required" khi tải file). Chi phí thực: cần build lại `04_build_dataset.py`-style
  split cho dataset mới + chạy lại toàn bộ pipeline detect/align/embed cho ít nhất các biến thể
  chính (E0, E3, E0_aug, E6) — ước lượng nửa ngày tới 1 ngày công, không rẻ như các thí nghiệm
  6D khác.
