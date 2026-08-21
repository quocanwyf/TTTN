# KẾ HOẠCH NGHIÊN CỨU & BÀI BÁO — TỪ GIAI ĐOẠN 6C ĐẾN KẾT THÚC

**Phiên bản:** 1.0 (31/07/2026)
**Thay thế:** phần "Giai đoạn 7" của `docs/08-ExecutionPlan.md` (được đánh số lại thành Giai đoạn 8 ở đây).
**Kết quả 6C:** `docs/14-KetQuaChanDoan6C.md` (cổng G1 đã qua ngày 31/07/2026).
**Kết quả 6D:** `docs/15-KetQua6D.md` (cổng G2 đã qua ngày 31/07/2026).
**Đọc trước:** `docs/09-DinhHuongGVHD.md` (định hướng học thuật) · `docs/10-KienTrucMoHinh.md` (kiến trúc) · `docs/12-KetQuaThucNghiem.md` (số liệu 6B).

> **Lý do tài liệu này tồn tại.** Giai đoạn 6A + 6B đã tạo ra **nguyên liệu tốt** (kiến trúc tự mổ, hạ tầng đo, phân tích hành vi, ablation có đối chứng). Cái còn thiếu — và là cái GVHD nhắm tới khi nói *"cải tiến cấu trúc mô hình chứ không phải cải tiến cách dùng nó"* — là: (a) can thiệp **vào chính đồ thị mạng** (thêm/bớt lớp), và (b) một **chuỗi lập luận nghiên cứu** dẫn dắt các can thiệp đó, thay vì thử ngẫu nhiên rồi hợp lý hoá.

---

## 0. Nguyên tắc bất di bất dịch của giai đoạn này

Bảy quy tắc dưới đây là ranh giới giữa nghiên cứu chuyên nghiệp và dò tìm nghiệp dư. Vi phạm bất kỳ điều nào thì kết quả **không dùng được cho bài báo**.

| # | Nguyên tắc | Vì sao |
|---|---|---|
| **N1** | **Nghịch lý trước, can thiệp sau.** Không được thêm/bớt lớp nào trước khi trả lời được "hỏng vì cơ chế gì" | Can thiệp là *phép thử* cho giả thuyết, không phải mục đích |
| **N2** | **Ghi dự đoán ra giấy TRƯỚC khi chạy** (`data/eval/preregistered_predictions.md`), có ngày giờ, không sửa về sau | Chặn việc hợp lý hoá ngược sau khi thấy kết quả. Rẻ nhất, hiệu lực cao nhất |
| **N3** | **Mỗi can thiệp phải có một dòng đối chứng** — làm cùng lượng việc nhưng thiếu đúng cơ chế đang xét | Đã có tiền lệ đúng ở `docs/12` §3.4 (dòng "gộp đều") |
| **N4** | **Kết quả âm được giữ nguyên trong báo cáo** | Đã có tiền lệ: B2 vô tác dụng, AdaFace thua. Đây là điểm mạnh, không phải điểm yếu |
| **N5** | **Chống rò rỉ bằng CODE, không bằng trí nhớ** — script train phải tự `assert` rằng tập train giao rỗng với 70 ID đánh giá | Rò rỉ làm hỏng toàn bộ kết quả và không phát hiện được bằng mắt |
| **N6** | **Mỗi biến thể kiến trúc có ngưỡng riêng** | Đổi kiến trúc là đổi thang similarity. Dùng chung ngưỡng 0.35 là lỗi phương pháp (`docs/12` §5.3) |
| **N7** | **Trước khi kết luận, liệt kê mọi cách giải thích khác và loại từng cái bằng số** | Chính là mục "alternative explanations" reviewer tìm đầu tiên |

---

## 1. Bản đồ tổng thể

### ⛔ Ràng buộc chi phối tất cả: **nộp quyển 10–11/08/2026**

