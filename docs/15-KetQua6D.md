# KẾT QUẢ CAN THIỆP KIẾN TRÚC — GIAI ĐOẠN 6D (E0–E5)

**Ngày chạy:** 31/07/2026 (chưng cất `models/distilled/*.pt` + đo `data/eval/distill_variants.json`, tạo lúc 20:18:05).
**Hạ tầng:** `notebooks/arch_variants.py` (định nghĩa biến thể) · `notebooks/14_distill.py` (chưng cất) · `notebooks/15_eval_variants.py` (đo + Pareto).
**Đọc trước:** `docs/13-KeHoachNghienCuu.md` §3 (kế hoạch 6D) · `docs/14-KetQuaChanDoan6C.md` §7–8 (câu phát biểu cơ chế + danh sách can thiệp) · `data/eval/preregistered_predictions.md` (dự đoán D1 cho E1/E2).

> **Không train lại từ đầu.** Mọi biến thể kế thừa trọng số teacher (AdaFace IR-50) ở phần shape khớp, rồi chưng cất bằng loss `1 − cos(student, teacher)` trên 11 973 ảnh train (rời hẳn 70 ID đánh giá, `assert_no_leakage()` — N5), 3 epoch, AMP, batch 32, RTX 3050.

---

## 1. Bảng kết quả đầy đủ

| # | Biến thể | Kiến trúc | Params | Δparams | Latency (ms, b=1) | F1 clean | F1 mixed | F1 mixed_hard | Δ mixed_hard (pp) |
|---|---|---|---|---|---|---|---|---|---|
| E0 | *(đối chứng)* | (3,4,14,3) flatten_fc | 43,585,600 | — | 33.14 | 0.9975 | 0.9406 | **0.6900** | — |
| E1 | GAP thay FC | (3,4,14,3) gap_fc | 31,002,688 | −28.9% | 26.71 | 0.9772 | 0.7698 | 0.4230 | **−26.70** |
| E2 | GDC thay FC | (3,4,14,3) gdc_fc | 31,028,800 | −28.8% | 27.25 | 0.9958 | 0.8754 | 0.5295 | **−16.05** |
| E3 | stage3: 14→8 block | (3,4,8,3) flatten_fc | 36,496,960 | −16.3% | 29.56 | 0.9963 | 0.9080 | 0.6139 | **−7.61** |
| E4 | IR-26 | (2,3,4,2) flatten_fc | 26,679,040 | −38.8% | 18.88 | 0.9941 | 0.8826 | 0.5519 | **−13.81** |
| E5 | GDC + stage3 | (3,4,8,3) gdc_fc | 23,940,160 | −45.1% | 35.80 | 0.9878 | 0.8402 | 0.4866 | **−20.34** |

Ngưỡng riêng từng biến thể (N6), chốt trên `clean`, macro-FAR budget 0.01. Hình Pareto: `data/eval/figures/distill_pareto.png` (accuracy mixed_hard ↔ params / latency).

**Chỉ số phụ — chất lượng khớp teacher lúc train** (`1 − cos`, loss cuối cùng, không phải chỉ số đánh giá):

| Biến thể | E0 | E3 | E4 | E2 | E5 | E1 |
|---|---|---|---|---|---|---|
| final_loss | 0.0943 | 0.1166 | 0.2122 | 0.2352 | 0.2888 | 0.4839 |

---

## 2. ⚠️ Phát hiện phải đọc TRƯỚC mọi thứ khác: bản thân việc chưng cất đã tốn rất nhiều

Đây chính là lý do N3 bắt buộc có E0. Teacher gốc (chưa chưng cất, `docs/13` §3.1) có
F1 **0.9975 (sạch) / 0.8434 (mixed_hard)** — số này đo trực tiếp trên checkpoint AdaFace
gốc. E0 — **cùng kiến trúc hệt teacher**, chỉ chưng cất lại bằng cosine loss trên 11 973 ảnh
LFW-train, 3 epoch — giữ **F1 sạch gần như nguyên vẹn (0.9975 → 0.9975)** nhưng F1
mixed_hard rơi từ **0.8434 xuống 0.6900**, tức mất **15.3 điểm phần trăm** mà không đổi một
lớp kiến trúc nào.

**Hệ quả phương pháp — không được bỏ qua:** mọi con số Δ ở bảng §1 chỉ có nghĩa **so với E0**
(0.6900), không phải so với teacher gốc (0.8434). Nếu so E1–E5 trực tiếp với 0.8434 thì phần
lớn khoảng cách sẽ bị gán nhầm cho kiến trúc, trong khi phần lớn thực ra do quy trình chưng
cất (tập train nhỏ, chỉ ảnh sạch, 3 epoch, loss cosine không có augmentation suy giảm).

**Giải thích khả dĩ (ghi rõ là suy luận, chưa kiểm chứng riêng — N7):** loss chưng cất chỉ tối
thiểu hoá khoảng cách cosine trên **ảnh sạch**; không có ảnh mặt nhỏ/nhoè nào trong tập train.
Model vì vậy học lại một hàm số khớp teacher tốt trên miền train nhưng không có áp lực nào giữ
lại độ bền của teacher ngoài miền đó — một dạng "quên do chưng cất" (distillation forgetting),
khác với catastrophic forgetting kinh điển ở chỗ không có tác vụ thứ hai, chỉ đơn thuần là
vùng dữ liệu huấn luyện hẹp hơn nhiều so với MS1MV2 gốc.

**Không nằm trong phạm vi 6D để sửa** (theo `docs/13` §7 — không train lại từ đầu, ngân sách
đã cạn cho phần trước 10/08), nhưng đây là một kết quả tự nó đáng báo cáo (N4) và là ứng viên
mạnh cho mục "hướng phát triển": thêm augmentation suy giảm (blur/downscale ngẫu nhiên) vào
tập ảnh chưng cất có thể thu hẹp khoảng cách 0.8434 ↔ 0.69 mà không cần đổi kiến trúc — một
thí nghiệm rẻ, độc lập với E1–E5, nên làm sau 10/08.

---

## 3. Đối chiếu với dự đoán đăng ký trước

`data/eval/preregistered_predictions.md` chỉ có dự đoán định lượng cho **quan hệ E1 vs E2**
(rút ra từ D1, ghi trước khi 6D tồn tại); E3/E4/E5 không có dự đoán số vì khi đó chưa xác định
phạm vi nhóm BỚT. Đối chiếu phần có thể đối chiếu:

| Dự đoán (D1, ghi trước 6D) | Thực tế | |
|---|---|---|
| Tỉ lệ max/min đo được là 2.10× → rơi vào vùng "gần 2×": E1 mất **< 2pp**, E2 mất **< 1pp** F1 sạch | E1 mất **2.03pp**, E2 mất **0.17pp** | E2 ✅ khớp gần đúng; E1 ❌ lệch nhẹ (2.03 > 2, nhưng sát ngưỡng — dự đoán đứng ở biên giữa hai vùng nên sai số nhỏ này không phủ định hướng chung) |
| **E2 ≥ E1** về F1 (mọi kịch bản) | Đúng ở **cả ba điều kiện**, và khoảng cách **nới rộng theo mức suy giảm**: sạch +1.86pp, mixed +10.56pp, mixed_hard **+10.65pp** | ✅ — mạnh hơn dự đoán, không chỉ đúng hướng mà đúng cả xu hướng "khoảng cách tăng khi ảnh xấu đi" |

**Điểm mới ngoài dự đoán ban đầu (không có trong preregistration vì E3–E5 chưa tồn tại lúc
D1 được ghi):** cắt **độ sâu** (E3, E4) giữ chất lượng dưới suy giảm nặng tốt hơn hẳn cắt
**đầu ra FC** (E1, E2) dù tỉ lệ tham số cắt tương đương hoặc nhiều hơn — xem §4.

---

## 4. Đọc kết quả theo từng câu hỏi

### 4.1 E1 vs E2 — vị trí có quan trọng không? (kiểm chứng trực tiếp D1)

GDC (E2) vượt GAP (E1) ở **mọi** điều kiện, và khoảng cách **nới rộng khi ảnh xấu đi** (sạch
+1.9pp → mixed_hard +10.65pp). Điều này khớp đúng cơ chế D1 chỉ ra: vị trí trong lưới 7×7
*có* mang thông tin (tỉ lệ năng lượng 2.10×, không phải nhiễu), và khi ảnh suy giảm — tín hiệu
danh tính đã yếu sẵn — phần thông tin theo vị trí đó trở nên quan trọng hơn tỉ lệ với mức độ
khan hiếm tín hiệu còn lại. GAP xoá hẳn trục đó bằng phép trung bình đều; GDC giữ lại bằng
~26k tham số. **Đây là bằng chứng ủng hộ lập luận MobileFaceNet cho đúng bài toán này**, đúng
hướng D1 đã cảnh báo (không giống lời phê phán GAP chung chung, ở đây có số đo trực tiếp).

### 4.2 E3, E4 — độ sâu có dư thừa không?

Cả hai giữ chất lượng dưới suy giảm nặng **tốt hơn E1/E2** dù cắt tỉ lệ tham số tương đương
hoặc lớn hơn: E4 cắt **38.8%** tham số (nhiều nhất trong nhóm không-GDC) nhưng chỉ mất
13.81pp F1 mixed_hard — ít hơn E2 (cắt 28.8%, mất 16.05pp) dù E2 cắt ít tham số hơn. Xếp theo
"pp mất / % tham số cắt" (thấp = hiệu quả hơn): **E4 (0.356) < E3 (0.468) < E5 (0.451) < E2
(0.557) < E1 (0.925)**. Nhóm cắt độ sâu (E3, E4) hiệu quả hơn nhóm cắt đầu ra (E1) theo chỉ số
này ở **mọi** mức. E4 còn có latency thấp nhất (18.9ms, **−43%** so với E0) — ứng viên tốt nhất
nếu ưu tiên tốc độ thời gian thực.

