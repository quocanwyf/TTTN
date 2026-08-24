# BÀN GIAO: ĐỊNH DẠNG QUYỂN BÁO CÁO CUỐI KỲ SANG WORD (.DOCX) ĐÚNG KHUÔN MẪU

**Mục đích tài liệu này:** cho một phiên làm việc mới (không có lịch sử hội thoại trước đó) đủ ngữ cảnh để bắt tay ngay vào việc định dạng file `.docx` cuối cùng, không cần đọc lại toàn bộ lịch sử session đã tạo ra nội dung. Đọc một mình tài liệu này là đủ.

**Việc cần làm, nói ngắn gọn:** toàn bộ nội dung quyển báo cáo TTTN đã viết xong ở dạng markdown (`docs/19-QuyenBaoCaoCuoiKy-Draft.md`), có đủ 5 hình thật. Việc còn lại là **dàn trang thành file `.docx` đúng khuôn mẫu quy chế** (bìa, mục lục, header/footer, đánh số trang, font chữ...) — dùng skill `docx` có sẵn trong Claude Code để tạo file này.

---

## 1. File nguồn — đọc theo đúng thứ tự

1. **`docs/19-QuyenBaoCaoCuoiKy-Draft.md`** — toàn bộ nội dung quyển, đã viết xong từ Mở đầu tới Phụ lục (Mở đầu, Chương 1–6, Kết luận & Kiến nghị, Tài liệu tham khảo, Phụ lục A/B/C). Đã chèn 5 hình thật bằng cú pháp markdown `![...](../bao-cao/images/....png)`. Đây là **nguồn nội dung chính**, không cần viết thêm chữ nào trừ phần front-matter liệt kê ở §4 dưới đây.
2. **`docs/18-ChuyenTiepBaoCaoCuoiKy.md`** — tài liệu bàn giao gốc, chứa **toàn bộ quy định trình bày chi tiết** (§1: khổ giấy, margin, font, giãn dòng, đánh số đề mục, header/footer, quy tắc hình/bảng), **thông tin bìa** (§1, cuối mục), và **bảng Kế hoạch thực hiện công việc nhóm đầy đủ** (§12) — bảng này bắt buộc phải có trong quyển nhưng **chưa được đưa vào `docs/19`**, phải lấy nguyên từ đây.
3. **`huong-dan-nop-bao-cao-thuc-tap-tot-nghiep/Phu luc_Hinh thuc va quy cach trinh bay quyen TTTN QD 922-210313.doc`** — văn bản quy chế gốc của trường. Nếu có mâu thuẫn giữa file này và tóm tắt ở `docs/18` §1, **file quy chế gốc là chuẩn**, ưu tiên hơn.
4. **`huong-dan-nop-bao-cao-thuc-tap-tot-nghiep/Van ban Huong dan nop quyen TTTN DHCQ nam 2026.docx`** — hướng dẫn nộp (deadline, quy trình), tham khảo thêm nếu cần nhưng không ảnh hưởng khuôn mẫu trình bày.

---

## 2. Hình đã có sẵn — không cần tạo lại

Tất cả ở thư mục `bao-cao/images/`:

| File | Dùng ở | Nội dung |
|---|---|---|
| `hinh_2_1_kientruc.png` | §2.3, Chương 2 | Sơ đồ kiến trúc tổng thể (PlantUML tự render, nguồn `docs/diagrams/KienTrucTongThe.puml`) |
| `hinh_3_tudangky.png` | §3.6.1, Chương 3 | Trang tự đăng ký — form + oval liveness (ảnh chụp thật, camera không bật nên oval màu đen — xem lưu ý §5 bên dưới) |
| `hinh_3_duyet_khach_ghep.png` | §3.6.2/§3.7, Chương 3 | Hàng đợi duyệt (nửa trên) + Khách vãng lai (nửa dưới), đã ghép sẵn bằng PIL |
| `hinh_3_dashboard.png` | §3.9, Chương 3 | Dashboard: 2 thẻ thống kê + biểu đồ theo giờ, dữ liệu demo thật |
| `hinh_4_1_pareto.png` | §4.5, Chương 4 | Biểu đồ Pareto 12 biến thể (bản sao từ `data/eval/figures/distill_pareto.png`) |

Không cần chụp/vẽ thêm hình nào khác — quyển đã đủ 5/5 hình yêu cầu.

---

## 3. Việc cần làm — dàn trang `.docx`

### 3.1 Dùng skill `docx`
Trong danh sách skill có sẵn, gọi skill tên `docx` (không cần cài thêm) để tạo file Word. Đọc kỹ hướng dẫn skill trước khi bắt đầu — skill này biết cách tạo heading numbering, header/footer khác nhau theo section, page numbering kiểu i/ii/iii rồi 1/2/3, và chèn ảnh.

### 3.2 Cấu trúc file đích, đúng thứ tự (theo `docs/18` §1)