`docs/08-ExecutionPlan.md` §Giai đoạn 7 ghi rõ **"Nộp quyển 10–11/08"**. Hôm nay **31/07/2026** → còn **11 ngày lịch**. Đây là ràng buộc cứng và nó quyết định hai điều:

1. **Nhóm THÊM (§3.3) bị cắt khỏi phạm vi trước hạn nộp.** Chỉ làm nhóm BỚT — rẻ, chắc ăn, số đã đo sẵn.
2. **Bài báo KHÔNG nộp cùng quyển.** Hội nghị có deadline riêng, không ràng buộc bởi 10/08. Ép viết bài báo trong 11 ngày sẽ làm hỏng **cả hai**. → **Quyển trước, bài báo sau.**

```
31/07 ─── 01/08 ─── 04/08 ─────────── 09/08 ── 10-11/08        sau 10/08
  │  6C     │   6D rút gọn  │      QUYỂN + DEMO      │  NỘP  │   7 BÀI BÁO
  │ chẩn đoán│  chỉ nhóm BỚT │   (hard deadline)      │       │ (không bị ràng buộc)
      2 ngày      3 ngày            5 ngày
```

| Giai đoạn | Nội dung | Lịch | Ngày |
|---|---|---|---|
| **6C** | Chẩn đoán (D1/D2/D3, không train) | 31/07 – 01/08 | 2 |
| **6D** | Can thiệp kiến trúc — **chỉ nhóm BỚT** | 02/08 – 04/08 | 3 |
| **8** | Quyển TTTN + demo end-to-end | 05/08 – 09/08 | 5 |
| | **NỘP QUYỂN** | **10–11/08** | |
| **7** | Bài báo | sau 10/08 | 6–8 |

**Về tỉ lệ 40/60 GVHD nói:** trước hạn nộp, tỉ lệ là 5 ngày mô hình / 5 ngày viết ≈ 50/50. Phần 60% "viết" đạt đủ khi tính cả bài báo sau 10/08. Nói cách khác **tỉ lệ 40/60 đúng cho toàn cục, nhưng không đúng cho 11 ngày tới** — đừng lấy nó làm cớ để cắt phần chạy model xuống dưới 5 ngày.

---

## 2. GIAI ĐOẠN 6C — CHẨN ĐOÁN *(31/07 – 01/08, không train, không cần GPU nhiều)*

**Mục tiêu:** trả lời "hỏng vì cơ chế gì" **trước khi** động vào kiến trúc. Ba thí nghiệm dưới đây tổng cộng **dưới 1 giờ chạy máy** nhưng quyết định toàn bộ phần còn lại của đồ án.

### 6C-0. Chuẩn bị *(bắt buộc trước D1–D3)*

- [x] Viết `notebooks/10_build_trainset.py`: chia LFW thành tập train **rời hẳn** 70 ID đánh giá (20 test + 50 stranger) → còn ~5679 ID.
  - [x] **Cưỡng chế N5:** hàm `assert_no_leakage()` đọc `data/dataset_manifest.json`, `assert` giao rỗng, **ném lỗi và dừng** nếu vi phạm. Mọi script train phải gọi hàm này ở dòng đầu.
  - [x] Ghi `data/trainset_manifest.json` (seed cố định, danh sách ID, số ảnh).
- [x] Tạo `data/eval/preregistered_predictions.md` — ghi dự đoán cho D1/D2/D3 **trước khi chạy** (N2).

### 6C-D1. Bản đồ năng lượng không gian của lớp FC *(~2 phút, không cần GPU)*

**Nghịch lý:** 29.47% tham số của IR-50 nằm trong **một** lớp `Linear(25088→512)` — thứ mà mọi CNN hiện đại đã bỏ từ 2015 để dùng Global Average Pooling. Tại sao dòng nhận dạng khuôn mặt giữ lại?

**Giả thuyết cạnh tranh:**
- **H_spatial** — FC đang học **trọng số hoá theo vị trí** (mỗi ô trong 7×7 ứng một vùng khác nhau trên mặt), đúng như MobileFaceNet lập luận khi phê phán GAP → **không cắt được**.
- **H_thua** — FC gần như đối xử đều mọi vị trí, tức ≈ GAP kèm 12.58M tham số thừa → **cắt được gần như miễn phí**.

