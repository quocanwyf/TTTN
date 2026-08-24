# NGỮ CẢNH CHO AI HƯỚNG DẪN — TỪ PHÁT HIỆN VẤN ĐỀ ĐẾN D1–D5 VÀ E0–E8

## 1. Tài liệu này dùng để làm gì?

Tài liệu này gom lại toàn bộ mạch lập luận của phần nghiên cứu mô hình trong đồ án TTTN,
đặc biệt là giai đoạn 6C–6D. Có thể đưa nguyên file này cho một AI khác để AI:

- giải thích lại từng bước theo kiểu gia sư;
- hỏi đáp phản biện về phương pháp nghiên cứu;
- phân biệt rõ hiện tượng, giả thuyết, thí nghiệm, kết quả và giới hạn;
- giúp luyện trình bày với GVHD hoặc hội đồng;
- không suy diễn quá mức từ các con số đã đo.

Đây là tài liệu ngữ cảnh và diễn giải. Khi cần kiểm tra con số hoặc chi tiết triển khai, nguồn
gốc ưu tiên là:

1. `docs/12-KetQuaThucNghiem.md` — hạ tầng đo và phát hiện ban đầu ở 6B.
2. `docs/13-KeHoachNghienCuu.md` — kế hoạch, dự đoán và các cổng G1/G2.
3. `docs/14-KetQuaChanDoan6C.md` — kết quả D1–D5.
4. `docs/15-KetQua6D.md` — kết quả E0–E8, E0_aug, bootstrap và thí nghiệm bổ sung.
5. `docs/17-BaoCaoTienDo-08082026.md` — bản kể đầy đủ theo mạch đầu–giữa–đuôi.

## 2. Làm rõ tên gọi để tránh nhầm

Trong báo cáo tiến độ, **Phần D** là giai đoạn **6C — chẩn đoán cơ chế hỏng** và **Phần E** là
giai đoạn **6D — can thiệp kiến trúc**.

Ở cấp thí nghiệm:

- `D1` đến `D5` là năm thí nghiệm **diagnosis/chẩn đoán** trong 6C.
- `E0` đến `E8` là các **experiment/can thiệp** trong 6D.
- `E0_aug`, `E0_aug_ext`, `E7b`, `E6-D1`, `E7-D1` là các phép kiểm bổ sung nảy sinh sau kết
  quả ban đầu.

Vì vậy “các D, các E” không phải là phase độc lập. Chúng là chuỗi thí nghiệm nằm trong hai
phase 6C và 6D.

## 3. Điểm xuất phát: vì sao phải chuyển sang nghiên cứu cơ chế?

### 3.1 Hai lần đổi hướng

Ban đầu, đề tài tập trung xây hệ thống kiểm soát ra/vào bằng nhận diện khuôn mặt: SCRFD phát
hiện mặt, ArcFace sinh embedding, sau đó so độ tương đồng để xác định danh tính.

Ngày 25/07/2026, GVHD phản biện rằng việc ghép các mô hình pretrained, chạy realtime và báo
accuracy/FPS chủ yếu là công việc kỹ thuật. Nếu muốn có giá trị học thuật, nhóm phải hiểu cấu
trúc, cơ chế vận hành và có can thiệp vào mô hình.

Ngày 31/07/2026, hai cải tiến đã làm — gộp embedding nhiều frame và gán trọng số theo chất
lượng — tiếp tục được phân loại là cải tiến **cách dùng mô hình**, chưa phải cải tiến **bản thân
mô hình**. Yêu cầu mới là phải thêm/bớt lớp trong đồ thị mạng và giải thích được vì sao.

Hệ quả:

- accuracy, F1, FAR, FPS vẫn cần, nhưng trở thành **công cụ đo**, không còn là đóng góp chính;
- hạ tầng 6B không bị bỏ: nó được tái dùng để đo công bằng mọi biến thể kiến trúc ở 6D;
- không được sửa kiến trúc theo kiểu thử ngẫu nhiên; phải chẩn đoán cơ chế hỏng trước.

### 3.2 Phát hiện làm đổi hướng toàn bộ nghiên cứu

Trên hạ tầng 6B, kết quả cho thấy:

- ảnh bị nhoè mạnh `blur13`: recall vẫn **0.9943**;
- mặt nhỏ, ví dụ `small24_blur7`: recall chỉ khoảng **0.53 với ArcFace** và **0.16 với
  AdaFace**;