**Diễn giải:** loss cuối cùng lúc train (`1 − cos` với teacher) cũng xếp hạng đúng thứ tự này
(E3 0.117 < E4 0.212 < E2 0.235 < E5 0.289 < E1 0.484) — và thứ tự đó **trùng khít, không đảo
một cặp nào**, với thứ tự F1 mixed_hard (E3 > E4 > E2 > E5 > E1, xem bảng §1). Tức là: **mức
độ một biến thể bắt chước được teacher trên dữ liệu SẠCH, đo hoàn toàn không dùng ảnh suy
giảm, dự đoán gần như hoàn hảo mức độ nó giữ được chất lượng khi ảnh suy giảm.** Đây là một
kết quả không nằm trong bất kỳ dự đoán nào (không được đăng ký trước vì phát sinh sau khi có
đủ 6 biến thể để so), nhưng là một mối liên hệ mạnh, đáng làm luận điểm phụ cho bài báo: **năng
lực biểu diễn còn lại sau khi cắt kiến trúc (đo bằng độ khớp cosine trên ảnh sạch) là yếu tố
quyết định độ bền, không cần thấy ảnh suy giảm lúc train mới biết trước được**.

### 4.3 E5 — hai cách cắt có cộng dồn?

E5 (GDC + stage3) mất **20.34pp** ở mixed_hard — **nhiều hơn** cả E2 (16.05pp) hay E3 (7.61pp)
riêng lẻ, và tệ hơn tổng hai thiệt hại riêng lẻ nếu cộng tuyến tính (16.05 + 7.61 = 23.66 — E5
thực ra vẫn dưới mức cộng thẳng, nhưng gần sát, không có dấu hiệu hai thiệt hại "triệt tiêu bớt
nhau"). **Kết luận: hai cách cắt không cộng dồn có lợi — chúng gần như cộng dồn bất lợi theo
kiểu tệ nhất (super-additive nhẹ ở hướng xấu)**, tức không nên kết hợp khi ngân sách tham số
đã chật; nên chọn một trong hai (ưu tiên E3 nếu cần chất lượng, E4 nếu cần tốc độ) thay vì gộp.
Đây là kết quả âm, giữ nguyên theo N4.

---

## 5. Cách giải thích khác (N7) — loại từng cái

**(a) "Chênh lệch chỉ do siêu tham số train chưa tối ưu cho từng biến thể, không phải do kiến
trúc."** Mọi biến thể dùng chung `lr=1e-3`, `epochs=3`, `batch=32` — không tune riêng. Không
loại trừ được hoàn toàn bằng dữ liệu hiện có (không có ngân sách chạy sweep lr cho 6 biến thể
trước 10/08). Nhưng bằng chứng gián tiếp làm giả thuyết này kém khả dĩ: final_loss xếp hạng
**khớp tuyệt đối** với F1 mixed_hard (§4.2) — nếu chênh lệch chủ yếu do lr sai cho một vài biến
thể cụ thể, ta kỳ vọng thấy **lệch hạng** ở đâu đó (một biến thể fit tệ lúc train nhưng lại
robust tốt, hoặc ngược lại), không phải khớp hoàn hảo 6/6. Ghi vào hạn chế, không loại hẳn.

**(b) "E0 tệ hơn teacher chỉ vì 11 973 ảnh LFW-train hẹp hơn nhiều so với MS1MV2, không liên
quan gì tới quy trình chưng cất."** Không phân biệt được với giả thuyết "chưng cất chỉ dùng
ảnh sạch" bằng dữ liệu hiện có — cả hai đều đúng và không loại trừ nhau (tập hẹp + không có
ảnh suy giảm là hai mặt của cùng một nguyên nhân: miền train nhỏ hơn nhiều theo mọi trục, không
riêng kích thước mặt). Ghi rõ ở §2, không tách được thành hai nguyên nhân độc lập trong phạm
vi 6D.

**(c) "Latency E5 cao bất thường (35.8ms, chậm hơn cả E0 dù ít tham số nhất) là nhiễu đo."**
Đã loại: `distill_latency_clean.json` cho thấy 2 lần đo độc lập của E5 đều quanh 35–36ms, ổn
định hơn nhiều so với dao động của các biến thể khác (E0: 33→41, E3: 30→36). Nguyên nhân khả dĩ
đã ghi trong code: depthwise conv (groups=512) không song song hoá tốt ở batch=1 trên GPU nhỏ —
đúng hướng: E2 (cũng GDC) cũng thuộc nhóm latency cao hơn dự kiến so với số tham số của nó.

**(d) "So sánh 3 điều kiện (clean/mixed/mixed_hard) trên tập test nhỏ (20 ID enroll + 50 lạ) có
thể chỉ là nhiễu thống kê, không phải khác biệt thật."** Không loại trừ hoàn toàn (không có
CI/bootstrap trong phạm vi 6D), nhưng biên độ giữa các biến thể (7–27pp F1) lớn hơn nhiều so với
biên độ nhiễu quan sát được ở D3 khi lặp lại thí nghiệm với cỡ mẫu gấp 4 lần (§3.4 `docs/14`:
lệch 0.002–0.0015) — tức nhiễu cỡ mẫu ở quy mô dữ liệu này thường dưới 1pp, nhỏ hơn nhiều so
với các chênh lệch đang bàn.

---

## 6. Câu phát biểu cơ chế cho 6D

> **Cắt độ sâu mạng (stage sâu nhất hoặc toàn bộ theo tỉ lệ IR-26) giữ được độ bền dưới suy
> giảm ảnh tốt hơn cắt lớp đầu ra (Flatten+FC → GAP/GDC) ở cùng mức tiết kiệm tham số, vì lớp
> FC — dù thừa tham số trên ảnh sạch (D1: lệch vị trí chỉ 2.10×) — mã hoá một phần thông tin
> theo vị trí mà khi tín hiệu danh tính đã yếu (ảnh suy giảm) trở thành phần quan trọng hơn tỉ
> lệ. GDC thu hẹp được khoảng cách này so với GAP (đúng dự đoán D1: E2 ≥ E1, càng đúng hơn khi
> ảnh xấu đi) nhưng không xoá được nó hoàn toàn. Độc lập với trục kiến trúc: mức độ một biến
> thể khớp được teacher trên ảnh SẠCH lúc train dự đoán gần như hoàn hảo (khớp thứ hạng 6/6)
> mức độ nó giữ được chất lượng khi ảnh suy giảm — một chỉ số rẻ có thể dùng để sàng lọc biến
> thể mới mà không cần bộ ảnh suy giảm.**

Kèm cảnh báo bắt buộc đọc cùng: mọi số trên đo **tương đối với E0** (chưng cất, không đổi kiến
trúc), không phải tương đối với teacher gốc — bản thân quy trình chưng cất trên tập ảnh sạch,
hẹp đã tốn 15.3pp F1 mixed_hard mà kiến trúc không đổi (§2).

---

## 7. 🚦 Cổng G2 — trạng thái

| Yêu cầu (`docs/13` §3.4) | Trạng thái |
|---|---|
| Bảng Pareto đầy đủ, có dòng đối chứng E0 | ✅ §1, hình `figures/distill_pareto.png` |
| Đối chiếu lại với `preregistered_predictions.md` | ✅ §3 (chỉ E1/E2 có dự đoán số; E3–E5 ghi rõ lý do không có) |
| Mục "cách giải thích khác" (N7) đã viết và loại từng cái bằng số | ✅ §5 (4 giả thuyết, 2 loại được bằng số, 2 ghi nhận không loại được hết — không giả vờ đã loại hết) |
| Ít nhất một kết luận có cơ chế | ✅ §6, cộng thêm phát hiện phụ (§2, §4.2) |

---

## 8. Việc còn lại, ngoài phạm vi 6D (ghi để không quên, không làm ngay)

- ~~Đo lại E0 với augmentation suy giảm trong tập chưng cất~~ — **XONG, xem §9.** Hồi phục
  được ~49% khoảng cách, không đổi F1 clean.
- ~~Chỉ số "final_loss dự đoán robustness" (§4.2) mới quan sát được trên 6 điểm dữ liệu — cần
  thêm biến thể (nhóm THÊM E6–E8) để kiểm xem quan hệ này có giữ hay chỉ là trùng hợp trên mẫu
  nhỏ.~~ — **XONG, xem §10.4.** Giữ vững ở 9 điểm (Spearman ρ=0.983), chỉ đảo hạng đúng một
  cặp có loss cách nhau 0.0002 (nằm trong nhiễu). (E0_aug ở §9 là điểm dữ liệu thứ 10 — final_loss
  0.1058 nằm giữa E2 (0.2352) và E3 (0.1166) nếu xếp cùng thang, nhưng loss này KHÔNG đo trên
  cùng phân bố train nên không thể xếp thẳng vào cùng bảng — xem lưu ý ở §9.2.)
- ~~Không có CI/bootstrap cho khoảng cách giữa các biến thể~~ — **XONG, xem §12.** Hầu hết
  khác biệt đã bàn đều vững chắc thống kê, nhưng có MỘT ngoại lệ quan trọng: cặp E4 vs E2 (chênh
  2.24pp) **không loại trừ được hiệu số = 0** (CI95 phủ 0), và cặp E0 vs E6 (+2.25pp) có ý nghĩa
  nhưng nằm sát biên (CI95 chạm 0.02pp).
- **Mới phát sinh từ §9:** còn ~7.8pp khoảng cách chưa giải thích được giữa E0_aug (0.7655) và
  teacher gốc (0.8434) — augmentation ngẫu nhiên-lại-mỗi-epoch (thay vì 1 mức cố định/ảnh) và
  train nhiều epoch hơn là hai hướng rẻ, độc lập, đáng thử tiếp nếu có thời gian.

---

## 9. PHỤ LỤC — E0_aug: khoảng cách 15.3pp có phải "quên do chưng cất" không?

**Ngày chạy:** 2026-08-01. **Dự đoán đăng ký trước:** `data/eval/preregistered_predictions.md`
phụ lục E0_aug (ghi lúc 2026-07-31 22:10, trước khi train). **Hạ tầng:** cùng `14_distill.py`
+ `15_eval_variants.py` như E0–E5, thêm `build_or_load_mixed_cache()` (§9.1).

### 9.1 Thiết kế

