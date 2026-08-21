"""E7-D1 — fusion (E7b) hội tụ tốt nhưng không robust hơn E0: đầu fusion BỎ QUA nhánh nông,
hay dùng đủ cả 3 nhánh mà CẢ 3 đều bị suy giảm như nhau?

NGHỊCH LÝ ĐANG ĐIỀU TRA: E7b (12 epoch, hội tụ đầy đủ — macro-FAR ảnh sạch 0.34->0.0, F1 clean
0.92->0.96) vẫn có F1 mixed_hard gần như đứng yên so với E7 3-epoch (0.3166->0.3208), thấp hơn
NHIỀU so với E0 (0.6900) dù E7 có thêm quyền truy cập đặc trưng tầng nông (stage2/stage3) mà
mọi head khác không có. `docs/15` §14 kết luận "có quyền truy cập không tự động nghĩa là dùng
bền vững được nó" nhưng chưa chẩn đoán TẠI SAO.

Hai giả thuyết cạnh tranh + ngưỡng phán định đã đăng ký TRƯỚC ở
`data/eval/preregistered_predictions.md` (phụ lục E7-D1):
  H_ignore             — tỉ trọng đóng góp stage4 >= 70% (đầu fusion bỏ qua nhánh nông)
  H_equally_corrupted  — |cos_stage2 - cos_stage4| < 0.05 VÀ |cos_stage3 - cos_stage4| < 0.05
                          (cả 3 nhánh đều bị suy giảm như nhau -- mở rộng phát hiện D2)

CÁCH ĐO: với đúng 804 ảnh test LFW (protocol giống D2/E6-D1: dùng chung 1 phép align lấy từ
ảnh sạch, degrade-trước-detect cho bản mixed_hard), hook 3 nhánh của FusionHead (đặc trưng sau
BN2d riêng + GAP, TRƯỚC concat/dropout/fc) trên bản sạch VÀ bản mixed_hard của CÙNG ảnh.
  - Đo 1 (tỉ trọng đóng góp): term_i = W_i @ x_i (cắt cột fc.weight ứng nhánh i, ảnh sạch),
    tỉ trọng = mean(||term_i||) / sum_j mean(||term_j||).
  - Đo 2 (độ bền từng nhánh): cos(x_i_sạch, x_i_suy_giảm) trung bình theo từng nhánh.

Đầu ra:
  data/eval/e7_fusion_contrib_diag.json
  data/eval/figures/e7_fusion_contrib_diag.png

Chạy: conda run -n tttn python notebooks/18_diag_e7_fusion_contrib.py
"""

from __future__ import annotations

import json
from datetime import datetime

import cv2
import numpy as np
import torch

from arch_variants import FUSION_TAP_CHANNELS, VARIANTS, build_student
from degradations import apply_ops, resolve, stable_seed
from eval_common import EVAL_DIR, REPO_ROOT, ScrfdDetector, align_landmark, ensure_eval_dir, list_split, pick_largest

FIG_DIR = EVAL_DIR / "figures"
CKPT_PATH = REPO_ROOT / "models" / "distilled" / "E7b.pt"
BRANCH_NAMES = ["stage2", "stage3", "stage4"]