- detector vẫn tìm thấy mặt, nên phần hỏng chính nằm ở nhận dạng/embedding, không phải detect.

Kết luận hiện tượng: **kẻ thù số một là kích thước mặt, không phải độ nhoè**.

Nhưng câu “mặt nhỏ làm mất thông tin” lúc này chỉ là một lời giải thích hợp lý, chưa phải kết
luận khoa học. Có hai giả thuyết cạnh tranh:

- **H_info — mất thông tin:** mặt chỉ còn rất ít pixel nên chi tiết danh tính đã mất thật;
  resize lên 112×112 không thể tạo lại thông tin.
- **H_shift — lệch phân bố:** thông tin vẫn còn, nhưng ảnh phóng to có thống kê lạ so với ảnh
  mạng từng học, nên mạng phản ứng sai.

Hai giả thuyết dẫn tới hai cách chữa hoàn toàn khác nhau:

- nếu H_info đúng: phải thay đổi cách mô hình trích/tổng hợp đặc trưng;
- nếu H_shift đúng: có thể chỉ cần hiệu chỉnh chuẩn hoá/thống kê, rẻ hơn rất nhiều.

Đó là lý do phase 6C tồn tại.

## 4. Nguyên tắc phương pháp của 6C–6D

Các kết quả phải được đọc cùng bảy nguyên tắc sau:

1. **N1 — nghịch lý trước, can thiệp sau:** chưa hiểu hỏng vì sao thì chưa sửa mạng.
2. **N2 — đăng ký dự đoán trước:** dự đoán được ghi ra file trước khi chạy để chống hợp lý hoá
   ngược sau khi thấy kết quả.
3. **N3 — có đối chứng:** mỗi can thiệp cần một dòng làm cùng lượng việc nhưng thiếu đúng cơ
   chế đang xét.
4. **N4 — giữ kết quả âm:** thí nghiệm thất bại hoặc dự đoán sai vẫn phải báo cáo.
5. **N5 — chống rò rỉ bằng code:** tập train loại hẳn 70 danh tính đánh giá; script phải dừng
   nếu phát hiện giao nhau.
6. **N6 — ngưỡng riêng cho mỗi biến thể:** đổi kiến trúc làm đổi thang similarity; dùng một
   ngưỡng chung là sai phương pháp.
7. **N7 — loại cách giải thích khác:** trước khi kết luận phải liệt kê và kiểm tra các nguyên
   nhân thay thế.

Tập học dùng 5.679 danh tính/12.017 ảnh LFW, tách khỏi 20 danh tính đã enroll và 50 người lạ
dùng đánh giá. Seed chính là 42. Hạ tầng giữ detector, aligner và dữ liệu đo cố định khi chỉ
muốn so embedder/kiến trúc.

## 5. Phase 6C — D1 đến D5 chẩn đoán điều gì?

### D1 — Lớp FC 12,85 triệu tham số thật sự làm gì?

**Nghịch lý:** 12.845.056 tham số, tương đương 29,47% toàn IR-50, nằm trong
`Linear(25088→512)`. CNN tổng quát thường dùng GAP rẻ hơn, nhưng face recognition vẫn giữ FC.

**Câu hỏi:** FC có thật sự mã hoá vị trí không, hay gần như đối xử đều 49 ô của lưới 7×7 và
chứa rất nhiều tham số thừa?

**Cách đo:** reshape ma trận trọng số theo đúng thứ tự C-H-W thành cấu trúc 7×7, rồi lấy năng
lượng trọng số theo từng vị trí. Thứ tự flatten được kiểm chứng bằng code để tránh heatmap giả
nhưng trông vẫn hợp lý.

**Kết quả chính:**

- ô mạnh nhất/ô yếu nhất = **2,10×**;
- độ lệch chuẩn tương đối = **0,162**;
- tâm 3×3 mạnh hơn bốn góc **1,62×**;
- vùng mũi/miệng mạnh, vùng trán/tóc/góc yếu;
- đỉnh nằm ở hàng 4, không phải vùng mắt như dự đoán ban đầu.

