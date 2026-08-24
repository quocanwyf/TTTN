"""Thư viện dùng chung cho Giai đoạn 6B — thực nghiệm / cải tiến / phân tích hành vi.

Mục tiêu thiết kế: TÁCH ba thành phần có thể thay thế độc lập
    detector (SCRFD | YOLOv11n-face)  ->  aligner (5-landmark | bbox)  ->  embedder (ArcFace | AdaFace | FaceNet)
để mọi thí nghiệm ở 6B chỉ cần đổi ĐÚNG MỘT thành phần mỗi lần (nguyên tắc biến đối chứng
của docs/09-DinhHuongGVHD.md §4). Nhờ vậy:
  - Ablation align (B3) = giữ nguyên detector + embedder, đổi mỗi aligner.
  - Cặp 1 (B4)          = giữ nguyên embedder, đổi mỗi detector.
  - Cặp 2 (B4)          = giữ nguyên detector + aligner, đổi mỗi embedder.

Toàn bộ chỉ số dùng MACRO-average theo danh tính (xem docs/08-ExecutionPlan.md 6B-B1):
tập test LFW lệch rất nặng (10-190 ảnh/người), micro-average sẽ biến "accuracy hệ thống"
thành "accuracy trên Colin Powell".

⚠️ Bẫy tiền xử lý (models/README.md §3): mạng ArcFace ăn RGB, mạng AdaFace ăn BGR —
NGƯỢC NHAU. Mỗi embedder ở đây tự lo phần tiền xử lý của riêng nó, tuyệt đối không dùng
chung. Hàm `sanity_check_embedder()` là chốt chặn bắt buộc chạy trước mọi bảng so sánh.
"""

from __future__ import annotations

import functools
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
for _extra_path in (REPO_ROOT / "backend", REPO_ROOT / "notebooks"):
    if str(_extra_path) not in sys.path:
        sys.path.insert(0, str(_extra_path))

DATA_DIR = REPO_ROOT / "data"
EVAL_DIR = DATA_DIR / "eval"
MANIFEST_PATH = DATA_DIR / "dataset_manifest.json"

SPLIT_DIRS = {
    "enrollment": DATA_DIR / "enrollment",
    "test": DATA_DIR / "test",
    "stranger": DATA_DIR / "strangers",
}


# --------------------------------------------------------------------------------------
# Dataset
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ImageItem:
    split: str  # "enrollment" | "test" | "stranger"
    code: str  # LFW001.. (đã enroll) hoặc STR001.. (người lạ)
    path: Path

    @property
    def name(self) -> str:
        return f"{self.code}/{self.path.name}"


def load_manifest() -> dict:
    if not MANIFEST_PATH.is_file():
        raise SystemExit(f"[x] Thiếu {MANIFEST_PATH} — chạy notebooks/04_build_dataset.py trước.")
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def list_split(split: str) -> list[ImageItem]:
    """Liệt kê ảnh của một tập theo thứ tự cố định (sort theo code rồi tên file) — thứ tự
    ổn định là điều kiện để mọi lần chạy lại ra đúng cùng kết quả."""
    root = SPLIT_DIRS[split]
    if not root.is_dir():
        raise SystemExit(f"[x] Thiếu thư mục {root} — chạy notebooks/04_build_dataset.py trước.")
    items: list[ImageItem] = []
    for code_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        # Bỏ qua thư mục ảnh do hệ thống tự lưu khi enroll qua API (tên là user_id dạng số),
        # chỉ lấy các thư mục dataset (LFWxxx / STRxxx).
        if code_dir.name.isdigit():
            continue
        for img in sorted(code_dir.glob("*.jpg")):
            items.append(ImageItem(split=split, code=code_dir.name, path=img))
    return items


def gallery_codes() -> list[str]:
    return sorted(load_manifest()["enrollment"].keys())


def code_to_fullname() -> dict[str, str]:
    manifest = load_manifest()
    return {code: info["full_name"] for code, info in manifest["enrollment"].items()}


# --------------------------------------------------------------------------------------
# Detector
# --------------------------------------------------------------------------------------


@dataclass
class Detection:
    bbox: np.ndarray  # (4,) x1,y1,x2,y2
    score: float
    kps: np.ndarray | None  # (5,2) hoặc None nếu detector không có nhánh landmark

    @property
    def area(self) -> float:
        return float(max(0.0, self.bbox[2] - self.bbox[0]) * max(0.0, self.bbox[3] - self.bbox[1]))