**Cách đo:** đọc `output_layer.3.weight` (512 × 25088) từ `adaface_ir50_ms1mv2.ckpt`, reshape về `(512, 512, 7, 7)`, tính chuẩn năng lượng tại **từng vị trí trong 49 ô**, chuẩn hoá rồi vẽ heatmap 7×7.

- [x] `notebooks/11_diag_fc_spatial.py` → `data/eval/figures/fc_spatial_energy.png` + `fc_spatial_energy.json`
- [x] Chỉ số chốt: **tỉ lệ (max/min)** và **độ lệch chuẩn** năng lượng giữa 49 ô.

| Kết quả | Diễn giải | Hành động |
|---|---|---|
| Năng lượng **gần đều** (tỉ lệ < ~2×) | H_thua thắng | E1/E2 gần như chắc thắng → **ưu tiên cao nhất** |
| Năng lượng **lệch mạnh**, tập trung vùng giữa | H_spatial thắng | GAP sẽ hại; **GDC (E2) mới là đáp án**, bỏ E1 hoặc giữ làm đối chứng âm |

**Giá trị kèm theo:** heatmap 7×7 cho biết mạng thực sự nhìn vào vùng nào của khuôn mặt — một hình reviewer nhớ được.

### 6C-D2. Phân kỳ activation theo tầng *(~15 phút)*

**Nghịch lý (số của chính nhóm, `docs/12` §4.1):** `blur13` giữ recall **0.9943**; `small24_blur7` chỉ còn **0.5267**. Cả hai đều phá tần số cao, detector **không sót ảnh nào** ở cả hai. Vậy vì sao chênh gần gấp đôi?

**Giả thuyết cạnh tranh:**

| | **H_info** — mất thông tin | **H_shift** — lệch phân bố |
|---|---|---|
| Nội dung | Mặt 24 px thật sự không còn chi tiết; phóng lên 112 không tạo lại được | Ảnh phóng to có thống kê tầng thấp lạ (mượt bất thường, không nhiễu cảm biến, vệt nội suy) mà WebFace600K chưa từng có → tầng đầu phản ứng sai |
| Chữ ký dự đoán | Phân kỳ **tăng dần đều** qua các stage | Phân kỳ **đã lớn ngay stage 1–2** rồi đi ngang |
| Cách chữa đúng | Multi-scale / siêu phân giải — **phải sửa kiến trúc** | Hiệu chỉnh chuẩn hoá — **gần như miễn phí** |

> `docs/12` §4.1(a) hiện đang **mặc định H_info** mà chưa kiểm chứng — một giả định đội lốt kết luận. Reviewer sẽ bắt được ngay. Đây chính là chỗ phải sửa.

**Cách đo:** đăng ký forward hook trên output từng stage của `IRBackbone`; với **cùng một ảnh gốc**, tạo hai đầu vào 112×112 (bản sạch, bản mặt-nhỏ-phóng-to); đo phân kỳ tương đối `‖a_sạch − a_suygiảm‖ / ‖a_sạch‖` tại mỗi stage.

- [x] **Đối chứng có sẵn (N3): `blur13`.** Ta *biết* nó vô hại (recall 0.9943). Nếu đường cong của `small24` **khác HÌNH DẠNG** so với `blur13` → chữ ký khác nhau → cơ chế khác nhau. Không có đối chứng này thì con số phân kỳ vô nghĩa.
- [x] `notebooks/12_diag_layer_divergence.py` → `figures/layer_divergence.png` + json

### 6C-D3. Hiệu chỉnh lại BatchNorm *(~5 phút — thí nghiệm quan trọng nhất)*

**Chỉ tính lại `running_mean` / `running_var` của các lớp BN trên ảnh phóng to. Không train một trọng số nào. Không gradient. Không optimizer.**