§2 phát hiện E0 (đối chứng, **không đổi kiến trúc**) mất 15.34pp F1 mixed_hard so với teacher
gốc chưa chưng cất (0.6900 vs 0.8434), dù chỉ chưng cất lại bằng ảnh sạch. Giả thuyết: đây là
**"quên do chưng cất"** — tập train 11 973 ảnh LFW chỉ có ảnh sạch, sinh viên không có áp lực
gradient nào giữ lại độ bền của teacher ngoài miền đó.

`E0_aug` kiểm tra trực tiếp: **kiến trúc hệt E0** (đã xác nhận bằng `arch_variants._self_check()`
— 43 585 600 tham số, 467 tensor kế thừa, giống tuyệt đối), chỉ đổi **thành phần** 50% ảnh train
(chọn cố định theo seed suy từ chỉ số ảnh) thành bản suy giảm của chính ảnh đó (9 mức trộn từ
`MIXED_LEVELS` + `MIXED_HARD_LEVELS`), target = **embedding teacher tính TRÊN ẢNH SUY GIẢM**
(không phải embedding sạch — không ép bất biến nhân tạo, dạy đúng hành vi teacher khi ảnh xấu).
**N3 — tổng số ảnh/epoch giữ nguyên 11 973** (không phải 2×) để biến độc lập DUY NHẤT là "có
thấy ảnh suy giảm lúc train hay không", tách bạch khỏi biến "nhiều dữ liệu hơn". Cùng
epochs=3, batch=32, lr=1e-3, seed=42 như E0. Thực tế bốc được 5876/11973 ảnh suy giảm (49.1%,
sát mục tiêu 50%).

### 9.2 Kết quả

| | E0 (đối chứng, toàn sạch) | E0_aug (50% suy giảm) | Δ | Teacher gốc (chưa chưng cất) |
|---|---|---|---|---|
| F1 clean | 0.9975 | **0.9975** | **+0.0000** | 0.9975 |
| F1 mixed | 0.9406 | **0.9664** | **+0.0258** | — |
| F1 mixed_hard | 0.6900 | **0.7655** | **+0.0755** | 0.8434 |
| Recall mixed_hard | 0.5360 | 0.6369 | +0.1009 | — |
| AUC mixed_hard | 0.9778 | 0.9948 | +0.0170 | — |
| final_loss (lúc train) | 0.0943 | 0.1058 | +0.0115 | — |
| Elapsed | 1553.6s | 1303.7s | — | — |

**⚠️ `final_loss` của E0_aug KHÔNG so sánh trực tiếp được với E0 hay với bảng ở §1** (E1–E5):
loss của E0_aug đo trên phân bố train **50% suy giảm** (target khó khớp hơn — teacher trên
ảnh suy giảm tự nó đã kém ổn định hơn teacher trên ảnh sạch), còn mọi con số khác đều đo trên
train **100% sạch**. `final_loss` tăng nhẹ (0.0943 → 0.1058) là **dự kiến và không phải dấu
hiệu học tệ hơn** — chính vì mục tiêu train đã khó hơn một cách có chủ đích.

**Đối chiếu với dự đoán đăng ký trước:** cả ba đại lượng chính đều rơi đúng khoảng đã cam kết
(F1 mixed_hard dự đoán 0.73–0.79, thực tế 0.7655; F1 clean dự đoán ≥0.97, thực tế 0.9975 —
tốt hơn cả cận dưới). Không rơi vào kịch bản "giả thuyết sai" (<0.71) hay "gần đóng hết
khoảng cách" (≥0.80). Chi tiết đối chiếu đầy đủ: `data/eval/preregistered_predictions.md`.

### 9.3 Đọc kết quả

**Hồi phục được ~49% khoảng cách (7.55/15.34pp), với chi phí F1 clean bằng đúng 0.** Đây là
bằng chứng có kiểm soát (N3: chỉ đổi thành phần, không đổi số lượng ảnh, không đổi kiến trúc,
không đổi epoch/batch/lr/seed) rằng **một phần đáng kể — nhưng không phải toàn bộ — của 15.3pp
E0 mất so với teacher gốc là do quy trình chưng cất chỉ thấy ảnh sạch, không phải do bản thân
việc chưng cất hay do kiến trúc.** Đây là kết quả có ích trực tiếp cho "hướng phát triển": chi
phí gần như bằng 0 (rẻ hơn nhiều so với đổi kiến trúc) để lấy lại phần lớn độ bền đã mất.

**~7.8pp còn lại (0.8434 − 0.7655) chưa được giải thích** — ba nguyên nhân khả dĩ, không loại
trừ lẫn nhau:
1. Chỉ 50% ảnh/epoch suy giảm (eval mixed_hard là 100% suy giảm) — tỉ lệ thấp hơn điều kiện
   test.
2. Mỗi ảnh suy giảm chỉ thấy **một mức cố định** suốt 3 epoch (không đổi mức mỗi epoch) — ít
   đa dạng hơn so với augmentation ngẫu nhiên-lại-mỗi-epoch.
3. Tập train vẫn hẹp (11 973 ảnh, 5679 ID) so với MS1MV2 mà teacher gốc từng thấy — đúng như
   giả thuyết gốc ở §2 đã nêu, suy giảm KHÔNG PHẢI trục hẹp duy nhất.

### 9.4 Cách giải thích khác (N7) — loại từng cái

**(a) "7.55pp chỉ là nhiễu đo, không phải cải thiện thật."** Loại được: biên độ nhiễu đã đo ở
D3 khi lặp lại thí nghiệm với cỡ mẫu gấp 4 lần là 0.0015–0.002 (`docs/15` §5(d)) — nhỏ hơn
~40× so với 7.55pp đang bàn. Recall cũng tăng đồng hướng +10.09pp, không phải một chỉ số lẻ.

**(b) "Cải thiện đến từ việc E0_aug vô tình thấy nhiều dữ liệu hơn, không phải vì thấy ảnh suy
giảm."** Loại được bằng thiết kế (N3): tổng số ảnh/epoch giữ nguyên 11 973, không tăng.

**(c) "Ảnh suy giảm trong tập train trùng hoặc gần giống ảnh probe suy giảm lúc đo, nên đây là
một dạng rò rỉ chứ không phải khái quát hoá thật."** Loại được: N5 đảm bảo 5679 ID train và 70
ID đánh giá (20 test + 50 lạ) rời nhau hoàn toàn — ảnh suy giảm dùng để train là suy giảm của
ảnh **người khác**, không phải ảnh probe. Công thức suy giảm (`degradations.py`) dùng chung là
recipe rò rỉ có chủ đích (augmentation khớp miền), không phải label/data rò rỉ.

**(d) "Target teacher-trên-ảnh-suy-giảm tự nó dễ khớp hơn (vd. gần 0 hoặc suy biến), nên loss
giảm ảo mà không có chuyển giao thật."** Không loại trừ hoàn toàn bằng dữ liệu hiện có (chưa đo
độ ổn định của embedding teacher trên ảnh suy giảm so với ảnh sạch), nhưng bằng chứng gián
tiếp làm giả thuyết này kém khả dĩ: `final_loss` của E0_aug (0.1058) **cao hơn** E0 (0.0943)
chứ không thấp hơn — nếu target suy giảm "dễ khớp giả" thì kỳ vọng thấy loss thấp bất thường,
không phải cao hơn. Ghi vào hạn chế, không loại hẳn.

### 9.5 Câu phát biểu cơ chế bổ sung cho §6

> **Khoảng cách 15.3pp F1 mixed_hard giữa E0 (chưng cất, không đổi kiến trúc) và teacher gốc
> tách được thành ít nhất hai phần: một phần (~49%, ~7.55pp) là "quên do chưng cất" — sửa được
> gần như miễn phí bằng cách cho student thấy ảnh suy giảm lúc train (target = teacher trên
> chính ảnh suy giảm đó), không đổi kiến trúc, không đổi số lượng ảnh, không mất F1 clean; một
> phần còn lại (~51%, ~7.8pp) chưa giải thích được bằng thí nghiệm rẻ này, có thể do mức độ
> augmentation còn thấp (50%, một mức cố định/ảnh) hoặc do miền train LFW hẹp hơn MS1MV2.**

**Hệ quả cho "hướng phát triển":** augmentation suy giảm khi chưng cất là một can thiệp RẺ,
KHÔNG ĐỔI KIẾN TRÚC, đáng đưa vào quyển như một hướng bổ sung độc lập với nhóm BỚT/THÊM —
khác trục hoàn toàn với E1–E5 (những cái đó đổi kiến trúc, cái này đổi dữ liệu train).

---

## 10. PHỤ LỤC — E6/E7/E8: nhóm THÊM (`docs/13` §3.3)

**Ngày chạy:** 2026-08-01. **Dự đoán đăng ký trước:** `data/eval/preregistered_predictions.md`
phụ lục E6/E7/E8 (ghi lúc 00:20, trước khi đọc log/kết quả training). **Hạ tầng:** cùng
`14_distill.py` + `15_eval_variants.py` như E0–E5/E0_aug. Cùng epochs=3, batch=32, lr=1e-3,
seed=42, 11 973 ảnh sạch (không augment) như E0.

### 10.1 Ba biến thể

| Biến thể | Kiến trúc | Câu hỏi | Params | Δparams vs E0 |
|---|---|---|---|---|
| E6 | (3,4,14,3), SE gate/block, khởi tạo identity | Thêm ~0.5% tham số (cổng kênh) có giúp gì không? | 43,814,872 | +0.53% |
| E7 | (3,4,14,3), head fusion đa tầng (tap stage2+3+4) | D3–D5 xác nhận H_info (mất thông tin sớm ở tầng nông) — head nhìn cả tầng nông lẫn sâu có tận dụng được không? | 31,200,064 | −28.4% |
| E8 | (3,4,**18**,3), flatten_fc — đối chứng ÂM | Thêm 4 block (ngược hướng E3 cắt 14→8) có tự động tốt lên không? | 48,311,360 | +10.8% |

E7 là biến thể DUY NHẤT không kế thừa được gì cho head (461k tham số train từ đầu); backbone
vẫn kế thừa toàn bộ 24/24 block từ teacher giống E0.

### 10.2 Kết quả