class ScrfdDetector:
    """SCRFD det_10g qua insightface — baseline. CÓ nhánh 5 landmark."""

    name = "scrfd"
    has_landmark = True

    def __init__(self, det_size: tuple[int, int] = (640, 640)) -> None:
        from app.services.face_pipeline import _register_cuda_dll_dirs

        _register_cuda_dll_dirs()
        from insightface.model_zoo import get_model

        root = Path.home() / ".insightface" / "models" / "buffalo_l"
        self.model = get_model(str(root / "det_10g.onnx"), providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
        self.model.prepare(ctx_id=0, input_size=det_size)

    def detect(self, bgr: np.ndarray) -> list[Detection]:
        bboxes, kpss = self.model.detect(bgr, max_num=0, metric="default")
        out = []
        for i in range(bboxes.shape[0]):
            out.append(
                Detection(
                    bbox=bboxes[i, :4].astype(np.float32),
                    score=float(bboxes[i, 4]),
                    kps=None if kpss is None else kpss[i].astype(np.float32),
                )
            )
        return out


class YoloFaceDetector:
    """YOLOv11n-face (Ultralytics) — đối chứng detect. KHÔNG có landmark (models/README.md §2.2)
    nên bắt buộc phải align bằng bbox; chênh lệch đo được vì thế bao gồm cả phần mất mát do align."""

    name = "yolov11n-face"
    has_landmark = False

    def __init__(self, weights: Path | None = None, imgsz: int = 640, conf: float = 0.25) -> None:
        from ultralytics import YOLO

        self.imgsz = imgsz
        self.conf = conf
        self.model = YOLO(str(weights or REPO_ROOT / "models" / "detection" / "yolov11n-face.pt"))

    def detect(self, bgr: np.ndarray) -> list[Detection]:
        results = self.model.predict(bgr, imgsz=self.imgsz, conf=self.conf, verbose=False)
        out = []
        for box in results[0].boxes:
            xyxy = box.xyxy[0].cpu().numpy().astype(np.float32)
            out.append(Detection(bbox=xyxy, score=float(box.conf[0]), kps=None))
        return out


def pick_largest(dets: list[Detection]) -> Detection | None:
    """Ảnh LFW có thể lọt mặt người phía sau — luôn lấy mặt LỚN NHẤT làm chủ thể, đúng như
    quy ước ngầm của dataset (ảnh được canh giữa quanh người chính)."""
    return max(dets, key=lambda d: d.area) if dets else None


# --------------------------------------------------------------------------------------
# Aligner
# --------------------------------------------------------------------------------------


def align_landmark(bgr: np.ndarray, det: Detection, size: int = 112) -> np.ndarray:
    """Similarity transform 5 điểm về template ArcFace chuẩn (insightface.norm_crop)."""
    from insightface.utils import face_align

    assert det.kps is not None, "aligner 'landmark' cần detector có nhánh landmark"
    return face_align.norm_crop(bgr, landmark=det.kps, image_size=size)


def align_bbox(bgr: np.ndarray, det: Detection, size: int = 112, margin: float = 0.20) -> np.ndarray:
    """Align 'nghèo': mở rộng bbox thành hình vuông + biên `margin`, crop rồi resize.
    KHÔNG xoay được mặt nghiêng vì không có landmark — đây chính là thứ ta muốn lượng hoá
    (đóng góp của nhánh landmark SCRFD, và bất lợi của YOLOv11n-face)."""
    h, w = bgr.shape[:2]
    x1, y1, x2, y2 = det.bbox
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    half = max(x2 - x1, y2 - y1) * (1.0 + margin) / 2.0
    sx1, sy1 = int(round(cx - half)), int(round(cy - half))
    sx2, sy2 = int(round(cx + half)), int(round(cy + half))

    # Pad phản chiếu khi bbox tràn khỏi ảnh để không bóp méo tỉ lệ khuôn mặt.
    pad_l, pad_t = max(0, -sx1), max(0, -sy1)
    pad_r, pad_b = max(0, sx2 - w), max(0, sy2 - h)
    if pad_l or pad_t or pad_r or pad_b:
        bgr = cv2.copyMakeBorder(bgr, pad_t, pad_b, pad_l, pad_r, cv2.BORDER_REFLECT_101)
        sx1, sx2, sy1, sy2 = sx1 + pad_l, sx2 + pad_l, sy1 + pad_t, sy2 + pad_t
    crop = bgr[sy1:sy2, sx1:sx2]
    if crop.size == 0:
        return np.zeros((size, size, 3), dtype=np.uint8)
    return cv2.resize(crop, (size, size), interpolation=cv2.INTER_LINEAR)


ALIGNERS = {"landmark": align_landmark, "bbox": align_bbox}


# --------------------------------------------------------------------------------------
# Embedder
# --------------------------------------------------------------------------------------


class ArcFaceEmbedder:
    """ArcFace w600k_r50 (ONNX, buffalo_l) — BASELINE.

    Tiền xử lý do chính `ArcFaceONNX.get_feat()` lo: nhận ảnh BGR 112x112 rồi
    `blobFromImages(..., swapRB=True)` -> MẠNG ăn RGB, chuẩn hoá (x-127.5)/127.5.
    """

    name = "arcface_r50_w600k"
    dim = 512
    input_is_bgr = True  # API nhận BGR (mạng tự đảo sang RGB bên trong)

    def __init__(self) -> None:
        from app.services.face_pipeline import _register_cuda_dll_dirs

        _register_cuda_dll_dirs()
        from insightface.model_zoo import get_model

        root = Path.home() / ".insightface" / "models" / "buffalo_l"
        self.model = get_model(str(root / "w600k_r50.onnx"), providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
        self.model.prepare(ctx_id=0)

    def embed(self, aligned_bgr: list[np.ndarray]) -> np.ndarray:
        """Trả embedding THÔ (chưa L2-normalize) — norm của nó là tín hiệu chất lượng
        mà cải tiến B1 cần (docs/09 §3.B)."""
        return np.asarray(self.model.get_feat(list(aligned_bgr)), dtype=np.float32)


class AdaFaceEmbedder:
    """AdaFace IR-50 / MS1MV2 (CVPR 2022) — đối chứng MỚI HƠN ArcFace.

    ⚠️ Mạng này ăn BGR (ngược ArcFace), chuẩn hoá (x/255 - 0.5)/0.5. Xem models/README.md §3.
    """

    name = "adaface_ir50_ms1mv2"
    dim = 512
    input_is_bgr = True

    def __init__(self, ckpt: Path | None = None, device: str | None = None) -> None:
        import torch

        from adaface_net import DEFAULT_CKPT, build_and_load

        self.torch = torch
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = build_and_load(ckpt or DEFAULT_CKPT).to(self.device)

    def embed(self, aligned_bgr: list[np.ndarray]) -> np.ndarray:
        torch = self.torch
        batch = np.stack([img.astype(np.float32) for img in aligned_bgr])  # BGR, giữ nguyên
        batch = (batch / 255.0 - 0.5) / 0.5
        tensor = torch.from_numpy(batch.transpose(0, 3, 1, 2)).float().to(self.device)
        with torch.no_grad():
            feat, _norm = self.model(tensor)
        return feat.cpu().numpy().astype(np.float32)


class FaceNetEmbedder:
    """FaceNet InceptionResnetV1 / VGGFace2 (2015, triplet loss) — mốc CŨ HƠN trong trục
    tiến hoá hàm loss. Mạng ăn RGB 160x160, chuẩn hoá (x-127.5)/128."""

    name = "facenet_vggface2"
    dim = 512
    input_is_bgr = True

    def __init__(self, device: str | None = None) -> None:
        import torch
        from facenet_pytorch import InceptionResnetV1

        self.torch = torch
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = InceptionResnetV1(pretrained="vggface2").eval().to(self.device)

    def embed(self, aligned_bgr: list[np.ndarray]) -> np.ndarray:
        torch = self.torch
        imgs = [cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), (160, 160)) for img in aligned_bgr]
        batch = (np.stack(imgs).astype(np.float32) - 127.5) / 128.0
        tensor = torch.from_numpy(batch.transpose(0, 3, 1, 2)).float().to(self.device)
        with torch.no_grad():
            feat = self.model(tensor)
        return feat.cpu().numpy().astype(np.float32)