- [x] Reset running stats → `model.train()` chỉ cho BN → forward ~2000 ảnh phóng to (từ **ID rời tập eval**, N5) với `no_grad` → `model.eval()`.
- [x] Đo lại recall trên `small24_blur7`.
- [x] **Đối chứng bắt buộc (N3):** đo lại luôn trên **ảnh sạch**. BN mới ảnh hưởng mọi đầu vào — nếu mặt nhỏ tốt lên mà ảnh sạch tệ đi thì đó là **đánh đổi**, không phải cải thiện.
- [x] `notebooks/13_diag_bn_recalib.py`

| Kết quả | Kết luận | Hệ quả cho 6D |
|---|---|---|
| Recall hồi phục **đáng kể** | **H_shift thắng** | Nhánh multi-scale **là thừa** → bỏ E7, chuyển trọng tâm sang chuẩn hoá/thích ứng. **Đây là phát hiện bất ngờ và rẻ — có thể thành luận điểm chính của bài báo** |
| Recall **gần như không đổi** | **H_info thắng** | E7 được biện minh **bằng bằng chứng**, và bài báo có thêm luận điểm "cách chữa rẻ đã được thử và không đủ" |

> **Đây là ranh giới nghiệp dư / chuyên nghiệp của cả đồ án:** một thí nghiệm 5 phút có khả năng **giết chết đóng góp mà ta định dành cả tuần để xây**. Phải chạy nó **trước**, không phải sau.

### 🚦 CỔNG G1 — không được bắt đầu 6D nếu chưa qua

- [x] D1, D2, D3 đã chạy, có log và hình (+ D4, D5 phát sinh, + 2 đối chứng D3)
- [x] Đã đối chiếu kết quả với `preregistered_predictions.md` — **ghi rõ chỗ nào dự đoán sai** (đây là nội dung có giá trị, không phải điều đáng giấu)
- [x] Chốt được **1 câu phát biểu cơ chế** dạng *"X hỏng vì Y, nên phải chữa bằng Z"*
- [x] Từ đó chốt **danh sách can thiệp cho 6D** — mỗi can thiệp gắn với đúng một giả thuyết

> **Addendum (31/07 tối) — D5, ngoài phạm vi §2 gốc.** D4 (`docs/14` §4.4) để ngỏ một khe hở
> hình thức: H_shift chưa bị loại tại điểm vận hành 11px dù hướng hiệu ứng đã mâu thuẫn với nó.
> Thêm `notebooks/13c_diag_alias_vs_stat.py` (D5) — làm mượt `nearest` bằng Gaussian blur (toán
> tử chỉ có thể xoá thông tin, không thể thêm) ở hai liều, đo mức phục hồi so với `cubic`. Cả
> hai liều dưới ngưỡng 0.2 đã đăng ký trước (liều thấp cho kết quả **âm**: −0.31) → **H_shift bị
> loại chính thức**, không chỉ "nghiêng về". Không đổi danh sách can thiệp 6D (E0–E5 vẫn như cũ,
> E7 vẫn hoãn sau 10/08) nhưng làm câu phát biểu cơ chế ở `docs/14` §7 vững hơn — có ích khi
> viết mục "alternative explanations" (N7) cho cả quyển lẫn bài báo. Chi tiết: `docs/14` §5.

---

## 3. GIAI ĐOẠN 6D — CAN THIỆP KIẾN TRÚC *(02/08 – 04/08)*

> **Phạm vi đã nén theo deadline 10/08:** chỉ làm **nhóm BỚT** (§3.2). Nhóm THÊM (§3.3) dời sang sau khi nộp quyển, phục vụ bài báo. Lý do: nhóm BỚT có số nền đã đo sẵn, mỗi biến thể ~25 phút, và **một mình nó đã đủ làm xương sống cho cả quyển lẫn bài báo**.

### 3.1 Hạ tầng chưng cất *(02/08)*

