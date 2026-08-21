# DỰ ĐOÁN ĐĂNG KÝ TRƯỚC — GIAI ĐOẠN 6C (D1 · D2 · D3)

**Ghi lúc:** 2026-07-31 14:47 (giờ máy chạy thí nghiệm)
**Trạng thái khi ghi:** `notebooks/11_diag_fc_spatial.py`, `12_diag_layer_divergence.py`,
`13_diag_bn_recalib.py` **CHƯA ĐƯỢC VIẾT VÀ CHƯA CHẠY LẦN NÀO.** Con số duy nhất đã biết ở
thời điểm này là số liệu 6B trong `docs/12-KetQuaThucNghiem.md` và số baseline AdaFace ở §D3
dưới đây (đọc lại từ `data/eval/adaface_scrfd_landmark_mixed_hard/scores.csv` đã có sẵn từ 6B).

> **Vì sao có file này** (nguyên tắc N2, `docs/13-KeHoachNghienCuu.md` §0). Sau khi nhìn thấy
> kết quả, bộ não luôn tìm được một lời giải thích nghe hợp lý cho *bất kỳ* kết quả nào —
> kể cả kết quả ngược hẳn với cái mình từng nghĩ. Ghi dự đoán ra trước là cách rẻ nhất và
> gần như là cách duy nhất để phân biệt "đã hiểu cơ chế" với "đã kể được một câu chuyện hay".
>
> **File này KHÔNG được sửa sau khi chạy.** Chỗ nào dự đoán sai thì ghi vào phần đối chiếu ở
> `docs/12` / báo cáo 6C, **không sửa ngược lên đây**. Dự đoán sai là dữ liệu, không phải lỗi.

---

## D1 — Bản đồ năng lượng không gian của lớp FC

**Đo gì:** `output_layer.3.weight` (512 × 25088) → reshape `(512, 512, 7, 7)` → chuẩn năng
lượng tại từng ô trong 49 ô → heatmap 7×7 + tỉ lệ max/min + độ lệch chuẩn tương đối.

**Dự đoán (nghiêng về H_spatial YẾU — nằm giữa hai ô của bảng trong kế hoạch):**

| Đại lượng | Dự đoán | Khoảng tin |
|---|---|---|
| Tỉ lệ **max/min** năng lượng giữa 49 ô | **1.5 – 3.0×** | nếu < 1.2× thì H_thua thắng tuyệt đối; nếu > 4× thì H_spatial thắng tuyệt đối |
| Độ lệch chuẩn tương đối (std/mean) | **0.10 – 0.30** | |
| Ô năng lượng **cao nhất** | vùng **giữa, hơi lệch lên trên** (ô hàng 2–4, cột 3–5) — tương ứng vùng mắt/sống mũi sau khi align 5 điểm | |
| Ô năng lượng **thấp nhất** | **4 góc** — sau align, góc ảnh là tóc/nền, gần như không mang thông tin danh tính | |

**Lý do dự đoán như vậy:** ảnh đã được align 5 điểm về template cố định, nên mỗi ô trong
7×7 *thật sự* ứng với một vùng giải phẫu ổn định — đây là điều kiện để trọng số theo vị trí
có ý nghĩa (và là lập luận của MobileFaceNet khi phê phán GAP). Nhưng receptive field ở tầng
cuối của IResNet-50 lớn hơn nhiều so với 1/7 khuôn mặt, nên mỗi ô đã "nhìn thấy" gần như cả
mặt → khác biệt giữa các ô sẽ **có nhưng không lớn**.

**Hệ quả tôi cam kết trước:**
- Nếu tỉ lệ **< 2×**: dự đoán E1 (GAP) mất **< 2 pp** F1 trên ảnh sạch, E2 (GDC) mất **< 1 pp**.
- Nếu tỉ lệ **> 4×**: dự đoán E1 mất **> 5 pp**, và E2 vẫn giữ được **< 2 pp** — vì GDC giữ
  được trọng số theo vị trí bằng ~26k tham số thay vì 12.85M.
- Trong cả hai trường hợp, dự đoán **E2 ≥ E1** về F1. Nếu E1 ≥ E2 thì luận điểm
  MobileFaceNet **không đúng cho tình huống này** và đó là kết quả đáng báo cáo (N4).

---

## D2 — Phân kỳ activation theo tầng

**Đo gì:** với **cùng một ảnh gốc**, tạo hai đầu vào 112×112 (bản sạch / bản suy giảm), đo
`‖a_sạch − a_suygiảm‖ / ‖a_sạch‖` tại output của 4 stage. Hai điều kiện suy giảm:
`blur13` (**đối chứng vô hại**, recall 0.9943) và `small24_blur7` (**chí mạng**).

**Dự đoán:**

1. **Cả hai** đều có phân kỳ **đáng kể ngay stage 1** (dự đoán 0.25 – 0.60), vì cả hai đều là
   phép lọc thông thấp và tầng đầu của mạng chủ yếu bắt cạnh/tần số cao.
   → **Riêng "phân kỳ stage 1 lớn" KHÔNG chứng minh được H_shift.** Đây chính là lý do phải
   có dòng đối chứng `blur13`; không có nó thì con số của `small24` diễn giải kiểu gì cũng được.
2. **Chữ ký phân biệt nằm ở HÌNH DẠNG đường cong, không ở độ cao:**
   - `blur13`: phân kỳ **đi ngang hoặc giảm** từ stage 2 → stage 4 (mạng "hấp thụ" được nhiễu loạn).
   - `small24_blur7`: phân kỳ **tăng đơn điệu**, và ở stage 4 **cao hơn `blur13` ít nhất 1.5×**.
3. Cụ thể ở stage 4: dự đoán `blur13` **< 0.45**, `small24_blur7` **> 0.70**.

**Diễn giải đã cam kết trước:**
- Nếu (2) và (3) đúng → nghiêng về **H_info**: nhiễu loạn không bị dập tắt mà bị khuếch đại
  qua độ sâu, tức thông tin dùng để phân biệt danh tính thật sự không còn ở đầu vào.
- Nếu `small24_blur7` **cũng đi ngang** sau stage 2 (chênh với `blur13` < 1.2× ở stage 4) →
  nghiêng về **H_shift**: hỏng từ tầng đầu rồi cứ thế trôi đi, cách chữa nằm ở chuẩn hoá.
- **Tôi dự đoán kết quả sẽ là H_info** — và D3 dưới đây chính là phép thử có thể giết dự đoán này.

---

## D3 — Hiệu chỉnh lại BatchNorm *(thí nghiệm quan trọng nhất)*

**Đo gì:** reset `running_mean`/`running_var` của **mọi lớp BN** trong AdaFace IR-50, forward
~2000 ảnh **đã phóng to** lấy từ ID **rời tập eval** (`data/trainset_manifest.json`, N5), không
gradient, không optimizer, rồi đo lại. **Không một trọng số nào được train.**

