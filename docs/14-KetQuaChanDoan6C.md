# KẾT QUẢ CHẨN ĐOÁN — GIAI ĐOẠN 6C (D1 · D2 · D3 · D4 · D5)

**Phiên bản:** 1.1 (31/07/2026 — thêm D5)
**Phạm vi:** ba thí nghiệm chẩn đoán của `docs/13-KeHoachNghienCuu.md` §2, cộng **D4 phát sinh
từ kết quả âm của D3**, **D5 phát sinh từ kết quả mập mờ của D4** (§4.4), và **hai dòng đối
chứng** cho D3 — chạy TRƯỚC khi động vào kiến trúc, để trả lời "hỏng vì cơ chế gì" thay vì thử
ngẫu nhiên rồi hợp lý hoá.
**Đọc kèm:** `data/eval/preregistered_predictions.md` (dự đoán ghi trước khi chạy — N2) ·
`docs/12-KetQuaThucNghiem.md` (số 6B) · `docs/10-KienTrucMoHinh.md` (kiến trúc).

> **Không train một trọng số nào trong toàn bộ tài liệu này.** D1 chỉ đọc file trọng số;
> D2 chỉ forward; D3 chỉ tính lại thống kê BatchNorm. Tổng thời gian máy dưới 10 phút.

---

## 0. Chống rò rỉ dữ liệu (N5) — làm bằng CODE, không bằng trí nhớ

`notebooks/10_build_trainset.py` chia LFW thành tập học **rời hẳn** 70 danh tính dùng để
đánh giá (20 người đã enroll + 50 người lạ):

| | Số ID | Số ảnh |
|---|---|---|
| LFW toàn bộ | 5 749 | — |
| Loại ra (tập đánh giá) | 70 | — |
| **Tập học** | **5 679** | **12 017** |

Hàm `assert_no_leakage()` đọc `data/dataset_manifest.json`, so giao và **ném lỗi dừng
chương trình** nếu khác rỗng. Nó được gọi ở dòng đầu của D3 và sẽ được gọi ở dòng đầu của
mọi script chưng cất trong 6D. Lý do phải làm bằng code: rò rỉ dữ liệu **không nhìn thấy
được bằng mắt** — hậu quả duy nhất là kết quả đẹp lên một cách khó giải thích, và không có
cách nào phát hiện sau khi đã viết vào báo cáo.

Đầu ra: `data/trainset_manifest.json` (seed 42, danh sách đầy đủ ID + ảnh).

---

## 1. D1 — Lớp FC 12.85M tham số thực sự làm gì?

*(`notebooks/11_diag_fc_spatial.py` → `data/eval/fc_spatial_energy.json`, `figures/fc_spatial_energy.png`)*

### 1.1 Nghịch lý

29.47% tham số của IR-50 (12 845 056 / 43 585 600) nằm trong **một** lớp
`Linear(25088 → 512)`. Dòng CNN tổng quát đã bỏ lớp này từ 2015 để thay bằng Global Average
Pooling. Dòng nhận dạng khuôn mặt vẫn giữ. Giữ vì nó thật sự làm việc gì đó, hay giữ theo
quán tính?

### 1.2 Cách đo

`nn.Flatten()` duyệt tensor (B, 512, 7, 7) theo thứ tự C-H-W, nên cột `c·49 + h·7 + w` của ma
trận (512 × 25088) chính là trọng số nối kênh `c` tại ô `(h, w)`. Reshape về (512, 512, 7, 7),
lấy chuẩn Frobenius trên hai trục đầu → 49 con số = sức nặng mạng dồn vào từng ô của lưới 7×7.

Toàn bộ kết luận dựa vào đúng một giả định — thứ tự Flatten là C-H-W — nên giả định đó được
**kiểm chứng bằng code** (`verify_flatten_order()`), không phải bằng tài liệu. Nếu sai, heatmap
thu được sẽ là rác nhưng vẫn trông như một heatmap hợp lệ; đó là kiểu lỗi không nhìn thấy được.

### 1.3 Kết quả

| Đại lượng | Giá trị | Dự đoán ghi trước | Đúng? |
|---|---|---|---|
| Tỉ lệ max/min giữa 49 ô | **2.10×** | 1.5 – 3.0× | ✅ |
| Độ lệch chuẩn tương đối | **0.162** | 0.10 – 0.30 | ✅ |
| Ô mạnh nhất | **(hàng 4, cột 3)** | hàng 2–4, cột 3–5 | ⚠️ lệch 1 hàng xuống dưới |
| Ô yếu nhất | **(hàng 0, cột 0)** — góc trên trái | 4 góc | ✅ |
| Tâm 3×3 / 4 góc | **1.62×** | — | |

Bản đồ chuẩn hoá (trung bình = 1) trơn và có cấu trúc rõ, không nhiễu:

```
hàng 0 (trán/tóc) : 0.57  0.70  0.80  0.88  0.87  0.78  0.70
hàng 1            : 0.76  0.91  0.98  1.04  1.02  0.99  0.92
hàng 2            : 0.82  1.00  1.10  1.16  1.12  1.11  1.00
hàng 3 (mắt/mũi)  : 0.84  1.05  1.14  1.18  1.15  1.16  1.06
hàng 4 (mũi/miệng): 0.85  1.03  1.18  1.20  1.18  1.20  1.05
hàng 5            : 0.79  1.01  1.14  1.18  1.16  1.14  1.02
hàng 6 (cằm)      : 0.68  0.93  1.11  1.18  1.16  1.09  0.91
```