**Cách đọc đúng:** vị trí **có** ý nghĩa và heatmap khớp cấu trúc mặt sau align, nhưng mức
2,10× nhỏ so với chi phí 12,85 triệu tham số. D1 không chứng minh GAP/GDC sẽ tốt; nó chỉ tạo
dự đoán có căn cứ: **GDC phải tốt hơn hoặc bằng GAP**, vì GDC giữ cấu trúc vị trí với khoảng
26 nghìn tham số.

### D2 — Mạng có khuếch đại lỗi mặt nhỏ khác lỗi nhoè không?

**Câu hỏi:** lỗi mặt nhỏ có phát sinh bên trong mạng, hay khác biệt đã tồn tại ngay ở pixel?

**Cách đo:** với cùng ảnh, đo phân kỳ tương đối giữa activation sạch và suy giảm tại stem và
bốn stage. Dùng chung align, có `blur13` làm đối chứng, và chia phân kỳ mỗi stage cho phân kỳ
đầu vào.

**Kết quả:** ở stage cuối, hệ số khuếch đại gần như giống nhau:

- `blur13`: **3,80×**;
- `small28`: **3,96×**;
- `small24_blur7`: **3,78×**.

Phân kỳ thô stage4 của mặt nhỏ lớn hơn blur khoảng 2,05×, nhưng phân kỳ ở pixel đầu vào cũng
lớn hơn khoảng 2,06×.

**Cách đọc đúng:** mạng không có phản ứng đặc biệt chỉ dành cho mặt nhỏ. Nó khuếch đại các
nhiễu loạn theo hệ số gần giống nhau; khác biệt “vô hại/chí mạng” đã có trước khi mạng xử lý.
D2 thu hẹp câu hỏi nhưng **chưa** phân biệt được H_info với H_shift.

### D3 — Hiệu chỉnh BatchNorm có cứu được mặt nhỏ không?

**Ý tưởng:** tính lại `running_mean/running_var` cho 78 lớp BatchNorm bằng ảnh suy giảm, không
train trọng số. Nếu chất lượng phục hồi, H_shift có cơ sở và không cần sửa kiến trúc phức tạp.

**Dự đoán trước:** genuine similarity tăng khoảng 0,03–0,12.

**Kết quả thực tế:**

- genuine của `small24_blur7`: **0,2592 → 0,1680**;
- AUC: **0,9830 → 0,9107**;
- macro-recall: **0,3869 → 0,0066**;
- tức genuine giảm **0,091**, sai cả dấu so với dự đoán.

Hai đối chứng loại cách giải thích tầm thường:

- recalibrate trên khoảng 1.988 ảnh sạch gần như không gây hại;
- tăng ảnh suy giảm từ khoảng 1.965 lên 7.890 không đổi kết quả đáng kể.

**Kết luận:** đổi thống kê BN về miền mặt nhỏ không cứu được mà còn phá thêm. Đây là bằng
chứng mạnh cho H_info, nhưng về logic nó mới bác một cách sửa H_shift, chưa bác mọi dạng
distribution shift.

### D4 — Giữ cùng lượng thông tin, chỉ đổi kiểu nội suy

**Mục tiêu:** cùng thu ảnh qua một nút cổ chai số pixel giống nhau, rồi chỉ đổi kernel phóng
lên. Nếu chỉ đổi thống kê tầng thấp mà kết quả đổi mạnh theo hướng “giống ảnh thật hơn thì tốt
hơn”, H_shift còn sống.

**D4-v1:** tự vô hiệu vì align cuối xoá gần hết khác biệt kernel; biên độ tần số cao chỉ
0,0061, dưới điều kiện tiên quyết. Kết quả này được giữ lại theo N4 và không dùng để kết luận
về embedder.

**D4-v2 ở 24 px crop:** model chưa hỏng; đổi kernel chỉ làm genuine dao động 0,0089, nghiêng
H_info.

**D4-v2 ở 11 px crop:** đúng điểm vận hành hỏng; genuine dao động 0,0687, nên theo luật đăng
ký trước H_shift chưa bị loại. Tuy nhiên hướng hiệu ứng lại mâu thuẫn H_shift:

- `linear+unsharp` có thống kê gần ảnh sạch nhất nhưng chỉ xếp 4/5;
- `cubic` lệch thống kê nhiều hơn lại tốt nhất;
- bơm thêm tần số cao làm kết quả tệ hơn.