**Số nền đã biết (AdaFace IR-50, SCRFD + align 5 điểm, ngưỡng 0.35 — `data/eval/adaface_scrfd_landmark_mixed_hard/scores.csv`):**

| Điều kiện | Recall | Detect sót |
|---|---|---|
| `blur13` | 0.9943 | 0 |
| `small28` | 0.5422 | 1 |
| `small24_blur7` | **0.1600** | 0 |

> Lưu ý phương pháp: ngưỡng 0.35 được chốt cho **ArcFace**; dùng lại cho AdaFace là sai
> (N6) và giải thích phần lớn khoảng cách 0.16 vs 0.5267 của ArcFace ở `docs/12` §4.1.
> Vì vậy **chỉ số chính của D3 là hai đại lượng ĐỘC LẬP NGƯỠNG**: similarity trung bình của
> cặp đúng người (intra) và AUC. Recall @ngưỡng chỉ là số phụ, và ngưỡng phải tính lại cho
> mô hình sau hiệu chỉnh.

**Dự đoán — hồi phục MỘT PHẦN (rơi vào ô "mập mờ" của sổ rủi ro):**

| Đại lượng | Dự đoán |
|---|---|
| intra trung bình trên `small24_blur7` | **tăng 0.03 – 0.12** (tương đối +10% đến +35%) |
| AUC trên `small24_blur7` | tăng, nhưng **không** về mức của ảnh sạch |
| Recall @ngưỡng tính lại, `small24_blur7` | **tăng 5 – 20 pp** |
| **Đối chứng bắt buộc — ảnh SẠCH** | intra **giảm 0.00 – 0.03**; recall giảm **0 – 3 pp** |

**Lý do:** hiệu chỉnh BN chỉ sửa được **thống kê bậc 1 và bậc 2** của activation. Nó xử lý
được phần "ảnh phóng to có thống kê lạ" nhưng không tạo lại được chi tiết đã mất ở bước thu
về 24 px. Nên tôi dự đoán **cả hai cơ chế cùng góp phần**, với H_info chiếm phần lớn hơn.

**Cam kết trước — ba kịch bản, ba hệ quả:**

| Nếu | Kết luận | Hệ quả cho 6D |
|---|---|---|
| intra tăng **> 0.15** (recall > +30 pp) | **H_shift thắng, dự đoán của tôi SAI** | Nhánh multi-scale (E7) là thừa. Chuyển trọng tâm bài báo sang chuẩn hoá/thích ứng — đây sẽ là **luận điểm chính**, và giá trị của nó đến chính từ việc nó phủ định dự đoán ghi ở đây |
| intra tăng **< 0.02** | **H_info thắng tuyệt đối** | E7 được biện minh bằng bằng chứng; bài báo có thêm luận điểm "cách chữa rẻ đã thử, không đủ" |
| **nằm giữa (dự đoán của tôi)** | Cả hai cơ chế cùng góp phần | Định lượng tỉ trọng, viết thành một mục riêng. Vẫn **không** đủ để biện minh E7 một mình → nhóm BỚT giữ nguyên là trọng tâm cho quyển |
| Ảnh sạch **tệ đi > 5 pp** | Đây là **đánh đổi**, không phải cải thiện | Phải báo cáo như đánh đổi, cấm trình bày như "cải thiện" |

---

## Điều tôi tin là mình có thể sai nhất

Xếp theo mức độ dễ sai:

1. **D3** — nếu BN recalib hồi phục mạnh thì toàn bộ diễn giải "mặt nhỏ = mất thông tin" ở
   `docs/12` §4.1(a) là **một giả định đội lốt kết luận**, và phải sửa lại trong quyển.
2. **D1** — có khả năng năng lượng FC gần như đều tuyệt đối (tỉ lệ < 1.2×), tức lớp 12.85M
   tham số đang làm đúng việc của một phép trung bình. Nếu vậy E1 gần như chắc thắng.
3. **D2** — rủi ro lớn nhất không phải sai số mà là **hình dạng hai đường cong giống hệt
   nhau**, tức phép đo này không phân biệt được gì. Khi đó phải nói thẳng là thí nghiệm
   không có sức phân giải, **không được** cố đọc ra xu hướng từ chênh lệch trong nhiễu.

---

## PHỤ LỤC — D4 (thí nghiệm THÊM, đăng ký lúc 2026-07-31 15:03)

> **Cách phần này được thêm vào.** D1/D2/D3 ở trên **không bị sửa một chữ nào**. Phần này là
> một thí nghiệm MỚI, phát sinh từ kết quả D3, và được ghi vào lúc `13b_diag_interp_kernel.py`
> đã viết xong nhưng **chưa chạy lần nào**.

**Vì sao cần D4.** D3 cho kết quả âm mạnh: hiệu chỉnh BN không cứu được mặt nhỏ mà còn làm
tệ đi. Nhưng D3 chỉ bác được **một cách chữa cụ thể** của H_shift (thống kê bậc 1-2), chưa
bác được **bản thân H_shift**. Cần một can thiệp đổi ĐÚNG biến đang tranh cãi.

**Thiết kế:** mọi cánh thu ảnh về **đúng 24 px bằng cùng một phép INTER_AREA** (lượng thông
tin như nhau), chỉ khác cách **phóng ngược lên**: nearest / linear / cubic / lanczos4 /
linear+unsharp. Biến độc lập duy nhất = thống kê tầng thấp.

**Dự đoán (nghiêng H_info, đúng hướng D2 + D3 đã chỉ):**

| Đại lượng | Dự đoán | Ngưỡng phán định |
|---|---|---|
| Biên độ `genuine_mean` giữa 5 kernel | **< 0.03** | > 0.06 thì H_shift còn sống |
| `linear_unsharp` − `linear` | **−0.01 đến +0.02** (gần như vô tác dụng) | > +0.03 thì H_shift còn sống |
| Biên độ tỉ lệ tần số cao giữa 5 kernel | **> 0.05** — điều kiện tiên quyết | < 0.02 thì thí nghiệm VÔ HIỆU vì không đổi được biến độc lập |
| Cánh yếu nhất | `nearest` (cạnh khối vuông làm hỏng cả detect lẫn align) | |

**Điều dễ sai nhất:** `nearest` có thể lại **tốt hơn** `linear` — nếu vậy thì thống kê tầng
thấp CÓ ảnh hưởng thật và H_shift chưa chết, dù D3 đã âm.

### D4 — bản v2 (đăng ký lúc 2026-07-31 15:17, sau khi v1 TỰ PHỦ ĐỊNH)

**v1 VÔ HIỆU theo đúng quy tắc đã ghi ở trên**: biên độ tỉ lệ tần số cao giữa các kernel chỉ
**0.0061** (< 0.02), tức thí nghiệm **không có biến độc lập** — nguyên nhân là phép align cuối
cùng resize vùng mặt về 112 px và xoá gần hết dấu vết của kernel. Kết quả v1 **được giữ nguyên
trong báo cáo** (`data/eval/interp_kernel.json`), không xoá.

