"""Pipeline core Giai đoạn 2: SCRFD detect + align (5 landmark) + ArcFace embed,
qua insightface (model pack buffalo_l) — xem docs/08-ExecutionPlan.md Giai đoạn 2.

insightface.app.FaceAnalysis.get() đã gộp sẵn cả 3 bước (detect SCRFD -> align bằng
norm_crop 5 điểm landmark -> embed ArcFace) nên không cần tách riêng từng bước.
"""

import logging
import os
import sys
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from app.core.config import settings

logger = logging.getLogger(__name__)

DET_SIZE = (640, 640)


def _register_cuda_dll_dirs() -> None:
    """torch bundles CUDA 12.x runtime + cuDNN 9 riêng trong site-packages/torch/lib.
    onnxruntime cần các DLL này trên search path để CUDAExecutionProvider load được
    trên Windows (autodiscovery mặc định không tìm ra)."""
    if sys.platform != "win32":
        return
    try:
        import torch

        torch_lib = os.path.join(os.path.dirname(torch.__file__), "lib")
        if os.path.isdir(torch_lib):
            os.add_dll_directory(torch_lib)
    except ImportError:
        pass


@dataclass
class FaceResult:
    bbox: tuple[float, float, float, float]
    det_score: float
    kps: np.ndarray
    embedding: np.ndarray  # 512-dim, đã L2-normalize (insightface normed_embedding)
    # Norm (độ dài) của embedding THÔ trước khi L2-normalize. Bước normalize vứt bỏ
    # đại lượng này, nhưng theo MagFace/AdaFace nó tương quan với CHẤT LƯỢNG ảnh
    # (mặt rõ/chính diện -> norm lớn; mờ/nghiêng/thiếu sáng -> norm nhỏ). Giữ lại để
    # dùng làm trọng số khi hợp nhất embedding đa frame — xem docs/08-ExecutionPlan.md
    # Giai đoạn 6B, cải tiến B1-improve.
    embedding_norm: float = 0.0


@lru_cache(maxsize=1)
def get_face_app():
    _register_cuda_dll_dirs()
    from insightface.app import FaceAnalysis

    # Chỉ cần detection (SCRFD) + recognition (ArcFace) cho pipeline điểm danh —
    # bỏ landmark_3d_68/landmark_2d_106/genderage (buffalo_l có sẵn nhưng không dùng)
    # để giảm đáng kể chi phí suy luận mỗi frame.
    app = FaceAnalysis(
        name="buffalo_l",
        root=settings.insightface_root,
        providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
        allowed_modules=["detection", "recognition"],
    )
    app.prepare(ctx_id=0, det_size=DET_SIZE)

    active_providers = app.models["detection"].session.get_providers()
    logger.info("FaceAnalysis (buffalo_l) loaded, active providers: %s", active_providers)
    return app


def detect_and_embed(frame: np.ndarray) -> list[FaceResult]:
    """frame: ảnh BGR (opencv). Trả về danh sách khuôn mặt phát hiện được, mỗi cái
    kèm embedding đã chuẩn hoá sẵn (dùng dot product = cosine similarity khi matching)."""
    app = get_face_app()
    faces = app.get(frame)
    return [
        FaceResult(
            bbox=tuple(float(v) for v in face.bbox),
            det_score=float(face.det_score),
            kps=face.kps,
            embedding=face.normed_embedding,
            embedding_norm=float(np.linalg.norm(face.embedding)),
        )
        for face in faces
    ]