### 1.4 Đọc kết quả

**Phán định: TRUNG GIAN, nghiêng H_thua.** Ngưỡng phân định (< 2.0 = H_thua, > 4.0 =
H_spatial) đã ghi trước khi chạy; 2.10 rơi sát mép trên của vùng H_thua.

Ba điều đọc được, mỗi điều dẫn tới một hệ quả thiết kế:

**(a) Vị trí CÓ ý nghĩa, nhưng ý nghĩa nhỏ.** Chênh lệch 2.1× giữa ô mạnh nhất và yếu nhất
là thật và có cấu trúc (không phải nhiễu), nên GAP — vốn ép mọi ô về đúng một trọng số — sẽ
mất một phần thông tin. Nhưng 2.1× là **quá nhỏ để biện minh cho 12.85M tham số**: cùng một
hiệu ứng có thể tái tạo bằng một lớp depthwise 7×7 (GDC) tốn ~26k tham số, tức **rẻ hơn gần
500 lần**. Đây là dự đoán cụ thể mà 6D sẽ kiểm: **E2 (GDC) ≥ E1 (GAP)**, và cả hai cùng nằm
gần baseline.

**(b) Cấu trúc thu được khớp với giải phẫu khuôn mặt sau khi align.** Hàng 0 (trán/tóc/nền
phía trên) yếu rõ rệt — 0.57 ở góc trái, thấp nhất bảng — trong khi vùng giữa từ hàng 2 đến
hàng 5 đều ≥ 1.1. Điều này **không được lập trình vào mạng**; nó xuất hiện từ dữ liệu, và là
bằng chứng gián tiếp rằng template align 5 điểm đang đặt các vùng giải phẫu vào đúng vị trí
ổn định giữa các ảnh. Nếu align sai lệch nhiều, bản đồ sẽ phẳng vì không ô nào ứng với một
vùng cố định.

**(c) Đỉnh nằm ở hàng 4, không phải hàng mắt.** Dự đoán ghi trước là vùng mắt/sống mũi (hàng
2–3); thực tế đỉnh ở hàng 4 (mũi/miệng) và toàn bộ nửa dưới khuôn mặt mạnh hơn nửa trên. Đây
là chỗ dự đoán **sai** và nó đáng ghi lại: nó cho thấy trực giác "mắt là vùng quan trọng
nhất" — đúng với thị giác người — **không** tự động đúng với mạng đã học. Một lý giải khả dĩ
(chưa kiểm chứng, ghi ở mục hạn chế): hàng trên của ảnh đã align chứa tóc và nền, hai thứ
thay đổi mạnh giữa các ảnh của cùng một người, nên mạng học cách hạ trọng số ở đó.

**Giá trị kèm theo:** heatmap này trả lời được câu hỏi "mạng nhìn vào đâu trên khuôn mặt"
bằng chính trọng số của nó, không cần Grad-CAM, không cần chạy ảnh nào.

---

## 2. D2 — Mặt nhỏ và ảnh nhoè hỏng theo hai cơ chế khác nhau?

*(`notebooks/12_diag_layer_divergence.py` → `data/eval/layer_divergence.json`, `figures/layer_divergence.png`)*

### 2.1 Nghịch lý

Số của chính nhóm (`docs/12` §4.1): `blur13` giữ recall **0.9943**; `small24_blur7` chỉ còn
**0.16** (AdaFace) / **0.53** (ArcFace). Cả hai đều là phép lọc thông thấp, cả hai detector
**không sót ảnh nào**. `docs/12` §4.1(a) giải thích bằng H_info (mặt 24 px mất hẳn thông tin)
— nhưng đó là một **giả định chưa kiểm chứng đang đội lốt kết luận**, và là điều reviewer bắt
được đầu tiên.

### 2.2 Cách đo, và ba chốt chặn

Với **cùng một ảnh gốc**, tạo hai đầu vào 112×112 (sạch / suy giảm), đo phân kỳ tương đối
`‖a_sạch − a_suygiảm‖ / ‖a_sạch‖` tại output của stem + 4 stage. 200 ảnh test, AdaFace IR-50.

1. **Dùng chung một phép align** — landmark lấy từ ảnh sạch, áp cho cả bản suy giảm. Nếu để
   detector chạy lại trên ảnh xấu thì chênh lệch đo được lẫn cả sai số hình học của align.
2. **Có dòng đối chứng `blur13`** (N3) — ta *biết* nó vô hại. Không có nó thì con số phân kỳ
   của `small24_blur7` diễn giải kiểu gì cũng được.
3. **Chuẩn hoá theo phân kỳ ở ĐẦU VÀO.** Hai điều kiện phá pixel ở mức khác nhau ngay từ
   đầu; so activation thô là so hai thứ xuất phát từ hai điểm khác nhau. Tỉ số
   `phân kỳ_stage / phân kỳ_đầu_vào` mới trả lời được câu hỏi thật: mạng **khuếch đại** hay
   **dập tắt** nhiễu loạn khi đi sâu?

### 2.3 Kết quả