class StudentEmbedder:
    """Biến thể chưng cất Giai đoạn 6D (E0-E5, `notebooks/arch_variants.py` + `14_distill.py`).

    Cùng quy ước tiền xử lý với `AdaFaceEmbedder` (teacher) — BGR, (x/255-0.5)/0.5 — vì
    student được chưng cất TRỰC TIẾP từ AdaFace IR-50, không đổi tiền xử lý là biến độc lập.
    """

    dim = 512
    input_is_bgr = True

    def __init__(self, variant: str, device: str | None = None) -> None:
        import torch

        from arch_variants import VARIANTS, build_student

        ckpt_path = REPO_ROOT / "models" / "distilled" / f"{variant}.pt"
        if not ckpt_path.is_file():
            raise SystemExit(
                f"[x] Thiếu {ckpt_path} — chạy `notebooks/14_distill.py --variant {variant}` trước (Giai đoạn 6D)."
            )
        self.torch = torch
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        model = build_student(VARIANTS[variant])
        model.load_state_dict(torch.load(ckpt_path, map_location=self.device))
        self.model = model.to(self.device).eval()
        self.variant = variant
        self.name = f"distilled_{variant.lower()}"

    def embed(self, aligned_bgr: list[np.ndarray]) -> np.ndarray:
        torch = self.torch
        batch = np.stack([img.astype(np.float32) for img in aligned_bgr])
        batch = (batch / 255.0 - 0.5) / 0.5
        tensor = torch.from_numpy(batch.transpose(0, 3, 1, 2)).float().to(self.device)
        with torch.no_grad():
            feat, _norm = self.model(tensor)
        return feat.cpu().numpy().astype(np.float32)


