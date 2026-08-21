"""E6-D1 — Gate SE thích nghi theo suy giảm hay chỉ là dung lượng tĩnh?

NGHỊCH LÝ ĐANG ĐIỀU TRA: bootstrap (`docs/15` §12) xác nhận E6 (SE gate, khởi tạo identity)
tốt hơn E0 +2.25pp F1 mixed_hard, có ý nghĩa thống kê nhưng SÁT BIÊN (p≈0.045). Đó là "một
con số cao hơn", chưa phải một cơ chế. Câu hỏi: gate có thật sự PHẢN ỨNG với suy giảm ảnh, hay
chỉ là một ưu tiên kênh gần như tĩnh (tương đương thêm ~0.5% tham số vào residual branch)?

Hai giả thuyết cạnh tranh + ngưỡng phán định đã đăng ký TRƯỚC ở
`data/eval/preregistered_predictions.md` (phụ lục E6-D1):
  H_thích_nghi      — ratio >= 1.3
  H_dung_lượng_tĩnh — ratio <= 0.8

CÁCH ĐO: với đúng 804 ảnh test LFW, dựng bản sạch + bản suy giảm mixed_hard của CÙNG ảnh
(cùng quy ước degrade-trước-khi-detect của 02_evaluate.py), hook `se_fc2` của cả 24 block SE,
lấy gate thô (N, depth) mỗi block. So `same_image_delta` (lệch gate khi CHÍNH ảnh đó bị suy
giảm) với `cross_image_delta` (lệch gate tự nhiên giữa hai khuôn mặt SẠCH khác nhau, hoán vị
cố định seed=42) — baseline "khác biệt do suy giảm" so với "khác biệt do khác người".

Đầu ra:
  data/eval/se_gate_diag.json
  data/eval/figures/se_gate_diag.png

Chạy: conda run -n tttn python notebooks/17_diag_se_gate.py
"""

from __future__ import annotations

import json
from datetime import datetime

import cv2
import numpy as np
import torch

from arch_variants import VARIANTS, _block_stage_starts, build_student
from degradations import apply_ops, resolve, stable_seed
from eval_common import REPO_ROOT, EVAL_DIR, ScrfdDetector, align_landmark, ensure_eval_dir, list_split, pick_largest

FIG_DIR = EVAL_DIR / "figures"
CKPT_PATH = REPO_ROOT / "models" / "distilled" / "E6.pt"
STAGE_NAMES = ["stage1", "stage2", "stage3", "stage4"]


def block_to_stage(depths: tuple[int, int, int, int]) -> list[int]:
    starts = _block_stage_starts(depths)
    total = sum(depths)
    stage_of = [0] * total
    for stage_i, start in enumerate(starts):
        end = starts[stage_i + 1] if stage_i + 1 < len(starts) else total
        for b in range(start, end):
            stage_of[b] = stage_i
    return stage_of