| Điều kiện | đầu vào | stem | stage1 | stage2 | stage3 | stage4 | cos(embedding) |
|---|---|---|---|---|---|---|---|
| `blur13` *(đối chứng)* | 0.158 | 0.108 | 0.397 | 0.657 | 0.490 | 0.600 | **0.8779** |
| `small28` | 0.291 | 0.179 | 0.567 | 0.979 | 0.884 | 1.154 | 0.4288 |
| `small24_blur7` | 0.326 | 0.195 | 0.596 | 1.036 | 0.954 | **1.232** | **0.3133** |

Sau khi chia cho phân kỳ đầu vào (mạng khuếch đại bao nhiêu lần):

| Điều kiện | stem | stage1 | stage2 | stage3 | **stage4** |
|---|---|---|---|---|---|
| `blur13` | 0.68 | 2.51 | 4.15 | 3.10 | **3.80** |
| `small28` | 0.61 | 1.95 | 3.36 | 3.04 | **3.96** |
| `small24_blur7` | 0.60 | 1.83 | 3.18 | 2.93 | **3.78** |

### 2.4 Đọc kết quả — kể cả chỗ dự đoán sai

**Đối chiếu với dự đoán ghi trước:**

| Dự đoán | Thực tế | |
|---|---|---|
| Cả hai đều phân kỳ đáng kể ngay stage 1 (0.25–0.60) | 0.397 và 0.596 | ✅ |
| Chênh lệch ở stage 4 ≥ 1.5× | **2.05×** | ✅ |
| `blur13` ở stage 4 < 0.45 | **0.600** | ❌ |
| `small24_blur7` ở stage 4 > 0.70 | **1.232** | ✅ |
| `small24_blur7` tăng **đơn điệu** qua các stage | tăng nhưng **tụt ở stage 3** rồi vọt lại | ❌ |
| `blur13` đi ngang / giảm sau stage 2 | đúng: 0.657 → 0.490 → 0.600 | ✅ |

**Phán định theo quy tắc ghi trước: nghiêng H_info** (đường cong của `small24_blur7` "mọc"
2.07× từ stage 1 tới stage 4, đối chứng chỉ 1.51×).

**Nhưng có một quan sát KHÔNG nằm trong dự đoán, và nó quan trọng hơn phán định trên:**

> **Hệ số khuếch đại ở stage cuối gần như BẰNG NHAU cho cả ba điều kiện: 3.80 / 3.96 / 3.78.**
> Và tỉ số phân kỳ ở stage 4 (2.05×) gần đúng bằng tỉ số phân kỳ ngay tại **đầu vào**
> (0.326 / 0.158 = **2.06×**).

Nói cách khác: **mạng không phản ứng đặc biệt với mặt nhỏ.** Nó khuếch đại mọi nhiễu loạn
theo cùng một hệ số ≈ 3.8×; toàn bộ chênh lệch giữa "vô hại" và "chí mạng" đã có sẵn ở **mức
pixel**, trước khi mạng chạm vào ảnh. Đây là điều mà chỉ có dòng đối chứng + phép chuẩn hoá
theo đầu vào mới lộ ra — nhìn riêng cột `small24_blur7` thì ta sẽ kể một câu chuyện về "độ
sâu khuếch đại lỗi" hoàn toàn không có trong dữ liệu.

**Hệ quả:** D2 **không** phân định được H_info với H_shift. Nó thu hẹp câu hỏi lại: chênh
lệch nằm ở đầu vào, nên câu hỏi trở thành *"phần chênh lệch ở đầu vào đó là thông tin đã mất
hẳn, hay chỉ là thống kê lạ mà mạng chưa từng thấy?"* — và đó chính xác là câu hỏi D3 trả lời.

Quan sát bổ sung này được ghi vào JSON dưới khoá `unanticipated_observation` và **không** được
dùng để sửa quy tắc phán định — quy tắc giữ nguyên như lúc viết, kể cả khi nó dẫn tới một
kết luận mà chính tài liệu này đang làm nhẹ đi.

---

## 3. D3 — Hiệu chỉnh lại BatchNorm

*(`notebooks/13_diag_bn_recalib.py` → `data/eval/bn_recalibration*.json`, `figures/bn_recalibration*.png`)*

### 3.1 Ý tưởng — và vì sao nó phải chạy TRƯỚC

Chỉ tính lại `running_mean` / `running_var` của 78 lớp BatchNorm trên phân bố ảnh suy giảm.
**Không train một trọng số nào. Không gradient. Không optimizer.** Nếu chỉ vậy mà chất lượng
hồi phục thì chế độ hỏng "mặt nhỏ" phần lớn là lệch phân bố (H_shift), và **nhánh multi-scale
E7 — thứ nhóm định dành cả tuần để xây — là công dã tràng.**

Một thí nghiệm 5 phút có khả năng phủ định một tuần công việc thì phải chạy **trước**, không
phải sau. Đây là toàn bộ lý do 6C tồn tại.

### 3.2 Bốn chốt chặn

| | Nội dung |
|---|---|
| **N5** | Ảnh hiệu chỉnh lấy từ `data/trainset_manifest.json` — 5 679 ID rời hẳn tập đánh giá; `assert_no_leakage()` chạy ở dòng đầu |
| **N3** | Đo lại trên **cả** ảnh sạch và `blur13`. BN mới ảnh hưởng mọi đầu vào — mặt nhỏ tốt lên mà ảnh sạch tệ đi thì đó là **đánh đổi**, không phải cải thiện |
| **N6** | **Ngưỡng riêng cho từng mô hình**, chốt trên điều kiện sạch rồi áp cho mọi điều kiện (hiệu chuẩn lúc đăng ký — ngoài đời không ai biết trước hôm nay camera mờ bao nhiêu để chỉnh ngưỡng theo) |
| — | **Chỉ số chính độc lập ngưỡng**: `genuine_mean` và AUC. Recall chỉ là số phụ |