EMBEDDERS = {
    "arcface": ArcFaceEmbedder,
    "adaface": AdaFaceEmbedder,
    "facenet": FaceNetEmbedder,
}
# Đăng ký student_e0..student_e5 -> 02_evaluate.py --embedder student_e0 dùng được ngay,
# không cần sửa CLI. functools.partial thoả mãn EMBEDDERS[name]() (gọi không tham số).
for _variant_name in ("E0", "E1", "E2", "E3", "E4", "E5", "E0_aug", "E6", "E7", "E8", "E7b", "E0_aug_ext"):
    EMBEDDERS[f"student_{_variant_name.lower()}"] = functools.partial(StudentEmbedder, variant=_variant_name)


# --------------------------------------------------------------------------------------
# Tiện ích vector
# --------------------------------------------------------------------------------------


def l2_normalize(mat: np.ndarray) -> np.ndarray:
    mat = np.atleast_2d(np.asarray(mat, dtype=np.float32))
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return mat / norms


def sanity_check_embedder(embedder, detector, aligner_name: str = "landmark", per_identity: int = 3) -> dict:
    """CHỐT CHẶN BẮT BUỘC trước mọi bảng so sánh (models/README.md §3, cuối mục).

    Lấy vài ảnh enrollment, tính similarity trung bình của cặp CÙNG người và cặp KHÁC người.
    Nếu cách biệt thấp bất thường (< 0.30) thì gần như chắc chắn lỗi TIỀN XỬ LÝ (sai thứ tự
    kênh RGB/BGR, sai template align), KHÔNG phải model kém — dừng lại sửa trước khi đo.
    """
    aligner = ALIGNERS[aligner_name]
    codes = gallery_codes()
    vecs_by_code: dict[str, np.ndarray] = {}
    for code in codes:
        paths = sorted((SPLIT_DIRS["enrollment"] / code).glob("*.jpg"))[:per_identity]
        aligned = []
        for path in paths:
            img = cv2.imread(str(path))
            det = pick_largest(detector.detect(img))
            if det is None:
                continue
            aligned.append(aligner(img, det))
        if len(aligned) >= 2:
            vecs_by_code[code] = l2_normalize(embedder.embed(aligned))

    intra, inter = [], []
    all_codes = list(vecs_by_code)
    for i, code in enumerate(all_codes):
        vecs = vecs_by_code[code]
        for a in range(len(vecs)):
            for b in range(a + 1, len(vecs)):
                intra.append(float(vecs[a] @ vecs[b]))
        for other in all_codes[i + 1 :]:
            inter.append(float(vecs[0] @ vecs_by_code[other][0]))

    result = {
        "embedder": embedder.name,
        "detector": detector.name,
        "aligner": aligner_name,
        "intra_mean": float(np.mean(intra)),
        "inter_mean": float(np.mean(inter)),
        "gap": float(np.mean(intra) - np.mean(inter)),
        "n_intra": len(intra),
        "n_inter": len(inter),
    }
    result["suspect_preprocessing"] = result["gap"] < 0.30
    return result


