"""Matching max-similarity per user trên embedding cache in-memory — Giai đoạn 2.

Quyết định đã chốt (docs/01-Requirement.md): so khớp bằng similarity CAO NHẤT trong
các ảnh enrollment của từng user (không dùng embedding trung bình), rồi chọn user có
similarity cao nhất toàn cục. Threshold đọc từ SystemConfig.matching_threshold (sẽ
được tinh chỉnh qua ROC/F1 trên test set ở Giai đoạn 6).
"""

from dataclasses import dataclass

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.face_embedding import FaceEmbedding
from app.models.system_config import SystemConfig

DEFAULT_THRESHOLD = 0.55


@dataclass
class MatchResult:
    user_id: int
    similarity: float


def _normalize(vec: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(vec)
    return vec / norm if norm > 0 else vec


class EmbeddingCache:
    """Cache embedding active theo user_id. Reload lại mỗi khi enrollment/soft-delete
    (Giai đoạn 3) — xem docs/08-ExecutionPlan.md."""

    def __init__(self) -> None:
        self._by_user: dict[int, list[np.ndarray]] = {}
        self.threshold: float = DEFAULT_THRESHOLD

    def reload(self, db: Session) -> None:
        self._by_user.clear()
        rows = db.scalars(select(FaceEmbedding).where(FaceEmbedding.is_active.is_(True))).all()
        for row in rows:
            vec = _normalize(np.asarray(row.embedding_vector, dtype=np.float32))
            self._by_user.setdefault(row.user_id, []).append(vec)

        config = db.get(SystemConfig, "matching_threshold")
        if config is not None:
            self.threshold = float(config.config_value)

    def add(self, user_id: int, embedding: np.ndarray) -> None:
        self._by_user.setdefault(user_id, []).append(_normalize(embedding))

    def is_empty(self) -> bool:
        return not self._by_user

    def match(self, embedding: np.ndarray) -> MatchResult | None:
        best_user_id: int | None = None
        best_similarity = -1.0
        for user_id, vectors in self._by_user.items():
            user_best = max(float(np.dot(embedding, v)) for v in vectors)
            if user_best > best_similarity:
                best_similarity = user_best
                best_user_id = user_id

        if best_user_id is None or best_similarity < self.threshold:
            return None
        return MatchResult(user_id=best_user_id, similarity=best_similarity)


embedding_cache = EmbeddingCache()