```
Bìa xanh nước biển (không bìa kiếng)
Bìa đệm
Phiếu giao đề cương          ← mẫu có sẵn, xin từ phòng đào tạo/GVHD, KHÔNG tự soạn nội dung
─────────────── trang i, ii, iii... từ đây ───────────────
Mục lục
Lời cảm ơn                    ← CẦN VIẾT MỚI, xem §4 dưới
Danh mục ký hiệu và chữ viết tắt   ← CẦN VIẾT MỚI, xem §4 dưới
Danh mục các bảng             ← rút ra từ docs/19, liệt kê lại có số trang
Danh mục các hình vẽ          ← rút ra từ docs/19, liệt kê lại có số trang
Kế hoạch thực hiện công việc nhóm  ← LẤY NGUYÊN từ docs/18 §12
─────────────── trang 1, 2, 3... từ đây ───────────────
MỞ ĐẦU                        ← nội dung có sẵn trong docs/19
CHƯƠNG 1 ... CHƯƠNG 6         ← nội dung có sẵn trong docs/19
KẾT LUẬN VÀ KIẾN NGHỊ         ← nội dung có sẵn trong docs/19
TÀI LIỆU THAM KHẢO            ← nội dung có sẵn trong docs/19
PHỤ LỤC                       ← nội dung có sẵn trong docs/19
```

### 3.3 Quy tắc trình bày bắt buộc (tóm tắt từ `docs/18` §1 — đối chiếu lại bản gốc `.doc` nếu có gì chưa chắc)

| Mục | Quy định |
|---|---|
| Giấy | A4; lề trên/dưới/phải 2,0 cm; lề trái 3,0 cm; header/footer 1,0 cm |
| Font | Times New Roman, cỡ 12–13. Tên chương: IN HOA, đậm, cỡ 13–15. Tên mục trong chương: đậm, cỡ 13 |
| Đoạn văn | Căn đều hai bên (justify); before/after 3pt; giãn dòng 1,1–1,2 |
| Đánh số đề mục | 1.1, 1.1.1, 1.1.1.a — số đầu là số chương (đã đúng format trong `docs/19`, chỉ cần map `## 1.1` → heading style tương ứng) |
| Hình vẽ | Số thứ tự + chú thích ghi **phía dưới** hình, đánh theo chương (Hình 1.1, Hình 2.1...), phải ghi rõ nguồn |
| Bảng | Đánh theo chương (Bảng 1.1, Bảng 2.3...), phải ghi rõ nguồn |
| Header | Trái: "Báo cáo TTTN Đại học" · Phải: tên chương hiện tại (cần header khác nhau theo từng chương — dùng section break trong Word) |
| Footer | Trái: "Nhóm_E23" · Phải: số trang |
| Đánh số trang | i, ii, iii... từ Mục lục đến hết Kế hoạch nhóm; 1, 2, 3... từ Mở đầu đến hết Phụ lục (hai vùng đánh số riêng, cần section break) |
| Cấm | Trích tục ngữ/thành ngữ, hoa văn/hình trang trí đầu trang hoặc đầu chương |
| Giới hạn trang | **30–45 trang nội dung** (từ Mở đầu đến hết Phụ lục) — xem cảnh báo ở §6 |

### 3.4 Thông tin trang bìa (lấy nguyên từ `docs/18` §1)

- Đề tài: *"Hệ thống điểm danh và kiểm soát ra vào bằng nhận dạng khuôn mặt ứng dụng trong trường học, doanh nghiệp và tòa nhà thông minh"*
- Người hướng dẫn: Thầy Nguyễn Minh Tuấn · Mã nhóm: **E23** · Ngành: Công nghệ thông tin
- Sinh viên: Nguyễn Quốc An (N22DCCN002) · Trần Quốc Huy (N22DCAT026) · Nguyễn Minh Hy (N22DCAT028)
- Lớp: E22CQCNTT01-N
- **Lưu ý:** bìa dùng tên đề tài chính thức, KHÔNG dùng tên sản phẩm "SmartGate" trên bìa (SmartGate chỉ là tên gọi tắt giới thiệu trong Mở đầu).

---

## 4. Ba mục front-matter cần viết mới (không có sẵn trong `docs/19`)

`docs/19` bắt đầu thẳng từ Mở đầu, chưa có ba mục bắt buộc đứng trước nó. Viết ngắn gọn khi làm bước này:

- **Lời cảm ơn** — 1 đoạn ngắn, cảm ơn GVHD (thầy Nguyễn Minh Tuấn) và trường/khoa. Không có nội dung kỹ thuật để tham khảo, viết theo văn phong chuẩn báo cáo, khoảng nửa trang.
- **Danh mục ký hiệu và chữ viết tắt** — liệt kê các từ viết tắt đã dùng xuyên suốt `docs/19`: FAR, FRR, F1, AUC, JWT, RBAC, API, REST, ONNX, FPS, GFLOPs, GMACs, LFW, SCRFD, FPN, NAS, CLAHE, ESP32-CAM, IR (IResNet), GDC, GAP, SE (Squeeze-Excitation), CI (confidence interval)... — rà lại toàn văn `docs/19` để không sót từ viết tắt nào xuất hiện từ 2 lần trở lên.
- **Danh mục các bảng / Danh mục các hình vẽ** — liệt kê lại tên + số trang của toàn bộ bảng/hình đã đánh số trong `docs/19` (Bảng 1.1, 3.3, 4.1, 4.2... · Hình 2.1, 3.1, 3.2, 3.3, 4.1) sau khi đã dàn trang xong và biết chính xác số trang.

