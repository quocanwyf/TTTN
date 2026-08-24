"""Create deterministic lighting stress images from real webcam captures.

These images are robustness simulations, not substitutes for field captures.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np


def darken(image: np.ndarray, exposure: float, gamma: float) -> np.ndarray:
    normalized = image.astype(np.float32) / 255.0
    transformed = np.power(np.clip(normalized * exposure, 0.0, 1.0), gamma)
    return np.clip(transformed * 255.0, 0, 255).astype(np.uint8)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    profiles = ((0.55, 1.15), (0.40, 1.25), (0.28, 1.35))
    args.output.mkdir(parents=True, exist_ok=True)
    written = 0
    for index, path in enumerate(sorted(args.input.glob("*.jpg"))):
        image = cv2.imread(str(path))
        if image is None:
            continue
        exposure, gamma = profiles[index % len(profiles)]
        output = darken(image, exposure, gamma)
        cv2.imwrite(str(args.output / path.name), output)
        written += 1

    print(f"source={args.input.resolve()}")
    print(f"output={args.output.resolve()}")
    print(f"written={written}")
    print("evidence_kind=SIMULATED_NOT_FIELD")


if __name__ == "__main__":
    main()
