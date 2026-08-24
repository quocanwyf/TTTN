"""Build a lightweight MP4 backup walkthrough from verified UI captures."""

from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "demo-artifacts" / "TTTN-demo-backup.mp4"
SLIDES = [
    ("bao-cao/images/hinh_3_dashboard.png", "1. Dashboard & realtime recognition"),
    ("bao-cao/images/hinh_3_tudangky.png", "2. Invitation self-enrollment"),
    ("bao-cao/images/hinh_3_duyetyeucau.png", "3. Enrollment approval"),
    ("bao-cao/images/hinh_3_khachvanglai.png", "4. Visitor management"),
    ("bao-cao/images/hinh_3_duyet_khach_ghep.png", "5. Visitor host validation"),
]
WIDTH, HEIGHT, FPS, SECONDS_PER_SLIDE = 1280, 720, 12, 4


def letterbox(image: np.ndarray) -> np.ndarray:
    canvas = np.full((HEIGHT, WIDTH, 3), 245, dtype=np.uint8)
    scale = min(WIDTH / image.shape[1], (HEIGHT - 72) / image.shape[0])
    resized = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    y = 72 + (HEIGHT - 72 - resized.shape[0]) // 2
    x = (WIDTH - resized.shape[1]) // 2
    canvas[y : y + resized.shape[0], x : x + resized.shape[1]] = resized
    return canvas


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(
        str(OUT), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (WIDTH, HEIGHT)
    )
    if not writer.isOpened():
        raise RuntimeError("OpenCV cannot create MP4 output")
    try:
        for relative, title in SLIDES:
            image = cv2.imread(str(ROOT / relative))
            if image is None:
                raise FileNotFoundError(relative)
            frame = letterbox(image)
            cv2.putText(frame, title, (32, 46), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (25, 43, 64), 2, cv2.LINE_AA)
            for _ in range(FPS * SECONDS_PER_SLIDE):
                writer.write(frame)
    finally:
        writer.release()
    print(f"{OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