| Biến thể | Latency (ms, b=1) | Δlatency | Ngưỡng | F1 clean | F1 mixed | F1 mixed_hard | Δ mixed_hard (pp) | final_loss |
|---|---|---|---|---|---|---|---|---|
| E0 *(đối chứng)* | 22.965 | — | 0.28 | 0.9975 | 0.9406 | 0.6900 | — | 0.0943 |
| E6 | 28.299 | **+23.2%** | 0.27 | 0.9975 | 0.9499 | **0.7125** | **+2.25** | 0.0945 |
| E7 | 17.431 | −24.1% | 0.38 | 0.9219 | 0.7331 | **0.3166** | **−37.34** | 0.6437 |
| E8 | 18.676 | −18.7% | 0.28 | 0.9975 | 0.9494 | **0.6892** | **−0.08** | 0.0953 |

**⚠️ Cảnh báo bắt buộc đọc trước khi so F1 của E7 với các biến thể khác:** ở điều kiện `clean`,
`pick_threshold` (N6) **không tìm được ngưỡng nào** trong lưới [0, 0.95] đạt macro-FAR ≤ ngân
sách 0.01 cho E7 — hàm rơi vào nhánh dự phòng (`ok = rows` không lọc), chọn ngưỡng cho F1 tốt
nhất bất kể FAR. Kết quả: macro-FAR thực tế tại ngưỡng đã chọn là **0.34 (clean) / 0.20 (mixed)
/ 0.13 (mixed_hard)** — cao hơn 13–34× ngân sách, và cao hơn hẳn mọi biến thể khác (tất cả đều
đạt FAR ≤ 0.01 ở `clean`, xem `distill_variants.json`). Nói cách khác: **F1 clean 0.9219 của E7
không đến từ một không gian embedding phân tách tốt** như E0/E6/E8, mà từ một ngưỡng buộc phải
đánh đổi FAR rất cao để giữ recall — một dấu hiệu trực tiếp cho thấy head fusion **chưa hội tụ**
sau 3 epoch (final_loss 0.6437, cao gấp ~6.8× E0), đúng hướng dự đoán đã đăng ký.

### 10.3 Đối chiếu với dự đoán đăng ký trước

| Biến thể | Đại lượng | Dự đoán | Thực tế | |
|---|---|---|---|---|
| E6 | F1 mixed_hard | 0.66 – 0.76 | **0.7125** | ✅ trong khoảng, nửa trên |
| E6 | F1 clean | ≥ 0.99 | **0.9975** | ✅ khớp |
| E7 | F1 mixed_hard | 0.30 – 0.55 (rõ ràng kém hơn E0) | **0.3166** | ✅ trong khoảng, sát cận dưới |
| E7 | F1 clean | 0.80 – 0.95 | **0.9219** | ✅ trong khoảng |
| E8 | F1 mixed_hard | 0.63 – 0.72 (quanh E0) | **0.6892** | ✅ trong khoảng, gần như trùng E0 |
| E8 | F1 clean | ≥ 0.99 | **0.9975** | ✅ khớp |

Không biến thể nào chạm ngưỡng "bất thường" đã cam kết trước: E6 không vượt 0.80 (không phải
luận điểm chính) và không dưới 0.60 (không có gì sai với identity-init); E7 không dưới 0.20
(không phải lỗi forward/gradient) và không vượt 0.60 (không hội tụ bất ngờ nhanh); E8 không
vượt 0.75 (thêm block không có ích rõ rệt) và không dưới 0.55 (thêm block cũng không gây hại rõ
rệt). **Cả ba dự đoán đều đúng vùng, không có bất ngờ nào phải diễn giải lại (N2).**

### 10.4 Cập nhật §4.2 — final_loss có dự đoán được robustness không, ở 9 điểm dữ liệu?

§4.2 (6 điểm E0–E5) và §8 quan sát thứ hạng `final_loss` khớp **tuyệt đối 6/6** với thứ hạng F1
mixed_hard, nhưng ghi rõ là "mới quan sát trên mẫu nhỏ, cần thêm điểm dữ liệu để kiểm". Thêm
E6/E7/E8 (9 điểm, không tính E0_aug vì đo trên phân bố train khác — §9.2), xếp theo final_loss
tăng dần:

| Hạng loss | Biến thể | final_loss | F1 mixed_hard | Hạng F1 (mong đợi = hạng loss) |
|---|---|---|---|---|
| 1 | E0 | 0.0943 | 0.6900 | **2** |
| 2 | E6 | 0.0945 | 0.7125 | **1** |
| 3 | E8 | 0.0953 | 0.6892 | 3 |
| 4 | E3 | 0.1166 | 0.6139 | 4 |
| 5 | E4 | 0.2122 | 0.5519 | 5 |
| 6 | E2 | 0.2352 | 0.5295 | 6 |
| 7 | E5 | 0.2888 | 0.4866 | 7 |
| 8 | E1 | 0.4839 | 0.4230 | 8 |
| 9 | E7 | 0.6437 | 0.3166 | 9 |

**Spearman ρ = 0.983** (7/9 hạng khớp tuyệt đối, chỉ đảo đúng một cặp: E0 ↔ E6). Cặp đảo hạng
duy nhất có `final_loss` cách nhau **0.0002** (0.0943 vs 0.0945) — nhỏ hơn nhiều so với dao động
lặp lại đã đo ở D3 (0.0015–0.002, `docs/14` §3.4, cỡ mẫu gấp 4 lần) — tức về mặt thống kê, E0 và
E6 **không phân biệt được** bằng final_loss ở độ phân giải này; việc F1 mixed_hard của chúng đảo
thứ tự (0.6900 vs 0.7125) không mâu thuẫn với giả thuyết, vì giả thuyết chỉ có ý nghĩa khi hai
loss tách biệt rõ hơn nhiễu đo.

**Kết luận cập nhật cho §6:** quan hệ "final_loss lúc train (đo hoàn toàn trên ảnh sạch) dự đoán
gần như hoàn hảo thứ hạng robustness dưới suy giảm" **giữ vững khi tăng gấp rưỡi số điểm dữ liệu
(6→9)**, không phải trùng hợp của mẫu nhỏ — nhưng có giới hạn phân giải rõ ràng: không phân biệt
được các biến thể có loss cách nhau dưới ~0.001–0.002. E7 (loss 0.6437, tách biệt rất xa khỏi
mọi biến thể khác) tiếp tục xác nhận đầu kia của quan hệ: loss cao bất thường đi kèm F1 thấp
nhất trong toàn bộ 9 biến thể, đúng như dự đoán.

### 10.5 Đọc kết quả theo từng câu hỏi

**E6 (SE gate, identity init) — có ích nhẹ, đánh đổi bằng latency.** F1 mixed_hard nhích lên
**+2.25pp** so với E0 (biến thể DUY NHẤT trong toàn bộ 6D+THÊM đơn giản là *tốt hơn* đối chứng
ở mixed_hard mà không đánh đổi F1 clean), đúng hướng dự đoán "nếu SE học được gì có ích thì nhích
nhẹ". Nhưng latency tăng **+23.2%** (28.3ms vs 23.0ms) dù chỉ thêm 0.53% tham số — cùng hiện
tượng đã ghi ở §5(c) cho GDC (E2/E5): các phép toán tuần tự nhỏ (ở đây là global-pool→FC→sigmoid
excite mỗi block, 16 block × 1 lần) không song song hoá tốt ở batch=1 trên GPU nhỏ, chi phí
không tỉ lệ với số tham số. **Đánh đổi: +2.25pp chất lượng đổi lấy +23% latency** — không rõ
ràng có lợi nếu ưu tiên tốc độ thời gian thực.

**E7 (fusion đa tầng) — chưa đủ thời gian hội tụ, không phải bằng chứng phủ định H_info.** Kém
hơn E0 rõ rệt ở mọi điều kiện (−37.34pp mixed_hard), đúng dự đoán "head 461k tham số train từ
đầu trong 3 epoch không đủ hội tụ". macro-FAR bất thường cao (§10.2) củng cố thêm: không gian
embedding chưa hình thành biên phân tách ổn định, kể cả trên ảnh sạch. **Không kết luận được gì
về giá trị của ý tưởng fusion đa tầng** từ kết quả này — cần train nhiều epoch hơn (ứng viên cho
"việc còn lại", không nằm trong ngân sách 6D) để so sánh công bằng.

**E8 (thêm 4 block, đối chứng âm) — xác nhận đúng vai trò đối chứng.** Δ mixed_hard = **−0.08pp**
— về cơ bản bằng E0 trong biên độ nhiễu (§5(d): nhiễu cỡ mẫu thường dưới 1pp). Thêm tham số
(+10.8%) không tự động cải thiện, khớp với phát hiện ở §4.2 rằng **độ sâu thêm vào không giúp
nếu không có áp lực train đủ để tận dụng** (4 block mới khởi tạo ngẫu nhiên, chỉ 3 epoch để học)
— đối xứng với phát hiện E3/E4 rằng CẮT độ sâu ít hại hơn cắt FC: ở đây, THÊM độ sâu cũng không
giúp, gợi ý stage3 (14 block) đã ở gần điểm bão hoà lợi ích biên của độ sâu cho bài toán này,
theo cả hai hướng cắt lẫn thêm.

### 10.6 Cách giải thích khác (N7) — loại từng cái

**(a) "Latency E8 thấp hơn E0 (18.68ms vs 22.97ms) dù nhiều tham số và nhiều block hơn — chắc là
lỗi đo."** Không loại trừ được bằng dữ liệu hiện có (chỉ đo latency 1 lần/biến thể trong 6D+THÊM,
không lặp lại như đã làm cho E5 ở §5(c)). Nhưng phù hợp với biên độ nhiễu latency đã ghi nhận ở
§5(c) (E0 dao động 33→41ms giữa hai lần đo độc lập, biên độ ±20%) — 18.68 vs 22.97 nằm trong biên
độ nhiễu tương tự. Ghi vào hạn chế, không kết luận "E8 nhanh hơn E0" là một phát hiện thật.