Diễn giải “khác biệt là chất lượng tái tạo thông tin, không phải độ giống thống kê” chỉ hình
thành sau khi thấy số, nên chưa được dùng như kết luận. Nó trở thành giả thuyết cho D5.

### D5 — Làm mượt nearest để đóng lỗ hổng của D4

**Thiết kế:** lấy ảnh `nearest` tệ nhất rồi thêm Gaussian blur ở σ=0,8 và 1,6. Blur chỉ xoá,
không thể tạo lại thông tin; vì vậy phép thử đổi thống kê nhưng không có kẽ hở “đã thêm tín
hiệu thật”.

Định nghĩa recovery so với khoảng cách từ nearest đến cubic. Quy tắc ghi trước:

- recovery ≥ 0,5 ở cả hai liều và tăng theo liều: H_shift còn sống;
- recovery < 0,2 ở cả hai liều: loại H_shift;
- trường hợp khác: mập mờ.

**Kết quả:** recovery = **−0,3071** và **0,1659**. Cả hai dưới 0,2. Ở liều thấp, làm thống kê
gần mục tiêu hơn còn làm kết quả tệ hơn nearest.

**Kết luận D5:** H_shift bị loại tại điểm vận hành 11 px. Khác biệt giữa các kernel phản ánh
khả năng giữ/tái tạo tín hiệu còn sót lại, không phải chỉ mức khớp thống kê tầng thấp.

### Kết luận hợp nhất của 6C

Chế độ hỏng chính là mặt quá nhỏ. Nguyên nhân chủ đạo là **thông tin danh tính đã mất ở mức
pixel**, không phải chỉ do thống kê đầu vào lạ. Chuẩn hoá không chữa được; nếu muốn chữa phải
can thiệp vào cách kiến trúc giữ và tổng hợp thông tin.

Tuy nhiên 6C chưa chứng minh:

- GAP/GDC sẽ giữ chất lượng; đó là câu hỏi E1/E2;
- chính xác tín hiệu nào cubic giữ được mà nearest làm mất;
- kết quả có tổng quát sang camera thật hay tập khác ngoài suy giảm tổng hợp LFW.

## 6. Cầu nối từ D sang E

Mỗi E phải trả lời một câu hỏi phát sinh từ chẩn đoán hoặc đóng vai trò đối chứng:

| Biến thể | Thay đổi | Câu hỏi |
|---|---|---|
| E0 | Chưng cất nhưng giữ nguyên kiến trúc | Riêng quá trình chưng cất làm mất bao nhiêu? |
| E1 | Flatten+FC → GAP+FC | Xoá vị trí có hại không? |
| E2 | Flatten+FC → GDC+FC | Giữ vị trí bằng head rẻ có tốt hơn GAP không? |
| E3 | Stage3 từ 14 xuống 8 block | Độ sâu stage3 có dư thừa không? |
| E4 | IR-26 `(2,3,4,2)` | Có thể nén đều tới đâu? |
| E5 | GDC + cắt stage3 | Hai cách cắt có cộng dồn lợi ích không? |
| E6 | Thêm SE gate | Điều phối kênh theo nội dung có giúp không? |
| E7 | Fusion stage2+3+4 | Lấy tín hiệu tầng nông có cứu mặt nhỏ không? |
| E8 | Thêm 4 block | Thêm tham số tự nó có làm tốt hơn không? |

## 7. Phase 6D — E0 đến E8 cho biết điều gì?

### 7.1 Cảnh báo phải đọc trước mọi bảng E

Teacher AdaFace gốc đạt F1 `mixed_hard` **0,8434**. E0 giữ nguyên kiến trúc nhưng chưng cất
lại trên 11.973 ảnh sạch chỉ còn **0,6900** — mất **15,34 điểm phần trăm** dù không cắt/ghép
lớp nào.

Vì vậy:

- mọi delta E1–E8 phải so với **E0**, không so trực tiếp với teacher;
- thiệt hại của một biến thể gồm ít nhất hai nguồn: mất do chưng cất và mất do đổi kiến trúc;
- nếu so E1–E8 thẳng với teacher rồi quy hết cho kiến trúc, kết luận sẽ sai.

### 7.2 Bảng kết quả cốt lõi

