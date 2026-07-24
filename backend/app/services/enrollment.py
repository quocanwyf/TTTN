"""Xử lý ảnh enrollment: decode -> detect+align+embed -> phân loại hợp lệ/bị từ chối.
Dùng chung cho POST /users (enrollment mới) và POST /users/{id}/embeddings (bổ sung ảnh).
Xem docs/07-RestApi.md mục 3.3/3.5, FR-01, BR-5.
"""

import os
import uuid
from dataclasses import dataclass

import cv2
import numpy as np

from app.services.face_pipeline import detect_and_embed

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024


@dataclass
class ImageEvalResult:
    filename: str
    ok: bool
    reason: str | None
    raw_bytes: bytes | None
    ext: str | None
    embedding: np.ndarray | None


def evaluate_images(filenames: list[str], contents: list[bytes]) -> list[ImageEvalResult]:
    results: list[ImageEvalResult] = []
    for filename, raw in zip(filenames, contents):
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            results.append(ImageEvalResult(filename, False, "UNSUPPORTED_FORMAT", None, None, None))
            continue
        if len(raw) > MAX_IMAGE_BYTES:
            results.append(ImageEvalResult(filename, False, "FILE_TOO_LARGE", None, None, None))
            continue

        frame = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            results.append(ImageEvalResult(filename, False, "UNREADABLE_IMAGE", None, None, None))
            continue

        faces = detect_and_embed(frame)
        if len(faces) == 0:
            results.append(ImageEvalResult(filename, False, "NO_FACE_DETECTED", None, None, None))
            continue
        if len(faces) > 1:
            results.append(ImageEvalResult(filename, False, "MULTIPLE_FACES_DETECTED", None, None, None))
            continue

        results.append(ImageEvalResult(filename, True, None, raw, ext, faces[0].embedding))
    return results


def save_image(media_root: str, user_id: int, ext: str, raw: bytes) -> str:
    """Lưu ảnh enrollment đã qua validate, trả về đường dẫn tương đối (source_image_path)."""
    rel_dir = os.path.join("enrollment", str(user_id))
    abs_dir = os.path.join(media_root, rel_dir)
    os.makedirs(abs_dir, exist_ok=True)

    filename = f"{uuid.uuid4().hex}{ext}"
    abs_path = os.path.join(abs_dir, filename)
    with open(abs_path, "wb") as f:
        f.write(raw)

    return f"enrollment/{user_id}/{filename}"