Nút thắt: bỏ block khỏi mạng pretrained thì mạng hỏng; train lại từ đầu thì bất khả thi với 4 GB VRAM. Gỡ bằng ba mẹo cộng lại:

1. **Kế thừa trọng số** — student giữ nguyên trọng số teacher ở các block được giữ lại → khởi đầu đã gần teacher, hội tụ nhanh.
2. **Chưng cất thay vì phân loại** — loss `1 − cos(student(x), teacher(x))`; **không cần nhãn danh tính** → không head 5749 lớp (tiết kiệm VRAM) và **không có đường rò rỉ nhãn**.
3. **Cache embedding teacher một lần** → training chỉ còn forward/backward của student; teacher tốn **0 VRAM, 0 thời gian**.

- [x] `notebooks/arch_variants.py` — định nghĩa biến thể (đã thuận lợi: `IRBackbone` **đã tham số hoá sẵn `depths`**)
- [x] `notebooks/14_distill.py` — cache teacher → train student (AMP, batch 32) → lưu ckpt + `meta.json`
  - [x] Gọi `assert_no_leakage()` ở dòng đầu (N5)
- [ ] Teacher = **AdaFace IR-50** (không phải ArcFace ONNX) — vì student kế thừa trọng số từ chính nó. Baseline so sánh đã đo sẵn: F1 **0.9975** (sạch) / **0.8434** (suy giảm nặng), `docs/12` §5.3.
- [ ] Ngân sách: dưới 3 GB VRAM, **~25 phút/biến thể** trên RTX 3050.

### 3.2 Nhóm BỚT — làm trước, chắc ăn *(số đã đo sẵn)*

| # | Can thiệp | Tiết kiệm | Câu hỏi khoa học |
|---|---|---|---|
| **E0** | *(đối chứng)* Chưng cất mà **không đổi kiến trúc** | 0 | Bao nhiêu phần chênh lệch là do **bản thân việc chưng cất**, không phải do đổi kiến trúc? **Bắt buộc có (N3)** |
| **E1** | `Flatten+FC` → `GAP+FC` | **−12.58M (−28.9%)** | 25088→512 có cần thật không? |
| **E2** | `Flatten+FC` → `GDC+FC` | −12.56M | GAP có hại cho mặt không? **E1 vs E2 kiểm chứng trực tiếp luận điểm MobileFaceNet** |
| **E3** | stage3: 14 → 8 block (IR-38) | −7.09M · −2.66 ms | Stage sâu nhất có dư thừa? |
| **E4** | IR-26 (2,3,4,2) | −16.9M · **−53% latency** | Giới hạn nén ở đâu? |
| **E5** | E2 + E3 gộp | **≈ −19.7M (−45%)** | Hai cách cắt có cộng dồn? |

Số nền đã đo (`scratchpad/arch_budget.py`, RTX 3050, batch 1, 112×112):

| Cấu hình | #block | Params | vs base | GFLOPs | Latency |
|---|---|---|---|---|---|
| IR-50 (3,4,14,3) | 24 | 43,585,600 | 100.0% | 12.59 | 11.95 ms |
| IR-44 (3,4,11,3) | 21 | 40,041,280 | 91.9% | 11.21 | — |
| IR-38 (3,4,8,3) | 18 | 36,496,960 | 83.7% | 9.82 | 9.29 ms |
| IR-32 (3,4,5,3) | 15 | 32,952,640 | 75.6% | 8.43 | — |
| IR-26 (2,3,4,2) | 11 | 26,679,040 | 61.2% | 6.58 | 5.63 ms |
| IR-100 (3,13,30,3) | 49 | 65,150,912 | 149.5% | 24.15 | — |

Head: `Flatten+FC` 12,846,592 · `GAP+FC` 263,680 · `GDC+FC` 289,792.

### 3.3 Nhóm THÊM — **HOÃN tới sau 10/08** *(phục vụ bài báo, không kịp cho quyển)*

Chỉ làm cái mà cổng G1 biện minh:

| # | Can thiệp | Điều kiện kích hoạt |
|---|---|---|
| **E6** | Chèn **SE block** vào mỗi residual block, khởi tạo identity (scale = 1) | Luôn làm được — rẻ, +~2% params |
| **E7** | **Nhánh hợp nhất đa tầng** (tap stage 2+3+4 → fuse → 512-d) | **Chỉ làm nếu D3 cho thấy H_info thắng.** Nếu H_shift thắng thì đây là công dã tràng |
| **E8** | stage3: 14 → 18 block | Đối chứng âm — thêm có tốt lên không? *(thường là không, và đó là kết quả đáng báo cáo — N4)* |

Trong quyển nộp 10/08, nhóm THÊM xuất hiện ở chương **"Hướng phát triển"** kèm lý giải *vì sao* chọn chúng (dựa trên kết quả 6C) — tức vẫn thể hiện được năng lực nghiên cứu mà không cần chạy xong.

### 3.4 Đo *(gần như miễn phí — hạ tầng 6B dùng lại 100%)*

- [x] Cắm mỗi biến thể vào `eval_common.py` như một `Embedder` mới (`student_e0`…`student_e5`)
- [x] Chạy `sanity_check_embedder()` **trước khi tin bất kỳ con số nào** (chốt chặn tiền xử lý đã có)
- [x] `02_evaluate.py` ở **3 mức điều kiện** (nguyên bản / mixed / mixed_hard) — `07_ablation.py` chưa chạy grid đầy đủ, không cần cho phạm vi hiện tại
- [x] **Ngưỡng riêng cho từng biến thể (N6)**
- [x] Dựng **bảng + hình Pareto**: accuracy ↔ (params, latency) — `data/eval/distill_variants.json` + `figures/distill_pareto.png` — GFLOPs chưa đo riêng, params+latency đã đủ cho hình chủ đạo

### 🚦 CỔNG G2 — ✅ đã qua, chi tiết ở `docs/15-KetQua6D.md`

- [x] Bảng Pareto đầy đủ, có dòng đối chứng E0
- [x] Đối chiếu lại với `preregistered_predictions.md`
- [x] **Mục "cách giải thích khác" (N7)** đã viết và loại từng cái bằng số
- [x] Ít nhất **một kết luận có cơ chế** — không phải chỉ một con số cao hơn

---

## 4. GIAI ĐOẠN 7 — BÀI BÁO *(SAU 10/08 — 6–8 ngày)*

> **Thứ tự này là cố ý.** Quyển có deadline cứng 10/08; bài báo thì không. Viết quyển trước rồi bài báo sau **không mất công**: bài báo dùng lại số liệu và hình của quyển, chỉ thay khung lập luận và nén xuống 6 trang. Làm ngược lại (ép bài báo trước) sẽ hỏng cả hai.

> **Tin tốt:** `docs/12` đã là ~60% của một bài báo. Nó đã có thứ mà bài báo sinh viên thường thiếu: lý do chọn macro-average, dòng đối chứng trong ablation, báo cáo kết quả âm, chỉ số độc lập ngưỡng (AUC/EER), mục hạn chế thẳng thắn. Phần khó nhất đã xong.

### 7.1 Chọn đích *(làm ĐẦU TIÊN — quyết định số trang và phạm vi)*

- [ ] Tra deadline + template các hội nghị trong nước: **NICS · KSE · RIVF · SoICT · FAIR**
- [ ] Chốt 1 hội nghị chính + 1 dự phòng → lấy template (thường IEEE 2 cột, **6 trang**)
- [ ] **Giới hạn 6 trang là ràng buộc thiết kế**, không phải chi tiết kỹ thuật: nó quyết định bỏ thí nghiệm nào ra khỏi bài

### 7.2 Contribution claim *(viết TRƯỚC khi viết nội dung)*

Đây là câu quyết định bài được nhận hay không.

**Sai** (mô tả hệ thống): *"Chúng tôi xây dựng hệ thống điểm danh bằng nhận dạng khuôn mặt đạt F1 99.75%."* → reject, vì đó là công của tác giả ArcFace.

