"""Giai đoạn 1 — tải model pretrained + chạy thử 1 ảnh (xem docs/08-ExecutionPlan.md).

Tải:
- SCRFD + ArcFace: qua gói `insightface`, model pack "buffalo_l" (tự tải về
  ~/.insightface/models/buffalo_l khi khởi tạo FaceAnalysis lần đầu).
- YOLOv11n-face: qua `ultralytics`, dùng làm baseline so sánh detection (FR-08).
- FaceNet: qua `facenet-pytorch` (InceptionResnetV1 pretrained='vggface2'),
  dùng làm baseline so sánh recognition (FR-08).

Chạy: conda run -n tttn python notebooks/00_download_and_smoketest_models.py [path/to/anh.jpg]
Nếu không truyền ảnh, script tự sinh 1 ảnh test (không có mặt) chỉ để xác nhận
model load được và pipeline chạy không lỗi — Giai đoạn 2 mới cần ảnh có mặt thật.
"""

import sys
import time
from pathlib import Path

import cv2
import numpy as np

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def get_test_image(path_arg: str | None) -> np.ndarray:
    if path_arg:
        img = cv2.imread(path_arg)
        if img is None:
            raise FileNotFoundError(f"Không đọc được ảnh: {path_arg}")
        return img
    print("[!] Không truyền ảnh test -> dùng ảnh giả (chỉ test load model, chưa test detect thật).")
    return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)


def smoke_test_scrfd_arcface(img: np.ndarray) -> None:
    print("\n=== SCRFD + ArcFace (insightface buffalo_l) ===")
    from insightface.app import FaceAnalysis

    app = FaceAnalysis(name="buffalo_l", providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))

    t0 = time.time()
    faces = app.get(img)
    elapsed_ms = (time.time() - t0) * 1000
    print(f"Detect + embed xong trong {elapsed_ms:.1f}ms, số mặt phát hiện: {len(faces)}")
    if faces:
        print(f"Embedding shape: {faces[0].embedding.shape}")


def smoke_test_yolov11n_face(img: np.ndarray) -> None:
    print("\n=== YOLOv11n-face (ultralytics) ===")
    from ultralytics import YOLO

    # Chưa có checkpoint fine-tune riêng cho face -> dùng yolo11n.pt gốc để test
    # load + inference pipeline; Giai đoạn 6 thay bằng checkpoint yolov11n-face thật
    # (tải từ nguồn cộng đồng, lưu vào models/detection/yolov11n-face.pt) khi benchmark.
    weights_path = MODELS_DIR / "detection" / "yolo11n.pt"
    model = YOLO("yolo11n.pt")  # ultralytics tự tải về cache nếu chưa có
    if not weights_path.exists():
        model.save(str(weights_path))

    t0 = time.time()
    results = model.predict(img, verbose=False)
    elapsed_ms = (time.time() - t0) * 1000
    print(f"Inference xong trong {elapsed_ms:.1f}ms, số box: {len(results[0].boxes)}")


def smoke_test_facenet(img: np.ndarray) -> None:
    print("\n=== FaceNet (facenet-pytorch, InceptionResnetV1) ===")
    import torch
    from facenet_pytorch import InceptionResnetV1

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = InceptionResnetV1(pretrained="vggface2").eval().to(device)

    face_crop = cv2.resize(img, (160, 160))
    tensor = torch.from_numpy(face_crop).permute(2, 0, 1).unsqueeze(0).float().to(device)
    tensor = (tensor - 127.5) / 128.0

    t0 = time.time()
    with torch.no_grad():
        embedding = model(tensor)
    elapsed_ms = (time.time() - t0) * 1000
    print(f"Embed xong trong {elapsed_ms:.1f}ms trên device={device}, embedding shape: {tuple(embedding.shape)}")


def main():
    img_arg = sys.argv[1] if len(sys.argv) > 1 else None
    img = get_test_image(img_arg)

    import torch

    print(f"torch {torch.__version__}, CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    smoke_test_scrfd_arcface(img)
    smoke_test_yolov11n_face(img)
    smoke_test_facenet(img)

    print("\n[OK] Tất cả model load + chạy thử thành công.")


if __name__ == "__main__":
    main()