# --------------------------------------------------------------------------------------
# Chỉ số — LUÔN macro-average theo danh tính
# --------------------------------------------------------------------------------------


@dataclass
class IdentityMetrics:
    code: str
    n: int
    tp: int
    fn_reject: int  # đúng người nhưng bị từ chối (similarity < threshold) -> FRR
    fn_misid: int  # NHẬN SAI SANG NGƯỜI KHÁC — tách riêng vì hệ quả nghiệp vụ khác hẳn
    fp: int  # người khác/người lạ bị nhận thành người này

    @property
    def recall(self) -> float:
        return self.tp / self.n if self.n else 0.0

    @property
    def precision(self) -> float:
        denom = self.tp + self.fp
        return self.tp / denom if denom else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) else 0.0


@dataclass
class EvalResult:
    threshold: float
    per_identity: list[IdentityMetrics]
    macro_precision: float
    macro_recall: float
    macro_f1: float
    std_f1: float
    macro_far: float  # người lạ bị nhận nhầm thành ai đó (macro theo danh tính lạ)
    macro_frr: float  # người đã enroll bị từ chối (macro)
    misid_rate: float  # nhận sai danh tính A->B (macro)
    micro_accuracy: float  # chỉ để đối chiếu, KHÔNG dùng làm số chính
    extra: dict = field(default_factory=dict)

    def as_row(self) -> dict:
        return {
            "threshold": round(self.threshold, 4),
            "macro_precision": round(self.macro_precision, 4),
            "macro_recall": round(self.macro_recall, 4),
            "macro_f1": round(self.macro_f1, 4),
            "std_f1": round(self.std_f1, 4),
            "macro_far": round(self.macro_far, 4),
            "macro_frr": round(self.macro_frr, 4),
            "misid_rate": round(self.misid_rate, 4),
            "micro_accuracy": round(self.micro_accuracy, 4),
        }


def evaluate_scores(
    scores: np.ndarray,
    probe_codes: list[str],
    probe_splits: list[str],
    codes: list[str],
    threshold: float,
) -> EvalResult:
    """scores: (n_probe, n_gallery) similarity đã gộp về mức DANH TÍNH (max theo ảnh enroll).

    Quy tắc quyết định đúng như hệ thống thật (`services/matching.py`): lấy danh tính có
    similarity cao nhất; nếu điểm đó < threshold thì trả Unknown.
    """
    best_idx = np.argmax(scores, axis=1)
    best_sim = scores[np.arange(scores.shape[0]), best_idx]
    predicted = [codes[i] if s >= threshold else None for i, s in zip(best_idx, best_sim)]
    return evaluate_predictions(predicted, probe_codes, probe_splits, codes, threshold)


def evaluate_predictions(
    predicted: list[str | None],
    probe_codes: list[str],
    probe_splits: list[str],
    codes: list[str],
    threshold: float = float("nan"),
) -> EvalResult:
    """Tính chỉ số từ QUYẾT ĐỊNH đã có sẵn (mỗi probe: mã danh tính hoặc None = Unknown).

    Tách khỏi `evaluate_scores` để các cải tiến có luật quyết định riêng — ví dụ B2 dùng
    thêm điều kiện z-score theo cohort — vẫn dùng chung đúng một bộ công thức chỉ số,
    không ai được tự tính kiểu khác rồi so với nhau (đó là cách bảng ablation mất giá trị).
    """
    per_identity: list[IdentityMetrics] = []
    for code in codes:
        rows = [i for i, (c, s) in enumerate(zip(probe_codes, probe_splits)) if s == "test" and c == code]
        tp = sum(1 for i in rows if predicted[i] == code)
        fn_reject = sum(1 for i in rows if predicted[i] is None)
        fn_misid = sum(1 for i in rows if predicted[i] is not None and predicted[i] != code)
        fp = sum(1 for i, c in enumerate(probe_codes) if predicted[i] == code and not (probe_splits[i] == "test" and c == code))
        per_identity.append(IdentityMetrics(code, len(rows), tp, fn_reject, fn_misid, fp))

    f1s = np.array([m.f1 for m in per_identity], dtype=np.float64)
    recalls = np.array([m.recall for m in per_identity], dtype=np.float64)

    # FAR: macro theo TỪNG danh tính lạ (mỗi người lạ 1-3 ảnh, không được gộp chung)
    stranger_codes = sorted({c for c, s in zip(probe_codes, probe_splits) if s == "stranger"})
    far_per_code = []
    for code in stranger_codes:
        rows = [i for i, (c, s) in enumerate(zip(probe_codes, probe_splits)) if s == "stranger" and c == code]
        far_per_code.append(sum(1 for i in rows if predicted[i] is not None) / len(rows))

    misid_per_code = [m.fn_misid / m.n if m.n else 0.0 for m in per_identity]
    test_rows = [i for i, s in enumerate(probe_splits) if s == "test"]
    micro_correct = sum(1 for i in test_rows if predicted[i] == probe_codes[i])
    micro_correct += sum(1 for i, s in enumerate(probe_splits) if s == "stranger" and predicted[i] is None)
    micro_total = len(test_rows) + sum(1 for s in probe_splits if s == "stranger")

    return EvalResult(
        threshold=threshold,
        per_identity=per_identity,
        macro_precision=float(np.mean([m.precision for m in per_identity])),
        macro_recall=float(np.mean(recalls)),
        macro_f1=float(np.mean(f1s)),
        std_f1=float(np.std(f1s)),
        macro_far=float(np.mean(far_per_code)) if far_per_code else 0.0,
        macro_frr=float(np.mean([m.fn_reject / m.n if m.n else 0.0 for m in per_identity])),
        misid_rate=float(np.mean(misid_per_code)),
        micro_accuracy=micro_correct / micro_total if micro_total else 0.0,
    )