Gallery được tính **lại** bằng chính mô hình đã hiệu chỉnh — đổi model thì ngoài đời phải
enroll lại; so gallery cũ với probe mới là so hai không gian embedding khác nhau.

### 3.3 Kết quả — ngược hẳn dự đoán

Mô hình gốc, ngưỡng riêng **0.270**:

| Điều kiện | genuine_mean | AUC | macro-recall |
|---|---|---|---|
| clean | 0.7385 | 0.9999 | 0.9952 |
| blur13 | 0.6694 | 0.9994 | 0.9952 |
| `small24_blur7` | 0.2592 | 0.9830 | 0.3869 |

Sau khi hiệu chỉnh BN trên **1 965 ảnh suy giảm** (ngưỡng riêng 0.390):

| Điều kiện | genuine_mean | AUC | macro-recall |
|---|---|---|---|
| clean | 0.6864 *(−0.052)* | 0.9980 | 0.9924 |
| blur13 | 0.6236 *(−0.046)* | 0.9965 | 0.9835 |
| `small24_blur7` | **0.1680** *(−0.091)* | **0.9107** *(−0.072)* | **0.0066** |

Dự đoán ghi trước là **tăng 0.03 – 0.12**. Thực tế **giảm 0.091**. Không chỉ sai về độ lớn mà
**sai cả dấu** — đây là chỗ dự đoán sai nặng nhất của cả giai đoạn 6C.

### 3.4 Loại trừ cách giải thích khác (N7) — hai dòng đối chứng bắt buộc

Một kết quả âm mạnh như trên có **hai cách giải thích tầm thường** phải loại trước khi được
phép kết luận bất cứ điều gì:

**(a) "Bất kỳ phép tính lại thống kê nào trên ~2k ảnh LFW cũng phá mạng"** — vì ta đang thay
thống kê ước lượng từ MS1MV2 (hàng triệu ảnh) bằng thống kê từ một tập nhỏ và hẹp.
→ Đối chứng: hiệu chỉnh trên **1 988 ảnh SẠCH**, mọi thứ khác giữ nguyên.

**(b) "Thiếu mẫu nên ước lượng phương sai bị nhiễu"**
→ Đối chứng: lặp lại với **8 000 ảnh** suy giảm.

| Phép hiệu chỉnh | clean genuine | clean AUC | `small24_blur7` genuine | `small24_blur7` AUC |
|---|---|---|---|---|
| — *(mô hình gốc)* | 0.7385 | 0.9999 | 0.2592 | 0.9830 |
| **1 988 ảnh SẠCH** *(đối chứng a)* | 0.7324 | 0.9997 | 0.2357 | 0.9729 |
| 1 965 ảnh suy giảm | 0.6864 | 0.9980 | **0.1680** | **0.9107** |
| 7 890 ảnh suy giảm *(đối chứng b)* | 0.6849 | 0.9979 | **0.1661** | **0.9092** |

**Đối chứng (a) là mấu chốt.** Hiệu chỉnh BN **tự nó gần như vô hại**: hiệu chỉnh trên ảnh
sạch chỉ làm AUC nhúc nhích 0.9999 → 0.9997 và macro-recall trên ảnh sạch **không đổi một
phần vạn nào**. Vậy thiệt hại ở dòng dưới **không** đến từ "tính lại thống kê trên tập nhỏ",
mà đến **đúng từ việc kéo thống kê về phía phân bố suy giảm**.

**Đối chứng (b) đóng nốt lối thoát còn lại.** Gấp **4 lần** số ảnh hiệu chỉnh (1 965 → 7 890)
làm kết quả xê dịch đúng 0.002 trên `genuine_mean` và 0.0015 trên AUC — nằm trong nhiễu. Thiếu
mẫu **không phải** nguyên nhân; con số đã hội tụ từ 2 000 ảnh.

### 3.5 Kết luận D3

**Phán định theo quy tắc ghi trước: H_info thắng.** Nhưng kết quả mạnh hơn cả những gì quy
tắc đó dự trù — nó không dừng ở "cách chữa rẻ không đủ" mà là:

> **Thích ứng thống kê BatchNorm về phía phân bố ảnh mặt nhỏ không những không cứu được, mà
> còn phá thêm** — AUC 0.9830 → 0.9107, similarity cặp đúng người mất 35% giá trị. Trong khi
> đúng phép hiệu chỉnh ấy làm trên ảnh sạch thì gần như không để lại dấu vết.

Cơ chế khả dĩ (ghi rõ là **suy luận, chưa kiểm chứng riêng**): trọng số của mạng đã được học
**đồng thời** với thống kê BN của MS1MV2. Thay thống kê đó bằng thống kê của một miền khác sẽ
đặt mọi tầng sau vào một thang chuẩn hoá mà trọng số chưa từng thấy — và mất mát do lệch thang
lớn hơn phần lợi thu được từ việc khớp miền. Đây cũng là lý do AdaBN chỉ hiệu quả khi lệch
miền **nhẹ**.

