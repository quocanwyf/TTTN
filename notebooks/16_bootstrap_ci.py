"""Giai đoạn 6D §8 — việc còn treo: bootstrap/CI cho khoảng cách giữa các biến thể.

Trả lời câu hỏi để ở `docs/15-KetQua6D.md` §5(d): biên độ 7-27pp F1 giữa các biến thể có lớn
hơn nhiễu lấy mẫu ảnh hay không, định lượng bằng số thay vì suy luận gián tiếp qua D3.

Thiết kế bootstrap (đọc kỹ trước khi diễn giải số ra):
  - STRATIFIED theo danh tính: với mỗi lần lặp, resample ảnh CÓ HOÀN LẠI *bên trong* từng
    danh tính (giữ nguyên cỡ mẫu gốc của từng người), cho cả 20 danh tính test lẫn danh tính
    người lạ. Toàn bộ 20 danh tính LUÔN có mặt ở mọi lần lặp (không resample danh tính nào bị
    "rớt" khỏi macro-average) — câu hỏi trả lời được là "kết quả có nhạy với ảnh nào được bốc
    trúng cho từng người hay không", KHÔNG PHẢI "kết quả có tổng quát hoá sang một tập người
    khác hay không" (roster 20 người enroll là cố định trong toàn bộ 6B/6D/THÊM).
  - PAIRED giữa các biến thể: 868 probe giống hệt nhau ở mọi biến thể (đã xác nhận bằng code)
    nên mỗi lần lặp dùng CHUNG một chỉ số resample cho mọi biến thể — cho phép tính CI của
    HIỆU (vd F1(E3) - F1(E4)) bằng bootstrap ghép cặp, mạnh hơn nhiều so với lấy hiệu của hai
    CI biên độc lập.
  - Ngưỡng GIỮ NGUYÊN theo N6 (đã chốt trên toàn bộ tập clean, không chọn lại mỗi lần lặp) —
    bootstrap này đo nhiễu lấy mẫu của TẬP ĐO, không đo nhiễu của quy trình chọn ngưỡng.

Chạy:
  conda run -n tttn python notebooks/16_bootstrap_ci.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from eval_common import EVAL_DIR, evaluate_predictions

N_BOOT = 2000
SEED = 42
CONDITIONS = {"clean": "", "mixed": "_mixed", "mixed_hard": "_mixed_hard"}

# Cặp biến thể cần trả lời trực tiếp các câu hỏi đã nêu ở docs/15 (§3, §4.1, §4.2, §5(d), §10.4-10.6)
PAIRS = [
    ("E1", "E2", "mixed_hard"),
    ("E1", "E2", "clean"),
    ("E3", "E4", "mixed_hard"),
    ("E4", "E2", "mixed_hard"),
    ("E2", "E5", "mixed_hard"),
    ("E5", "E1", "mixed_hard"),
    ("E0", "E6", "mixed_hard"),
    ("E0", "E8", "mixed_hard"),
    ("E0", "E0_aug", "mixed_hard"),
    ("E0", "E0_aug", "clean"),
]

FINAL_LOSS = {  # từ docs/15 §1 và §10.4 — final_loss lúc train (đo trên ảnh sạch, trừ E0_aug)
    "E0": 0.0943, "E6": 0.0945, "E8": 0.0953, "E3": 0.1166, "E4": 0.2122,
    "E2": 0.2352, "E5": 0.2888, "E1": 0.4839, "E7": 0.6437,
}


def load_variant_data(variant: str, cond: str) -> dict:
    tag = f"distilled_{variant.lower()}{CONDITIONS[cond]}"
    d = np.load(EVAL_DIR / tag / "embeddings.npz", allow_pickle=False)
    return {
        "scores": d["scores"],
        "codes": [str(c) for c in d["codes"]],
        "probe_codes": [str(c) for c in d["probe_codes"]],
        "probe_splits": [str(s) for s in d["probe_splits"]],
    }


def predicted_labels(data: dict, threshold: float) -> list[str | None]:
    scores, codes = data["scores"], data["codes"]
    best_idx = np.argmax(scores, axis=1)
    best_sim = scores[np.arange(scores.shape[0]), best_idx]
    return [codes[i] if s >= threshold else None for i, s in zip(best_idx, best_sim)]


def row_groups(probe_codes: list[str], probe_splits: list[str]) -> dict[str, list[int]]:
    """code -> list chỉ số hàng (gộp cả 20 danh tính test lẫn danh tính người lạ)."""
    groups: dict[str, list[int]] = {}
    for i, (c, s) in enumerate(zip(probe_codes, probe_splits)):
        if s in ("test", "stranger"):
            groups.setdefault(c, []).append(i)
    return groups


def resample_indices(rng: np.random.Generator, groups: dict[str, list[int]]) -> np.ndarray:
    """Stratified bootstrap: resample có hoàn lại BÊN TRONG mỗi danh tính, giữ nguyên cỡ mẫu."""
    idx = []
    for rows in groups.values():
        idx.append(rng.choice(rows, size=len(rows), replace=True))
    return np.concatenate(idx)


def macro_f1_at(idx: np.ndarray, predicted: list, probe_codes: list[str], probe_splits: list[str], codes: list[str]) -> float:
    predicted_sub = [predicted[i] for i in idx]
    probe_codes_sub = [probe_codes[i] for i in idx]
    probe_splits_sub = [probe_splits[i] for i in idx]
    res = evaluate_predictions(predicted_sub, probe_codes_sub, probe_splits_sub, codes, threshold=float("nan"))
    return res.macro_f1


def percentile_ci(arr: np.ndarray) -> tuple[float, float]:
    lo, hi = np.percentile(arr, [2.5, 97.5])
    return float(lo), float(hi)


def main() -> None:
    variants_meta = json.loads((EVAL_DIR / "distill_variants.json").read_text(encoding="utf-8"))
    thresholds = {r["variant"]: r["threshold"] for r in variants_meta["variants"]}
    all_variants = list(thresholds)
    print(f"[i] Biến thể: {all_variants}")
    print(f"[i] B={N_BOOT} lần lặp, seed={SEED}")

    # ---- 1. Bootstrap macro_f1 cho từng biến thể, từng điều kiện (CHUNG chỉ số resample
    #         mỗi lần lặp trong cùng điều kiện -> cho phép ghép cặp) ----
    boot_f1: dict[tuple[str, str], np.ndarray] = {}
    point_f1: dict[tuple[str, str], float] = {}

    for cond in CONDITIONS:
        cached: dict[str, dict] = {}
        predicted_by_variant: dict[str, list] = {}
        for v in all_variants:
            data = load_variant_data(v, cond)
            cached[v] = data
            predicted_by_variant[v] = predicted_labels(data, thresholds[v])

        ref = cached[all_variants[0]]
        groups = row_groups(ref["probe_codes"], ref["probe_splits"])
        codes = ref["codes"]
        # sanity: mọi biến thể phải cùng probe_codes/probe_splits/codes (đã xác nhận trước khi viết script)
        for v in all_variants[1:]:
            assert cached[v]["probe_codes"] == ref["probe_codes"], f"probe_codes lệch ở {v}/{cond}"
            assert cached[v]["codes"] == ref["codes"], f"codes lệch ở {v}/{cond}"

        for v in all_variants:
            point_f1[(v, cond)] = macro_f1_at(np.arange(len(ref["probe_codes"])), predicted_by_variant[v], ref["probe_codes"], ref["probe_splits"], codes)
            boot_f1[(v, cond)] = np.empty(N_BOOT, dtype=np.float64)

        rng = np.random.default_rng(SEED)
        print(f"[i] Điều kiện {cond}...")
        for b in range(N_BOOT):
            idx = resample_indices(rng, groups)
            for v in all_variants:
                boot_f1[(v, cond)][b] = macro_f1_at(idx, predicted_by_variant[v], ref["probe_codes"], ref["probe_splits"], codes)
            if (b + 1) % 500 == 0:
                print(f"    {b + 1}/{N_BOOT}")

    # ---- 2. Bảng CI riêng từng biến thể ----
    per_variant_rows = []
    for cond in CONDITIONS:
        for v in all_variants:
            lo, hi = percentile_ci(boot_f1[(v, cond)])
            per_variant_rows.append({
                "variant": v, "condition": cond,
                "point": round(point_f1[(v, cond)], 4),
                "boot_mean": round(float(boot_f1[(v, cond)].mean()), 4),
                "ci_lo": round(lo, 4), "ci_hi": round(hi, 4),
                "ci_width": round(hi - lo, 4),
            })

    # ---- 3. CI ghép cặp cho hiệu số (Δ pp) ----
    pair_rows = []
    for a, b, cond in PAIRS:
        diffs = boot_f1[(b, cond)] - boot_f1[(a, cond)]
        lo, hi = percentile_ci(diffs)
        point_diff = point_f1[(b, cond)] - point_f1[(a, cond)]
        excludes_zero = (lo > 0) or (hi < 0)
        p_two_sided = 2.0 * min((diffs <= 0).mean(), (diffs >= 0).mean())
        pair_rows.append({
            "a": a, "b": b, "condition": cond,
            "point_diff_pp": round(point_diff * 100, 2),
            "ci_lo_pp": round(lo * 100, 2), "ci_hi_pp": round(hi * 100, 2),
            "excludes_zero": bool(excludes_zero),
            "p_approx": round(float(p_two_sided), 4),
        })
        sig = "✅ khác biệt có ý nghĩa (CI không phủ 0)" if excludes_zero else "⚠️ KHÔNG loại trừ được hiệu số = 0"
        print(f"    {b} - {a} @ {cond}: {point_diff*100:+.2f}pp, CI95=[{lo*100:+.2f}, {hi*100:+.2f}]pp -- {sig}")

    # ---- 4. Spearman CI cho final_loss <-> F1 mixed_hard (9 điểm E0-E8, không tính E0_aug) ----
    variants_9 = [v for v in FINAL_LOSS if (v, "mixed_hard") in point_f1]
    losses = np.array([FINAL_LOSS[v] for v in variants_9])
    f1s = np.array([point_f1[(v, "mixed_hard")] for v in variants_9])
    rho_point, _ = spearmanr(losses, f1s)
    rng2 = np.random.default_rng(SEED)
    n = len(variants_9)
    rhos = np.empty(5000)
    for b in range(5000):
        pick = rng2.integers(0, n, size=n)
        if len(set(pick.tolist())) < 3:
            rhos[b] = np.nan
            continue
        r, _ = spearmanr(losses[pick], f1s[pick])
        rhos[b] = r
    rhos = rhos[~np.isnan(rhos)]
    rho_lo, rho_hi = percentile_ci(rhos)
    print(f"\n[i] Spearman rho(final_loss, F1 mixed_hard), n={n}: point={rho_point:.4f}, CI95=[{rho_lo:.4f}, {rho_hi:.4f}] (B={len(rhos)} hợp lệ / 5000)")

    out = {
        "n_boot": N_BOOT,
        "seed": SEED,
        "method": "stratified-by-identity bootstrap (resample images within each of 20 test + N stranger identities, "
                  "identities always present, threshold fixed at N6 value), paired across variants within a condition",
        "per_variant": per_variant_rows,
        "pairs": pair_rows,
        "spearman_final_loss_vs_f1_mixed_hard": {
            "n_points": n,
            "point_estimate": round(float(rho_point), 4),
            "ci_lo": round(rho_lo, 4),
            "ci_hi": round(rho_hi, 4),
        },
    }
    out_path = EVAL_DIR / "bootstrap_ci.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[✓] {out_path}")


if __name__ == "__main__":
    main()