---

## 5. Các điểm cần lưu ý / có thể cải thiện thêm (không bắt buộc)

1. **Hình 3.1 (trang tự đăng ký) có oval camera màu đen** — vì lúc chụp webcam không bật/không được cấp quyền. Ảnh vẫn dùng được (thấy rõ form + oval hướng dẫn tư thế), nhưng nếu muốn đẹp hơn (thấy khuôn mặt thật đang quét), người dùng có thể chụp lại lúc webcam hoạt động và thay file `bao-cao/images/hinh_3_tudangky.png` (giữ nguyên tên file, không cần sửa `docs/19`).
2. **Hình 2.1 (sơ đồ kiến trúc) hơi rối** — do PlantUML tự động dàn layout, một vài mũi tên/nhãn chồng lên nhau ở góc trên bên phải (khu vực ESP32-CAM). Vẫn đọc được đầy đủ thông tin, nhưng nếu có thời gian nên chỉnh tay layout trong PlantUML (`docs/diagrams/KienTrucTongThe.puml`, thêm `together {}` hoặc đổi hướng `-right->`/`-down->`) để đẹp hơn khi in.
3. **§3.4.4 (bảng đo chống giả mạo) đang để trống theo yêu cầu người dùng** — không phải thiếu sót, là quyết định có chủ đích (không để bảng rỗng trong quyển). Nếu tới lúc này mà việc hiện thực chống giả mạo (§3.4, ước 2 ngày code theo kế hoạch gốc) đã xong và có số đo thật, hỏi người dùng có muốn bổ sung bảng kết quả vào §3.4.4 trước khi hoàn tất bản Word không.

---

## 6. Cảnh báo ngân sách trang — kiểm tra lại sau khi dàn trang

Ước tính bằng số từ (markdown, ~480 từ/trang cho Times New Roman 12-13, giãn dòng 1,1–1,2) cho ra khoảng **39–40 trang nội dung** (Mở đầu → Phụ lục), nằm trong ngân sách 30–45 trang nhưng **chỉ còn khoảng 4–5 trang dư**. Ước tính này CHƯA tính:
- Không gian thật của 5 hình đã chèn (mỗi hình chiếm 1/3–1/2 trang tùy kích cỡ khi dàn trong Word, khác hẳn cách đếm theo từ).
- Bảng nhiều dòng (Bảng 3.3, Bảng 4.1 12 dòng, Bảng 4.2) — bảng luôn chiếm nhiều không gian dọc hơn ước tính theo từ.
- Ba mục front-matter mới ở §4 (Lời cảm ơn, danh mục ký hiệu, danh mục bảng/hình) — các mục này KHÔNG tính vào 30–45 trang (chúng thuộc phần đánh số i/ii/iii), nên không ảnh hưởng ngân sách, chỉ nêu để không quên làm.

**Việc bắt buộc phải làm sau khi dàn trang xong lần đầu:** đếm lại số trang thật của file `.docx` (từ Mở đầu đến hết Phụ lục). Nếu vượt 45 trang, cắt tiếp theo thứ tự ưu tiên: (1) Chương 4 — phần diễn giải D1–D5 ở §4.4 đang giữ ở mức tóm tắt, có thể tóm tắt thêm; (2) Chương 3 — §3.6 (đăng ký tự phục vụ) là mục dài nhất, có thể nén câu chữ thêm mà không mất nội dung; (3) không cắt Chương 1 thêm nữa (đã cắt một lần, cắt tiếp sẽ mất chiều sâu học thuật — đây là phần GVHD yêu cầu chứng minh hiểu cấu trúc mô hình).

---

## 7. Việc KHÔNG thuộc phạm vi bước này

- Không viết thêm nội dung kỹ thuật nào ngoài 3 mục ở §4 — toàn bộ nội dung chương 1–6 đã hoàn chỉnh, không cần bổ sung.
- Không tự ý đổi số liệu, bảng, hoặc kết luận đã có trong `docs/19` — nếu nghi ngờ một con số, đối chiếu lại nguồn gốc đã ghi trong chính đoạn văn đó (link tới `docs/12`, `docs/14`, `docs/15` v.v.), không tự suy diễn.
- Không cần hiện thực code (chống giả mạo §3.4, cơ chế lời mời token §3.6.4, QR, Telegram...) — đó là việc của người dùng, không phải phạm vi của bước định dạng Word này.