**Hệ quả trực tiếp cho 6D:** nhánh multi-scale **E7 được biện minh bằng bằng chứng, không
phải bằng trực giác** — cách chữa rẻ đã được thử một cách nghiêm túc và thất bại. Đây đúng
là thứ `docs/13` §2 gọi là "ranh giới nghiệp dư / chuyên nghiệp": ta biết E7 đáng làm vì đã
loại được phương án rẻ hơn, chứ không phải vì nó nghe hay.

---

## 4. D4 — Tách "mất thông tin" khỏi "lệch thống kê"

*(`notebooks/13b_diag_interp_kernel.py` → `data/eval/interp_kernel_v1_void.json`,
`interp_kernel_v2.json`, `interp_kernel_v2_w11.json`; hình `figures/interp_kernel_v2*.png`)*

### 4.1 Vì sao phải có D4

D3 chỉ bác được **một cách chữa cụ thể** của H_shift (thống kê bậc 1-2), chưa bác được **bản
thân H_shift**: vẫn có thể lập luận rằng lệch phân bố là thật, chỉ có điều BN không mô tả nổi
nó. Muốn đóng câu hỏi thì cần một can thiệp đổi **đúng biến đang tranh cãi**.

**Thiết kế:** mọi cánh đều thu ảnh về **cùng một số pixel bằng cùng một phép INTER_AREA** — tức
đi qua **cùng một nút cổ chai thông tin** — và chỉ khác nhau ở cách **phóng ngược lên**
(nearest / linear / cubic / lanczos4 / linear+unsharp). Biến độc lập duy nhất là thống kê tầng thấp.

### 4.2 v1 TỰ VÔ HIỆU — và vì sao vẫn giữ trong báo cáo

Bản v1 suy giảm ảnh gốc rồi detect + align lại. Kết quả: biên độ tỉ lệ năng lượng tần số cao
giữa các kernel chỉ **0.0061**, dưới ngưỡng 0.02 mà chính nhóm đã ghi trước → **thí nghiệm
không có biến độc lập**, vì phép align cuối cùng resize vùng mặt về 112 px và xoá gần hết dấu
vết của kernel. Theo đúng quy tắc đã ghi, v1 bị tuyên **VÔ HIỆU** và **không** được dùng để
kết luận gì.

Giữ lại trong báo cáo vì hai lý do: (i) đó là bằng chứng rằng điều kiện tiên quyết thật sự có
hiệu lực chứ không phải câu chữ trang trí; (ii) v1 cho **một kết quả riêng vẫn đúng**: cánh
`nearest` làm **detector sập hoàn toàn — 0/868 ảnh tìm thấy mặt**. Thống kê tầng thấp ảnh
hưởng rất mạnh tới **detector**, dù chưa nói được gì về **embedder**. Hai khâu hỏng theo hai
kiểu khác nhau, đúng như `docs/12` §4.1(b) đã tách.

### 4.3 v2 — hai điểm vận hành

v2 áp phép thu-phóng **ngay trên crop 112×112 đã align**, nên kernel là thứ cuối cùng chạm vào
tensor đầu vào. Biên độ tần số cao đạt **0.098 – 0.138** ≫ 0.05 → điều kiện tiên quyết đạt.

**(a) 24 px trên crop** — nhưng recall vẫn **0.9952**, tức đang thử ở chỗ model **chưa hỏng**:

| Cánh | tần số cao | genuine | AUC |
|---|---|---|---|
| *(ảnh sạch, mốc trên)* | 0.2004 | 0.7385 | 0.9999 |
| nearest | 0.2971 | 0.5782 | 0.9985 |
| linear | 0.1664 | 0.5831 | 0.9987 |
| cubic | 0.1599 | 0.5871 | 0.9988 |
| lanczos4 | 0.1593 | 0.5815 | 0.9986 |
| linear+unsharp | 0.1717 | 0.5835 | 0.9988 |

Biên độ genuine **0.0089**, unsharp − linear **+0.0004** → khớp dự đoán, phán định **H_info**.

**(b) 11 px trên crop** — mức tương đương `small24_blur7` của 6B, tức **đúng điểm hỏng**:

| Cánh | tần số cao | lệch so với ảnh sạch | genuine | AUC | macro-recall |
|---|---|---|---|---|---|
| nearest | 0.2712 | **0.0708** | **0.1485** | 0.8875 | 0.4470 |
| linear | 0.1739 | 0.0265 | 0.1997 | 0.9632 | 0.6898 |
| cubic | 0.1731 | 0.0273 | **0.2172** | **0.9691** | 0.7369 |
| lanczos4 | 0.1729 | 0.0275 | 0.2117 | 0.9643 | 0.7475 |
| linear+unsharp | 0.1838 | **0.0166** | 0.1897 | 0.9567 | 0.6771 |

Biên độ genuine **0.0687** > ngưỡng 0.04 → **theo đúng quy tắc ghi trước, phán định là
"H_shift còn sống"**, và **dự đoán của nhóm lại sai một lần nữa**.

### 4.4 Nhưng cơ chế đi ngược lại chính phán định đó (N7)

Phán định trên chỉ nói "kết quả phụ thuộc vào kernel". Nó **không** nói phụ thuộc **theo hướng
nào** — và hướng mới là chỗ H_shift chết:

> **H_shift dự đoán:** thống kê càng gần ảnh thật thì càng tốt. Cột "lệch so với ảnh sạch"
> vì vậy phải **tương quan âm** với genuine.
>
> **Thực tế:** `linear+unsharp` **gần ảnh sạch nhất** (lệch 0.0166) nhưng chỉ xếp **thứ 4/5**
> (0.1897) — **thua cả `linear`** mà nó được sinh ra để sửa (−0.0100). Còn `cubic` lệch **gấp
> 1.6 lần** unsharp lại **tốt nhất**.

Bơm tần số cao trở lại — đúng thứ H_shift bảo là thiếu — **làm kết quả tệ đi**. Vậy biên độ
0.0687 không đến từ "khớp thống kê", mà đến từ một biến khác: **chất lượng tái tạo tín hiệu
thật**. `nearest` lấy đúng một mẫu cho cả vùng lân cận nên tạo méo răng cưa — đó là **hỏng
thông tin**, không phải lệch thống kê; `cubic`/`lanczos4` nội suy từ nhiều mẫu nên giữ lại
nhiều tín hiệu thật hơn. Và `unsharp` khuếch đại luôn cả méo lẫn tín hiệu, nên lỗ vốn.

**Trạng thái ghi vào báo cáo, không làm tròn theo hướng có lợi:**

| | |
|---|---|
| Theo quy tắc đăng ký trước | H_shift **chưa bị loại** ở điểm vận hành 11 px |
| Theo hướng của hiệu ứng | Cơ chế quan sát được **mâu thuẫn** với H_shift; giải thích khớp hơn là "chất lượng tái tạo" (một dạng của H_info) |
| Mức tin cậy | Phần diễn giải ở dòng trên **hình thành SAU khi thấy số liệu** — nó là **giả thuyết cho lần sau**, không phải kết luận đã kiểm chứng |

Cách kiểm dứt điểm (chưa làm, ghi vào hướng phát triển): so `nearest` với một cánh có **cùng
mức méo răng cưa nhưng thống kê khác** — ví dụ nearest rồi làm mượt nhẹ. Nếu vẫn tệ như nhau
thì méo thông tin là nguyên nhân, và H_shift đóng lại hoàn toàn.

---

## 5. D5 — Làm mượt `nearest` để đóng câu hỏi mà D4 để ngỏ

*(`notebooks/13c_diag_alias_vs_stat.py` → `data/eval/alias_vs_stat_w11.json`,
`figures/alias_vs_stat_w11.png` — **phát sinh sau khi đọc D4, không nằm trong `docs/13` §2**)*

### 5.1 Vì sao có D5

D4-v2 tại 11 px (điểm hỏng thật) không loại được H_shift theo đúng luật đã đăng ký (biên độ
0.0687 > ngưỡng 0.04), nhưng *hướng* của hiệu ứng mâu thuẫn với chính H_shift (§4.4): bơm tần
số cao (`linear_unsharp`) làm kết quả tệ đi thay vì tốt lên. Đó là quan sát hình thành **sau
khi thấy số liệu** — đúng quy trình thì phải kiểm lại bằng một thí nghiệm mới, không được dùng
trực tiếp để kết luận. D5 là phép kiểm đó, đã ghi sẵn hướng làm ở cuối §4.4.

### 5.2 Thiết kế — một chốt chặn logic sạch hơn D4

Giữ nguyên cánh `nearest` (méo khối vuông, tệ nhất nhóm D4), **cộng thêm** Gaussian blur ở hai
liều (σ = 0.8 và 1.6). Điểm mấu chốt: **blur chỉ có thể xoá thông tin, không thể tái tạo lại
thông tin đã mất** — khác với `cubic`/`lanczos4` vốn là phép nội suy có thể bị nghi ngờ là "tái
tạo tín hiệu thật". Vì vậy đây là cách duy nhất đổi thống kê tầng thấp mà **không** để lại kẽ hở
"có lẽ nó thêm thông tin thật".

**Đăng ký trước (N2):** `recovery = (gen[nearest_smooth] − gen[nearest]) / (gen[cubic] − gen[nearest])`.
≥ 0.5 ở cả hai liều và tăng theo liều → H_shift còn sống. < 0.2 ở cả hai liều → H_shift bị loại.
Còn lại → mập mờ.

**Đối chứng có sẵn (N3):** `nearest`, `linear`, `cubic` lấy lại nguyên số từ D4 (cùng hạ tầng,
cùng seed dữ liệu) — không chạy lại, dùng để xác nhận tính lặp lại: cả ba khớp D4 tuyệt đối
(0.1485 / 0.1997 / 0.2172), xác nhận hai thí nghiệm đo đúng cùng một hệ thống.

### 5.3 Kết quả — recovery ÂM ở liều thấp

| Cánh | tần số cao | genuine | AUC | macro-recall | recovery |
|---|---|---|---|---|---|
| `nearest` *(mốc dưới)* | 0.2712 | 0.1485 | 0.8875 | 0.4470 | 0 *(định nghĩa)* |
| `nearest_smooth_lo` (σ=0.8) | 0.1651 | **0.1274** | 0.8448 | **0.2988** | **−0.3071** |
| `nearest_smooth_hi` (σ=1.6) | 0.1614 | 0.1599 | 0.9159 | 0.5337 | **0.1659** |
| `linear` | 0.1739 | 0.1997 | 0.9632 | 0.6898 | — |
| `cubic` *(mốc trên)* | 0.1731 | 0.2172 | 0.9691 | 0.7369 | 1 *(định nghĩa)* |

