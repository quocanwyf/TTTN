# MÔ HÌNH & KẾ HOẠCH THỰC NGHIỆM

*Tài liệu trả lời câu hỏi của GVHD: dùng mô hình gì, xử lý ra sao, so sánh như thế nào, đã làm được đến đâu.*
Ngày: 25/07/2026 · Trạng thái code: Giai đoạn 1–5 xong, Giai đoạn 6 (thực nghiệm) chưa chạy vì còn chờ dữ liệu.

---

## 1. Bài toán ở dạng học máy

Hệ thống KHÔNG huấn luyện mô hình mới. Đây là bài **face recognition open-set 1:N** dùng mô hình pretrained làm bộ trích xuất đặc trưng (feature extractor):

- **Gallery (tập đăng ký):** mỗi người 5–8 ảnh → 5–8 vector 512-d lưu trong DB (`face_embedding`).
- **Probe (ảnh cần nhận diện):** 1 khuôn mặt từ frame webcam → 1 vector 512-d.
- **Quyết định:** so cosine similarity với toàn bộ gallery. Nếu điểm cao nhất ≥ threshold → gán danh tính đó; nếu < threshold → **Unknown** (đây là phần "open-set": người lạ chưa đăng ký phải bị từ chối, không được gán bừa cho người gần nhất).

Vì không train, phần "học máy" của đồ án nằm ở **lựa chọn mô hình + chọn threshold + đo lường**, không phải ở loss/epoch. Đây là điểm cần nói rõ với hội đồng.

---

## 2. Các mô hình dùng trong hệ thống (đã tải, đã chạy)

| Vai trò | Mô hình | File weight | Đầu vào | Đầu ra | Ghi chú |
|---|---|---|---|---|---|
| **Detection (baseline)** | **SCRFD-10GF** (trong pack `buffalo_l` của InsightFace) | `~/.insightface/models/buffalo_l/det_10g.onnx` | ảnh BGR, resize 640×640 | bbox + det_score + **5 landmark** | Anchor-free, single-stage, thiết kế riêng cho mặt; có landmark nên align được ngay |
| **Detection (đối chứng)** | **YOLOv11n-face** | `models/detection/yolo11n.pt` (ultralytics 8.4.104) | ảnh, imgsz 640 | bbox (+conf) | Nhẹ nhất họ YOLO11 (~2.6M params). **Không có 5 landmark** → khi so sánh phải align bằng cách khác (xem §5.2) |
| **Recognition (baseline)** | **ArcFace R50** (`w600k_r50`, train trên WebFace600K) | `~/.insightface/models/buffalo_l/w600k_r50.onnx` | crop 112×112 đã align | **vector 512-d đã L2-normalize** | Loss ArcFace (additive angular margin) → embedding phân tách tốt theo góc, nên cosine similarity là metric đúng |
| **Recognition (đối chứng)** | **FaceNet InceptionResnetV1** (`facenet-pytorch 2.5.3`, pretrained VGGFace2) | tải qua thư viện | crop 160×160 | vector 512-d | Loss triplet, thế hệ cũ hơn (2015) → dùng làm mốc so sánh lịch sử |

Ba model khác có sẵn trong pack `buffalo_l` (`2d106det`, `1k3d68`, `genderage`) **đã bị tắt chủ động** trong code (`allowed_modules=["detection","recognition"]`, xem `backend/app/services/face_pipeline.py:52`) vì không dùng tới và làm chậm mỗi frame.

Không dùng anti-spoofing / liveness — đã ghi rõ là giới hạn phạm vi trong `docs/01-Requirement.md`.

---

## 3. Luồng xử lý một frame (đã cài đặt, đang chạy)