| Biến thể | Thay đổi tham số so E0 | F1 clean | F1 mixed_hard | Delta so E0 |
|---|---:|---:|---:|---:|
| E0 | đối chứng | 0,9975 | 0,6900 | — |
| E1 GAP | −28,9% | 0,9772 | 0,4230 | −26,70 pp |
| E2 GDC | −28,8% | 0,9958 | 0,5295 | −16,05 pp |
| E3 cắt stage3 | −16,3% | 0,9963 | 0,6139 | −7,61 pp |
| E4 IR-26 | −38,8% | 0,9941 | 0,5519 | −13,81 pp |
| E5 GDC+cắt stage3 | −45,1% | 0,9878 | 0,4866 | −20,34 pp |
| E6 SE | +0,53% | 0,9975 | 0,7125 | +2,25 pp |
| E7 fusion | −28,4% | 0,9219 | 0,3166 | −37,34 pp |
| E8 thêm 4 block | +10,8% | 0,9975 | 0,6892 | −0,08 pp |

### E1 và E2 — D1 được kiểm chứng ra sao?

E2 hơn E1 **10,64 pp** ở `mixed_hard` và **1,87 pp** ở clean. Bootstrap ghép cặp cho E2−E1
ở `mixed_hard` có CI95 **[7,62; 13,71]**, nên khác biệt vững chắc.

Kết luận: thông tin vị trí thật sự quan trọng, đặc biệt khi tín hiệu danh tính yếu. GDC giữ
được một phần cấu trúc vị trí nên tốt hơn GAP. Nhưng E2 vẫn thua E0 16,05 pp, vì lớp FC gốc
không thể được thay hoàn toàn bằng head rẻ mà không mất độ bền.

### E3 và E4 — cắt độ sâu

E3 chỉ mất 7,61 pp khi cắt 6 block stage3. E4 cắt 38,8% tham số, mất 13,81 pp và có latency
thấp nhất, khoảng **−43% so với E0**.

Kết luận cơ chế: ở cùng mục tiêu nén, **cắt độ sâu giữ robustness tốt hơn cắt head FC**. Tuy
nhiên không được xếp E4 chắc chắn trên E2: CI95 của E2−E4 là **[−5,69; +1,08]**, p=0,202,
nên hai biến thể này chưa phân biệt được thống kê. Xếp hạng đúng là:

`E3 > {E4 ≈ E2} > E5 > E1`.

### E5 — hai cách cắt có cộng dồn không?

E5 kết hợp GDC và cắt stage3, tổng tham số giảm 45,1%, nhưng mất 20,34 pp. Nó tệ hơn cả E2
và E3 riêng lẻ. Hai cách cắt gần như cộng dồn thiệt hại, không tạo hiệp lực có lợi.

Nếu ưu tiên chất lượng khi nén, E3 hợp lý hơn. Nếu ưu tiên tốc độ, E4 là ứng viên tốt hơn.

### E6 — thêm SE gate

E6 là biến thể kiến trúc duy nhất cao hơn E0: **+2,25 pp**, nhưng CI95 **[+0,02; +4,67]** và
p≈0,045, tức chỉ sát biên ý nghĩa. Phải mô tả là “cải thiện nhẹ, cần xác nhận thêm seed”, không
được gọi là cải thiện chắc chắn.

E6-D1 kiểm tra xem SE chỉ thêm dung lượng hay thật sự thích nghi theo ảnh. Dịch chuyển gate do
cùng ảnh bị suy giảm lớn gấp **2,3444×** khác biệt tự nhiên giữa hai khuôn mặt sạch; 22/24
block vượt ngưỡng. Cơ chế thích nghi là có thật, nhưng lợi ích nhỏ và latency tăng khoảng 23%.

### E7 và E7b — kết quả âm quan trọng nhất

Ý tưởng ban đầu: nếu mặt nhỏ mất chi tiết, lấy đặc trưng sớm ở stage2/stage3 trước khi tầng sâu
gộp mất chi tiết. E7 fusion ba tầng lại thua E0 **37,34 pp**.

Nghi ngờ đầu tiên là head mới chưa hội tụ. Train E7b 12 epoch làm:

- loss giảm 0,644 → 0,280;
- F1 clean tăng 0,9219 → 0,9599;
- FAR clean từ 0,34 → 0;
- nhưng F1 `mixed_hard` chỉ 0,3166 → **0,3208**.

