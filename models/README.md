# Inventory model — dự án TTTN (Face Recognition Attendance/Access Control)

Tài liệu này liệt kê toàn bộ model đang dùng trong đồ án: đường dẫn, kiến trúc, tập
train, nguồn tải, license, kích thước, vai trò, và input size/tiền xử lý yêu cầu.
Cập nhật lần cuối: 2026-07-30.

**Lưu ý quan trọng về git:** thư mục `/models/` bị loại trừ toàn bộ trong `.gitignore`
gốc của repo (dòng `/models/`), nên **file README.md này cũng KHÔNG được git track**
dù không phải weight nặng. Cần người có quyền sửa `.gitignore` cân nhắc thêm ngoại lệ
kiểu `!/models/README.md` nếu muốn file này lên git — không tự sửa trong lúc chuẩn bị
inventory này vì nằm ngoài phạm vi được giao.

---

## 1. Baseline hiện tại của pipeline (Giai đoạn 1-5)

### 1.1 SCRFD (detection) — `det_10g.onnx`

- **Đường dẫn:** `C:\Users\Admin\.insightface\models\buffalo_l\det_10g.onnx`
  **KHÔNG nằm trong repo** — do gói `insightface` tự tải về cache người dùng khi
  khởi tạo `FaceAnalysis(name="buffalo_l")` lần đầu (xem
  `notebooks/00_download_and_smoketest_models.py`).
- **Kiến trúc:** SCRFD (Sample and Computation Redistribution for Face Detection),
  backbone nhẹ, xuất 9 output = 3 stride (8/16/32) × 3 nhánh (cls 1 kênh / bbox 4
  kênh / kps 10 kênh — tức **có landmark 5 điểm**), 2 anchor mỗi vị trí.
- **Tham số:** 4,225,835. **Kích thước file:** 16.1 MB.
- **FLOPs:** 10.006 GMACs @640×480 (khớp tên gọi "10GF"; nếu đo theo quy ước
  2×MAC ở 640×640 thì ra 26.68 GFLOPs — khác quy ước đo, không phải sai số).