**Đúng** (phát biểu tri thức mới, có số) — mẫu, điền theo kết quả thật:
> Chúng tôi chỉ ra rằng **29.5% tham số của IResNet-50 tập trung trong một lớp fully-connected duy nhất**, và thay nó bằng \<GAP/GDC\> giữ được \<X\>% chất lượng trong khi giảm \<Y\>% tham số và \<Z\>% độ trễ. Qua phân tích hành vi có kiểm soát, chúng tôi cho thấy chế độ hỏng chủ đạo là **kích thước mặt nhỏ chứ không phải nhoè** (recall 0.53 so với 0.99), và xác định cơ chế gây ra nó là \<H_info / H_shift\> bằng \<phân kỳ theo tầng + hiệu chỉnh BN\>.

Ba đặc điểm bắt buộc: **có số** · **nói điều người đọc chưa biết** · **nêu cả cái không hiệu quả**.

- [ ] Viết claim ra 3 câu, dán lên đầu file outline, **mọi mục sau phải phục vụ nó**

### 7.3 Ánh xạ nội dung — cái gì tái dùng, cái gì viết mới

| Mục | Nguồn | Còn phải làm |
|---|---|---|
| Abstract | — | Viết **sau cùng** |
| 1. Introduction | `docs/09` §2 | Contribution claim (§7.2) |
| 2. Related Work | `docs/10` §B.2 (SphereFace→CosFace→ArcFace→AdaFace) | ⚠️ **Thiếu hẳn nhánh nén model** — bổ sung MobileFaceNet, ShuffleFaceNet, distillation. **Đây là phần tốn công nhất** |
| 3. Method | `docs/10` §A, §B | Mô tả biến thể + scheme chưng cất |
| 4. Experiments | **`docs/12` gần như nguyên vẹn** | Thêm bảng + hình Pareto, kết quả 6C |
| 5. Discussion | `docs/12` §3.4, §4.1, §5.3 | Thêm mục **alternative explanations** (N7) |
| 6. Limitations | `docs/12` §6.2 | Gần đủ |
| References | `docs/10` (7 refs) | Bổ sung ~10 refs |

### 7.4 Thứ tự viết *(không viết tuần tự từ đầu)*

- [ ] **B1.** Hình + bảng trước tất cả (Pareto, heatmap 7×7, phân kỳ theo tầng, ablation)
- [ ] **B2.** Method + Experiments (bám hình đã có)
- [ ] **B3.** Related Work
- [ ] **B4.** Discussion + Limitations
- [ ] **B5.** Introduction
- [ ] **B6.** Abstract — **cuối cùng**, sau khi đã biết chính xác bài nói gì
- [ ] **B7.** Rà số: mọi con số trong bài phải truy ngược được về một file trong `data/eval/`

### 7.5 Tự phản biện trước khi nộp

- [ ] Đọc lại toàn bài, tự hỏi ở mỗi kết luận: *"còn cách giải thích nào khác không?"* → nếu có mà chưa loại được bằng số → hạ giọng kết luận
- [ ] Kiểm mọi phát biểu nhân quả có thí nghiệm đối chứng chống lưng
- [ ] Mục tái lập: seed, phiên bản, câu lệnh (`docs/12` §7 đã có mẫu)

---

## 5. GIAI ĐOẠN 8 — QUYỂN TTTN + DEMO *(05/08 – 09/08, nộp 10–11/08 — chính là Giai đoạn 7 cũ của `docs/08`)*

**Ưu tiên cao nhất trong 11 ngày tới.** Nếu 6C hoặc 6D trượt lịch, cắt chúng chứ không cắt phần này.