def build_aligned_pairs(detector: ScrfdDetector) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Trả (clean_crops, hard_crops, names) — chỉ giữ ảnh mà CẢ HAI bản đều detect được."""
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


def collect_gates(model: torch.nn.Module, images_uint8: np.ndarray, device: str, batch: int = 64) -> list[np.ndarray]:
    """Trả list 24 phần tử, mỗi phần tử (N, depth) — gate THÔ (trước +1) của từng block SE."""
    n_blocks = len(model.body)
    captured: list[list[torch.Tensor]] = [[] for _ in range(n_blocks)]
    hooks = []

    def make_hook(idx: int):
        def hook(_module, _inp, out):
            captured[idx].append(out.detach().squeeze(-1).squeeze(-1).cpu())

        return hook

    for i, block in enumerate(model.body):
        hooks.append(block.se_fc2.register_forward_hook(make_hook(i)))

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

    spec = VARIANTS["E6"]
    model = build_student(spec).to(device)
    model.load_state_dict(torch.load(CKPT_PATH, map_location=device))
    stage_of = block_to_stage(spec.depths)
    n_blocks = sum(spec.depths)
    assert n_blocks == 24, f"kỳ vọng 24 block, thấy {n_blocks}"

    detector = ScrfdDetector()
    print("[i] Dựng cặp ảnh sạch/suy giảm (test split, mixed_hard)...")
    clean, hard, names = build_aligned_pairs(detector)
    n = len(names)
    assert n >= 300, f"quá ít ảnh dùng được ({n}) — kết quả không đủ tin cậy"

    print("[i] Forward + hook gate SE (bản sạch)...")
    gates_clean = collect_gates(model, clean, device)
    print("[i] Forward + hook gate SE (bản mixed_hard)...")
    gates_hard = collect_gates(model, hard, device)

    rng = np.random.default_rng(42)
    perm = rng.permutation(n)
    # Đảm bảo không có điểm cố định (j != i) — hoán vị vòng nếu trùng.
    fixed = np.where(perm == np.arange(n))[0]
    if len(fixed) > 0:
        perm[fixed] = perm[(fixed + 1) % n]

    per_block = []
    for b in range(n_blocks):
        gc, gh = gates_clean[b], gates_hard[b]  # (N, depth)
        same_delta = np.linalg.norm(gh - gc, axis=1)  # (N,)
        cross_delta = np.linalg.norm(gc - gc[perm], axis=1)  # (N,)
        same_mean, cross_mean = float(same_delta.mean()), float(cross_delta.mean())
        ratio = same_mean / cross_mean if cross_mean > 0 else float("nan")
        per_block.append(
            {
                "block": b,
                "stage": STAGE_NAMES[stage_of[b]],
                "depth": int(gc.shape[1]),
                "same_image_delta": round(same_mean, 5),
                "cross_image_delta": round(cross_mean, 5),
                "ratio": round(ratio, 4),
                "mean_abs_gate_clean": round(float(np.abs(gc).mean()), 5),
                "mean_abs_gate_hard": round(float(np.abs(gh).mean()), 5),
                "magnitude_ratio": round(float(np.abs(gh).mean() / max(np.abs(gc).mean(), 1e-8)), 4),
            }
        )

    overall_ratio = float(np.mean([r["ratio"] for r in per_block]))
    by_stage = {}
    for stage_name in STAGE_NAMES:
        rs = [r["ratio"] for r in per_block if r["stage"] == stage_name]
        by_stage[stage_name] = round(float(np.mean(rs)), 4) if rs else None

    if overall_ratio >= 1.3:
        verdict = "H_thích_nghi thắng (ratio >= 1.3) — gate SE phản ứng với suy giảm ảnh mạnh hơn khác biệt tự nhiên giữa hai người"
    elif overall_ratio <= 0.8:
        verdict = "H_dung_lượng_tĩnh thắng (ratio <= 0.8) — dịch chuyển do suy giảm nhỏ hơn nhiễu tự nhiên giữa các khuôn mặt"
    else:
        verdict = "MẬP MỜ (0.8 < ratio < 1.3) — không đủ để phân định, ghi nguyên"

    stage_trend_note = (
        "Ratio TĂNG dần từ stage1->stage4 (khớp D1-D5: hiệu ứng tập trung tầng sâu)"
        if all(
            by_stage[STAGE_NAMES[i]] is not None
            and by_stage[STAGE_NAMES[i + 1]] is not None
            and by_stage[STAGE_NAMES[i]] <= by_stage[STAGE_NAMES[i + 1]] + 0.05
            for i in range(3)
        )
        else "Ratio KHÔNG tăng đơn điệu theo stage — không khớp mẫu hình D1-D5, cần ghi rõ là điểm bất thường"
    )

    payload = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "experiment": "E6-D1 — gate SE thích nghi theo suy giảm hay chỉ dung lượng tĩnh?",
        "checkpoint": str(CKPT_PATH),
        "n_images_used": n,
        "n_blocks": n_blocks,
        "overall_ratio": round(overall_ratio, 4),
        "by_stage_ratio": by_stage,
        "stage_trend_note": stage_trend_note,
        "per_block": per_block,
        "verdict": verdict,
        "note": (
            "Ngưỡng phán định (>=1.3 = H_thích_nghi, <=0.8 = H_dung_lượng_tĩnh) đăng ký trước "
            "ở data/eval/preregistered_predictions.md, phụ lục E6-D1."
        ),
    }
    json_path = EVAL_DIR / "se_gate_diag.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    plot(per_block, by_stage, FIG_DIR / "se_gate_diag.png")

    print(f"\n[i] overall ratio = {overall_ratio:.4f}")
    print(f"[i] by stage       = {by_stage}")
    print(f"[i] {stage_trend_note}")
    print(f"[=>] {verdict}")
    print(f"[✓] {json_path}\n    {FIG_DIR / 'se_gate_diag.png'}")


def plot(per_block: list[dict], by_stage: dict, out_path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ratios = [r["ratio"] for r in per_block]
    stages = [r["stage"] for r in per_block]
    stage_colors = {"stage1": "#2a78d6", "stage2": "#3fa7a0", "stage3": "#eb6834", "stage4": "#8b3fa0"}
    colors = [stage_colors[s] for s in stages]

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5))
    axes[0].bar(range(len(ratios)), ratios, color=colors)
    axes[0].axhline(1.3, color="green", ls="--", lw=1, label="ngưỡng H_thích_nghi (1.3)")
    axes[0].axhline(0.8, color="red", ls="--", lw=1, label="ngưỡng H_dung_lượng_tĩnh (0.8)")
    axes[0].axhline(1.0, color="gray", ls=":", lw=1)
    axes[0].set_xlabel("chỉ số block (0-23, theo thứ tự stage)")
    axes[0].set_ylabel("ratio = same_image_delta / cross_image_delta")
    axes[0].set_title("Ratio theo từng block SE")
    axes[0].legend(fontsize=8)

    names = list(by_stage.keys())
    vals = [by_stage[k] for k in names]
    axes[1].plot(names, vals, marker="o", color="#1E2761")
    axes[1].axhline(1.3, color="green", ls="--", lw=1)
    axes[1].axhline(0.8, color="red", ls="--", lw=1)
    axes[1].axhline(1.0, color="gray", ls=":", lw=1)
    axes[1].set_ylabel("ratio trung bình")
    axes[1].set_title("Ratio trung bình theo stage")
    axes[1].grid(alpha=0.3)

    fig.suptitle("E6-D1 · Gate SE: thích nghi theo suy giảm hay dung lượng tĩnh?", fontsize=11)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