Vậy hội tụ trên ảnh sạch và robustness là hai trục khác nhau; “chỉ vì train chưa đủ” bị bác.

E7-D1 đo độ bền của từng tap point cho thấy:

`cos_stage2 0,14 < cos_stage3 0,29 < cos_stage4 0,33`.

Tầng nông **kém bền hơn** tầng sâu dưới blur/downscale, trái tiền đề E7. Lý do hợp lý: tầng
nông giữ chi tiết tần số cao cục bộ, đúng loại thông tin phép lọc thông thấp xoá trước; tầng
sâu giữ đặc trưng toàn cục và bất biến hơn.

Còn một giả thuyết chưa kiểm chứng: FusionHead dùng GAP cho cả nhánh stage4, nên một phần lớn
thiệt hại có thể đến từ việc lặp lại nhược điểm đã biết của E1, không chỉ từ stage2/stage3.

### E8 — đối chứng âm

E8 thêm 4 block, tăng 10,8% tham số nhưng F1 `mixed_hard` gần như bằng E0: delta **−0,08 pp**,
CI95 **[−2,27; +2,03]**, p=0,944.

Đây là kết quả đúng vai trò đối chứng: thêm tham số tự nó không tạo cải thiện. Nhờ E8 mới có
cơ sở nói lợi ích nhỏ của E6 liên quan cơ chế SE, không chỉ do model lớn hơn.

## 8. E0_aug — phát hiện “quên do chưng cất”

Giả thuyết cho khoảng cách 15,34 pp giữa teacher và E0: student chỉ học từ 11.973 ảnh sạch,
hẹp hơn rất nhiều phân bố teacher từng thấy, nên mất độ bền với ảnh xấu.

E0_aug giữ kiến trúc, số ảnh mỗi epoch và tách train/test y hệt E0. Biến duy nhất là khoảng
50% ảnh train được suy giảm; target là embedding teacher trên chính ảnh suy giảm đó.

Kết quả:

| Mô hình | Epoch | F1 clean | F1 mixed_hard |
|---|---:|---:|---:|
| E0 | 3 | 0,9975 | 0,6900 |
| E0_aug | 3 | 0,9975 | 0,7655 |
| E0_aug_ext | 9 | 0,9975 | 0,7916 |
| Teacher gốc | — | 0,9975 | 0,8434 |

E0_aug_ext hồi phục khoảng **66%** khoảng cách ban đầu mà không mất F1 clean. Điều này chứng
minh quy trình chưng cất chỉ trên ảnh sạch là một nguồn suy giảm độc lập với kiến trúc.

Khoảng 5,18 pp còn lại có thể đến từ tỉ lệ ảnh suy giảm chỉ 50%, mỗi ảnh thấy một mức suy giảm
cố định, hoặc tập chưng cất quá hẹp so với MS1MV2. Chưa được chọn một nguyên nhân duy nhất.

Không so trực tiếp `final_loss` E0_aug với E0/E1–E8 vì phân bố train và độ khó target khác.

## 9. Phát hiện về final_loss

Trên 9 điểm E0–E8, thứ hạng `final_loss` lúc chưng cất trên ảnh sạch gần như trùng thứ hạng F1
`mixed_hard`, Spearman **ρ=0,983**. Điều này gợi ý loss với teacher trên ảnh sạch có thể là
chỉ số sàng lọc kiến trúc rẻ trước khi đánh giá robustness.

Nhưng đây mới là tương quan trên chín biến thể của cùng một họ kiến trúc và cùng dữ liệu. Chưa
được gọi là quy luật tổng quát hoặc quan hệ nhân quả. Cần kiểm tra backbone, dataset và seed
khác.

## 10. Câu chuyện hoàn chỉnh phải kể theo thứ tự nào?