**Sửa thiết kế:** áp phép thu-nhỏ-rồi-phóng-lại **ngay trên crop 112×112 đã align** (24×24 →
112×112), bỏ hẳn khâu detect lại. Khi đó kernel là biến cuối cùng chạm vào tensor đầu vào.

**Dự đoán v2 (giữ nguyên hướng H_info):**

| Đại lượng | Dự đoán | Ngưỡng phán định |
|---|---|---|
| Biên độ tần số cao giữa các kernel | **> 0.05** *(điều kiện tiên quyết)* | < 0.02 thì lại VÔ HIỆU, và khi đó bỏ hẳn hướng D4 |
| Biên độ `genuine_mean` | **< 0.04** | > 0.08 thì H_shift còn sống |
| `linear_unsharp` − `linear` | **−0.02 đến +0.02** | > +0.04 thì H_shift còn sống |

**Một kết quả v1 vẫn có giá trị và được giữ:** cánh `nearest` làm detector **sập hoàn toàn**
(0/868 ảnh tìm thấy mặt) — thống kê tầng thấp có ảnh hưởng lớn tới **detector**, dù không đo
được ảnh hưởng tới **embedder**. Hai khâu hỏng theo hai kiểu khác nhau, đúng như `docs/12` §4.1(b).

**Bổ sung v2 lúc 2026-07-31 15:21 (trước khi chạy):** v2 ở 24 px *trên crop* vẫn giữ recall
0.9952 — tức đang thử ở chỗ model **chưa hỏng**, và một reviewer sẽ bắt đúng chỗ đó. Chạy lại
ở **11 px trên crop**, mức tương đương `small24_blur7` của 6B (ảnh 250 px thu về 24 px thì
khuôn mặt chỉ còn ~10 px). **Ngưỡng phán định giữ nguyên không đổi.** Dự đoán vẫn là H_info:
biên độ `genuine_mean` < 0.04 và `unsharp − linear` trong khoảng ±0.02.

---

## PHỤ LỤC — D5 (thí nghiệm THÊM, đăng ký lúc 2026-07-31 15:40, viết trong docstring của
`notebooks/13c_diag_alias_vs_stat.py` trước khi chạy — chép lại nguyên văn ở đây để cùng một
chỗ với D1–D4)

**Vì sao cần D5.** D4-v2 tại 11 px không loại được H_shift theo đúng luật đã đăng ký (biên độ
0.0687 > 0.04), nhưng hướng hiệu ứng (`unsharp` thua `linear`) mâu thuẫn với H_shift. Cần một
can thiệp không thể bị nghi ngờ là "có lẽ đã thêm thông tin thật" — khác với `cubic`/`lanczos4`.

**Thiết kế:** giữ nguyên cánh `nearest` của D4, cộng thêm Gaussian blur (toán tử chỉ xoá được
thông tin) ở hai liều σ = 0.8 và σ = 1.6, tại 11 px trên crop — đúng điểm D4 để ngỏ.

**Dự đoán (đăng ký trước, chưa biết kết quả):**

| Đại lượng | Công thức | Ngưỡng phán định |
|---|---|---|
| `recovery` | `(gen[nearest_smooth] − gen[nearest]) / (gen[cubic] − gen[nearest])` | ≥ 0.5 ở **cả hai** liều, tăng theo liều → H_shift còn sống |
| `recovery` | (như trên) | < 0.2 ở **cả hai** liều → H_shift bị loại |
| còn lại | — | mập mờ, ghi nguyên |

**Điều kiện tiên quyết:** tần số cao phải giảm đơn điệu theo liều (nearest > lo > hi), nếu
không thí nghiệm không có biến độc lập.

**Dự đoán chủ quan của tôi lúc đăng ký:** nghiêng về H_shift bị loại (< 0.2), vì D2+D3 đã cho
hai bằng chứng độc lập nghiêng H_info; nhưng không loại trừ khả năng recovery ở mức trung gian
(0.2–0.5) vì làm mượt vẫn xoá bớt cạnh khối vuông — một dạng cải thiện không liên quan tới
"khớp thống kê" theo đúng nghĩa H_shift.

**Kết quả thực tế (ghi ở `docs/14` §5, không sửa dự đoán ở trên):** recovery = −0.3071 (σ=0.8)
và 0.1659 (σ=1.6) — cả hai dưới 0.2 → **H_shift bị loại**, đúng hướng dự đoán chủ quan nhưng
**mạnh hơn dự kiến**: recovery âm ở liều thấp không nằm trong ba kịch bản đã liệt kê ở trên
(tôi chỉ tính tới "không giúp", không tính tới "có hại") — đây là điều ngoài dự kiến, ghi lại
đúng theo nguyên tắc N4/N2.

---

## PHỤ LỤC — E0_aug (thí nghiệm bổ sung Giai đoạn 6D, đăng ký lúc 2026-07-31 22:10, TRƯỚC khi
chạy `notebooks/14_distill.py --variant E0_aug --augment`)

**Vì sao cần thí nghiệm này.** `docs/15-KetQua6D.md` §2 phát hiện: E0 (đối chứng chưng cất,
**không đổi kiến trúc**) chỉ đạt F1 mixed_hard **0.6900**, trong khi teacher gốc (chưa chưng
cất) đạt **0.8434** trên đúng bộ ảnh đó — mất **15.34pp** mà không đổi một lớp kiến trúc nào.
Giả thuyết ghi ở `docs/15` §2: đây là "quên do chưng cất" — tập train chưng cất (11 973 ảnh
LFW-train) chỉ có ảnh **sạch**, không có ảnh suy giảm, nên student không có áp lực nào giữ lại
độ bền của teacher ngoài miền ảnh sạch. Thí nghiệm này kiểm tra trực tiếp giả thuyết đó.

**Thiết kế (N3 — đối chứng giữ nguyên số lượng):** `E0_aug` — kiến trúc **hệt E0**
(depths=(3,4,14,3), head=flatten_fc, đã xác nhận bằng `arch_variants._self_check()`: 43,585,600
tham số, 467 tensor kế thừa, giống E0 tuyệt đối). Chỉ đổi **thành phần** tập train: đúng
**50%** ảnh (chọn cố định theo seed suy từ chỉ số ảnh, không đổi mỗi lần chạy) được thay bằng
bản suy giảm của **chính ảnh đó** (bốc ngẫu nhiên có seed trong 9 mức của `MIXED_LEVELS` +
`MIXED_HARD_LEVELS`, trừ "clean"), target = **embedding teacher tính trên ảnh suy giảm đó**
(không phải embedding sạch — không ép bất biến nhân tạo). **Tổng số ảnh/epoch không đổi**
(vẫn 11 973) — biến độc lập DUY NHẤT so với E0 là "có thấy ảnh suy giảm lúc train hay không",
tách bạch khỏi biến "nhiều dữ liệu hơn". Cùng epochs=3, batch=32, lr=1e-3, seed=42 như E0.