```
Webcam (browser getUserMedia)
   │ canvas → JPEG → WebSocket /ws/recognition/{camera_id}
   ▼
[1] SCRFD detect (det_size 640×640, GPU RTX 3050 qua CUDAExecutionProvider)
   │  → bbox, det_score, 5 landmark (2 mắt, mũi, 2 khoé miệng)
   ▼
[2] Align: similarity transform 5 landmark về template chuẩn → crop 112×112
   │  (insightface norm_crop — chuẩn hoá tư thế, giảm ảnh hưởng nghiêng/xoay)
   ▼
[3] ArcFace embed → vector 512-d, L2-normalize
   ▼
[4] Matching 1:N — backend/app/services/matching.py
   │  similarity(user) = MAX(cos(probe, e)) với mọi e trong gallery của user
   │  chọn user có similarity toàn cục lớn nhất
   │  nếu best_similarity < threshold → Unknown
   ▼
[5] 3 guard chống nhiễu (backend/app/services/access_control.py)
   │  guard 1 – n-frame: phải nhận đúng 1 người ≥ 3 frame liên tiếp mới tính
   │  guard 2 – presence T_absence 3–5s: phải rời khung đủ lâu mới tính lượt mới
   │  guard 3 – cooldown 5 phút: so với sự kiện đã ghi trong DB
   ▼
[6] Ghi AccessLog (IN/OUT đảo chiều theo sự kiện gần nhất) hoặc UnknownLog
       + broadcast realtime lên Dashboard qua /ws/dashboard/events
```

**Hai quyết định thiết kế cần giải thích khi bị hỏi:**

1. **MAX per user, không dùng embedding trung bình.** Trung bình cộng các embedding của một người sẽ làm nhoè các biến thể (đeo kính / không, nghiêng trái / phải). Lấy max giữ được từng "biến thể" như một mẫu độc lập → probe chỉ cần khớp với **một** điều kiện đã đăng ký là đủ. Đổi lại chi phí so khớp tăng tuyến tính theo số ảnh, nhưng với 10–15 người × 8 ảnh = ~120 vector thì chỉ là một phép nhân ma trận 120×512, không đáng kể.
2. **Cosine similarity trên vector đã L2-normalize** → tương đương dot product, nên code chỉ cần `np.dot` (`matching.py:60`). Đúng bản chất của ArcFace: margin được áp trên **góc**, nên khoảng cách góc mới là metric hợp lệ, không phải L2 thô.

Threshold hiện tại là **giá trị tạm 0.55** (`DEFAULT_THRESHOLD`, `matching.py:17`), đọc động từ bảng `SystemConfig.matching_threshold`. **Đây chính là con số sẽ được thay bằng kết quả thực nghiệm ở Giai đoạn 6** — không hardcode để không phải sửa code sau khi có số liệu.

---

## 4. Đã đo được gì (số liệu thật, không phải dự kiến)

| Hạng mục | Kết quả | Cách đo |
|---|---|---|
| **Hiệu năng webcam realtime** | **18.2 FPS** trung bình (54.9 ms/frame), 213 frame / 20.5s | `python notebooks/01_webcam_pipeline_demo.py --duration 20`, RTX 3050 4GB |
| So sánh CPU vs GPU | 1.5 FPS (CPU) → 10.1 FPS (GPU) trên ảnh nặng 1280×886 có 6 mặt | cùng script, đổi provider |
| Mục tiêu phi chức năng ≥ 15 FPS | **ĐẠT** (18.2 ≥ 15) | như trên |
| 3 guard chống nhiễu | 13 test pytest pass + kịch bản E2E trên DB/WebSocket thật | `backend/tests/test_access_control.py` |
| Độ ổn định hạ tầng | Đã test thật 3 tình huống: rút webcam, `docker stop tttn_db` giữa phiên, model load fail | Giai đoạn 5 |

**Chưa có:** Accuracy / Precision / Recall / F1 / FAR. Lý do trung thực: các chỉ số này chỉ có nghĩa khi đo trên **người thật đã đăng ký + người lạ thật**, mà tập dữ liệu 10–15 người đang trong quá trình thu thập (xin consent + chụp ảnh). Không thể bịa hoặc đo trên ảnh mẫu của thư viện rồi báo là kết quả hệ thống.

