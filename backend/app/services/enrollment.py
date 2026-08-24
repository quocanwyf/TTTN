"""Xử lý ảnh enrollment: decode -> detect+align+embed -> phân loại hợp lệ/bị từ chối.
Dùng chung cho POST /users (enrollment mới) và POST /users/{id}/embeddings (bổ sung ảnh).
Xem docs/07-RestApi.md mục 3.3/3.5, FR-01, BR-5.
"""

import os
import shutil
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


ALLOWED_MIME_TYPES = {"image/jpeg", "image/png"}


def evaluate_images(
    filenames: list[str], contents: list[bytes], content_types: list[str | None] | None = None
) -> list[ImageEvalResult]:
    results: list[ImageEvalResult] = []
    mime_types = content_types or [None] * len(filenames)
    for filename, raw, content_type in zip(filenames, contents, mime_types):
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            results.append(ImageEvalResult(filename, False, "UNSUPPORTED_FORMAT", None, None, None))
            continue
        if content_type is not None and content_type.lower() not in ALLOWED_MIME_TYPES:
            results.append(ImageEvalResult(filename, False, "UNSUPPORTED_MIME_TYPE", None, None, None))
            continue
        if not raw:
            results.append(ImageEvalResult(filename, False, "EMPTY_FILE", None, None, None))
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


def save_image(media_root: str, subject_id: int, ext: str, raw: bytes, subject_type: str = "user") -> str:
    """Lưu ảnh enrollment đã qua validate, trả về đường dẫn tương đối (source_image_path)."""
    if subject_type not in {"user", "visitor", "request"}:
        raise ValueError("subject_type must be user, visitor or request")
    rel_dir = os.path.join("enrollment", f"{subject_type}_{subject_id}")
    abs_dir = os.path.join(media_root, rel_dir)
    os.makedirs(abs_dir, exist_ok=True)

    filename = f"{uuid.uuid4().hex}{ext}"
    abs_path = os.path.join(abs_dir, filename)
    with open(abs_path, "wb") as f:
        f.write(raw)

    return f"enrollment/{subject_type}_{subject_id}/{filename}"


def remove_saved_images(media_root: str, relative_paths: list[str]) -> None:
    """Best-effort cleanup for files written before a database transaction failed."""
    for relative_path in relative_paths:
        absolute_path = os.path.abspath(os.path.join(media_root, relative_path))
        root = os.path.abspath(media_root)
        if os.path.commonpath([root, absolute_path]) != root:
            continue
        try:
            os.remove(absolute_path)
        except FileNotFoundError:
            pass
    for directory in {os.path.dirname(os.path.join(media_root, p)) for p in relative_paths}:
        try:
            os.rmdir(directory)
        except OSError:
            pass


def copy_enrollment_image(media_root: str, source_relative_path: str, subject_id: int) -> str:
    """Copy a validated request image into the canonical user enrollment directory."""
    source = os.path.abspath(os.path.join(media_root, source_relative_path))
    root = os.path.abspath(media_root)
    if os.path.commonpath([root, source]) != root or not os.path.isfile(source):
        raise FileNotFoundError(source_relative_path)
    ext = os.path.splitext(source)[1].lower()
    with open(source, "rb") as handle:
        return save_image(media_root, subject_id, ext, handle.read(), "user")