**Số nền đã biết trước khi chạy:**

| Đại lượng | E0 (đối chứng) | Teacher gốc (chưa chưng cất) |
|---|---|---|
| F1 clean | 0.9975 | 0.9975 |
| F1 mixed | 0.9406 | — (chưa đo ở điều kiện này cho teacher gốc) |
| F1 mixed_hard | 0.6900 | 0.8434 |
| final_loss (train, toàn ảnh sạch) | 0.0943 | — |

**Dự đoán (ghi TRƯỚC khi chạy):**

| Đại lượng | Dự đoán | Ngưỡng phán định |
|---|---|---|
| F1 mixed_hard của E0_aug | **0.73 – 0.79** (hồi phục 4–10pp so với E0's 0.6900) | **< 0.71** (hồi phục < 2pp) → giả thuyết "quên do chưng cất" phần lớn SAI, khoảng cách đến từ nguyên nhân khác (vd. embedding teacher-trên-ảnh-suy-giảm tự nó không đủ tốt làm target, hoặc 3 epoch quá ít). **≥ 0.80** (hồi phục ≥ 11pp) → hồi phục mạnh hơn dự kiến, gần đóng hết khoảng cách 15.34pp bằng đúng một thay đổi rẻ, không đổi kiến trúc — ứng viên luận điểm chính cho "hướng phát triển" |
| F1 clean của E0_aug | **≥ 0.97** (mất ≤ 2.7pp so với E0) | **< 0.95** → đây là một ĐÁNH ĐỔI đáng kể, phải báo cáo thẳng (N4), không được trình bày như cải thiện thuần |
| F1 mixed của E0_aug | **0.95 – 0.99** (cải thiện nhẹ so với E0's 0.9406, có thể chạm trần) | — |

**Vì sao dự đoán không phải "gần đóng hết khoảng cách":** chỉ 50% ảnh mỗi epoch là suy giảm,
mỗi ảnh suy giảm CHỈ THẤY MỘT mức cố định trong suốt 3 epoch (không đổi mức mỗi epoch — khác
với augmentation ngẫu nhiên lại mỗi epoch, vốn tốn thêm một vòng cache embedding mỗi epoch nên
bị cắt khỏi phạm vi rẻ của thí nghiệm này), và tập train vẫn hẹp (11 973 ảnh, một phần nhỏ so
với MS1MV2 teacher từng thấy). Ba giới hạn này đủ để dự đoán hồi phục **một phần**, không phải
toàn bộ.

**Điều tôi tin là mình có thể sai nhất:** F1 clean có thể giảm MẠNH hơn dự đoán (dưới 0.95) nếu
50% ảnh suy giảm với 9 mức khác nhau tạo tín hiệu gradient quá nhiễu cho BatchNorm/Linear head
hội tụ trong chỉ 3 epoch — nếu vậy đây là bằng chứng cho thấy cần nhiều epoch hơn hoặc augment
nhẹ tay hơn (vd. 25% thay vì 50%), không phải bằng chứng phủ định giả thuyết "quên do chưng cất".

**Không nằm trong phạm vi thí nghiệm này (ghi rõ để không tự nhận vơ):** không có bootstrap/CI
cho khoảng cách E0 vs E0_aug; không lặp lại với seed augmentation khác (chỉ một cách bốc 50%
duy nhất); không kiểm tra augmentation ngẫu nhiên-lại-mỗi-epoch (tốn hơn, hoãn nếu kết quả này
đáng theo đuổi tiếp).

**Kết quả thực tế (chạy lúc 2026-08-01 00:01, chi tiết + phân tích ở `docs/15` §9, không sửa
dự đoán ở trên):**

| Đại lượng | Dự đoán | Thực tế | |
|---|---|---|---|
| F1 mixed_hard | 0.73 – 0.79 | **0.7655** (hồi phục +7.55pp so với E0) | ✅ đúng trong khoảng dự đoán |
| F1 clean | ≥ 0.97 | **0.9975** — **giống hệt E0**, không đổi | ✅ đúng hướng, tốt hơn cả cận dưới dự đoán (tôi có tính tới khả năng giảm nhẹ, thực tế không giảm chút nào) |
| F1 mixed | 0.95 – 0.99 | **0.9664** | ✅ đúng trong khoảng dự đoán |

Không rơi vào kịch bản "< 0.71" (giả thuyết sai) hay "≥ 0.80" (hồi phục gần hết). Kết quả nằm
đúng vùng dự đoán, nghiêng về cận trên — ủng hộ giả thuyết "quên do chưng cất" là MỘT PHẦN
NGUYÊN NHÂN thật (hồi phục được ~49% khoảng cách 15.34pp), nhưng không phải toàn bộ nguyên
nhân (còn ~7.8pp chưa giải thích được, xem `docs/15` §9.3).

---

## PHỤ LỤC — E6/E7/E8 (nhóm THÊM, `docs/13` §3.3, đăng ký lúc 2026-08-01 00:20, TRƯỚC khi
train full — training đã bắt đầu chạy nền cùng lúc viết mục này; KHÔNG đọc log/kết quả trước
khi ghi xong dự đoán dưới đây). Kiến trúc đã qua `arch_variants._self_check()`: E6=43,814,872
tham số (+0.526% so E0), E7=31,200,064 (head fusion 461,056, KHÔNG kế thừa được gì từ teacher
— train từ đầu), E8=48,311,360 (28 block, 4 block cuối stage3 khởi tạo ngẫu nhiên). Cùng
epochs=3, batch=32, lr=1e-3, seed=42, 11973 ảnh sạch như E0 (không augment).

**Điều kiện kích hoạt đã thoả (`docs/13` §3.3):** E7 chỉ làm nếu D3 cho H_info thắng — đã xác
nhận chính thức qua D3+D4+D5 (`docs/14` §5, §7; H_shift bị loại). E6/E8 luôn làm được.

| Biến thể | Dự đoán F1 mixed_hard | Dự đoán F1 clean | Lý do |
|---|---|---|---|
| E6 (SE, identity init) | **0.66 – 0.76** (gần E0, có thể nhích lên nhẹ) | **≥ 0.99** (gần như không đổi) | Gate khởi tạo = identity tuyệt đối, backbone+head kế thừa hệt E0 — nếu SE học được gì có ích trong 3 epoch thì nhích lên; nếu không, hành vi ≈ E0 vì identity không thể làm hại |
| E7 (fusion đa tầng) | **0.30 – 0.55** (RÕ RÀNG kém hơn E0) | **0.80 – 0.95** (kém hơn E0 nhiều) | Head 461k tham số train HOÀN TOÀN TỪ ĐẦU (không kế thừa gì, loss epoch 1 lúc smoke-test ≈0.99 so với E0 ≈0.30) trong chỉ 3 epoch — dự đoán CHƯA ĐỦ THỜI GIAN hội tụ, không phải bằng chứng "fusion không có ích". Nếu F1 mixed_hard > 0.60 thì đây là kết quả BẤT NGỜ (hội tụ nhanh hơn dự kiến, đáng chú ý) |
| E8 (thêm 4 block, đối chứng âm) | **0.63 – 0.72** (quanh E0, KHÔNG kỳ vọng tốt hơn rõ rệt) | **≥ 0.99** | 4 block thêm random-init trong 3 epoch khó hội tụ tốt hơn backbone đã có sẵn của E0 — dự đoán trung tính hoặc âm nhẹ, đúng vai trò đối chứng (N4: kết quả không-tốt-hơn là kết quả hợp lệ, không phải thất bại) |

**Ngưỡng phán định:**
- E6: nếu F1 mixed_hard **> 0.80** → SE có ích rõ rệt dù chỉ 3 epoch, đáng làm luận điểm chính. Nếu **< 0.60** → có gì đó sai (identity-init có thể không hoạt động đúng như thiết kế, cần kiểm lại code trước khi tin số).
- E7: nếu F1 mixed_hard **< 0.20** → có thể có lỗi (head không học được gì, kiểm lại gradient/forward). Nếu **> 0.60** → hội tụ bất ngờ nhanh, ghi nhận và cân nhắc train thêm epoch để so sánh công bằng hơn với E0.
- E8: nếu F1 mixed_hard **> 0.75** (rõ hơn 6pp so với E0) → "thêm block" có ích thật, ngược lại giả thuyết đối chứng âm — kết quả đáng chú ý, không phải lỗi. Nếu **< 0.55** → thêm block gây hại rõ (có thể do 4 block random-init chưa hội tụ làm nhiễu backward), cũng là kết quả hợp lệ (N4).

**Điều tôi tin có thể sai nhất:** dự đoán E7 kém hơn E0 dựa trên suy luận "head chưa kịp hội
tụ trong 3 epoch" — nhưng vì kế thừa TOÀN BỘ backbone từ teacher (24/24 block, giống hệt E0),
có khả năng backbone đã đủ tốt để một head nhỏ (461k tham số) học nhanh hơn dự kiến, đặc biệt
nếu tap tầng nông mang tín hiệu mạnh (đúng hướng D1-D5 đã chỉ). Đây là điều dễ sai nhất trong
ba dự đoán.

**Kết quả thực tế (chạy full lúc 2026-08-01 09:56–11:39, chi tiết + phân tích ở `docs/15` §10,
không sửa dự đoán ở trên):**

| Biến thể | Dự đoán F1 mixed_hard | Thực tế | | Dự đoán F1 clean | Thực tế | |
|---|---|---|---|---|---|---|
| E6 | 0.66 – 0.76 | **0.7125** | ✅ | ≥ 0.99 | **0.9975** | ✅ |
| E7 | 0.30 – 0.55 | **0.3166** | ✅ | 0.80 – 0.95 | **0.9219** | ✅ |
| E8 | 0.63 – 0.72 | **0.6892** | ✅ | ≥ 0.99 | **0.9975** | ✅ |

Cả ba biến thể rơi đúng khoảng đã cam kết, không kịch bản "bất thường" nào (>0.80 hay <0.60 cho
E6; <0.20 hay >0.60 cho E7; >0.75 hay <0.55 cho E8) bị chạm tới — không có gì bất ngờ phải diễn
giải lại. Một phát hiện KHÔNG nằm trong dự đoán ban đầu (vì không ai hỏi về FAR lúc đăng ký):
ở ngưỡng tốt nhất tìm được cho E7 trên ảnh sạch, macro-FAR = **0.34** — không đạt ngân sách 0.01
dùng cho mọi biến thể khác, tức F1 clean 0.9219 của E7 không đến từ một không gian embedding
phân tách tốt mà từ một ngưỡng buộc đánh đổi FAR rất cao để giữ recall. Xem `docs/15` §10.2.

---

## PHỤ LỤC — E6-D1: gate SE thích nghi theo suy giảm hay chỉ là dung lượng tĩnh? (đăng ký
lúc 2026-08-01, TRƯỚC khi chạy `notebooks/17_diag_se_gate.py`, chưa đọc bất kỳ số nào)