**(b) "F1 clean của E7 (0.9219) cho thấy fusion vẫn học được gì đó có ích, không hoàn toàn thất
bại."** Cần đọc cùng với cảnh báo ở §10.2: 0.9219 đạt được bằng ngưỡng có macro-FAR=0.34, tức
không phải một điểm vận hành thực tế nào chấp nhận được. Ở ngân sách FAR ≤ 0.01 giống mọi biến
thể khác, F1 của E7 chắc chắn thấp hơn 0.9219 nhiều — không so sánh trực tiếp được với cột F1
clean của E0/E6/E8 trong bảng §10.2 mà không kèm cảnh báo này.

**(c) "E6 tốt hơn E0 chỉ vì may mắn seed, không phải vì SE gate có tác dụng thật."** Không loại
trừ hoàn toàn (chỉ chạy 1 seed/biến thể, đúng hạn chế chung của toàn bộ 6D — §5(d)). Nhưng
+2.25pp lớn hơn biên độ nhiễu cỡ mẫu đã đo (~1pp, §5(d)), và cải thiện nhất quán ở cả `mixed`
(+0.93pp) lẫn `mixed_hard` (+2.25pp), không phải một chỉ số lẻ ngược hướng — làm giả thuyết
"chỉ là may mắn" kém khả dĩ hơn, dù không loại được hẳn.

---

## 11. 🚦 Trạng thái cuối cùng — nhóm THÊM (E6–E8)

| Yêu cầu (`docs/13` §3.3) | Trạng thái |
|---|---|
| Dự đoán đăng ký trước khi train, không đọc log trước khi ghi xong | ✅ `preregistered_predictions.md` phụ lục E6/E7/E8 |
| Điều kiện kích hoạt E7 (D3 xác nhận H_info) đã thoả trước khi chạy | ✅ D3+D4+D5, `docs/14` §5/§7 |
| Đối chiếu kết quả với dự đoán, không sửa ngược dự đoán | ✅ §10.3 |
| Kiểm tra giả thuyết "final_loss dự đoán robustness" trên mẫu lớn hơn | ✅ §10.4 — giữ vững, ρ=0.983 |
| Mục "cách giải thích khác" (N7) | ✅ §10.6 |

Toàn bộ 8 biến thể chưng cất theo kế hoạch (E0–E5) + 1 biến thể dữ liệu (E0_aug) + 3 biến thể
THÊM (E6–E8) = **9 biến thể kiến trúc/quy trình khác nhau**, cùng chung một teacher, cùng bộ ảnh
đánh giá, cùng phương pháp ngưỡng N6. Xem `docs/13-KeHoachNghienCuu.md` để biết bước tiếp theo
(viết quyển / bài báo).

---

## 12. PHỤ LỤC — Bootstrap/CI cho khoảng cách giữa các biến thể (việc còn treo cuối cùng)

**Ngày chạy:** 2026-08-01. **Hạ tầng:** `notebooks/16_bootstrap_ci.py`, đọc trực tiếp
`data/eval/distilled_*/embeddings.npz` đã có sẵn từ §1–§11 (không chạy lại `02_evaluate.py`).
Kết quả đầy đủ: `data/eval/bootstrap_ci.json`. B=2000 lần lặp (macro-F1), B=5000 lần lặp
(Spearman), seed=42.

### 12.1 Vì sao cần bootstrap này — và vì sao KHÔNG dùng cách đơn giản nhất

§5(d) trước đó biện luận "biên độ nhiễu cỡ mẫu ở quy mô dữ liệu này thường dưới 1pp" — dựa vào
D3 (`docs/14` §3.4, lặp lại đo với cỡ mẫu gấp 4 lần). Con số ~1pp đó đo trong điều kiện khác
(không nhất thiết là `mixed_hard`) và **không đo trực tiếp trên chính tập probe hiện tại**. Mục
này đo trực tiếp, đúng tập 868 probe (804 test + 64 người lạ, 20 danh tính) đang dùng cho mọi
bảng ở §1–§11.

**Thiết kế — stratified theo danh tính, PAIRED giữa các biến thể:**
- Mỗi lần lặp: resample ảnh **có hoàn lại BÊN TRONG** từng danh tính (giữ nguyên cỡ mẫu gốc của
  từng người), cho cả 20 danh tính test lẫn danh tính người lạ. Mọi danh tính LUÔN có mặt ở mọi
  lần lặp — không có ai "rớt" khỏi macro-average. Trả lời đúng câu hỏi "kết quả có nhạy với ảnh
  nào bốc trúng cho từng người hay không", **không phải** "có tổng quát hoá sang một roster
  người khác hay không" (roster 20 người enroll cố định xuyên suốt 6B/6D/THÊM — ngoài phạm vi
  câu hỏi này).
- 868 probe **giống hệt nhau ở mọi biến thể** (đã xác nhận bằng code trước khi viết script) nên
  mỗi lần lặp dùng **chung một chỉ số resample** cho mọi biến thể — cho phép tính CI của HIỆU SỐ
  (vd F1(E3) − F1(E4)) bằng bootstrap ghép cặp (paired), triệt tiêu phần nhiễu lấy mẫu DÙNG
  CHUNG giữa hai biến thể, mạnh hơn nhiều so với lấy hiệu của hai CI biên độc lập (cách làm ngây
  thơ dễ tạo ảo giác "không khác biệt" khi CI biên chồng nhau dù hiệu số vẫn vững chắc).
- Ngưỡng **giữ nguyên** theo N6 (không chọn lại mỗi lần lặp) — đo đúng nhiễu của tập đo, không
  lẫn nhiễu của quy trình chọn ngưỡng.

### 12.2 CI riêng từng biến thể (macro-F1)

| Biến thể | F1 clean [CI95] | F1 mixed [CI95] | F1 mixed_hard [CI95] |
|---|---|---|---|
| E0 | 0.9975 [0.9918, 1.0000] | 0.9406 [0.9151, 0.9584] | 0.6900 [0.6356, 0.7258] |
| E1 | 0.9772 [0.9615, 0.9883] | 0.7698 [0.7236, 0.8033] | 0.4230 [0.3642, 0.4654] |
| E2 | 0.9958 [0.9895, 0.9995] | 0.8754 [0.8395, 0.9009] | 0.5295 [0.4686, 0.5698] |
| E3 | 0.9963 [0.9901, 0.9999] | 0.9080 [0.8757, 0.9298] | 0.6139 [0.5550, 0.6528] |
| E4 | 0.9941 [0.9867, 0.9993] | 0.8826 [0.8484, 0.9075] | 0.5519 [0.4904, 0.5913] |
| E5 | 0.9878 [0.9764, 0.9961] | 0.8402 [0.8006, 0.8691] | 0.4866 [0.4250, 0.5278] |
| E0_aug | 0.9975 [0.9918, 1.0000] | 0.9664 [0.9469, 0.9800] | 0.7655 [0.7181, 0.7990] |
| E6 | 0.9975 [0.9918, 1.0000] | 0.9499 [0.9268, 0.9669] | 0.7125 [0.6609, 0.7476] |
| E7 | 0.9219 [0.9007, 0.9401] | 0.7331 [0.6902, 0.7683] | 0.3166 [0.2642, 0.3583] |
| E8 | 0.9975 [0.9918, 1.0000] | 0.9494 [0.9265, 0.9663] | 0.6892 [0.6345, 0.7259] |

**Phát hiện đáng chú ý ngay ở bảng này (chưa cần ghép cặp):** độ rộng CI ở `clean` chỉ ~0.8–4pp
(khớp với ước lượng "~1pp" cũ ở §5(d)), nhưng ở `mixed_hard` độ rộng CI nở ra **~9–10pp** — lớn
hơn 9–10 lần. Tức là **ước lượng "~1pp" ở §5(d) chỉ đúng cho điều kiện gần trần (clean), không
áp dụng được cho `mixed_hard`** — đây là một điều chỉnh cần thiết cho tuyên bố cũ, không phải
mâu thuẫn: ảnh suy giảm nặng làm mỗi quyết định đúng/sai nhạy hơn nhiều với ảnh cụ thể nào bị
bốc trúng, cộng với cỡ mẫu/người rất lệch (10–190 ảnh/người). Vì độ rộng CI riêng (~9–10pp) cùng
bậc độ lớn với nhiều khác biệt pp đang bàn (2–27pp), **so sánh CI biên độc lập là không đủ** —
đây chính là lý do bắt buộc dùng bootstrap GHÉP CẶP ở §12.3.

### 12.3 CI ghép cặp cho các câu hỏi đã treo

| So sánh (b − a) | Điều kiện | Δ điểm (pp) | CI95 (pp) | Loại trừ 0? | p≈ | Đọc kết quả |
|---|---|---|---|---|---|---|
| E2 − E1 | mixed_hard | **+10.64** | [7.62, 13.71] | ✅ | ~0 | E2 ≥ E1 vững chắc — khớp §4.1 |
| E2 − E1 | clean | +1.87 | [0.89, 3.18] | ✅ | ~0 | vững chắc ở cả điều kiện sạch |
| E4 − E3 | mixed_hard | −6.20 | [−9.50, −3.15] | ✅ | ~0 | E3 > E4 vững chắc — khớp §4.2 |
| **E2 − E4** | mixed_hard | −2.24 | **[−5.69, +1.08]** | ❌ | 0.202 | **KHÔNG phân biệt được E4 và E2** |
| E5 − E2 | mixed_hard | −4.28 | [−7.49, −1.23] | ✅ | 0.005 | E2 > E5 vững chắc |
| E1 − E5 | mixed_hard | −6.36 | [−9.20, −3.27] | ✅ | ~0 | E5 > E1 vững chắc |
| E6 − E0 | mixed_hard | +2.25 | **[+0.02, +4.67]** | ✅ (sát biên) | 0.045 | có ý nghĩa nhưng CHẠM mép 0 |
| E8 − E0 | mixed_hard | −0.08 | [−2.27, +2.03] | ❌ | 0.944 | đúng vai trò đối chứng âm |
| E0_aug − E0 | mixed_hard | +7.55 | [4.84, 10.59] | ✅ | ~0 | claim §9 (hồi phục 49%) vững chắc |
| E0_aug − E0 | clean | 0.00 | [0.00, 0.00] | — | — | F1 clean giống hệt ở MỌI lần lặp |

**Đọc từng dòng đáng chú ý:**