def build_aligned_pairs(detector: ScrfdDetector) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Trả (clean_crops, hard_crops, names) — chỉ giữ ảnh mà CẢ HAI bản đều detect được.
    Giống hệt protocol dùng ở 17_diag_se_gate.py (dùng chung align lấy từ ảnh sạch)."""
    items = list_split("test")
    clean, hard, names = [], [], []
    n_fail_clean, n_fail_hard = 0, 0
    for i, item in enumerate(items):
        img = cv2.imread(str(item.path))
        if img is None:
            continue
        det_c = pick_largest(detector.detect(img))
        if det_c is None:
            n_fail_clean += 1
            continue
        crop_c = align_landmark(img, det_c)

        level, ops = resolve("mixed_hard", item.name)
        img_h = apply_ops(img, ops, seed=stable_seed(item.name))
        det_h = pick_largest(detector.detect(img_h))
        if det_h is None:
            n_fail_hard += 1
            continue
        crop_h = align_landmark(img_h, det_h)

        clean.append(crop_c)
        hard.append(crop_h)
        names.append(item.name)
        if (i + 1) % 200 == 0:
            print(f"    {i + 1}/{len(items)}...")

    print(f"[i] Cặp dùng được: {len(names)}/{len(items)} (detect trượt: sạch={n_fail_clean}, hard={n_fail_hard})")
    return np.stack(clean).astype(np.uint8), np.stack(hard).astype(np.uint8), names


def preprocess(images_uint8: np.ndarray, device: str) -> torch.Tensor:
    arr = images_uint8.astype(np.float32)
    arr = (arr / 255.0 - 0.5) / 0.5
    return torch.from_numpy(arr.transpose(0, 3, 1, 2)).float().to(device)


def collect_branch_features(model: torch.nn.Module, images_uint8: np.ndarray, device: str, batch: int = 64) -> list[np.ndarray]:
    """Trả list 3 phần tử (stage2/stage3/stage4), mỗi phần tử (N, C) — đặc trưng SAU BN2d riêng
    + GAP của head fusion, TRƯỚC dropout/concat/fc (bám đúng `FusionHead.forward`)."""
    head = model.output_layer
    n_branches = len(head.bns)
    captured: list[list[torch.Tensor]] = [[] for _ in range(n_branches)]
    hooks = []

    def make_hook(idx: int):
        def hook(_module, _inp, out):
            # out của bn2d là (N,C,H,W) -> GAP thủ công để khớp đúng head.pool(bn(t)).flatten(1)
            pooled = head.pool(out).flatten(1)
            captured[idx].append(pooled.detach().cpu())

        return hook

    for i, bn in enumerate(head.bns):
        hooks.append(bn.register_forward_hook(make_hook(i)))

    model.eval()
    with torch.no_grad():
        for s in range(0, len(images_uint8), batch):
            chunk = images_uint8[s : s + batch]
            model(preprocess(chunk, device))

    for h in hooks:
        h.remove()
    return [torch.cat(c, dim=0).numpy() for c in captured]


def main() -> None:
    ensure_eval_dir()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[i] device={device}")

    spec = VARIANTS["E7b"]
    model = build_student(spec).to(device)
    model.load_state_dict(torch.load(CKPT_PATH, map_location=device))
    print(f"[i] Đã tải {CKPT_PATH.name}")

    detector = ScrfdDetector()
    print("[i] Dựng cặp ảnh sạch/suy giảm (test split, mixed_hard)...")
    clean, hard, names = build_aligned_pairs(detector)
    n = len(names)
    assert n >= 300, f"quá ít ảnh dùng được ({n}) — kết quả không đủ tin cậy"

    print("[i] Forward + hook 3 nhánh fusion (bản sạch)...")
    feats_clean = collect_branch_features(model, clean, device)
    print("[i] Forward + hook 3 nhánh fusion (bản mixed_hard)...")
    feats_hard = collect_branch_features(model, hard, device)

    # --- Đo 1: tỉ trọng đóng góp mỗi nhánh (term_i = W_i @ x_i, ảnh sạch) ---
    fc_weight = model.output_layer.fc.weight.detach().cpu().numpy()  # (512, 896)
    offsets = [0]
    for c in FUSION_TAP_CHANNELS:
        offsets.append(offsets[-1] + c)
    term_norms = []
    for i, name in enumerate(BRANCH_NAMES):
        w_i = fc_weight[:, offsets[i] : offsets[i + 1]]  # (512, C_i)
        x_i = feats_clean[i]  # (N, C_i)
        term_i = x_i @ w_i.T  # (N, 512)
        term_norms.append(float(np.linalg.norm(term_i, axis=1).mean()))
    total_norm = sum(term_norms)
    contrib_share = {name: round(term_norms[i] / total_norm, 4) for i, name in enumerate(BRANCH_NAMES)}

    # --- Đo 2: độ bền từng nhánh (cos sạch vs mixed_hard) ---
    branch_cos = {}
    for i, name in enumerate(BRANCH_NAMES):
        a, b = feats_clean[i], feats_hard[i]
        cos = np.sum(a * b, axis=1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-12)
        branch_cos[name] = round(float(cos.mean()), 4)

    stage4_share = contrib_share["stage4"]
    if stage4_share >= 0.70:
        verdict_ignore = "H_ignore CÓ CƠ SỞ (tỉ trọng stage4 >= 70%) — đầu fusion dồn phần lớn vào nhánh sâu nhất"
    elif stage4_share <= 0.60:
        verdict_ignore = "H_ignore BỊ BÁC (tỉ trọng stage4 <= 60%, gần tỉ lệ kênh 57.1%) — cả 3 nhánh đều được dùng"
    else:
        verdict_ignore = f"MẬP MỜ (tỉ trọng stage4={stage4_share:.1%}, giữa 60-70%) — không đủ để phán định H_ignore"

    d24 = branch_cos["stage2"] - branch_cos["stage4"]
    d34 = branch_cos["stage3"] - branch_cos["stage4"]
    if d24 >= 0.15 or d34 >= 0.15:
        verdict_robust = "Nhánh nông RÕ RÀNG bền hơn nhánh sâu (chênh >= 0.15) — có tín hiệu sạch dự trữ chưa khai thác hết"
    elif abs(d24) < 0.05 and abs(d34) < 0.05:
        verdict_robust = "H_equally_corrupted CÓ CƠ SỞ — cả 3 nhánh bị suy giảm gần như nhau (mở rộng phát hiện D2 tới stage2/stage3)"
    else:
        verdict_robust = "MẬP MỜ — chênh lệch giữa ngưỡng H_equally_corrupted (<0.05) và ngưỡng 'nhánh nông bền hơn' (>=0.15)"

    payload = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "experiment": "E7-D1 — đầu fusion (E7b) bỏ qua nhánh nông, hay cả 3 nhánh đều bị suy giảm như nhau?",
        "checkpoint": str(CKPT_PATH),
        "n_images_used": n,
        "contrib_share": contrib_share,
        "branch_cos_clean_vs_hard": branch_cos,
        "delta_stage2_minus_stage4": round(d24, 4),
        "delta_stage3_minus_stage4": round(d34, 4),
        "verdict_ignore": verdict_ignore,
        "verdict_robust": verdict_robust,
        "note": (
            "Ngưỡng phán định đăng ký trước ở data/eval/preregistered_predictions.md, phụ lục E7-D1. "
            "Đo 1 (contrib_share) là ước lượng đóng góp TUYẾN TÍNH (bỏ qua tương tác Dropout+BN1d sau fc), "
            "không phải ablation nhân quả thật."
        ),
    }
    json_path = EVAL_DIR / "e7_fusion_contrib_diag.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    plot(contrib_share, branch_cos, FIG_DIR / "e7_fusion_contrib_diag.png")

    print(f"\n[i] contrib_share = {contrib_share}")
    print(f"[i] branch_cos (sạch vs mixed_hard) = {branch_cos}")
    print(f"[=>] {verdict_ignore}")
    print(f"[=>] {verdict_robust}")
    print(f"[✓] {json_path}\n    {FIG_DIR / 'e7_fusion_contrib_diag.png'}")


def plot(contrib_share: dict, branch_cos: dict, out_path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = BRANCH_NAMES
    colors = ["#3fa7a0", "#eb6834", "#8b3fa0"]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))

    shares = [contrib_share[n] for n in names]
    axes[0].bar(names, shares, color=colors)
    axes[0].axhline(512 / 896, color="gray", ls=":", lw=1, label="tỉ lệ kênh stage4 (57.1%)")
    axes[0].axhline(0.70, color="red", ls="--", lw=1, label="ngưỡng H_ignore (70%)")
    axes[0].set_ylabel("tỉ trọng đóng góp vào output")
    axes[0].set_title("Đo 1: tỉ trọng đóng góp mỗi nhánh")
    axes[0].legend(fontsize=7)

    coss = [branch_cos[n] for n in names]
    axes[1].bar(names, coss, color=colors)
    axes[1].set_ylim(0, 1)
    axes[1].set_ylabel("cos(sạch, mixed_hard)")
    axes[1].set_title("Đo 2: độ bền từng nhánh dưới suy giảm")

    fig.suptitle("E7-D1 · Fusion head: bỏ qua nhánh nông hay cả 3 nhánh đều hỏng như nhau?", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