**Vì sao cần thí nghiệm này.** Bootstrap (`docs/15` §12) đã xác nhận E6 tốt hơn E0
(+2.25pp F1 mixed_hard) có ý nghĩa thống kê nhưng SÁT BIÊN (p≈0.045). Đây chỉ là "một con số
cao hơn" — chưa có lời giải TẠI SAO SE gate giúp. Theo đúng nguyên tắc N1
([[quy-trinh-nghien-cuu-chuyen-nghiep]]), không dừng lại ở can thiệp có tác dụng mà không biết
cơ chế; phải tìm một phép đo có thể PHỦ ĐỊNH câu chuyện "thích nghi" đang được ngầm giả định.

**Hai giả thuyết cạnh tranh:**
- **H_thích_nghi**: SE gate tái cấu hình theo NỘI DUNG suy giảm của ảnh — khi ảnh xấu đi,
  gate lệch khỏi vị trí "gần identity" (gần 0, theo đúng khởi tạo) nhiều hơn mức lệch tự
  nhiên giữa hai khuôn mặt khác nhau bất kỳ. Đây là câu chuyện "cơ chế" thật sự đứng sau lợi
  ích của SE.
- **H_dung_lượng_tĩnh**: gate chủ yếu phản ánh một ưu tiên kênh gần như CỐ ĐỊNH (một dạng
  "trọng số/bias học được" áp dụng tương tự bất kể ảnh sạch hay suy giảm) — nếu vậy lợi ích
  +2.25pp đến từ việc SE đơn thuần cho residual branch thêm ~0.5% tham số/phi tuyến để khớp
  dữ liệu tốt hơn (giống câu chuyện "thêm tham số" của E8), KHÔNG phải từ một cơ chế phát
  hiện-và-phản-ứng-với suy giảm.

**Đo gì.** Lấy toàn bộ 804 ảnh `test` LFW, tạo bản sạch + bản suy giảm `mixed_hard` (đúng quy
ước `resolve("mixed_hard", item.name)` của `02_evaluate.py`) của CÙNG ảnh, detect+align bằng
SCRFD+landmark (chỉ giữ ảnh cả hai bản đều detect được). Hook `se_fc2` của cả 24 block SE
(E6), lấy gate THÔ (trước `+1`), shape (N, depth) mỗi block.

