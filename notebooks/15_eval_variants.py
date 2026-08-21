"""Giai đoạn 6D §3.4 — Đo các biến thể đã chưng cất (E0-E5), dựng bảng + hình Pareto.

Tái dùng 100% hạ tầng 6B (docs/13 §3.4): gọi `02_evaluate.py` (subprocess, để không phải
nhái lại argparse) cho từng biến thể ở 3 mức điều kiện (nguyên bản / mixed / mixed_hard),
rồi tự chọn NGƯỠNG RIÊNG (N6) trên điều kiện `clean` — đúng quy tắc "hiệu chuẩn lúc đăng ký"
đã dùng ở D3 (`13_diag_bn_recalib.py`) — và áp ngưỡng đó cho hai điều kiện suy giảm.

Latency đo trực tiếp (batch=1, 112x112, RTX 3050) — không dùng lại bảng cũ trong docs/13 §3.2
vì bảng đó đo trên KIẾN TRÚC BACKBONE THÔ (chưa qua chưng cất, không có checkpoint thật).

Yêu cầu: checkpoint `models/distilled/{variant}.pt` đã có (chạy `14_distill.py` trước).

Chạy:
  conda run -n tttn python notebooks/15_eval_variants.py                    # tất cả biến thể có ckpt
  conda run -n tttn python notebooks/15_eval_variants.py --variant E0 E2    # chỉ vài biến thể
  conda run -n tttn python notebooks/15_eval_variants.py --skip-run         # chỉ tổng hợp lại (đã chạy 02_evaluate.py rồi)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

from arch_variants import VARIANTS, build_student
from eval_common import EVAL_DIR, REPO_ROOT, evaluate_scores, genuine_impostor, roc_auc

FIG_DIR = EVAL_DIR / "figures"
CKPT_DIR = REPO_ROOT / "models" / "distilled"
CONDITIONS = [("", None), ("_mixed", "mixed"), ("_mixed_hard", "mixed_hard")]
FAR_BUDGET = 0.01


def available_variants() -> list[str]:
    return [v for v in VARIANTS if (CKPT_DIR / f"{v}.pt").is_file()]


def run_evaluate(variant: str) -> None:
    for suffix, degrade in CONDITIONS:
        tag = f"distilled_{variant.lower()}{suffix}"
        if (EVAL_DIR / tag / "embeddings.npz").is_file():
            print(f"    [skip] {tag} đã có sẵn")
            continue
        cmd = [sys.executable, "02_evaluate.py", "--embedder", f"student_{variant.lower()}", "--tag", tag]
        if degrade:
            cmd += ["--degrade", degrade]
        print(f"    $ {' '.join(cmd)}")
        subprocess.run(cmd, cwd=str(REPO_ROOT / "notebooks"), check=True)


def load_scores(tag: str) -> dict:
    d = np.load(EVAL_DIR / tag / "embeddings.npz", allow_pickle=False)
    return {
        "scores": d["scores"],
        "codes": [str(c) for c in d["codes"]],
        "probe_codes": [str(c) for c in d["probe_codes"]],
        "probe_splits": [str(s) for s in d["probe_splits"]],
        "detected": d["probe_detected"].astype(bool),
    }


def pick_threshold(clean: dict) -> float:
    """N6 — ngưỡng riêng cho từng biến thể, chốt trên điều kiện SẠCH (như D3/09_model_comparison)."""
    grid = np.round(np.arange(0.0, 0.951, 0.01), 4)
    rows = [(float(t), evaluate_scores(clean["scores"], clean["probe_codes"], clean["probe_splits"], clean["codes"], float(t))) for t in grid]
    ok = [r for r in rows if r[1].macro_far <= FAR_BUDGET] or rows
    best_f1 = max(r[1].macro_f1 for r in ok)
    plateau = [r for r in ok if best_f1 - r[1].macro_f1 < 1e-9]
    return plateau[len(plateau) // 2][0]


def metrics_at(data: dict, threshold: float) -> dict:
    res = evaluate_scores(data["scores"], data["probe_codes"], data["probe_splits"], data["codes"], threshold)
    gen, imp = genuine_impostor(data["scores"], data["probe_codes"], data["probe_splits"], data["codes"], data["detected"])
    _fpr, _tpr, auc = roc_auc(gen, imp)
    return {
        "macro_f1": round(res.macro_f1, 4),
        "macro_recall": round(res.macro_recall, 4),
        "macro_far": round(res.macro_far, 4),
        "genuine_mean": round(float(gen.mean()), 4),
        "auc": round(auc, 4),
    }


def measure_latency(variant: str, device: str, n_warmup: int = 20, n_iters: int = 100) -> float:
    """ms/ảnh, batch=1, 112x112 — cùng điều kiện đo với bảng backbone thô ở docs/13 §3.2."""
    spec = VARIANTS[variant]
    model = build_student(spec)
    model.load_state_dict(torch.load(CKPT_DIR / f"{variant}.pt", map_location=device))
    model = model.to(device).eval()
    x = torch.randn(1, 3, 112, 112, device=device)
    with torch.no_grad():
        for _ in range(n_warmup):
            model(x)
        if device == "cuda":
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        for _ in range(n_iters):
            model(x)
        if device == "cuda":
            torch.cuda.synchronize()
        elapsed = (time.perf_counter() - t0) / n_iters * 1000.0
    del model
    if device == "cuda":
        torch.cuda.empty_cache()
    return round(elapsed, 3)


def fig_pareto(rows: list[dict], path: Path) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, xkey, xlabel in zip(axes, ("param_count", "latency_ms"), ("Tham số", "Latency batch=1 (ms)")):
        xs = [r[xkey] for r in rows]
        ys = [r["mixed_hard"]["macro_f1"] for r in rows]
        ax.scatter(xs, ys, s=60, color="#2b7bba")
        for r in rows:
            ax.annotate(r["variant"], (r[xkey], r["mixed_hard"]["macro_f1"]), fontsize=9, xytext=(4, 4), textcoords="offset points")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("macro-F1 (mixed_hard)")
        ax.grid(alpha=0.3)
    fig.suptitle("Pareto: chất lượng (mixed_hard) ↔ chi phí — Giai đoạn 6D")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="6D §3.4 — đo + bảng Pareto các biến thể chưng cất")
    parser.add_argument("--variant", nargs="*", default=None, help="mặc định: mọi biến thể đã có checkpoint")
    parser.add_argument("--skip-run", action="store_true", help="chỉ tổng hợp lại, không chạy 02_evaluate.py")
    args = parser.parse_args()

    variants = args.variant or available_variants()
    if not variants:
        raise SystemExit(f"[x] Chưa có checkpoint nào trong {CKPT_DIR} — chạy notebooks/14_distill.py trước.")
    print(f"[i] Biến thể: {variants}")

    if not args.skip_run:
        for v in variants:
            print(f"[i] Đo {v}...")
            run_evaluate(v)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    rows = []
    for v in variants:
        spec = VARIANTS[v]
        clean = load_scores(f"distilled_{v.lower()}")
        threshold = pick_threshold(clean)
        row = {
            "variant": v,
            "depths": list(spec.depths),
            "head_type": spec.head_type,
            "question": spec.question,
            "param_count": build_student(spec).param_count(),
            "threshold": round(threshold, 4),
            "latency_ms": measure_latency(v, device),
        }
        for suffix, _ in CONDITIONS:
            cond_name = (suffix or "_clean").lstrip("_")
            data = clean if not suffix else load_scores(f"distilled_{v.lower()}{suffix}")
            row[cond_name] = metrics_at(data, threshold)
        rows.append(row)
        print(
            f"    {v}: params={row['param_count']:,} latency={row['latency_ms']}ms thr={row['threshold']} "
            f"F1(clean)={row['clean']['macro_f1']} F1(mixed_hard)={row['mixed_hard']['macro_f1']}"
        )

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = fig_pareto(rows, FIG_DIR / "distill_pareto.png")

    out = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "far_budget": FAR_BUDGET,
        "note": "Ngưỡng riêng từng biến thể (N6), chốt trên điều kiện clean. Latency batch=1 112x112 RTX 3050.",
        "variants": rows,
    }
    out_path = EVAL_DIR / "distill_variants.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[✓] {out_path}\n    {fig_path}")


if __name__ == "__main__":
    main()