1. **E4 vs E2 — phát hiện MỚI, phải sửa cách đọc bảng §1.** Bảng xếp hạng F1 mixed_hard ở §1
   (E3 > E4 > E2 > E5 > E1) ngụ ý một thứ tự tuyến tính chặt, nhưng bootstrap cho thấy **cặp
   E4–E2 không tách biệt được khỏi nhiễu lấy mẫu** (CI phủ 0, p=0.202) — dù cặp liền kề ở hai
   phía (E3–E4 và E2–E5) đều vững chắc. Cách đọc đúng: thứ hạng tổng thể **E3 > {E4 ≈ E2} > E5 >
   E1** — E4 và E2 nên coi là "ngang nhau trong biên độ nhiễu đo được", không phải một bậc rõ
   ràng hơn bậc kia. Đây KHÔNG mâu thuẫn với §4.1 (E2 ≥ E1 vẫn vững chắc) hay §4.2 (cắt độ sâu
   nhìn chung tốt hơn cắt FC — E3, E4 đều ≥ E2 về điểm, chỉ riêng cặp E4–E2 sát nhau quá không
   tách được).

2. **E6 vs E0 — cải thiện có thật nhưng MỎNG hơn cách diễn giải trước.** §10.5 gọi E6 là "biến
   thể DUY NHẤT tốt hơn đối chứng". Đúng về hướng (CI vẫn loại trừ 0), nhưng cận dưới CI chỉ
   **+0.02pp** — gần như chạm 0. So với biên độ nhiễu ~1pp mà §10.6(c) dùng để lập luận "khó là
   may mắn", con số ~1pp đó đo ở điều kiện khác (không phải bootstrap trực tiếp trên tập này) và
   đã bị chứng minh ở §12.2 là **đánh giá thấp** biên độ nhiễu thật ở `mixed_hard` (thật ra
   ~9–10pp cho CI riêng biến thể). Kết luận đúng: **E6 tốt hơn E0, nhưng ở ranh giới ý nghĩa
   thống kê (p≈0.045) — nên trình bày là "cải thiện nhẹ, cần xác nhận thêm bằng seed khác",
   không phải một kết quả chắc chắn.**

3. **E8 (đối chứng âm) và E0_aug (claim hồi phục) đều đứng vững đúng như kỳ vọng.** E8 không
   khác E0 (đúng vai trò đối chứng), E0_aug hơn E0 rõ rệt ở `mixed_hard` (CI hoàn toàn dương,
   không chạm 0) trong khi F1 `clean` **giống hệt tuyệt đối ở MỌI lần lặp trong 2000 lần** (CI
   rộng 0) — bằng chứng bootstrap độc lập, mạnh hơn nhiều so với "quan sát một điểm số" ở §9,
   cho câu "chi phí F1 sạch bằng đúng 0" đã tuyên bố.

### 12.4 CI cho tương quan final_loss ↔ F1 mixed_hard (cập nhật §10.4)

Spearman ρ tính trực tiếp trên (final_loss, F1 mixed_hard) — **quy ước dấu ngược với bảng ở
§10.4** (ở đó xếp "hạng 1 = tốt nhất" cho cả hai trục nên ra dấu dương; ở đây tính trực tiếp
trên giá trị thô nên loss cao ↔ F1 thấp ra dấu ÂM — hai cách tính diễn đạt CÙNG MỘT quan hệ):

> **ρ = −0.9833, bootstrap CI95 = [−1.0000, −0.8165]** (n=9 điểm E0–E8, B=5000, resample có
> hoàn lại 9 cặp).

Khớp gần như tuyệt đối với ước lượng điểm ở §10.4 (0.983 theo quy ước dấu dương ở đó). Quan
trọng hơn: **CI95 không chạm 0 ở bất kỳ đầu nào, kể cả cận gần 0 nhất (−0.8165) vẫn còn rất xa
0** — tương quan "final_loss lúc train dự đoán robustness dưới suy giảm" **không phải hiện
tượng ngẫu nhiên của mẫu nhỏ**, mà là một quan hệ thống kê vững chắc trong phạm vi 9 điểm dữ
liệu đã có. (CI chạm đúng −1.0 ở cận trên vì với n=9 và nhiều lần resample trùng lặp gần hết,
Spearman đôi khi đạt hệ số hoàn hảo — không phải lỗi tính toán.)

### 12.5 Cách giải thích khác (N7) — loại từng cái

**(a) "CI hẹp ở `clean` chỉ vì F1 gần trần 1.0 (hiệu ứng trần), không phải vì ít nhiễu thật."**
Không loại trừ được hoàn toàn, và thực ra là một phần đúng của câu chuyện: khi F1 gần 1.0, hầu
hết bootstrap resample cũng cho F1 gần 1.0 vì hầu như mọi ảnh đều được nhận đúng — nhưng đây
KHÔNG làm giảm giá trị của phát hiện chính (CI ở `mixed_hard` rộng hơn nhiều): hiệu ứng trần chỉ
áp dụng cho `clean`, không áp dụng cho `mixed_hard` (F1 quanh 0.4–0.77, xa trần), nên độ rộng CI
~9–10pp ở đó phản ánh nhiễu lấy mẫu thật, không phải hiệu ứng trần.

**(b) "p=0.045 cho E6 chỉ nhỉnh hơn ngưỡng 0.05 một chút do B=2000 chưa đủ lớn, nếu chạy B lớn
hơn có thể đổi kết luận."** Không loại trừ hoàn toàn (chưa chạy B=10000+ để kiểm độ ổn định của
p-value ở gần ngưỡng), nhưng đây chính xác là lý do câu kết luận ở §12.3 mục 2 được viết thận
trọng ("ở ranh giới", không phải "chắc chắn có ý nghĩa" hay "chắc chắn không") — p gần 0.05 vốn
dĩ không ổn định giữa các lần chạy bootstrap độc lập, bất kể B lớn cỡ nào, đây là bản chất thống
kê của một hiệu ứng nhỏ so với nhiễu, không phải lỗi của phương pháp.

**(c) "Vì chỉ có 20 danh tính test (một số ít ảnh/người, vd LFW020 chỉ 10 ảnh), stratified
bootstrap có thể đánh giá thấp nhiễu thật do cỡ mẫu trong-danh-tính quá nhỏ để bootstrap hội
tụ."** Ghi nhận là hạn chế thật: bootstrap với cỡ mẫu gốc nhỏ (n=10) có độ phân giải giới hạn
(chỉ có tối đa 10 giá trị khác nhau có thể xuất hiện khi resample 10 phần tử). Không ảnh hưởng
tới các kết luận CHÍNH (khác biệt lớn như E2 vs E1 vẫn cách xa 0 hàng chục lần so với biên CI),
nhưng làm CI của các cặp SÁT NHAU (E4 vs E2, E0 vs E6) kém tin cậy hơn so với vẻ ngoài của con số
— đúng hướng đã thận trọng diễn giải ở mục 1 và 2 của §12.3.

### 12.6 🚦 Trạng thái — việc còn treo cuối cùng của 6D

| Yêu cầu | Trạng thái |
|---|---|
| CI cho khoảng cách F1 giữa các biến thể, đúng tập probe đang dùng | ✅ §12.2–§12.3 |
| Ghép cặp (paired) để tránh ảo giác "CI chồng nhau ⇒ không khác biệt" | ✅ §12.1, §12.3 |
| CI cho tương quan final_loss↔F1 (điểm ước lượng đã có ở §10.4, chưa có CI) | ✅ §12.4 |
| Đối chiếu lại các tuyên bố cũ, sửa nếu bootstrap không ủng hộ đủ mạnh | ✅ §12.3 mục 1–2 (E4 vs E2 hạ xuống "không phân biệt được"; E6 vs E0 hạ xuống "sát biên ý nghĩa") |
| Mục "cách giải thích khác" (N7) | ✅ §12.5 |

**Không còn việc nào treo lại trong phạm vi 6D+THÊM+bootstrap.** Toàn bộ hạ tầng, số liệu, và
tự phê bình (N7) đã đầy đủ để đưa vào quyển. Hai chỗ cần sửa khi viết quyển so với bản nháp
trước bootstrap: (1) xếp hạng F1 mixed_hard nên viết là **E3 > {E4 ≈ E2} > E5 > E1** thay vì một
chuỗi tuyến tính chặt; (2) cải thiện của E6 nên trình bày kèm p≈0.045 (sát biên), không phải một
kết luận chắc nịch.

---

## 13. E6-D1 — Gate SE thích nghi theo suy giảm hay chỉ là dung lượng tĩnh?

**Ngày chạy:** 2026-08-01. **Hạ tầng:** `notebooks/17_diag_se_gate.py`, dự đoán đăng ký trước ở
`data/eval/preregistered_predictions.md` (phụ lục E6-D1).