Với mỗi block: `same_image_delta` = trung bình `‖gate_hard[i] − gate_clean[i]‖₂` qua N ảnh (SO
VỚI CHÍNH NÓ khi suy giảm); `cross_image_delta` = trung bình `‖gate_clean[i] − gate_clean[j]‖₂`
với `j` là một hoán vị cố định (seed 42) không trùng `i` — đây là mức lệch "tự nhiên" giữa hai
khuôn mặt SẠCH khác nhau, KHÔNG liên quan gì tới suy giảm. `ratio = same_image_delta /
cross_image_delta`.

**Ngưỡng phán định (cam kết trước):**

| ratio (trung bình toàn mạng) | Kết luận |
|---|---|
| **≥ 1.3** | H_thích_nghi thắng — suy giảm tạo ra dịch chuyển gate LỚN HƠN cả khác biệt giữa hai người khác nhau, tức gate thật sự "nhìn thấy" và phản ứng với chất lượng ảnh |
| **≤ 0.8** | H_dung_lượng_tĩnh thắng — dịch chuyển do suy giảm nhỏ hơn cả nhiễu tự nhiên giữa các khuôn mặt, gate không mang tín hiệu suy giảm đặc thù |
| 0.8 – 1.3 | mập mờ, ghi nguyên không cố đọc xu hướng |

**Dự đoán chủ quan của tôi:** nghiêng nhẹ về H_thích_nghi (ratio 1.1–1.6) vì gate là hàm của
`se_pool(res)` — thống kê bậc 1 của activation vốn đã đổi khi ảnh suy giảm (đúng hướng D2 —
nhiễu loạn khuếch đại qua tầng) nên gate gần như chắc chắn lệch theo, nhưng biên độ có ý nghĩa
thống kê SÁT BIÊN (p≈0.045) của E6 khiến tôi không loại trừ khả năng ratio nằm trong vùng mập
mờ hoặc thậm chí nghiêng nhẹ về H_dung_lượng_tĩnh nếu phần lớn dịch chuyển do suy giảm chỉ là
nhiễu ngẫu nhiên không có cấu trúc.

**Điều tôi tin có thể sai nhất:** nếu ratio cao (ủng hộ H_thích_nghi) nhưng KHÔNG có xu hướng
nhất quán theo stage (vd. stage nông cũng thích nghi mạnh như stage sâu) thì mâu thuẫn với
D1–D5 (hiệu ứng luôn tập trung ở tầng sâu) — trường hợp đó phải nêu rõ là điểm không khớp,
không được lờ đi.

**Kết quả thực tế (chạy lúc 2026-08-01 12:48, chi tiết + phân tích ở `docs/15-KetQua6D.md`
§13, không sửa dự đoán ở trên):** overall ratio = **2.3444** — rơi vào kịch bản "≥ 1.3", **rõ
ràng hơn** dự đoán chủ quan (1.1–1.6). 22/24 block riêng lẻ vượt ngưỡng. **Điều dự đoán trước
là "có thể sai nhất" đã xảy ra thật**: ratio KHÔNG tăng đơn điệu theo stage (đỉnh ở stage2 =
3.45, không phải stage4) — mâu thuẫn với mẫu hình D1–D5, ghi nguyên là điểm bất thường chưa
giải thích được, không cố đọc thành xu hướng đẹp. Verdict: **H_thích_nghi thắng rõ rệt** — E6
có cơ chế thật (gate phản ứng khác nhau giữa ảnh sạch/suy giảm), không chỉ là "thêm tham số".

---

## PHỤ LỤC — E7b (train E7 dài hơn) & E0_aug_ext (train E0_aug dài hơn), đăng ký lúc
2026-08-01, TRƯỚC khi chạy `notebooks/14_distill.py --variant E7b --epochs 12` và
`--variant E0_aug_ext --augment --epochs 9`. Hai thí nghiệm ĐỘC LẬP, chỉ đổi ĐÚNG MỘT biến
(số epoch) so với E7/E0_aug gốc — kiến trúc + dữ liệu giữ nguyên tuyệt đối (xác nhận bằng
`arch_variants._self_check()`: params khớp E7/E0_aug từng chữ số). Checkpoint lưu riêng
(`E7b.pt`, `E0_aug_ext.pt`), KHÔNG ghi đè bản gốc.

### E7b — có phải "chưa hội tụ" là lời giải thích thật cho F1 mixed_hard thấp của E7?

**Số nền:** E7 (3 epoch) loss_history = [0.893, 0.758, 0.644] — vẫn giảm đều (~0.11-0.14/epoch,
suy giảm chậm dần), KHÔNG có dấu hiệu chạm đáy, khác hẳn E0 (loss 0.094 ở 3 epoch vì head kế
thừa 100%). F1 mixed_hard=0.3166, F1 clean=0.9219 nhưng macro-FAR=0.34 (không gian embedding
CHƯA phân tách tốt). Train 12 epoch (gấp 4×, cùng cosine LR schedule tính lại theo T_max mới,
không phải tiếp tục đuôi lịch cũ).

**Dự đoán:**

| Đại lượng | Dự đoán | Ngưỡng phán định |
|---|---|---|
| final_loss sau 12 epoch | **0.15 – 0.35** (ngang tầm E2=0.235 – E5=0.289, dựa trên tương quan final_loss↔F1 đã xác nhận vững ở §12.4) | **> 0.45** → vẫn chưa hội tụ đủ, "cần thêm epoch" chỉ là ước lượng sai, phải báo là KHÔNG kết luận được về fusion, không phải "fusion không có ích" |
| F1 mixed_hard | **0.45 – 0.65** (suy ra từ tương quan final_loss↔F1, tương đương vùng E2-E4) | **< 0.35** dù loss đã giảm mạnh → có gì đó sai lệch riêng của head fusion ngoài việc hội tụ chậm (đáng chẩn đoán tiếp). **> 0.69** (vượt E0) → phát hiện lớn, fusion thật sự có lợi thế |
| macro-FAR ở ngưỡng tốt nhất trên ảnh sạch | **< 0.05** (giảm mạnh so với 0.34 của bản 3 epoch) | **> 0.15** → vấn đề phân tách embedding không chỉ do thiếu thời gian train, cần chẩn đoán riêng (có thể do cấu trúc fusion — nối đặc trưng đa tầng theo cách nào đó tạo không gian khó phân tách hơn head đơn tầng) |

**Điều tôi tin có thể sai nhất:** dự đoán dựa trên NGOẠI SUY tuyến tính-log của một đường cong
loss 3 điểm — cực kỳ mong manh. 12 epoch có thể vẫn chưa đủ (loss dừng ở 0.4-0.5), hoặc ngược
lại hội tụ nhanh hơn hẳn dự đoán vì backbone đã kế thừa tốt và chỉ head 461k tham số cần học.

### E0_aug_ext — "train nhiều epoch hơn" có phải nguyên nhân chính của 7.8pp còn lại?