- [ ] Quyển 30–45 trang. **Bố cục theo định hướng mới:** chương kiến trúc (6A) + chương cơ chế & cải tiến (6C+6D) là **trọng tâm học thuật**; phần "hệ thống chạy được" là phần kỹ thuật, không phải luận điểm chính
- [ ] Chèn kết quả 6C/6D — **quyển và bài báo dùng chung số liệu**, nên công viết ở đây được tái dùng gần như nguyên vẹn cho Giai đoạn 7
- [ ] Chương "Hướng phát triển": nhóm THÊM (§3.3) kèm lý giải dựa trên kết quả 6C
- [ ] Chạy thử end-to-end ≥ 30 phút + quay video demo dự phòng
- [ ] Đổi mật khẩu `super_admin` trước khi bảo vệ
- [ ] Rà lại Q&A Readiness (`01-Requirement` mục 10)
- [ ] **[BẠN LÀM]** Xác nhận buổi bảo vệ dùng máy này demo trực tiếp

---

## 6. Sổ rủi ro

| Rủi ro | Dấu hiệu sớm | Phương án |
|---|---|---|
| Mọi biến thể cắt lớp đều **tệ hơn hẳn** baseline | E1/E2 tụt > 5 pp | Vẫn là kết quả hợp lệ (N4): *"FC 12.85M là cần thiết, đây là bằng chứng"*. Chuyển trọng tâm bài báo sang phần cơ chế 6C |
| Chưng cất không hội tụ trong 4 GB | Loss không giảm sau 3 epoch | Giảm batch 32→16, bật gradient checkpointing, hoặc chỉ train head (đóng băng backbone) |
| D3 cho kết quả **mập mờ** (hồi phục một phần) | Không rơi rõ vào ô nào | Đó cũng là kết quả: **cả hai cơ chế cùng góp phần** → định lượng tỉ trọng, thành một mục riêng |
| **6D trượt lịch, lấn sang tuần viết quyển** | Chưa xong E0–E2 hết ngày 04/08 | **Dừng 6D ngay, chuyển sang viết quyển.** Quyển có deadline cứng, 6D thì không — phần đã chạy được bao nhiêu đưa vào bấy nhiêu, phần còn lại thành "hướng phát triển" |
| Không tìm được hội nghị còn hạn | Sau khi tra §7.1 | Viết theo template IEEE chuẩn, nộp kỳ sau; quyển TTTN không phụ thuộc điều này |

---

## 7. Phạm vi — cái KHÔNG làm

Ghi rõ để chống phình việc:

- ❌ **Không** train lại model từ đầu trên WebFace600K/MS1MV2 (4 GB VRAM — bất khả thi)
- ❌ **Không** sửa kiến trúc SCRFD (cần mmdet + WIDER FACE — ngoài tầm)
- ❌ **Không** đuổi theo SOTA. Giá trị của bài nằm ở **nghiên cứu có hệ thống + phân tích trung thực**, không ở việc thắng bảng xếp hạng
- ❌ **Không** thêm anti-spoofing, tracking đa khuôn mặt, mở rộng gallery — đã ghi ở `docs/12` §6.3 là "nếu có thêm thời gian"

---

## 8. Việc tiếp theo, ngay bây giờ *(hôm nay 31/07)*

1. **6C-D1**: heatmap 7×7 — 2 phút, không cần GPU, chỉ đọc trọng số có sẵn. Cho ngay một hình dùng được trong cả quyển lẫn bài báo, và **dự đoán trước** kết quả E1/E2
2. **6C-0**: script chia tập train + `assert_no_leakage()` + file pre-registration
3. **6C-D3**: hiệu chỉnh BN — 5 phút, quyết định có cần sửa kiến trúc hay không

Cả ba không phụ thuộc phản hồi GVHD → làm được ngay, và với 11 ngày còn lại thì **không có thời gian chờ**. Tài liệu này đồng thời là bản đề xuất mang đi gặp thầy; câu hỏi nên hỏi: ***"thầy thấy hướng can thiệp nào (bớt lớp FC / bớt block / thêm nhánh đa tầng) đáng ưu tiên trong thời gian còn lại?"*** — nhưng **không dừng việc để chờ trả lời**.