- **Tập train:** WIDER FACE (theo công bố gốc của InsightFace).
- **Nguồn:** gói `insightface`, model pack `buffalo_l`
  (https://github.com/deepinsight/insightface).
- **License:** InsightFace models pack — non-commercial research use
  (theo điều khoản của InsightFace/DeepInsight).
- **Vai trò trong đồ án:** BASELINE detection (dùng cho pipeline chính hiện tại).
- **Input size / tiền xử lý:** ảnh BGR, resize giữ tỉ lệ về `det_size=(640, 640)`
  (mặc định khi gọi `app.prepare`), pad về hình vuông; chuẩn hoá nội bộ theo
  ONNX graph của SCRFD (mean/std chuẩn ImageNet-like, do `insightface` xử lý
  sẵn trong `FaceAnalysis.get()` — không cần tự viết tiền xử lý khi dùng qua
  gói `insightface`).

### 1.2 ArcFace — `w600k_r50.onnx`

- **Đường dẫn:** `C:\Users\Admin\.insightface\models\buffalo_l\w600k_r50.onnx`
  **KHÔNG nằm trong repo** (cùng cơ chế tải như SCRFD ở trên).
- **Kiến trúc:** ResNet-50 (R50) + ArcFace loss (Additive Angular Margin).
- **Tham số:** 43,590,976. **Kích thước file:** 166.3 MB.
- **Input/Output:** input `(None, 3, 112, 112)` → output `(1, 512)`.
  **Lưu ý:** output KHÔNG L2-normalize sẵn trong đồ thị ONNX (norm đo được
  ≈9.58); `insightface` tự L2-normalize ở bước postprocess (`face.normed_embedding`).
- **Tập train:** WebFace600K (tên gọi "w600k" trong buffalo_l).
- **Nguồn:** gói `insightface`, model pack `buffalo_l`.
- **License:** InsightFace models pack — non-commercial research use.
- **Vai trò trong đồ án:** BASELINE recognition/embedding (dùng cho pipeline
  chính hiện tại).
- **Input size / tiền xử lý:** ảnh 112×112 (alignment 5-điểm chuẩn ArcFace/insightface),
  chuẩn hoá `(pixel - 127.5) / 127.5` → khoảng [-1, 1].
- **⚠️ Thứ tự kênh — DỄ NHẦM, đọc kỹ:** API `insightface` **nhận** ảnh BGR (quy ước
  OpenCV), nhưng bên trong `ArcFaceONNX.get_feat()` gọi `cv2.dnn.blobFromImages(...,
  swapRB=True)` → **mạng thực sự nhận RGB**. Nói "ArcFace dùng BGR" là đúng ở mức API
  nhưng SAI ở mức mạng. Phân biệt điều này rất quan trọng khi so sánh với AdaFace
  (mạng đó kỳ vọng **BGR**, tức **ngược lại** — xem §4).

---

## 2. Đối chứng detection: YOLOv11n-face

### 2.1 File cũ bị ghi nhầm trong plan — `yolo11n.pt`

- **Đường dẫn:** `models/detection/yolo11n.pt` (5,613,636 bytes ≈ 5.6 MB).
- **THỰC TẾ ĐÃ XÁC MINH:** đây là **YOLO11n GỐC, train trên COCO, 80 class**
  (person, bicycle, car, ..., toothbrush) — KHÔNG PHẢI model detect khuôn mặt.
  Bằng chứng (chạy `ultralytics.YOLO('models/detection/yolo11n.pt').names`):
  `len(m.names) == 80`, class đầu tiên `{0: 'person', 1: 'bicycle', 2: 'car', ...}`.
- `docs/08-ExecutionPlan.md` Giai đoạn 1 đã ghi nhầm file này là "YOLOv11n-face" —
  đây là lỗi ghi chú, không phải lỗi model. File này **giữ lại để làm bằng chứng
  đối chiếu** (chứng minh sự khác biệt số class) và không nên dùng cho benchmark
  detect khuôn mặt.
- **Nguồn:** `ultralytics` tự tải về khi gọi `YOLO('yolo11n.pt')` lần đầu.
- **License:** AGPL-3.0 (Ultralytics YOLO11).
- **Vai trò trong đồ án:** KHÔNG dùng cho so sánh — chỉ giữ làm minh chứng lỗi
  ghi chú trong plan gốc.

### 2.2 File đúng — `yolov11n-face.pt`

- **Đường dẫn:** `models/detection/yolov11n-face.pt` (5,456,526 bytes ≈ 5.4 MB).
- **Kiến trúc:** YOLO11n fine-tune cho face detection, **1 class duy nhất = `face`**.
  Bằng chứng (đã chạy thực tế):
  - `model.names` → `{0: 'face'}` (đúng 1 class).
  - Chạy `model.predict()` trên ảnh test có mặt người thật
    (`insightface/data/images/t1.jpg`, cùng máy) → phát hiện **6 box**,
    confidence cao nhất ≈0.86.
  - `results[0].keypoints` → **`None`** — **KHÔNG trả về landmark/keypoint**.
- **Tập train:** WIDER FACE (theo mô tả repo `akanametov/yolo-face`).
- **Nguồn tải:** không tải trực tiếp được từ GitHub releases của
  `akanametov/yolo-face` (mạng chặn `github.com` trong môi trường này, thử
  `curl` bị timeout). Đã tải thành công qua mirror trên HuggingFace:
  `https://huggingface.co/deepghs/yolo-face` (repo này export lại checkpoint
  gốc từ `akanametov/yolo-face`), cụ thể file
  `deepghs/yolo-face/resolve/main/yolov11n-face/model.pt`.
- **License:** AGPL-3.0 (kế thừa từ Ultralytics YOLO11); dữ liệu train WIDER
  FACE dùng cho mục đích nghiên cứu/phi thương mại.
- **Vai trò trong đồ án:** ĐỐI CHỨNG detection (so sánh với SCRFD baseline —
  xem `docs/08-ExecutionPlan.md` Giai đoạn 6B mục B4).
- **Input size / tiền xử lý:** theo chuẩn Ultralytics YOLO — ảnh RGB, letterbox
  resize về kích thước vuông (mặc định 640×640 hoặc theo `imgsz` truyền vào),
  chuẩn hoá `pixel / 255.0` (Ultralytics tự xử lý trong `model.predict()`).
- **HẠN CHẾ QUAN TRỌNG khi so sánh với SCRFD:** YOLOv11n-face **không có
  landmark 5 điểm** như SCRFD. Vì bước align khuôn mặt (đưa về 112×112 chuẩn
  cho ArcFace/AdaFace) thường dùng 5 landmark để warp affine chính xác, khi
  dùng YOLOv11n-face sẽ phải align bằng bbox (crop + resize đơn giản, hoặc ước
  lượng landmark bằng phương pháp khác). Điều này có nghĩa là **chênh lệch độ
  chính xác end-to-end đo được giữa hai pipeline (SCRFD+align-landmark vs
  YOLOv11n-face+align-bbox) sẽ bao gồm cả phần mất mát do chất lượng align kém
  hơn, không thuần túy là chênh lệch chất lượng detect**. Đây là hạn chế cần
  nêu rõ trong báo cáo khi trình bày kết quả so sánh.

---

## 3. Đối chứng recognition: AdaFace (CVPR 2022)

- **Đường dẫn:** `models/recognition/adaface_ir50_ms1mv2.ckpt`
  (707,512,047 bytes ≈ 674 MB).
- **Kiến trúc:** IR-50 (Improved ResNet-50) backbone + AdaFace loss (Quality
  Adaptive Margin). **Đã xác minh cùng bậc tham số với ArcFace w600k_r50** để
  đảm bảo so sánh công bằng (chỉ đổi hàm loss, giữ nguyên backbone theo đúng
  nguyên tắc "mỗi lần chỉ đổi một thành phần"):
  - Backbone (`model.*` trong state_dict, 467 tensor): **43,623,694 tham số**
    — so với ArcFace w600k_r50: 43,590,976 tham số (cùng bậc, xác nhận IR-50 ≈ R50).
  - `model.body.0` .. `model.body.23` = 24 residual block, khớp cấu trúc IR-50
    (depth [3, 4, 14, 3] = 24 block).
  - Head phân loại (`head.kernel`, `head.t`, dùng để train softmax/margin trên
    MS1MV2 ~85K định danh): 43,899,905 tham số — **không dùng khi inference**,
    chỉ cần backbone.
  - File 674 MB lớn hơn nhiều so với ArcFace ONNX (166 MB) **vì đây là
    checkpoint train đầy đủ của PyTorch Lightning**, không phải weight suy
    diễn thuần: chứa thêm `optimizer_states`, `lr_schedulers`,
    `native_amp_scaling_state`, và head phân loại 43.9M tham số — tất cả đều
    thừa khi chỉ cần backbone để trích embedding. Khi dùng cho inference chỉ
    cần load các key có prefix `model.` (xem mục tiền xử lý bên dưới).
- **Tập train:** MS1MV2 (theo tên file `_ms1mv2`).
- **Nguồn tải:** trang chủ chính thức `mk-minchul/AdaFace`
  (https://github.com/mk-minchul/AdaFace) host checkpoint qua Google Drive.
  Google Drive chặn tải file lớn qua `curl`/`wget` trực tiếp (yêu cầu xác nhận
  virus-scan). Đã tải thành công qua mirror trên HuggingFace:
  `https://huggingface.co/VishalMishraTss/AdaFace/resolve/main/adaface_ir50_ms1mv2.ckpt`
  (mirror của đúng file `adaface_ir50_ms1mv2.ckpt` gốc). Lần tải đầu bị đứt
  giữa chừng (185MB/700MB) do timeout mạng, đã tải lại bằng `curl -C -` (resume)
  và xác minh kích thước cuối cùng khớp `Content-Length` server báo
  (707,512,047 bytes).
- **License:** theo giấy phép của repo `mk-minchul/AdaFace` — dùng cho nghiên
  cứu/phi thương mại (xem LICENSE trong repo gốc trước khi dùng ngoài phạm vi
  đồ án).
- **Vai trò trong đồ án:** ĐỐI CHỨNG recognition MỚI HƠN ArcFace (theo yêu cầu
  GVHD — xem `docs/09-DinhHuongGVHD.md` mục 4), cùng backbone R50/IR-50 với
  ArcFace w600k_r50 để đảm bảo so sánh công bằng, chỉ khác hàm loss
  (ArcFace = Additive Angular Margin cố định vs AdaFace = margin thích ứng
  theo chất lượng ảnh).

### Tiền xử lý AdaFace — ĐỌC KỸ TRƯỚC KHI DÙNG (khác ArcFace)

Lấy trực tiếp từ code chính thức `inference.py` của repo
`mk-minchul/AdaFace` (https://raw.githubusercontent.com/mk-minchul/AdaFace/master/inference.py,
đã tải và đọc trực tiếp, không suy đoán theo trí nhớ):

```python
def to_input(pil_rgb_image):
    np_img = np.array(pil_rgb_image)
    brg_img = ((np_img[:, :, ::-1] / 255.) - 0.5) / 0.5   # RGB -> BGR, rồi chuẩn hoá về [-1, 1]
    tensor = torch.tensor([brg_img.transpose(2, 0, 1)]).float()
    return tensor
```

- **Input size:** 112×112 (giống ArcFace).
- **⚠️ Thứ tự kênh — NGƯỢC với ArcFace, đây LÀ khác biệt thật:** ảnh vào là RGB
  (đọc bằng PIL), code đảo `[:, :, ::-1]` thành **BGR** rồi mới đưa vào mạng →
  **mạng AdaFace kỳ vọng BGR**. Trong khi đó mạng ArcFace kỳ vọng **RGB**
  (`insightface` nhận BGR nhưng tự `swapRB=True` bên trong, xem §1). **Hai mạng
  yêu cầu thứ tự kênh NGƯỢC NHAU** — không được dùng chung một hàm tiền xử lý.
- **Tác động nếu làm sai — đã đo thật (30/07/2026)**, trên 2 ảnh cùng người +
  1 ảnh người khác trong `data/enrollment/`, chạy ArcFace với/không `swapRB`:

  | Thứ tự kênh | Cùng người | Khác người | Cách biệt |
  |---|---|---|---|
  | RGB (đúng) | 0.5830 | 0.0519 | **0.5311** |
  | BGR (sai) | 0.5752 | 0.0956 | 0.4796 |

  Sai kênh **không làm model sập hẳn** (cùng người vẫn 0.575) nên rất dễ lọt
  qua mà không ai nhận ra — nhưng similarity *khác người* **tăng gần gấp đôi**
  (0.052 → 0.096), tức FAR xấu đi rõ rệt, và cách biệt giữa hai lớp mất ~10%.
  Đúng kiểu lỗi âm thầm làm hỏng cả bảng so sánh mà vẫn ra số "trông hợp lý".
- **Công thức chuẩn hoá:** `(pixel/255.0 - 0.5) / 0.5`, tức đưa mỗi kênh từ
  [0, 255] về khoảng **[-1, 1]** — **cùng công thức về mặt số học với ArcFace
  `(pixel - 127.5) / 127.5`** (hai công thức tương đương toán học), nên KHÔNG
  phải điểm khác biệt về giá trị chuẩn hoá.
- **Alignment:** repo gốc dùng `face_alignment.align.get_aligned_face()` — một
  hàm alignment 5-điểm riêng của AdaFace (không phải cùng code với insightface,
  nhưng cùng nguyên lý affine warp 5-landmark về 112×112). Khi dùng landmark từ
  SCRFD để align rồi đưa vào AdaFace, cần đối chiếu lại template 5 điểm chuẩn
  (`reference facial points`) của AdaFace có khác template của ArcFace/insightface
  hay không — nếu khác, ảnh align lệch sẽ làm giảm điểm AdaFace một cách giả tạo.
- **Load state_dict để inference (theo đúng code gốc):**
  ```python
  statedict = torch.load(path)['state_dict']
  model_statedict = {key[6:]: val for key, val in statedict.items() if key.startswith('model.')}
  model.load_state_dict(model_statedict)
  ```
  Tức chỉ lấy các key có prefix `model.` và cắt bỏ 6 ký tự đầu (`model.`) trước
  khi load vào kiến trúc IR-50 gốc (không tự ý cắt khác đi).
- **Output:** `model(x)` trả về tuple `(feature, norm)` — khác ArcFace ONNX
  (chỉ trả embedding chưa normalize, phải tự L2-normalize). AdaFace trả sẵn cả
  `norm` (dùng làm proxy chất lượng ảnh trong loss, không phải để dùng trực
  tiếp làm confidence) — khi so sánh cosine similarity vẫn nên L2-normalize
  `feature` trước khi so khớp, tương tự cách `insightface` làm với ArcFace.

**Tóm lại cho giai đoạn so sánh sau — 3 chỗ phải làm đúng, nếu không cả Cặp 2 vô nghĩa:**

1. **Thứ tự kênh NGƯỢC NHAU**: mạng ArcFace ăn **RGB**, mạng AdaFace ăn **BGR**.
   Tuyệt đối không dùng chung một hàm tiền xử lý cho cả hai. Đây là khác biệt
   THẬT, đã đo được tác động (bảng ở trên) — không phải lo hão.
2. **Chuẩn hoá pixel thì GIỐNG nhau**: `(pixel/255 - 0.5)/0.5` của AdaFace và
   `(pixel - 127.5)/127.5` của ArcFace tương đương hoàn toàn về mặt số học, đều
   đưa về [-1, 1]. Chỗ này KHÔNG cần lo.
3. **Load state_dict**: phải strip đúng prefix `model.` (cắt 6 ký tự đầu), và
   **template alignment 5 điểm** của hai repo có thể khác — cần đối chiếu trước
   khi dùng landmark SCRFD để align ảnh cho AdaFace, nếu lệch template thì điểm
   AdaFace sẽ thấp một cách giả tạo.

Cách tự bảo vệ: trước khi chạy bảng so sánh, làm **1 phép thử nhanh trên vài
cặp ảnh cùng người/khác người cho TỪNG model** và xác nhận cách biệt intra/inter
nằm ở mức hợp lý (ArcFace đúng cấu hình cho cách biệt ~0.53 trên mẫu thử ở trên).
Nếu một model ra cách biệt thấp bất thường thì gần như chắc chắn là lỗi tiền xử
lý, KHÔNG phải model đó kém — đừng vội kết luận rồi đưa vào quyển.

---

## 4. FaceNet

- Có tham chiếu trong `notebooks/00_download_and_smoketest_models.py`
  (`facenet_pytorch.InceptionResnetV1(pretrained='vggface2')`) nhưng **KHÔNG
  có file checkpoint nào trong `models/`** tại thời điểm viết tài liệu này —
  gói `facenet-pytorch` tự tải về cache riêng của thư viện
  (`~/.cache/torch/checkpoints/` hoặc tương đương) khi gọi, không lưu vào
  `models/`. Nếu cần đưa FaceNet vào bảng so sánh chính thức, nên tải checkpoint
  về `models/recognition/` tương tự cách đã làm với AdaFace để tiện quản lý.
- **Vai trò dự kiến:** đối chứng recognition cũ hơn (baseline lịch sử, dùng
  triplet loss thay vì angular margin) — hiện chưa có file, chưa xác minh.

---

## 5. Bảng tóm tắt

| Model | File | Vai trò | Backbone | Tham số | Kích thước | Input | Landmark? |
|---|---|---|---|---|---|---|---|
| SCRFD | `~/.insightface/models/buffalo_l/det_10g.onnx` (ngoài repo) | Baseline detect | custom (SCRFD-10GF) | 4,225,835 | 16.1 MB | 640×640 BGR | Có (5 điểm) |
| ArcFace | `~/.insightface/models/buffalo_l/w600k_r50.onnx` (ngoài repo) | Baseline embed | ResNet-50 | 43,590,976 | 166.3 MB | 112×112 **RGB** (API nhận BGR, tự swapRB), [-1,1] | — |
| YOLO11n gốc | `models/detection/yolo11n.pt` | Chứng cứ lỗi ghi chú (KHÔNG dùng so sánh) | YOLO11n | ~2.6M | 5.6 MB | 640×640 RGB | Không (80 class COCO) |
| YOLOv11n-face | `models/detection/yolov11n-face.pt` | Đối chứng detect | YOLO11n fine-tune | ~2.6M | 5.4 MB | 640×640 RGB | **Không** (chỉ bbox) |
| AdaFace | `models/recognition/adaface_ir50_ms1mv2.ckpt` | Đối chứng embed | IR-50 | 43,623,694 (backbone) | 674 MB (cả file, gồm optimizer+head) | 112×112 **BGR** (ngược ArcFace!), [-1,1] | — |
| FaceNet | chưa có file trong repo | Đối chứng embed (dự kiến) | InceptionResnetV1 | — | — | 160×160 RGB (theo `facenet-pytorch`) | — |

---

## 6. Passive anti-spoof — Silent-Face-Anti-Spoofing

- **Nguồn chính thức:** `minivision-ai/Silent-Face-Anti-Spoofing`, Apache-2.0.
- **Checkpoint upstream:** `2.7_80x80_MiniFASNetV2.pth` SHA-256
  `a5eb02e1843f19b5386b953cc4c9f011c3f985d0ee2bb9819eea9a142099bec0` và
  `4_0_0_80x80_MiniFASNetV1SE.pth` SHA-256
  `84ee1d37d96894d5e82de5a57df044ef80a58be2b218b5ed7cdfd875ec2f5990`.
- **ONNX local bắt buộc:** đặt hai file
  `models/anti_spoof/2.7_80x80_MiniFASNetV2.onnx` và
  `models/anti_spoof/4_0_0_80x80_MiniFASNetV1SE.onnx`. Weight không commit.
- **Export:** dùng `backend/tools/convert_minifasnet_onnx.py` với file kiến trúc
  `src/model_lib/MiniFASNet.py` và từng checkpoint chính thức. Script bắt buộc
  parity PyTorch/ONNX nhỏ hơn `1e-4` và in SHA-256 đầu ra.
- **Contract inference:** ảnh BGR uint8 được đổi sang float32 CHW nhưng không
  chia 255; model V2 nhận crop khuôn mặt 2,7x, V1SE nhận toàn frame; lấy trung
  bình softmax hai model và class index 1 là live.
- **Vận hành:** mặc định `ANTI_SPOOF_ENABLED=false`; chỉ dùng `monitor` cho tới
  khi có đủ field set thiếu sáng/ngược sáng và ảnh giấy.
