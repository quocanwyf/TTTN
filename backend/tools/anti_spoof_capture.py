"""Capture a labeled webcam burst for local anti-spoof field validation."""

import argparse
import time
from datetime import datetime
from pathlib import Path

import cv2


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--category", required=True)
    parser.add_argument("--count", type=int, default=15)
    parser.add_argument("--interval", type=float, default=0.35)
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()

    output = Path("data/anti_spoof") / args.category
    output.mkdir(parents=True, exist_ok=True)
    camera = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    if not camera.isOpened():
        raise RuntimeError(f"Cannot open camera {args.camera}")

    capturing = False
    captured = 0
    last_capture = 0.0
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                raise RuntimeError("Cannot read webcam frame")

            now = time.monotonic()
            if capturing and captured < args.count and now - last_capture >= args.interval:
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                cv2.imwrite(str(output / f"{stamp}.jpg"), frame)
                captured += 1
                last_capture = now

            preview = frame.copy()
            status = f"{args.category}: {captured}/{args.count}"
            instruction = "SPACE: start burst    ESC: cancel"
            cv2.putText(preview, status, (18, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 255, 0), 2)
            cv2.putText(preview, instruction, (18, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.imshow("TTTN Anti-spoof Capture", preview)

            if captured >= args.count:
                break
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            if key == 32:
                capturing = True
                last_capture = 0.0
    finally:
        camera.release()
        cv2.destroyAllWindows()

    print(f"category={args.category}")
    print(f"captured={captured}")
    print(f"output={output.resolve()}")


if __name__ == "__main__":
    main()