---

## 5. Kế hoạch thực nghiệm chi tiết (Giai đoạn 6)

### 5.1. Thiết kế tập dữ liệu

| Tập | Quy mô | Điều kiện | Vai trò |
|---|---|---|---|
| `data/enrollment/<user_code>/` | 10–15 người × 5–8 ảnh | Chính diện, đủ sáng, hơi nghiêng trái/phải | **Gallery** — nạp vào DB |
| `data/test/<user_code>/` | 10–15 ảnh/người | **Khác hẳn enrollment**: thiếu sáng, xa 2–3 m, nghiêng nhiều, đeo kính, khẩu trang một phần | **Probe positive** (~150 ảnh) |
| `data/strangers/` | 5–10 người **không** đăng ký | tương tự điều kiện test | **Probe negative** — dùng đo FAR |

Nguyên tắc bắt buộc: **không tái sử dụng ảnh enrollment làm ảnh test.** Nếu vi phạm, số liệu sẽ đẹp một cách vô nghĩa (mô hình so ảnh với chính nó) và đây là điểm hội đồng rất dễ hỏi.

Về consent: mỗi người tham gia được xin phép, ảnh chỉ dùng trong đồ án và xoá sau bảo vệ. Mục này sẽ ghi vào quyển báo cáo.

### 5.2. Ma trận so sánh mô hình (FR-08)

**Cặp 1 — Detection: SCRFD vs YOLOv11n-face** (ưu tiên, chắc chắn làm)

Giữ nguyên ArcFace ở khâu recognition, chỉ đổi bộ detect, đo:
- Detection rate: % ảnh test detect đúng khuôn mặt (IoU ≥ 0.5 với bbox tay dán nhãn).
- Missed / false detection.
- Thời gian detect trung bình mỗi ảnh (ms) và FPS end-to-end.
- **Ảnh hưởng lan xuống recognition**: cùng threshold, accuracy nhận diện thay đổi bao nhiêu.

*Điểm không công bằng phải nêu thẳng trong báo cáo:* YOLOv11n-face không xuất 5 landmark, nên nhánh này phải align bằng bbox (resize/center-crop) thay vì similarity transform. Nghĩa là chênh lệch accuracy quan sát được **bao gồm cả** phần mất mát do align kém hơn, chứ không phải thuần chất lượng detect. Đây là hạn chế đã được ghi nhận từ trước ở `docs/00-Overview.md:74`, không phải phát hiện muộn.

**Cặp 2 — Recognition: ArcFace R50 vs FaceNet InceptionResnetV1** (làm nếu còn thời gian)

Giữ nguyên SCRFD + landmark align, chỉ đổi bộ embed (crop 112×112 → 160×160 theo yêu cầu FaceNet), đo lại toàn bộ chỉ số + **threshold riêng cho từng model** — vì thang similarity của hai model khác nhau, dùng chung một ngưỡng 0.55 là sai phương pháp.

Đây là mục đầu tiên bị cắt nếu thiếu thời gian (theo nguyên tắc cắt số 2 trong `docs/08-ExecutionPlan.md`), vì cặp 1 đã đủ để minh chứng năng lực so sánh mô hình.

**Biến đối chứng:** cùng test set, cùng máy (RTX 3050), cùng cấu hình guard, cùng script đo. Mỗi lần chỉ đổi **một** thành phần.

### 5.3. Định nghĩa chỉ số (cho bài toán open-set)

Mỗi ảnh probe cho ra một trong các kết quả:

- **TP** — người đã đăng ký, nhận **đúng** danh tính.
- **FN** — người đã đăng ký nhưng bị trả về Unknown (bỏ sót → gây bất tiện: phải điểm danh tay).
- **Nhận sai danh tính** (người A → người B): đây là lỗi nặng nhất, sẽ **tách riêng** thành một cột trong bảng kết quả chứ không gộp chìm vào FN, vì hệ quả nghiệp vụ khác hẳn (ghi nhận sai người vào/ra).
- **FP / FAR** — người lạ (`strangers/`) bị nhận thành một người đã đăng ký. **FAR = số người lạ bị nhận sai / tổng ảnh người lạ.** Với hệ thống kiểm soát ra vào, đây là chỉ số an ninh quan trọng nhất.
- **TN** — người lạ bị từ chối đúng (Unknown).

Từ đó: Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = harmonic mean, Accuracy = (TP+TN)/tổng. Báo cáo kèm **confusion matrix** và **inference time** trung bình.

### 5.4. Chọn threshold bằng số liệu, không bằng cảm giác

1. Chạy pipeline trên toàn bộ probe (positive + negative), **lưu điểm similarity thô** của từng ảnh vào CSV — không quyết định gì ở bước này.
2. Quét threshold từ 0.20 → 0.80, bước 0.01. Với mỗi ngưỡng, tính lại toàn bộ chỉ số ở §5.3 từ file CSV (rất nhanh, không cần chạy lại model).
3. Vẽ **ROC** (TPR theo FPR) + **đường FAR/FRR theo threshold**, tính AUC.
4. Chọn điểm làm việc. **Không** chọn thuần theo F1 cao nhất: hệ thống kiểm soát ra vào cần ưu tiên chặn người lạ, nên tiêu chí là **F1 lớn nhất trong vùng FAR ≤ 1%**. Nếu vùng đó rỗng thì nới lên FAR ≤ 5% và ghi rõ lý do trong báo cáo.
5. Ghi giá trị chọn được vào `SystemConfig.matching_threshold` → hệ thống chạy production dùng đúng con số đã chứng minh (AC#5).
6. Báo cáo kèm biểu đồ phân bố similarity của hai nhóm (đã đăng ký vs người lạ) — biểu đồ này cho thấy trực quan hai phân bố tách nhau tốt đến đâu, và threshold nằm ở đâu giữa chúng.

**Hạn chế phải nói trước:** với 10–15 người, threshold tìm được là ngưỡng **hợp lý trên tập này**, không phải hằng số phổ quát. Cỡ mẫu nhỏ → khoảng tin cậy rộng. Đây là giới hạn cỡ mẫu của một đồ án thực tập, sẽ ghi rõ ở chương "Hạn chế và hướng phát triển" thay vì phát biểu quá mức về kết quả.

### 5.5. Đầu ra cụ thể của Giai đoạn 6

- Script `notebooks/02_evaluate.py`: chạy toàn bộ test set → CSV điểm thô + bảng chỉ số.
- Bảng so sánh model (SCRFD vs YOLOv11n-face, tuỳ thời gian thêm ArcFace vs FaceNet).
- Biểu đồ: ROC, FAR/FRR theo threshold, phân bố similarity, confusion matrix.
- Con số threshold cuối cùng + lý giải, đã nạp vào DB.

Sau đó Giai đoạn 7: chạy liên tục ≥ 30 phút không crash (đồng thời hiệu chỉnh T_absence bằng quan sát thực tế), quay video demo dự phòng, viết quyển 30–45 trang.

---

## 6. Nút thắt hiện tại

Toàn bộ Giai đoạn 6 phụ thuộc **một** việc: có ảnh của 10–15 người thật + 5–10 người lạ. Phần mềm đã sẵn sàng nhận dữ liệu (enrollment API + UI đã test end-to-end). Đây là việc ngoài code, nhóm đang làm; mốc BCĐK2 27–28/07 sẽ báo số liệu FPS + demo pipeline, còn bảng chỉ số nhận diện sẽ có ở báo cáo cuối (nộp quyển 10–11/08).