1. Hệ thống chạy được nhưng ghép pretrained + báo accuracy chưa đủ giá trị học thuật.
2. Hạ tầng 6B đo được nghịch lý: blur mạnh gần như không hại, mặt nhỏ làm recall sụp.
3. Không vội kết luận mất thông tin; đặt H_info cạnh tranh với H_shift.
4. D1 tìm hiểu vai trò thật của FC và tạo dự đoán GDC ≥ GAP.
5. D2 cho thấy khác biệt đã có ở pixel, mạng khuếch đại gần cùng hệ số.
6. D3 thử cách chữa rẻ bằng BN và thất bại mạnh, có đối chứng.
7. D4 phát hiện một kết quả mập mờ; không bẻ luật sau khi thấy số.
8. D5 là thí nghiệm mới đăng ký riêng, đóng lỗ hổng và loại H_shift tại điểm hỏng.
9. Sang 6D, E0 bất ngờ phát hiện chưng cất tự nó đã mất 15,34 pp; từ đây mọi delta phải so E0.
10. E1/E2 xác nhận vị trí quan trọng; GDC hơn GAP nhưng chưa thay được FC.
11. E3/E4 cho thấy cắt độ sâu hiệu quả hơn cắt head; E5 cho thấy hai cách cắt không hiệp lực.
12. E6 cải thiện nhẹ và có gate thích nghi thật, nhưng sát biên thống kê.
13. E7 thất bại; train lâu không cứu robustness; đo tap point lật ngược tiền đề “tầng nông bền”.
14. E8 làm đối chứng âm: thêm tham số không tự động giúp.
15. E0_aug cho thấy một trục độc lập: chưng cất trên ảnh suy giảm hồi phục phần lớn khoảng cách.
16. Bootstrap buộc sửa cách phát biểu: E4≈E2 và E6 chỉ là cải thiện nhẹ cần xác nhận.

## 11. Những câu tuyệt đối không được nói

- Không nói “AdaFace kém ArcFace về bản chất”. Hai checkpoint train trên dữ liệu khác quy mô;
  chỉ được nói cấu hình ArcFace-w600k đang dùng tốt hơn AdaFace-MS1MV2 trên phép đo này.
- Không nói FAR=0 nghĩa là hệ thống tuyệt đối an toàn; chỉ là không có false accept trên mẫu đo.
- Không nói D1 đã chứng minh GDC thay được FC; E2 cho thấy nó chỉ thay được một phần.
- Không nói D3 một mình đã bác toàn bộ distribution shift; D5 mới đóng câu hỏi tại 11 px.
- Không dùng D4-v1 để kết luận về embedder vì điều kiện tiên quyết thất bại.
- Không nói E4 chắc chắn tốt hơn E2; bootstrap không phân biệt được cặp này.
- Không nói E6 chắc chắn thắng E0; CI chỉ vừa chạm khỏi 0 và cần seed khác.
- Không nói E7 thất bại chỉ vì chưa hội tụ; E7b đã tách hội tụ sạch khỏi robustness.
- Không nói E0_aug là kỹ thuật mới; giá trị nằm ở việc tách và đo riêng nguồn suy giảm do chưng
  cất trên dữ liệu sạch/hẹp.
- Không nói ρ=0,983 là quy luật phổ quát; hiện chỉ là tương quan trên 9 biến thể.
- Không biến kết quả suy giảm tổng hợp LFW thành tuyên bố đã kiểm chứng trên camera thật.
- Không nói biến thể nghiên cứu đã thay model sản phẩm. ArcFace sản phẩm vẫn tốt hơn các student.

## 12. Các giới hạn phải luôn đi cùng kết luận

- Dữ liệu đánh giá nhỏ, chỉ 20 danh tính đã enroll và 50 người lạ, mất cân bằng số ảnh mỗi người.
- Suy giảm chủ yếu là tổng hợp từ LFW, chưa đại diện đầy đủ camera thật.
- Các biến thể chủ yếu train một seed và ít epoch; E6 đặc biệt cần xác nhận thêm.
- Teacher và student học từ dữ liệu quy mô rất khác nhau.
- CI ở `mixed_hard` rộng hơn clean khoảng 9–10 lần; điểm thô nhỏ không đủ để xếp hạng.
- E7 còn lẫn một yếu tố chưa tách: nhánh stage4 cũng bị GAP hoá.
- E0_aug chưa hồi phục hoàn toàn teacher và chưa phân định duy nhất nguyên nhân phần còn lại.

## 13. Prompt mẫu để đưa cho AI gia sư

Sao chép phần dưới đây cùng toàn bộ tài liệu này:

> Bạn là gia sư hướng dẫn tôi hiểu và bảo vệ phần nghiên cứu mô hình của đồ án TTTN. Hãy dùng
> đúng ngữ cảnh trong tài liệu, không tự bịa thêm số liệu và không làm mạnh kết luận hơn bằng
> chứng. Dạy theo thứ tự: phát hiện vấn đề → H_info/H_shift → D1–D5 → cầu nối giả thuyết →
> E0–E8 → E0_aug → bootstrap → giới hạn. Với mỗi D/E, hãy luôn trả lời đủ 7 ý: (1) vấn đề;
> (2) giả thuyết; (3) biến độc lập và biến giữ cố định; (4) đối chứng; (5) dự đoán đăng ký
> trước; (6) kết quả; (7) điều được phép và không được phép kết luận. Sau mỗi phần, hãy hỏi tôi
> 2 câu kiểm tra hiểu biết, đợi tôi trả lời rồi mới sang phần tiếp theo. Nếu tôi trả lời sai,
> hãy chỉ rõ tôi đang nhầm hiện tượng với cơ chế, tương quan với nhân quả, hay điểm thô với ý
> nghĩa thống kê. Khi luyện bảo vệ, hãy đóng vai hội đồng khó tính và ưu tiên hỏi vào kết quả
> âm, đối chứng, rò rỉ dữ liệu, E0, E7 và các giới hạn tổng quát hoá.

## 14. Bộ câu hỏi tự kiểm tra nhanh

1. Vì sao recall `blur13` và `small24_blur7` tạo thành một nghịch lý nghiên cứu?
2. H_info và H_shift khác nhau ở biến nguyên nhân và cách chữa thế nào?
3. Vì sao D2 phải chuẩn hoá phân kỳ theo đầu vào?
4. D3 đã loại hai cách giải thích tầm thường nào bằng đối chứng?
5. Vì sao D4-v1 không được dùng để kết luận dù đã chạy xong?
6. D5 có ưu điểm logic gì so với so cubic và nearest trực tiếp?
7. D1 dự đoán E2 ≥ E1 bằng cơ sở nào?
8. Vì sao mọi delta E phải so E0 chứ không so teacher gốc?
9. Tại sao E3 là biến thể nén giữ chất lượng tốt nhất, còn E4 là ứng viên tốc độ?
10. Bootstrap đã buộc sửa hai tuyên bố nào?
11. E7b đã tách hai vấn đề nào vốn bị gộp trong E7 ba epoch?
12. E7-D1 lật ngược tiền đề ban đầu ra sao?
13. Vì sao E8 không cải thiện vẫn là một kết quả có giá trị?
14. E0_aug chứng minh điều gì và không chứng minh điều gì?
15. Vì sao ρ=0,983 chưa thể gọi là quy luật tổng quát?

## 15. Bản tóm tắt 60 giây

Đề tài ban đầu chỉ tích hợp SCRFD và ArcFace, nên sau phản biện của GVHD đã chuyển từ báo cáo
accuracy sang nghiên cứu cơ chế và kiến trúc. Hạ tầng 6B phát hiện mặt nhỏ làm nhận dạng sụp,
trong khi blur mạnh gần như không hại. Phase 6C không mặc định nguyên nhân mà đặt hai giả
thuyết: mất thông tin và lệch phân bố. Chuỗi D1–D5 cho thấy khác biệt đã có ở pixel, hiệu chỉnh
BatchNorm không cứu được, và thay thống kê mà không thêm thông tin cũng không phục hồi; do đó
nguyên nhân chính là thông tin danh tính đã mất thật khi mặt quá nhỏ. Phase 6D kiểm chứng bằng
can thiệp kiến trúc. GDC hơn GAP vì giữ vị trí, nhưng cắt độ sâu vẫn giữ robustness tốt hơn
cắt lớp FC. SE giúp nhẹ nhưng sát biên thống kê. Fusion tầng nông thất bại vì tầng nông thực
ra kém bền hơn tầng sâu dưới downscale/blur. Đối chứng E0 còn phát hiện bản thân chưng cất trên
tập ảnh sạch hẹp đã làm mất 15,34 điểm F1; thêm ảnh suy giảm vào chưng cất hồi phục khoảng 66%
khoảng cách mà không giảm chất lượng ảnh sạch. Toàn bộ kết luận vẫn bị giới hạn bởi LFW suy
giảm tổng hợp, ít seed và chưa tổng quát sang camera thật.
