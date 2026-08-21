"""Matching max-similarity per user trên embedding cache in-memory — Giai đoạn 2,
mở rộng ở Giai đoạn 6B với hai cải tiến của nhóm (docs/09-DinhHuongGVHD.md §3.B).

Quyết định đã chốt (docs/01-Requirement.md): so khớp bằng similarity CAO NHẤT trong
các ảnh enrollment của từng user (không dùng embedding trung bình), rồi chọn user có
similarity cao nhất toàn cục. Threshold đọc từ SystemConfig.matching_threshold (đã tinh
chỉnh bằng ROC/F1 trên tập LFW ở Giai đoạn 6B — notebooks/06_threshold_metrics.py).

--- CẢI TIẾN B1: hợp nhất embedding đa frame theo chất lượng (`fuse_embeddings`) ---
Guard n-frame cũ đếm 3 frame liên tiếp cùng danh tính rồi DÙNG EMBEDDING FRAME CUỐI —
tức 2 frame trước chỉ dùng để "bỏ phiếu" rồi vứt bỏ vector. Thay bằng trung bình có trọng
số chất lượng. Cơ sở kiến trúc: ArcFace (và MagFace/AdaFace sau này) train trên siêu cầu
đơn vị, nên HƯỚNG của vector mang danh tính, còn ĐỘ DÀI vector thô tương quan với chất
lượng ảnh — mà bước L2-normalize của insightface lại vứt đúng đại lượng đó đi (đã đo
thực tế ở Giai đoạn 6A: norm 21.0 - 25.9 đi cùng chiều det_score). Trọng số dùng ở đây là
`det_score × norm`: nhân thêm độ tin cậy của SCRFD để loại frame mà detector cũng thấy mơ hồ.

--- CẢI TIẾN B2: chuẩn hoá điểm theo cohort (`cohort_normalize`) ---
Một ngưỡng chung cho mọi người là điểm yếu: người có gallery đa dạng thì mọi điểm đều cao
hơn. Kỹ thuật kinh điển trong speaker verification: quy điểm về đơn vị "lệch bao nhiêu độ
lệch chuẩn so với các danh tính KHÁC" (T-norm). Điểm sau chuẩn hoá so sánh được giữa các
user, và ngưỡng không còn phụ thuộc thang điểm tuyệt đối của từng người.
"""

from dataclasses import dataclass

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.face_embedding import FaceEmbedding
from app.models.system_config import SystemConfig

DEFAULT_THRESHOLD = 0.55
# Độ "nhọn" của trọng số chất lượng trong B1. p = 0 -> trung bình đều; p càng lớn frame tốt
# càng lấn át; p -> ∞ tương đương "chỉ lấy frame tốt nhất".
# Giá trị 4.0 chọn bằng thực nghiệm (notebooks/07_ablation.py --power-sweep, tập LFW suy giảm
# `mixed_hard`): p = 4 cho F1 macro cao nhất (0.9953 so với 0.9882 ở p ≤ 2) VÀ ca xấu nhất
# tốt nhất (similarity cùng người thấp nhất 0.2534 so với 0.2181 khi gộp đều). Tăng tiếp lên
# p = 8, 16 thì tụt lại — quá nhọn thì phép gộp thoái hoá thành "chỉ lấy 1 frame", mất đúng
# cái lợi giảm phương sai mà B1 nhắm tới.
QUALITY_POWER = 4.0
# B2 bật/tắt qua SystemConfig để có thể chạy A/B ngay trên hệ thống thật mà không sửa code.
DEFAULT_COHORT_NORM_ENABLED = False
DEFAULT_COHORT_Z_THRESHOLD = 3.0
MIN_COHORT_SIZE = 5  # dưới ngưỡng này, std của cohort quá nhiễu -> không chuẩn hoá


@dataclass
class MatchResult:
    subject_type: str  # "user" | "visitor"
    subject_id: int
    similarity: float
    # Điểm sau chuẩn hoá cohort (B2). None khi cohort quá nhỏ hoặc B2 đang tắt.
    cohort_z: float | None = None