Điều kiện tiên quyết đạt: tần số cao giảm đơn điệu theo liều (0.2712 → 0.1651 → 0.1614), vượt
xuống dưới cả `linear`/`cubic` — tức thống kê tầng thấp thực sự đã dịch chuyển đúng hướng H_shift
đòi hỏi, còn nhiều hơn cần thiết.

### 5.4 Đọc kết quả

**Cả hai liều đều dưới ngưỡng 0.2 → theo đúng quy tắc đã đăng ký, H_shift bị loại.**

Điều đáng chú ý hơn cả ngưỡng: ở liều thấp, recovery **âm** — làm mượt `nearest` khiến kết quả
**tệ hơn** chính `nearest` (macro-recall 0.4470 → 0.2988), dù thống kê tần số cao đã xích lại
gần `linear`/`cubic` hơn. Đây là bằng chứng trực tiếp, không chỉ là "không giúp gì", mà là
**thống kê tầng thấp tự nó không phải biến quyết định** — nếu nó là biến quyết định thì xích
gần thống kê mục tiêu phải luôn có lợi hoặc trung tính, không thể có lợi âm. Ở liều cao, kết quả
nhích lên (0.2988 → 0.5337) nhưng vẫn cách `cubic` (0.7369) rất xa — nhiều khả năng đây chỉ là
hiệu ứng làm mờ cạnh khối vuông (giảm méo cấu trúc cao tần cực đoan của `nearest`) chứ không
phải "khớp thống kê" theo nghĩa H_shift đề xuất.

**Kết luận D5:** H_shift bị loại tại điểm vận hành 11 px, bằng một thí nghiệm không thể bị bẻ
lại theo hướng "có lẽ đã thêm thông tin" (blur không tạo thông tin). Nghịch lý còn lại của D4
(`linear_unsharp` thua `linear`, `cubic` thắng dù lệch thống kê xa hơn) giờ có lời giải nhất
quán: khác biệt giữa các kernel ở D4 phản ánh **chất lượng tái tạo tín hiệu**, không phải mức
độ khớp thống kê — đúng như suy đoán chưa kiểm chứng ở §4.4, nay đã được kiểm chứng bằng một
thí nghiệm độc lập.

---

## 6. Đối chiếu toàn bộ với dự đoán đăng ký trước (N2)

| Thí nghiệm | Dự đoán | Thực tế | |
|---|---|---|---|
| D1 tỉ lệ max/min | 1.5 – 3.0× | 2.10× | ✅ |
| D1 std/mean | 0.10 – 0.30 | 0.162 | ✅ |
| D1 ô mạnh nhất | hàng 2–4 (vùng mắt) | hàng 4 (mũi/miệng) | ❌ |
| D1 ô yếu nhất | 4 góc | góc trên trái | ✅ |
| D2 phân kỳ stage 1 | 0.25 – 0.60 cả hai | 0.397 / 0.596 | ✅ |
| D2 tỉ số stage 4 | ≥ 1.5× | 2.05× | ✅ |
| D2 `blur13` stage 4 | < 0.45 | 0.600 | ❌ |
| D2 `small24_blur7` đơn điệu tăng | có | tụt ở stage 3 | ❌ |
| D2 hệ số khuếch đại | *(không dự đoán)* | **bằng nhau ở stage cuối** | ⚠️ ngoài dự kiến |
| **D3 Δgenuine** | **+0.03 … +0.12** | **−0.091** | ❌ **sai cả dấu** |
| D3 ảnh sạch | giảm 0.00 – 0.03 | giảm 0.052 | ❌ (tệ hơn dự đoán) |
| D4-v1 điều kiện tiên quyết | > 0.05 | 0.0061 | ❌ → **tự vô hiệu** |
| D4-v2 24px biên độ genuine | < 0.04 | 0.0089 | ✅ |
| D4-v2 11px biên độ genuine | < 0.04 | 0.0687 | ❌ |
| D4-v2 unsharp − linear | ±0.02 | −0.0100 | ✅ |
| D5 recovery (cả hai liều) | ≥ 0.5 hoặc < 0.2 | −0.3071 / 0.1659 | ✅ (< 0.2 cả hai → H_shift bị loại) |

**8 đúng / 7 sai / 1 ngoài dự kiến.** Tỉ lệ này tự nó là một kết quả: nếu dự đoán đúng gần
hết thì các thí nghiệm đã không cần chạy; nếu sai gần hết thì mô hình tư duy về hệ thống là
sai từ gốc. Chỗ sai nặng nhất — D3 sai cả dấu — chính là chỗ sinh ra phát hiện đáng giá nhất;
D5 không nằm trong luật đúng/sai (nó tự đăng ký hai ngưỡng loại trừ nhau) nhưng khoá lại đúng
chỗ D4 để ngỏ.

---

## 7. 🚦 CỔNG G1 — trạng thái

| Yêu cầu (`docs/13` §2) | Trạng thái |
|---|---|
| D1, D2, D3 đã chạy, có log và hình | ✅ (+ D4, D5 phát sinh, + 2 dòng đối chứng D3) |
| Đối chiếu với `preregistered_predictions.md`, ghi rõ chỗ sai | ✅ §5 |
| Chốt **1 câu phát biểu cơ chế** | ✅ dưới đây |
| Chốt danh sách can thiệp cho 6D | ✅ §7 |