**Số nền:** E0_aug (3 epoch) loss_history = [0.333, 0.174, 0.106] — **đã gần hội tụ**, sát floor
0.094 của E0 thuần (cùng kiến trúc, không augment). F1 mixed_hard=0.7655 (teacher gốc=0.8434,
còn cách 7.8pp). Train 9 epoch (gấp 3×) trên ĐÚNG cache mixed-aug 50% đã build sẵn (không đổi
seed/phân bố mức suy giảm).

**Dự đoán (nghiêng về "không phải nguyên nhân chính", vì loss đã gần đáy):**

| Đại lượng | Dự đoán | Ngưỡng phán định |
|---|---|---|
| final_loss sau 9 epoch | **0.06 – 0.10** (giảm ít, vì đã gần floor) | **< 0.04** → còn nhiều dư địa hội tụ hơn tưởng, phải xem lại giả định |
| F1 mixed_hard | **0.76 – 0.80** (hồi phục thêm **≤ 4.5pp** so với bản 3 epoch, KHÔNG đóng phần lớn 7.8pp còn lại) | **≥ 0.82** (hồi phục ≥ 6.5pp thêm) → "train lâu hơn" thật ra là nguyên nhân chính, ngược dự đoán — phải viết lại kết luận ở §9.3, ưu tiên hướng "augmentation ngẫu nhiên-lại-mỗi-epoch" xuống thấp hơn. **≤ 0.765** (không cải thiện gì) → epoch không phải vấn đề, càng củng cố 2 giả thuyết còn lại (mức suy giảm cố định/ảnh, miền train hẹp) |
| F1 clean | **≥ 0.995** (gần như không đổi, có thể nhích nhẹ vì head hội tụ thêm) | **< 0.99** → dấu hiệu overfit vào 50% ảnh suy giảm khi train lâu hơn, phải báo là đánh đổi |

**Điều tôi tin có thể sai nhất:** giả định "loss gần floor nên epoch không phải vấn đề" ngầm
coi loss trên tập TRAIN là đại diện tốt cho khả năng tổng quát hoá — có thể sai nếu 3 epoch đã
đủ để khớp tốt 11 973 ảnh train nhưng chưa đủ để BatchNorm/Linear head ổn định đúng hướng tổng
quát (over/under-fit khác nhau theo epoch dù loss cuối gần nhau) — nếu vậy F1 vẫn có thể nhích
lên đáng kể dù loss giảm ít, và dự đoán "≤ 4.5pp" sẽ sai.

**Kết quả thực tế (chạy lúc 2026-08-01 12:53–17:04, chi tiết + phân tích ở `docs/15-KetQua6D.md`
§14, không sửa dự đoán ở trên):**

| Biến thể | Đại lượng | Dự đoán | Thực tế | |
|---|---|---|---|---|
| E7b | final_loss | 0.15–0.35 | **0.2796** | ✅ |
| E7b | macro-FAR (ảnh sạch) | < 0.05 | **0.0** | ✅ |
| E7b | **F1 mixed_hard** | 0.45–0.65 | **0.3208** | ❌ **rơi vào kịch bản "< 0.35 dù loss giảm mạnh" — head fusion có vấn đề riêng ngoài hội tụ chậm** |
| E0_aug_ext | final_loss | 0.06–0.10 | **0.0585** | ✅ (sát cận dưới) |
| E0_aug_ext | F1 mixed_hard | 0.76–0.80 | **0.7916** | ✅ (gần cận trên, hồi phục thêm 2.61pp) |
| E0_aug_ext | F1 clean | ≥ 0.995 | **0.9975** | ✅ |

**E7b là dự đoán sai quan trọng nhất trong toàn bộ 6D+THÊM.** Dự đoán ban đầu tin rằng "chưa
hội tụ" là lời giải thích ĐẦY ĐỦ cho F1 mixed_hard thấp của E7 — sai. Train dài hơn giải quyết
TRỌN VẸN vấn đề phân tách embedding (FAR 0.34→0.0, F1 clean +3.8pp) nhưng KHÔNG đụng gì tới
robustness dưới suy giảm (F1 mixed_hard +0.4pp, coi như đứng yên). Đây là bằng chứng cho thấy
head fusion có một vấn đề THỨ HAI, độc lập với hội tụ — "có quyền truy cập đặc trưng tầng nông
không tự động nghĩa là dùng bền vững được". Kết quả âm này có giá trị: bác bỏ đúng cách giải
thích tưởng hợp lý nhất bằng một thí nghiệm có thể phủ định nó (N1).

**E0_aug_ext đúng vùng dự đoán, nghiêng cận trên** — "train nhiều epoch hơn" giải thích được
~33% của 7.8pp còn thiếu (thu hẹp xuống 5.18pp), xác nhận đúng dự đoán chủ quan "có giúp nhưng
không phải nguyên nhân chính".

---

## PHỤ LỤC — E7-D1: vì sao fusion (E7b) hội tụ tốt (FAR 0.34→0.0) nhưng KHÔNG robust hơn E0
## dưới suy giảm (F1 mixed_hard +0.4pp, coi như đứng yên)? Đăng ký lúc 2026-08-01 (chiều/tối),
## TRƯỚC khi chạy `notebooks/18_diag_e7_fusion_contrib.py`. Checkpoint dùng: `E7b.pt` (bản đã
## hội tụ, không dùng `E7.pt` 3-epoch vì nhiễu do chưa hội tụ đã loại trừ ở phụ lục E7b trên).