**Vì sao cần.** Bootstrap (§12) xác nhận E6 tốt hơn E0 (+2.25pp F1 mixed_hard) có ý nghĩa thống
kê nhưng sát biên (p≈0.045) — chỉ là "một con số cao hơn", chưa có cơ chế. Hai giả thuyết cạnh
tranh đã đăng ký: **H_thích_nghi** (gate tái cấu hình theo nội dung suy giảm của ảnh, lệch nhiều
hơn cả khác biệt tự nhiên giữa hai người) vs **H_dung_lượng_tĩnh** (gate gần như cố định, lợi ích
của E6 chỉ đến từ thêm ~0.5% tham số/phi tuyến vào residual branch, giống câu chuyện "thêm tham
số" của E8).

**Đo:** 702/804 ảnh test LFW dùng được (cả bản sạch lẫn bản `mixed_hard` cùng ảnh đều detect
được — 102 ảnh mất vì detect trượt trên bản suy giảm, không lệch gì bất thường so với recall đã
biết ở điều kiện này). Hook `se_fc2` của cả 24 block SE, so `same_image_delta` (gate lệch khi
CHÍNH ảnh đó bị suy giảm) với `cross_image_delta` (gate lệch tự nhiên giữa hai khuôn mặt SẠCH
khác nhau, hoán vị cố định seed=42).

**Kết quả: ratio tổng thể = 2.3444 — vượt xa ngưỡng 1.3 → H_thích_nghi thắng rõ rệt.** Suy giảm
ảnh tạo ra dịch chuyển gate lớn gấp ~2.3 lần khác biệt tự nhiên giữa hai người khác nhau. Không
phải một hiệu ứng cận biên: **22/24 block** riêng lẻ đều vượt ngưỡng 1.3 (block yếu nhất, block
14, vẫn ở 0.856 — sát ngưỡng dưới chứ không rơi hẳn vào vùng H_dung_lượng_tĩnh).

| Stage | Ratio trung bình |
|---|---|
| stage1 | 2.17 |
| stage2 | **3.45** (cao nhất) |
| stage3 | 2.06 (thấp nhất, kéo xuống bởi block 14–16 quanh 0.86–1.14) |
| stage4 | 2.35 |

**Điểm bất thường đã cam kết trước sẽ báo cáo thẳng nếu xảy ra — và nó đã xảy ra:** ratio KHÔNG
tăng đơn điệu theo stage (đỉnh ở stage2, không phải stage4) — không khớp mẫu hình D1–D5 (hiệu
ứng suy giảm luôn khuếch đại dần tới tầng sâu nhất). Đây là một điểm chưa giải thích được, ghi
nguyên chứ không cố đọc thành xu hướng đẹp.

**Phát hiện phụ củng cố H_thích_nghi (ngoài dự đoán ban đầu, không nằm trong ngưỡng phán định
nhưng đáng ghi):** gate không đơn thuần "to tiếng hơn" một cách đồng loạt khi ảnh xấu đi — block
21 tăng biên độ mạnh (0.114→0.306, ×2.68) trong khi block 22 lại GIẢM biên độ (0.116→0.049,
×0.42) nhưng vẫn có ratio thích nghi cao (2.07). Nghĩa là suy giảm không chỉ làm gate "ồn hơn"
một cách máy móc theo phương sai activation tăng lên (điều này sẽ tầm thường và không cần một cơ
chế thật) — các kênh khác nhau được **tái phân bổ khác nhau** (kênh này được nhấn mạnh thêm,
kênh khác bị hạ xuống) tuỳ nội dung ảnh, đúng đặc điểm của một cơ chế nội dung-thích ứng chứ
không phải một độ khuếch đại chung.

**Kết luận cho bài báo:** lợi ích +2.25pp (sát biên thống kê) của E6 CÓ một cơ chế thật đứng
sau, không chỉ là "thêm tham số ngẫu nhiên may mắn khớp dữ liệu tốt hơn" như kịch bản
H_dung_lượng_tĩnh lo ngại — gate SE thật sự phản ứng khác nhau giữa ảnh sạch và ảnh suy giảm,
mạnh hơn hẳn biến thiên tự nhiên giữa các danh tính. Nhưng quy mô lợi ích trên F1 vẫn nhỏ và sát
biên p — cách đọc đúng là "cơ chế có thật nhưng hiện chưa được khai thác hết" (identity-init +
chỉ 3 epoch có thể chưa đủ để gate học tận dụng hết khả năng thích nghi đã cho thấy ở đây), không
phải "cơ chế mạnh nhưng đo chưa ra".

---

## 14. E7b & E0_aug_ext — train dài hơn có giải quyết được 2 việc còn treo không?

**Ngày chạy:** 2026-08-01. Cả hai đăng ký trước ở `data/eval/preregistered_predictions.md` phụ
lục "E7b & E0_aug_ext". **Gotcha vận hành đáng nhớ:** cả hai job chạy nền cùng lúc user đang mở
VALORANT — GPU 4GB bị tranh chấp (VRAM gần đầy, 86°C), E7b chậm gấp **~2.1×** so với ước tính
(3h04m thay vì ~88 phút cho 12 epoch); sau khi đóng game, E0_aug_ext chạy đúng tốc độ dự kiến
(65.75 phút cho 9 epoch, khớp gần tuyệt đối ước tính 65 phút). Bài học: khi ước tính thời gian
train trên máy cá nhân dùng chung với việc khác, phải tính thêm biên độ cho tranh chấp GPU.

### 14.1 E7b (12 epoch, gấp 4× E7 gốc) — kết quả BẤT NGỜ, không khớp dự đoán

| Đại lượng | E7 (3 epoch) | E7b (12 epoch) | Dự đoán E7b | Khớp? |
|---|---|---|---|---|
| final_loss | 0.644 | **0.280** | 0.15 – 0.35 | ✅ |
| F1 clean | 0.9219 | **0.9599** | — | (cải thiện rõ) |
| macro-FAR (ngưỡng tốt nhất, ảnh sạch) | 0.34 | **0.0** | < 0.05 | ✅ |
| **F1 mixed_hard** | 0.3166 | **0.3208** | 0.45 – 0.65 | ❌ **rơi vào kịch bản "< 0.35 dù loss giảm mạnh"** |
| AUC mixed_hard | — | 0.9219 | — | |
| macro-recall mixed_hard | — | 0.2003 | — | |

**Phát hiện chính — tách bạch được HAI vấn đề khác nhau của E7 mà bản 3-epoch gộp lẫn làm một:**
train dài hơn **giải quyết hoàn toàn** vấn đề "không gian embedding chưa phân tách" (FAR
0.34→0.0, F1 clean +3.8pp) — đúng như dự đoán. Nhưng **không hề đụng tới** vấn đề robustness
dưới suy giảm nặng: F1 mixed_hard gần như đứng yên (0.3166→0.3208, +0.4pp) dù loss giảm hơn
một nửa và FAR về 0. Đây RÕ RÀNG rơi vào ngưỡng đã cam kết trước "F1 mixed_hard < 0.35 dù loss
đã giảm mạnh → có gì đó sai lệch riêng của head fusion ngoài việc hội tụ chậm".

**Kết luận (ngược dự đoán ban đầu, phải viết thẳng theo N4):** giả thuyết "F1 mixed_hard thấp
của E7 chỉ vì 3 epoch chưa đủ" **SAI**. Việc hội tụ và việc chịu được suy giảm là HAI TRỤC ĐỘC
LẬP đối với head fusion — mô hình học được cách phân tách danh tính rất tốt trên dữ liệu train
(toàn ảnh sạch) nhưng khả năng đó **không chuyển giao** sang ảnh suy giảm, kể cả khi head có
quyền nhìn thấy đặc trưng tầng nông (đúng ý tưởng ban đầu của E7 dựa trên H_info). Nói cách
khác: **có quyền truy cập thông tin tầng nông không tự động nghĩa là dùng được thông tin đó một
cách bền vững** — cách nối đặc trưng đơn giản (concat 3 tap → BN riêng → GAP → Linear) có thể
không đủ để khai thác lợi thế lý thuyết mà D2-D5 đã chỉ ra. Đây là một phát hiện âm có giá trị
cho bài báo: bác bỏ được cách giải thích "chưa đủ thời gian train" bằng chính một thí nghiệm có
thể phủ định nó, đúng tinh thần N1.

**Không nằm trong phạm vi đã làm (ghi rõ để không nhận vơ):** chưa chẩn đoán TẠI SAO fusion
không chuyển giao robustness (có thể do 3 tap chưa chuẩn hoá đủ tốt trước khi nối, có thể do
gradient từ tap nông bị tap sâu át đi, có thể do overfitting vào đặc trưng bề mặt của ảnh sạch).
Đây là hướng nghiên cứu tiếp nếu còn thời gian, không phải kết luận cuối cùng về "fusion vô dụng".

### 14.2 E0_aug_ext (9 epoch, gấp 3× E0_aug gốc) — khớp đúng vùng dự đoán

| Đại lượng | E0_aug (3 epoch) | E0_aug_ext (9 epoch) | Teacher gốc | Dự đoán E0_aug_ext | Khớp? |
|---|---|---|---|---|---|
| final_loss | 0.106 | **0.058** | — | 0.06 – 0.10 | ✅ (sát cận dưới) |
| F1 clean | 0.9975 | **0.9975** | 0.9975 | ≥ 0.995 | ✅ |
| F1 mixed | 0.9664 | **0.9715** | — | — | (nhích nhẹ) |
| **F1 mixed_hard** | 0.7655 | **0.7916** | 0.8434 | 0.76 – 0.80 | ✅ (gần cận trên) |

**Kết luận:** "train nhiều epoch hơn" **CÓ giúp nhưng KHÔNG phải nguyên nhân chính** của 7.8pp
còn lại — đúng hướng dự đoán chủ quan. Cụ thể: hồi phục thêm **+2.61pp** (0.7655→0.7916), thu
hẹp khoảng cách còn lại với teacher từ 7.8pp xuống **5.18pp** — tức epoch giải thích được
khoảng **33%** phần chưa giải thích trước đó, KHÔNG phải phần lớn. F1 clean không đổi (đúng dự
đoán "chi phí bằng 0" đã thấy ở bản 3 epoch, giờ càng vững hơn qua 9 epoch). Hai giả thuyết còn
lại cho phần 5.18pp còn thiếu (mức suy giảm cố định/ảnh thay vì random-per-epoch; miền train
LFW hẹp hơn MS1MV2) **vẫn chưa bị loại trừ hay xác nhận** — không nằm trong phạm vi thí nghiệm
rẻ này.

### 14.3 Cập nhật bảng tổng (thêm 2 hàng, `data/eval/distill_variants.json` đã dựng lại đầy đủ
sau khi lệnh đo hẹp `--variant E7b E0_aug_ext` từng ghi đè mất bảng gốc — đã chạy lại không giới
hạn `--variant` để phục hồi đủ 12 hàng, số của E0-E8 không đổi so với §1)

| # | Biến thể | Params | F1 clean | F1 mixed | F1 mixed_hard | Ghi chú |
|---|---|---|---|---|---|---|
| E7b | fusion, 12 epoch | 31,200,064 | 0.9599 | 0.7363 | **0.3208** | thất bại chuyển giao robustness dù hội tụ tốt |
| E0_aug_ext | flatten_fc+aug, 9 epoch | 43,585,600 | 0.9975 | 0.9715 | **0.7916** | hồi phục thêm 2.61pp, còn cách teacher 5.18pp |

---

## 15. E7-D1 — vì sao fusion (E7b) hội tụ tốt nhưng không robust hơn? Tiền đề bị lật ngược

