"""Probe the official two-model Silent-Face pipeline with its Caffe detector."""

import argparse
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort


def softmax(values: np.ndarray) -> np.ndarray:
    shifted = values - np.max(values)
    exp = np.exp(shifted)
    return exp / exp.sum()


def get_bbox(detector: cv2.dnn.Net, image: np.ndarray) -> list[int]:
    height, width = image.shape[:2]
    aspect_ratio = width / height
    resized = image
    if width * height >= 192 * 192:
        resized = cv2.resize(
            image,
            (int(192 * np.sqrt(aspect_ratio)), int(192 / np.sqrt(aspect_ratio))),
            interpolation=cv2.INTER_LINEAR,
        )
    detector.setInput(cv2.dnn.blobFromImage(resized, 1, mean=(104, 117, 123)), "data")
    output = detector.forward("detection_out").squeeze()
    best = output[np.argmax(output[:, 2])]
    left, top = best[3] * width, best[4] * height
    right, bottom = best[5] * width, best[6] * height
    return [int(left), int(top), int(right - left + 1), int(bottom - top + 1)]


def crop(image: np.ndarray, bbox: list[int], scale: float | None) -> np.ndarray:
    if scale is None:
        return cv2.resize(image, (80, 80))
    height, width = image.shape[:2]
    x, y, box_width, box_height = bbox
    scale = min((height - 1) / box_height, (width - 1) / box_width, scale)
    new_width, new_height = box_width * scale, box_height * scale
    center_x, center_y = x + box_width / 2, y + box_height / 2
    left, top = center_x - new_width / 2, center_y - new_height / 2
    right, bottom = center_x + new_width / 2, center_y + new_height / 2
    if left < 0:
        right -= left
        left = 0
    if top < 0:
        bottom -= top
        top = 0
    if right > width - 1:
        left -= right - width + 1
        right = width - 1
    if bottom > height - 1:
        top -= bottom - height + 1
        bottom = height - 1
    patch = image[int(top) : int(bottom) + 1, int(left) : int(right) + 1]
    return cv2.resize(patch, (80, 80))


def predict(session: ort.InferenceSession, image: np.ndarray) -> np.ndarray:
    # Upstream functional.to_tensor intentionally returns uint8 numpy data as
    # float32 without dividing by 255.
    tensor = image.transpose(2, 0, 1)[None].astype(np.float32)
    logits = session.run(None, {session.get_inputs()[0].name: tensor})[0].reshape(-1)
    return softmax(logits)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--detector", required=True, type=Path)
    parser.add_argument("--model-crop", required=True, type=Path)
    parser.add_argument("--model-full", required=True, type=Path)
    args = parser.parse_args()

    detector = cv2.dnn.readNetFromCaffe(
        str(args.detector / "deploy.prototxt"),
        str(args.detector / "Widerface-RetinaFace.caffemodel"),
    )
    crop_session = ort.InferenceSession(str(args.model_crop), providers=["CPUExecutionProvider"])
    full_session = ort.InferenceSession(str(args.model_full), providers=["CPUExecutionProvider"])
    for path in sorted(args.input.glob("*.jpg")):
        image = cv2.imread(str(path))
        bbox = get_bbox(detector, image)
        crop_prob = predict(crop_session, crop(image, bbox, 2.7))
        full_prob = predict(full_session, crop(image, bbox, None))
        ensemble = (crop_prob + full_prob) / 2
        print(
            f"{path.name}: bbox={bbox} "
            f"crop={np.round(crop_prob, 6).tolist()} "
            f"full={np.round(full_prob, 6).tolist()} "
            f"ensemble={np.round(ensemble, 6).tolist()} label={int(np.argmax(ensemble))}"
        )


if __name__ == "__main__":
    main()