**Bối cảnh cơ chế đã xác lập (không đo lại, chỉ tham chiếu):** D2 (`docs/14` §2) đo trên chính
teacher AdaFace IR-50 cho thấy hệ số khuếch đại nhiễu loạn ở **stage4 gần bằng nhau cho mọi
điều kiện suy giảm (≈3.8×)**, và tỉ số phân kỳ stage4 giữa `small24_blur7`/`blur13` (2.05×)
gần khớp tuyệt đối tỉ số phân kỳ ngay tại **đầu vào** (2.06×) — kết luận: mạng không khuếch
đại đặc biệt mặt nhỏ, phần lớn chênh lệch đã có sẵn ở mức pixel TRƯỚC khi vào mạng. Premise ban
đầu biện minh cho E7 (`docs/13` §3.3: "tap tầng nông để lấy tín hiệu SẠCH HƠN trước khi mạng
phá hỏng nó") ngầm giả định tầng nông ít bị suy giảm hơn tầng sâu — điều D2 CHƯA kiểm chứng
trực tiếp ở đúng 2 tap point của E7 (stage2, stage3), chỉ đo tới stage4.

**Hai giả thuyết cạnh tranh:**
- **H_ignore** — đầu fusion (`Linear(896,512)`) học cách gần như KHÔNG dùng nhánh stage2/stage3,
  dồn phần lớn "trọng lượng" đóng góp vào nhánh stage4 → về bản chất hành xử như 1 head đơn
  tầng trá hình, phần tham số/nhánh nông thêm vào là lãng phí không dùng tới.
- **H_equally_corrupted** — đầu fusion vẫn DÙNG cả 3 nhánh (không bỏ qua), nhưng cả 3 nhánh đều
  bị suy giảm giống nhau (khớp phát hiện D2 mở rộng ra stage2/stage3) → không có "tín hiệu sạch
  dự trữ" ở tầng nông để khai thác ngay từ đầu, fusion đúng hướng về mặt kỹ thuật nhưng tiền đề
  khoa học của nó đã bị D2 bác bỏ ngầm mà chưa ai kiểm lại ở đúng 2 tap point này.

**Đo 1 — tỉ trọng đóng góp mỗi nhánh vào output.** Forward ảnh test SẠCH (804 ảnh, `test`
split) qua `E7b.pt`, hook lấy `x_i` (đặc trưng đã qua BN2d riêng + GAP của từng nhánh, TRƯỚC
concat), tính `term_i = W_i @ x_i` (cắt cột tương ứng của `fc.weight`, KHÔNG cộng bias), lấy
`mean(||term_i||)` trên toàn bộ ảnh, chuẩn hoá thành tỉ trọng % (tổng 3 nhánh = 100%).

| Ngưỡng | Phán định |
|---|---|
| tỉ trọng stage4 **≥ 70%** | Ủng hộ **H_ignore** — đầu fusion dồn gần hết vào nhánh sâu nhất |
| tỉ trọng stage4 **≤ 60%** (gần tỉ lệ kênh 512/896=57.1%, tức dùng ~tỉ lệ số chiều, không thiên vị) | Bác **H_ignore** — cả 3 nhánh đều được dùng, không có nhánh nào bị "bỏ xó" |

**Đo 2 — độ bền từng nhánh dưới suy giảm.** Với ĐÚNG 804 ảnh trên, dựng cặp sạch/`mixed_hard`
CÙNG ảnh (cùng quy ước degrade-trước-detect như D2/E6-D1), forward cả 2 bản, lấy cosine
similarity giữa đặc trưng nhánh (post-BN, trước GAP hoặc sau GAP đều được — dùng sau GAP, tức
`x_i` ở Đo 1) của bản sạch và bản suy giảm, trung bình theo từng nhánh riêng (`cos_stage2`,
`cos_stage3`, `cos_stage4`).

| Ngưỡng | Phán định |
|---|---|
| `cos_stage2 − cos_stage4 ≥ 0.15` (nhánh nông rõ ràng bền hơn nhánh sâu) | Tín hiệu sạch dự trữ CÓ tồn tại ở tầng nông — nếu H_ignore cũng đúng thì đây là cơ hội bị bỏ lỡ do lỗi thiết kế đầu fusion (có thể sửa bằng cách ép cân bằng trọng số nhánh, vd auxiliary loss); nếu H_ignore SAI (đầu fusion đã dùng đều) thì đây là mâu thuẫn cần điều tra thêm |
| `\|cos_stage2 − cos_stage4\| < 0.05` VÀ `\|cos_stage3 − cos_stage4\| < 0.05` | Ủng hộ **H_equally_corrupted** — mở rộng đúng phát hiện D2 (khuếch đại ≈ đều ở stage4 so với đầu vào) ra tới tận stage2, xác nhận tiền đề ban đầu của E7 (tầng nông "sạch hơn") không đúng ngay từ gốc |

**Điều tôi tin có thể sai nhất:** Đo 1 dùng chuẩn `||W_i @ x_i||` bỏ qua tương tác chéo giữa
các nhánh qua Dropout+BN1d sau `fc` — đây là ước lượng ĐÓNG GÓP TUYẾN TÍNH, không phải đóng góp
nhân quả thật (ablation từng nhánh bằng zero-out mới là chuẩn nhân quả, nhưng tốn công hơn và
không nằm trong phạm vi chẩn đoán rẻ này — nếu Đo 1 cho kết quả mập mờ ở ngưỡng biên, cần làm
thêm ablation mới kết luận chắc). Ngoài ra dự đoán ngầm giả định `cos_stage4` (nhánh sâu nhất
của fusion) sẽ gần khớp với `cos(embedding)` của D2 cho `small24_blur7`/AdaFace gốc (0.3133) —
nhưng E7b có backbone đã bị **train lại** qua chưng cất 12 epoch (không đóng băng), có thể lệch
khỏi số D2 đo trên teacher gốc; nếu lệch nhiều, phải ghi rõ là do drift chưng cất chứ không phải
mâu thuẫn với D2.

**Kết quả thực tế (chạy lúc 2026-08-01 19:29, chi tiết + phân tích ở `docs/15-KetQua6D.md` §15,
không sửa phần dự đoán ở trên):** contrib_share = {stage2: 5.32%, stage3: 28.97%, stage4:
65.71%}; branch_cos(sạch,mixed_hard) = {stage2: 0.1402, stage3: 0.2919, stage4: 0.3283}.

| Ngưỡng đã đăng ký | Kết quả | Phán định |
|---|---|---|
| H_ignore (stage4 ≥ 70% thắng / ≤ 60% bác) | 65.7% | **MẬP MỜ** — rơi đúng khe hở 60-70% |
| H_equally_corrupted (\|Δcos\| < 0.05 cả 2 cặp) | Δ(stage2−stage4)=−0.188, Δ(stage3−stage4)=−0.036 | **MẬP MỜ theo chữ nghĩa** nhưng thực chất KHÔNG mập mờ — quy tắc không tính trường hợp dấu ngược |

**Cả hai giả thuyết đăng ký trước đều không thắng theo đúng ngưỡng đã cam kết — ghi thẳng, không
lách.** Nhưng phát hiện thật (ngoài 2 giả thuyết đã đặt tên, đúng tinh thần "kết quả ngoài dự
đoán có giá trị"): **tiền đề gốc của E7 bị đảo ngược** — `cos_stage2 (0.14) < cos_stage3 (0.29) <
cos_stage4 (0.33)`, tức tầng NÔNG kém bền hơn tầng SÂU dưới suy giảm blur/downscale (một phép lọc
thông thấp phá đúng loại chi tiết tần số cao mà tầng nông nắm giữ), không phải ngược lại như
`docs/13` §3.3 giả định khi biện minh cho E7. Đầu fusion học đúng hướng giảm tin tưởng nhánh
nhiễu (stage2 chỉ góp 5.3%, dưới tỉ lệ kênh công bằng 14.3%) nhưng không đủ mạnh để bù hết. Xem
`docs/15` §15.4-15.6 cho phân tích đầy đủ + giả thuyết bổ sung (GAP hoá cả nhánh stage4 kế thừa
điểm yếu đã biết của E1) chưa kiểm chứng riêng.