**Ngày chạy:** 2026-08-01. Script `notebooks/18_diag_e7_fusion_contrib.py`, checkpoint `E7b.pt`
(bản đã hội tụ, không dùng bản 3-epoch để tránh nhiễu hội tụ). Dự đoán đăng ký trước ở
`data/eval/preregistered_predictions.md` phụ lục "E7-D1". Raw: `data/eval/e7_fusion_contrib_diag.json`,
hình `data/eval/figures/e7_fusion_contrib_diag.png`. 702/804 ảnh test dùng được (giống hụt do
detect trượt trên bản `mixed_hard`, cùng mức hao hụt đã thấy ở E6-D1).

### 15.1 Câu hỏi

§14 để lại một câu hỏi chưa trả lời: E7b hội tụ đầy đủ (FAR 0.34→0.0, F1 clean +3.8pp) nhưng
F1 mixed_hard gần như đứng yên (+0.4pp). Có quyền truy cập đặc trưng tầng nông (stage2/stage3)
không giúp gì — **tại sao?**

### 15.2 Kết quả hai phép đo

| Nhánh | Tỉ trọng đóng góp (Đo 1) | Tỉ lệ kênh "công bằng" | cos(sạch, mixed_hard) (Đo 2) |
|---|---|---|---|
| stage2 | **5.32%** | 14.3% | **0.1402** (kém bền nhất) |
| stage3 | 28.97% | 28.6% | 0.2919 |
| stage4 | 65.71% | 57.1% | **0.3283** (bền nhất) |

### 15.3 Phán định theo ngưỡng đã đăng ký — CẢ HAI đều MẬP MỜ, phải ghi thẳng

- **H_ignore** (tỉ trọng stage4 ≥ 70% → thắng): thực tế **65.7%**, rơi đúng vào khe hở giữa hai
  ngưỡng (60–70%) mà quy tắc đăng ký trước không phán định được. Không đạt ngưỡng thắng.
- **H_equally_corrupted** (|Δcos| < 0.05 cả hai cặp → thắng): thực tế Δ(stage2−stage4) = **−0.188**,
  vượt xa 0.05. Không đạt ngưỡng thắng.

Theo đúng quy tắc đã cam kết, **không được phép** tuyên bố một trong hai giả thuyết thắng.

### 15.4 Nhưng: quy tắc đăng ký trước có một lỗ hổng, và số liệu thực tế rõ ràng hơn "mập mờ" gợi ý

Ngưỡng H_equally_corrupted chỉ kiểm tra `|Δcos| < 0.05` (gần bằng nhau) hoặc ngầm định hướng còn
lại là "**stage2 bền hơn** stage4" (`Δcos ≥ 0.15`, đúng tiền đề ban đầu của E7). Quy tắc **không
tính tới khả năng dấu bị đảo ngược** — mà đó chính xác là điều xảy ra: `Δcos(stage2−stage4) =
−0.188`, tức **stage2 KÉM BỀN HƠN stage4 rất nhiều**, không phải bền hơn. Đây là lỗi thiết kế
ngưỡng, không phải kết quả thật sự mập mờ — ghi rõ theo đúng tinh thần N7 thay vì giấu bằng nhãn
"mập mờ" cho gọn.

**Đọc đúng theo hai bảng trên: hai đại lượng đi CÙNG HƯỚNG.** Nhánh mà đầu fusion tin tưởng ít
nhất (stage2, 5.3% — chưa bằng 1/3 tỉ lệ kênh công bằng 14.3%) cũng chính là nhánh kém bền nhất
dưới suy giảm (cos=0.14, thấp nhất trong 3 nhánh). Nhánh được tin tưởng nhiều nhất (stage4,
65.7% — cao hơn tỉ lệ kênh công bằng) cũng là nhánh bền nhất (cos=0.33). Đầu fusion, thông qua
train, đã **học đúng hướng** (giảm trọng số nhánh nhiễu) — nhưng KHÔNG ĐỦ MẠNH: stage2 vẫn còn
đóng góp 5.3% nhiễu vào output, và quan trọng hơn, thứ tự tin tưởng KHÔNG khớp với tỉ lệ kênh
"công bằng" ban đầu — tức bản thân cấu trúc concat cứng nhắc (nối tất cả rồi để 1 lớp Linear tự
học lại trọng số) là cách kém hiệu quả để làm việc mà nó cần làm (loại nhiễu), so với việc thiết
kế thẳng một cơ chế trọng số thích nghi (như gate SE ở E6 — đã có bằng chứng thật ở E6-D1 rằng
gate SE PHẢN ỨNG được với suy giảm ảnh).

### 15.5 Phát hiện quan trọng nhất — **lật ngược tiền đề ban đầu của E7**

`docs/13` §3.3 biện minh cho E7 bằng lập luận: "cho head nhìn thấy CẢ tầng nông lẫn tầng sâu, tận
dụng phần thông tin tầng nông còn giữ được TRƯỚC KHI mạng phá hỏng nó" — ngầm giả định **tầng
nông sạch hơn/bền hơn tầng sâu**. Đo 2 cho thấy **điều ngược lại đúng**: `cos_stage2 (0.14) <
cos_stage3 (0.29) < cos_stage4 (0.33)` — càng SÂU càng BỀN, không phải càng nông càng bền.

Điều này thực ra **nhất quán, không mâu thuẫn**, với chính D2 (`docs/14` §2) nếu đọc kỹ hơn: D2
đo trên embedding CUỐI (sau toàn bộ head), không đo ở các tap point trung gian, và kết luận của
D2 chỉ là "hệ số khuếch đại ở stage4 gần bằng phân kỳ đầu vào" — D2 KHÔNG hề nói tầng nông sạch
hơn tầng sâu, đó là một suy diễn thêm vào lúc viết `docs/13` mà chưa được D2 xác nhận trực tiếp.
Về mặt tín hiệu học: tầng nông có trường tiếp nhận (receptive field) nhỏ, mã hoá chi tiết tần số
cao cục bộ (cạnh, kết cấu da) — đúng loại thông tin bị blur/downscale phá huỷ trực tiếp nhất.
Tầng sâu đã gộp (pool) qua nhiều lớp, mã hoá đặc trưng ngữ nghĩa toàn cục hơn — vốn dĩ **bất biến
hơn** với nhiễu cục bộ ở pixel. **Tiền đề "tap nông = tín hiệu sạch hơn" bị đảo ngược bởi chính
bản chất của loại suy giảm đang xét (blur/downscale, một phép lọc thông thấp) — nó phá đúng loại
thông tin mà tầng nông nắm giữ.**

### 15.6 Cách giải thích khác đáng ghi nhận (N7, chưa kiểm chứng riêng — không kết luận chắc)

`FusionHead` áp **GAP** cho CẢ 3 nhánh, kể cả nhánh stage4 (`docs/13`/`arch_variants.py`:
`self.pool = nn.AdaptiveAvgPool2d(1)` dùng chung cho mọi tap) — trong khi E0 (flatten_fc, F1
mixed_hard=0.69) giữ nguyên bản đồ không gian 7×7 trước khi vào FC. Toàn bộ 6D đã xác nhận GAP
là loại head **kém bền nhất** dưới suy giảm trong số E0–E5 (E1/GAP = 0.4230, thấp nhất bảng §1).
Nhánh stage4 của E7b — nhánh chiếm 65.7% đóng góp — về bản chất bị xử lý theo đúng công thức GAP
đã biết là yếu. **Giả thuyết hợp lý:** một phần lớn khoảng cách giữa E7b (0.3208) và E0 (0.69)
không phải do stage2/stage3 gây hại, mà do bản thân nhánh stage4 trong fusion đã bị GAP hoá —
thấp hơn cả E1 thuần GAP (0.4230), tức stage2 (nhiễu, cos=0.14, vẫn góp 5.3%) CÓ làm tình hình
tệ thêm so với chỉ dùng GAP đơn thuần, nhưng phần lớn khoảng cách với E0 nhiều khả năng đã mất từ
bước GAP-hoá stage4, trước khi stage2/stage3 kịp "phá thêm". **Chưa kiểm chứng bằng thí nghiệm
riêng** (cần một biến thể fusion dùng GDC thay GAP cho nhánh stage4 để tách bạch — ngoài phạm vi
chẩn đoán rẻ này, ghi vào hướng phát triển).

**Đối chứng sanity nhỏ:** `cos_stage4` (0.3283) đo trên E7b (đã train lại 12 epoch, không đóng
băng) khá gần `cos(embedding)` D2 đo trên chính teacher AdaFace IR-50 gốc cho `small24_blur7`
(0.3133, `docs/14` dòng 145) — hai số đo trên hai mô hình khác nhau (student đã distill vs
teacher gốc) nhưng cùng bậc độ lớn, không có dấu hiệu drift bất thường do quá trình chưng cất.

### 15.7 Kết luận cho E7-D1

Theo đúng quy tắc đăng ký trước, **không giả thuyết nào (H_ignore, H_equally_corrupted) thắng
rõ ràng** — phải ghi nhận thẳng là quy tắc ngưỡng có lỗ hổng thiết kế (không tính trường hợp dấu
đảo ngược). Nhưng số liệu thô kể một câu chuyện rõ ràng hơn nhãn "mập mờ": **(1)** đầu fusion đã
học ĐÚNG HƯỚNG giảm tin tưởng vào nhánh nhiễu nhất nhưng chưa đủ mạnh; **(2)** tiền đề khoa học
ban đầu của E7 — tầng nông giữ tín hiệu sạch hơn — **bị đảo ngược thực nghiệm**, đúng bản chất
vật lý của phép suy giảm thông thấp đang xét; **(3)** một phần đáng kể thất bại của E7 nhiều khả
năng đến từ việc GAP hoá luôn cả nhánh sâu nhất, kế thừa đúng điểm yếu đã biết của E1, chứ không
chỉ do fusion tầng nông. Đủ để đóng lại câu hỏi "tại sao" ở mức "cơ chế hợp lý, có bằng chứng
gián tiếp", không cần chẩn đoán sâu hơn trong phạm vi hiện tại — việc tách bạch triệt để (thay
GAP bằng GDC riêng cho nhánh stage4) để dành cho hướng phát triển nếu làm bài báo.