def _normalize(vec: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(vec)
    return vec / norm if norm > 0 else vec


def quality_weights(qualities: list[float], power: float = QUALITY_POWER) -> list[float]:
    """Chuyển tín hiệu chất lượng thô (`det_score × norm`) thành trọng số dùng cho B1.

    Hai việc, theo đúng thứ tự:
    1. CHIA CHO GIÁ TRỊ LỚN NHẤT trong chuỗi — chỉ TỈ LỆ giữa các frame mới có nghĩa, còn
       thang tuyệt đối thì không. Bước này cũng chặn tràn số: norm embedding thô cỡ ~20, nên
       nâng thẳng lên luỹ thừa lớn sẽ vượt dải float32 (đã gặp thật khi quét p = 16: trọng số
       thành inf -> vector hợp nhất thành NaN -> AUC tụt về 0.497, tức mất sạch khả năng phân biệt).
    2. Nâng luỹ thừa `power` để giãn khoảng cách giữa frame tốt và frame xấu.
    """
    q = np.clip(np.asarray(qualities, dtype=np.float64), 0.0, None)
    if q.size == 0:
        return []
    peak = float(q.max())
    if peak <= 0.0:
        return [1.0] * q.size
    return np.power(q / peak, float(power)).tolist()


def fuse_embeddings(embeddings: list[np.ndarray], weights: list[float] | None = None) -> np.ndarray:
    """CẢI TIẾN B1 — gộp nhiều embedding (đã L2-normalize) thành MỘT vector đại diện.

    `weights` là tín hiệu chất lượng của từng frame (`det_score × norm embedding thô`).
    Bỏ trống -> trung bình cộng đều, dùng làm nhóm ĐỐI CHỨNG trong bảng ablation để tách
    bạch phần lợi do "gộp nhiều frame" với phần lợi do "gộp CÓ TRỌNG SỐ chất lượng".

    Trả về vector đã L2-normalize (để dot product vẫn là cosine similarity).
    """
    if not embeddings:
        raise ValueError("fuse_embeddings cần ít nhất 1 embedding")
    mat = np.stack([np.asarray(e, dtype=np.float32) for e in embeddings])
    if weights is None:
        w = np.ones(len(mat), dtype=np.float32)
    else:
        w = np.asarray(weights, dtype=np.float32)
        if w.shape[0] != mat.shape[0]:
            raise ValueError("số trọng số phải bằng số embedding")
        w = np.clip(np.nan_to_num(w, nan=0.0, posinf=0.0, neginf=0.0), 0.0, None)
        if not np.any(w > 0):  # mọi trọng số = 0 -> thoái lui về trung bình đều
            w = np.ones(len(mat), dtype=np.float32)
    return _normalize((mat * w[:, None]).sum(axis=0))


def cohort_normalize(scores: dict[int, float]) -> dict[int, float]:
    """CẢI TIẾN B2 — T-norm: với MỖI danh tính, quy điểm về số độ lệch chuẩn so với phân
    bố điểm của CÁC DANH TÍNH CÒN LẠI trên cùng khuôn mặt đang xét.

    Chuẩn hoá theo cohort của chính lần so khớp này (không cần thống kê dựng sẵn), nên tự
    thích ứng theo điều kiện chụp: frame thiếu sáng làm TẤT CẢ điểm tụt, mean cohort tụt
    theo, nên điểm chuẩn hoá gần như không đổi — đây chính là chỗ nó hơn ngưỡng tuyệt đối.
    """
    if len(scores) < MIN_COHORT_SIZE:
        return {}
    user_ids = list(scores)
    values = np.array([scores[u] for u in user_ids], dtype=np.float64)
    out: dict[int, float] = {}
    for i, user_id in enumerate(user_ids):
        cohort = np.delete(values, i)
        std = float(cohort.std(ddof=1))
        if std <= 1e-6:
            return {}
        out[user_id] = float((values[i] - cohort.mean()) / std)
    return out


class EmbeddingCache:
    """Cache embedding active theo subject. Reload lại mỗi khi enrollment/soft-delete
    (Giai đoạn 3) — xem docs/08-ExecutionPlan.md."""

    def __init__(self) -> None:
        self._by_subject: dict[str, list[np.ndarray]] = {}
        self.threshold: float = DEFAULT_THRESHOLD
        self.cohort_norm_enabled: bool = DEFAULT_COHORT_NORM_ENABLED
        self.cohort_z_threshold: float = DEFAULT_COHORT_Z_THRESHOLD

    def reload(self, db: Session) -> None:
        self._by_subject.clear()
        rows = db.scalars(select(FaceEmbedding).where(FaceEmbedding.is_active.is_(True))).all()
        for row in rows:
            vec = _normalize(np.asarray(row.embedding_vector, dtype=np.float32))
            key = f"user_{row.user_id}" if row.user_id else f"visitor_{row.visitor_id}"
            self._by_subject.setdefault(key, []).append(vec)

        config = db.get(SystemConfig, "matching_threshold")
        if config is not None:
            self.threshold = float(config.config_value)
        cohort_cfg = db.get(SystemConfig, "cohort_norm_enabled")
        if cohort_cfg is not None:
            self.cohort_norm_enabled = str(cohort_cfg.config_value).strip().lower() in {"1", "true", "yes", "on"}
        z_cfg = db.get(SystemConfig, "cohort_z_threshold")
        if z_cfg is not None:
            self.cohort_z_threshold = float(z_cfg.config_value)

    def add(self, user_id: int | None, visitor_id: int | None, embedding: np.ndarray) -> None:
        key = f"user_{user_id}" if user_id else f"visitor_{visitor_id}"
        self._by_subject.setdefault(key, []).append(_normalize(embedding))

    def is_empty(self) -> bool:
        return not self._by_subject

    def score_all(self, embedding: np.ndarray) -> dict[str, float]:
        """Điểm THÔ của khuôn mặt này với TỪNG subject (max theo ảnh enrollment của subject đó).
        Tách riêng khỏi match() để B2 và các script đo dùng lại được chính hàm này."""
        return {
            subject_key: max(float(np.dot(embedding, v)) for v in vectors)
            for subject_key, vectors in self._by_subject.items()
        }

    def rank_candidates(self, embedding: np.ndarray) -> list[MatchResult]:
        """Trả các candidate vượt ngưỡng theo thứ tự tốt nhất.

        Matching chỉ trả lời "khuôn mặt giống ai"; quyền truy cập được quyết định ở
        service authorization. Việc giữ toàn bộ candidate giúp một subject không đủ
        điều kiện (ví dụ visitor hết hạn) không che subject hợp lệ đứng kế tiếp.
        """
        scores = self.score_all(embedding)
        if not scores:
            return []
        z_scores = cohort_normalize(scores) if self.cohort_norm_enabled else {}
        candidates: list[MatchResult] = []
        for subject_key, similarity in scores.items():
            cohort_z = z_scores.get(subject_key)
            if similarity < self.threshold:
                continue
            if cohort_z is not None and cohort_z < self.cohort_z_threshold:
                continue
            subject_type, subject_id = subject_key.split("_", 1)
            candidates.append(
                MatchResult(subject_type, int(subject_id), similarity, cohort_z)
            )
        return sorted(candidates, key=lambda item: item.similarity, reverse=True)

    def match(self, embedding: np.ndarray) -> MatchResult | None:
        candidates = self.rank_candidates(embedding)
        return candidates[0] if candidates else None


embedding_cache = EmbeddingCache()