def genuine_impostor(
    scores: np.ndarray,
    probe_codes: list[str],
    probe_splits: list[str],
    codes: list[str],
    detected: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Tách điểm theo kiểu VERIFICATION (độc lập ngưỡng):
      - genuine : điểm của ảnh probe với ĐÚNG danh tính của nó
      - impostor: điểm với các danh tính KHÁC + toàn bộ điểm của người lạ

    Ảnh DETECT TRƯỢT bị loại khỏi phần này (điểm -1 giả không phải similarity thật, đưa vào
    sẽ bóp méo phân bố). Chúng vẫn được tính đầy đủ ở nhóm chỉ số nhận dạng
    (`evaluate_scores`) dưới dạng "bị từ chối" — hai nhóm chỉ số trả lời hai câu hỏi khác nhau:
    "embedding phân biệt tốt đến đâu" và "cả hệ thống làm đúng bao nhiêu phần".
    """
    idx = {c: i for i, c in enumerate(codes)}
    genuine, impostor = [], []
    for row, (code, split) in enumerate(zip(probe_codes, probe_splits)):
        if detected is not None and not detected[row]:
            continue
        if split == "test" and code in idx:
            j = idx[code]
            genuine.append(float(scores[row, j]))
            impostor.extend(np.delete(scores[row], j).tolist())
        else:
            impostor.extend(scores[row].tolist())
    return np.asarray(genuine, dtype=np.float64), np.asarray(impostor, dtype=np.float64)


def roc_auc(genuine: np.ndarray, impostor: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """ROC + AUC theo kiểu verification (ĐỘC LẬP threshold). Trả (fpr, tpr, auc).
    AUC tính bằng Mann-Whitney U (tương đương diện tích dưới ROC, không cần lấy mẫu ngưỡng)."""
    thresholds = np.unique(np.concatenate([genuine, impostor]))
    thresholds = np.concatenate([[-1.0], thresholds, [1.0001]])
    tpr = np.array([(genuine >= t).mean() for t in thresholds])
    fpr = np.array([(impostor >= t).mean() for t in thresholds])
    order = np.argsort(fpr)
    fpr_sorted, tpr_sorted = fpr[order], tpr[order]

    all_scores = np.concatenate([genuine, impostor])
    ranks = all_scores.argsort().argsort().astype(np.float64) + 1
    # Xử lý hạng đồng điểm (nhiều similarity trùng nhau) bằng hạng trung bình
    order2 = np.argsort(all_scores, kind="mergesort")
    sorted_scores = all_scores[order2]
    i = 0
    while i < len(sorted_scores):
        j = i
        while j + 1 < len(sorted_scores) and sorted_scores[j + 1] == sorted_scores[i]:
            j += 1
        if j > i:
            ranks[order2[i : j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    n1, n2 = len(genuine), len(impostor)
    auc = (ranks[:n1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n2)
    return fpr_sorted, tpr_sorted, float(auc)


def ensure_eval_dir() -> Path:
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    return EVAL_DIR