### Câu phát biểu cơ chế

> **Chế độ hỏng chủ đạo của hệ thống là kích thước khuôn mặt, không phải độ nhoè; nguyên nhân
> là THÔNG TIN đã mất ở mức pixel chứ không phải lệch phân bố thống kê — nên phải chữa bằng
> KIẾN TRÚC (đa tầng / đa tỉ lệ), và mọi cách chữa bằng chuẩn hoá đều đã được thử và thất bại.**

Bốn bằng chứng độc lập chống lưng, không cái nào một mình đủ:

1. **D2** — mạng khuếch đại mọi nhiễu loạn theo **cùng một hệ số ≈3.8×**; chênh lệch giữa "vô
   hại" và "chí mạng" đã có sẵn **ở mức pixel** trước khi mạng chạm vào ảnh.
2. **D3** — thích ứng thống kê BatchNorm về phía phân bố mặt nhỏ làm AUC **tụt 0.983 → 0.911**;
   đối chứng trên ảnh sạch gần như không đổi (0.9999 → 0.9997) và tăng gấp 4 lần dữ liệu không
   đổi gì → không phải lỗi phương pháp, không phải thiếu mẫu.
3. **D4-v2 @24px** — đổi hẳn kiểu thống kê tầng thấp gần như **không đổi kết quả** (biên độ 0.0089).
4. **D4-v2 @11px** — bơm lại tần số cao (`unsharp`) làm kết quả **tệ đi**, tức thứ H_shift bảo
   là thiếu thì thêm vào lại có hại. Ở điểm vận hành này biên độ giữa các kernel vượt ngưỡng đã
   đăng ký, nên D4 một mình **chưa** loại được H_shift về mặt hình thức — đóng lại bằng D5.
5. **D5 @11px** — làm mượt `nearest` (chỉ xoá thông tin, không thể thêm) theo hai liều: liều
   thấp cho **recovery âm** (−0.31, tệ hơn cả `nearest` dù thống kê đã xích gần `linear`/`cubic`
   hơn), liều cao chỉ phục hồi 17% khoảng cách tới `cubic`. Cả hai dưới ngưỡng 0.2 đã đăng ký
   trước → **H_shift bị loại chính thức** tại điểm vận hành hỏng thật.

### Điều CHƯA chứng minh được (ghi để không tự lừa mình)

- D1 chỉ nói lớp FC **lệch nhẹ theo vị trí**; nó **không** chứng minh GAP/GDC sẽ giữ được chất
  lượng — đó là việc của E1/E2 ở 6D. D1 chỉ làm cho dự đoán trở nên có căn cứ.
- D5 cô lập được "blur không giúp gì" nhưng **chưa** chỉ ra chính xác `cubic`/`lanczos4` tái tạo
  được đặc điểm gì mà `nearest` không có — chỉ loại được lời giải thích thống kê, chưa mô tả
  đầy đủ lời giải thích thay thế (H_info dạng "chất lượng tái tạo"). Đủ để chốt hướng chữa
  (kiến trúc, không phải chuẩn hoá) nhưng chưa đủ để viết một cơ chế định lượng cho bài báo.
- Toàn bộ 6C chạy trên **suy giảm tổng hợp từ LFW**, không phải ảnh camera thật. Hạn chế này
  đã ghi ở `docs/12` §6.2 và vẫn nguyên giá trị.

---

## 8. Danh sách can thiệp chốt cho 6D — mỗi cái gắn một giả thuyết

| # | Can thiệp | Giả thuyết nó kiểm | Căn cứ từ 6C |
|---|---|---|---|
| **E0** | Chưng cất, **không** đổi kiến trúc | Bao nhiêu phần chênh lệch là do bản thân việc chưng cất | Bắt buộc (N3) |
| **E1** | Flatten+FC → **GAP**+FC | Vị trí có quan trọng không? | D1: lệch 2.10× — có nhưng nhỏ |
| **E2** | Flatten+FC → **GDC**+FC | GDC ~26k tham số có tái tạo được hiệu ứng vị trí? | D1: cấu trúc trơn, hợp giải phẫu ⇒ dự đoán **E2 ≥ E1** |
| **E3** | stage3: 14 → 8 block | Stage sâu nhất có dư thừa? | Không đổi so với kế hoạch |
| **E4** | IR-26 (2,3,4,2) | Giới hạn nén ở đâu? | — |
| **E5** | E2 + E3 | Hai cách cắt có cộng dồn? | — |
| **E7** *(hoãn)* | Nhánh hợp nhất đa tầng | **Được biện minh bằng bằng chứng** (D2+D3+D4+D5) nhưng **vẫn hoãn sau 10/08** | `docs/13` §1: deadline quyển là ràng buộc cứng |

**Thứ tự không đổi so với `docs/13` §3.2** — nhóm BỚT vẫn là xương sống của quyển. Cái 6C thay
đổi không phải danh sách việc, mà là **lý do** cho từng việc: trước 6C, E7 là một ý tưởng nghe
hay; sau 6C (+ D5), nó là kết luận rút ra từ năm thí nghiệm trong đó có bốn cái đã cố gắng phủ
định nó, và cái cuối cùng (D5) đóng nốt lỗ hổng hình thức mà D4 để lại.
