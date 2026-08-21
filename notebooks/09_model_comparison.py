"""Giai đoạn 6B-B4 — SO SÁNH MODEL (FR-08) + ABLATION ALIGN.

Ba câu hỏi, mỗi câu chỉ đổi ĐÚNG MỘT thành phần (docs/09-DinhHuongGVHD.md §4):

  Cặp 1 (detect)  SCRFD vs YOLOv11n-face — cùng ArcFace, cùng cách align bằng BBOX.
                  Phải ép SCRFD cũng align bằng bbox thì mới công bằng: nếu để SCRFD dùng
                  landmark còn YOLO dùng bbox thì chênh lệch đo được lẫn cả hai nguyên nhân.
  Cặp 2 (embed)   FaceNet (2015, triplet) -> ArcFace (2019, additive angular margin) ->
                  AdaFace (2022, margin thích ứng theo chất lượng). Mỗi model có NGƯỠNG
                  RIÊNG vì thang similarity khác nhau — dùng chung ngưỡng là lỗi phương pháp.
  Ablation align  SCRFD + landmark vs SCRFD + bbox: lượng hoá đóng góp của nhánh 5 landmark
                  trong SCRFD. Một thí nghiệm, hai kết luận — nó cũng chính là phần thiệt
                  của YOLOv11n-face (bản này không xuất landmark, models/README.md §2.2).

Yêu cầu: các tag tương ứng phải được sinh trước bằng 02_evaluate.py.

Chạy:
  conda run -n tttn python notebooks/09_model_comparison.py
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from eval_common import EVAL_DIR, evaluate_scores, genuine_impostor, roc_auc  # noqa: E402

FAR_BUDGET = 0.01
FIG_DIR = EVAL_DIR / "figures"

CONFIGS = {
    "arcface_scrfd_landmark": "ArcFace + SCRFD + align 5 landmark  (pipeline hiện tại)",
    "arcface_scrfd_bbox": "ArcFace + SCRFD + align bbox",
    "arcface_yolo_bbox": "ArcFace + YOLOv11n-face + align bbox",
    "adaface_scrfd_landmark": "AdaFace (2022) + SCRFD + align 5 landmark",
    "facenet_scrfd_landmark": "FaceNet (2015) + SCRFD + align 5 landmark",
}


def load(tag: str) -> dict | None:
    path = EVAL_DIR / tag / "embeddings.npz"
    if not path.is_file():
        return None
    d = np.load(path, allow_pickle=False)
    out = {k: d[k] for k in d.files}
    out["meta"] = json.loads((EVAL_DIR / tag / "meta.json").read_text(encoding="utf-8"))
    return out


def analyse(data: dict) -> dict:
    codes = [str(c) for c in data["codes"]]
    probe_codes = [str(c) for c in data["probe_codes"]]
    probe_splits = [str(s) for s in data["probe_splits"]]
    scores = data["scores"]

    genuine_arr, impostor_arr = genuine_impostor(
        scores, probe_codes, probe_splits, codes, data["probe_detected"].astype(bool)
    )
    _fpr, _tpr, auc = roc_auc(genuine_arr, impostor_arr)

    # Ngưỡng RIÊNG cho từng cấu hình, chọn theo đúng quy tắc của 06_threshold_metrics.py
    grid = np.round(np.arange(0.0, 0.951, 0.01), 4)
    rows = [(float(t), evaluate_scores(scores, probe_codes, probe_splits, codes, float(t))) for t in grid]
    ok = [r for r in rows if r[1].macro_far <= FAR_BUDGET] or rows
    best_f1 = max(r[1].macro_f1 for r in ok)
    plateau = [r for r in ok if best_f1 - r[1].macro_f1 < 1e-9]
    threshold, res = plateau[len(plateau) // 2]

    meta = data["meta"]
    counts = meta["counts"]
    detected = sum(counts[s]["detected"] for s in ("test", "stranger"))
    total = sum(counts[s]["images"] for s in ("test", "stranger"))
    return {
        "threshold": threshold,
        "macro_f1": res.macro_f1,
        "std_f1": res.std_f1,
        "macro_recall": res.macro_recall,
        "macro_far": res.macro_far,
        "misid_rate": res.misid_rate,
        "intra_mean": float(genuine_arr.mean()),
        "intra_min": float(genuine_arr.min()),
        "inter_max": float(impostor_arr.max()),
        "margin": float(genuine_arr.mean() - impostor_arr.mean()),
        "auc": auc,
        "detect_rate": detected / total,
        "detect_ms": meta["timing_ms"]["detect_ms_mean"],
        "embed_ms": meta["timing_ms"]["embed_ms_per_image_mean"],
        "sanity_gap": (meta.get("sanity_check") or {}).get("gap"),
    }


def print_table(title: str, rows: list[tuple[str, dict]]) -> None:
    print(f"\n=== {title} ===")
    header = (f"{'Cấu hình':<48}{'ngưỡng':>8}{'F1':>8}{'FAR':>7}{'intra':>8}{'inter_max':>10}"
              f"{'cách biệt':>10}{'AUC':>10}{'detect%':>9}{'ms/ảnh':>8}")
    print(header)
    print("-" * len(header))
    for tag, r in rows:
        print(
            f"{CONFIGS[tag]:<48}{r['threshold']:>8.2f}{r['macro_f1']:>8.4f}{r['macro_far']:>7.4f}"
            f"{r['intra_mean']:>8.4f}{r['inter_max']:>10.4f}{r['margin']:>10.4f}{r['auc']:>10.6f}"
            f"{r['detect_rate']*100:>9.2f}{r['detect_ms']+r['embed_ms']:>8.1f}"
        )


def fig_compare(results: dict, path: Path) -> Path:
    """Vẽ theo 'cách biệt intra-inter' và AUC thay vì F1: F1 chạm trần ở gần hết cấu hình
    nên cột nào cũng cao bằng nhau, không nói được gì."""
    tags = [t for t in CONFIGS if t in results]
    labels = ["\n".join(CONFIGS[t].split(" + ")[:2]) for t in tags]
    margins = [results[t]["margin"] for t in tags]
    intra = [results[t]["intra_mean"] for t in tags]
    inter = [results[t]["inter_max"] for t in tags]

    x = np.arange(len(tags))
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7.5), height_ratios=[3, 2])
    ax1.bar(x - 0.2, intra, 0.4, color="#2b7bba", label="similarity trung bình CÙNG người")
    ax1.bar(x + 0.2, inter, 0.4, color="#d1495b", label="similarity CAO NHẤT giữa người khác nhau")
    ax1.set_xticks(x); ax1.set_xticklabels(labels, fontsize=7.5)
    ax1.set_ylabel("Cosine similarity"); ax1.legend(fontsize=8); ax1.grid(alpha=0.2, axis="y")
    ax1.set_title("So sánh cấu hình — vùng an toàn giữa hai lớp càng rộng càng tốt")

    ax2.bar(x, margins, 0.5, color="#4d4d4d")
    for i, v in enumerate(margins):
        ax2.annotate(f"{v:.3f}", (i, v), ha="center", va="bottom", fontsize=8)
    ax2.set_xticks(x); ax2.set_xticklabels(labels, fontsize=7.5)
    ax2.set_ylabel("Cách biệt trung bình"); ax2.grid(alpha=0.2, axis="y")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="So sánh model + ablation align (Giai đoạn 6B-B4)")
    parser.add_argument("--out", default=None)
    parser.add_argument("--suffix", default="", help="hậu tố tag, ví dụ 'mixed_hard' để so ở điều kiện suy giảm")
    args = parser.parse_args()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    suffix = f"_{args.suffix}" if args.suffix else ""
    out_default = EVAL_DIR / f"model_comparison{suffix}.csv"

    results = {}
    for tag in CONFIGS:
        data = load(tag + suffix)
        if data is None:
            print(f"[!] Thiếu tag '{tag+suffix}' — bỏ qua (chạy 02_evaluate.py cho cấu hình này nếu cần).")
            continue
        results[tag] = analyse(data)

    pair1 = [t for t in ("arcface_scrfd_bbox", "arcface_yolo_bbox") if t in results]
    if len(pair1) == 2:
        print_table("CẶP 1 — DETECT (cùng ArcFace, cùng align bbox: chỉ khác detector)", [(t, results[t]) for t in pair1])
        a, b = results["arcface_scrfd_bbox"], results["arcface_yolo_bbox"]
        print(f"  -> Cách biệt intra/inter: SCRFD {a['margin']:.4f} vs YOLOv11n-face {b['margin']:.4f} "
              f"({(a['margin']-b['margin'])*100:+.2f} pp cho SCRFD)")
        print(f"  -> Tỉ lệ detect được: SCRFD {a['detect_rate']*100:.2f}% vs YOLO {b['detect_rate']*100:.2f}%")

    pair2 = [t for t in ("facenet_scrfd_landmark", "arcface_scrfd_landmark", "adaface_scrfd_landmark") if t in results]
    if pair2:
        print_table("CẶP 2 — EMBED, trục tiến hoá hàm loss (cùng SCRFD + align 5 landmark)",
                    [(t, results[t]) for t in pair2])
        print("  Lưu ý: mỗi model có thang similarity riêng nên NGƯỠNG khác nhau là bình thường;")
        print("  so sánh phải đọc ở cột cách biệt / AUC, không đọc ở giá trị similarity tuyệt đối.")

    align = [t for t in ("arcface_scrfd_landmark", "arcface_scrfd_bbox") if t in results]
    if len(align) == 2:
        print_table("ABLATION ALIGN — đóng góp của nhánh 5 landmark trong SCRFD", [(t, results[t]) for t in align])
        lm, bb = results["arcface_scrfd_landmark"], results["arcface_scrfd_bbox"]
        print(f"  -> Bỏ align bằng landmark, chỉ crop theo bbox: cách biệt {lm['margin']:.4f} -> {bb['margin']:.4f} "
              f"({(bb['margin']-lm['margin'])*100:+.2f} pp), similarity cùng người "
              f"{lm['intra_mean']:.4f} -> {bb['intra_mean']:.4f}")
        print("  -> Đây cũng chính là phần thiệt mà YOLOv11n-face phải chịu vì không có nhánh landmark:")
        print("     chênh lệch đo được ở Cặp 1 KHÔNG phải thuần chất lượng detect.")

    out_path = Path(args.out) if args.out else out_default
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["tag", "mo_ta", "threshold", "macro_f1", "std_f1", "macro_recall", "macro_far",
                         "misid_rate", "intra_mean", "intra_min", "inter_max", "margin", "auc",
                         "detect_rate", "detect_ms", "embed_ms", "sanity_gap"])
        for tag, r in results.items():
            writer.writerow([tag, CONFIGS[tag], round(r["threshold"], 4), round(r["macro_f1"], 4),
                             round(r["std_f1"], 4), round(r["macro_recall"], 4), round(r["macro_far"], 4),
                             round(r["misid_rate"], 4), round(r["intra_mean"], 4), round(r["intra_min"], 4),
                             round(r["inter_max"], 4), round(r["margin"], 4), round(r["auc"], 6),
                             round(r["detect_rate"], 4), r["detect_ms"], r["embed_ms"],
                             round(r["sanity_gap"], 4) if r["sanity_gap"] is not None else ""])

    fig_path = fig_compare(results, FIG_DIR / f"model_comparison{suffix}.png")
    (EVAL_DIR / f"model_comparison{suffix}.json").write_text(
        json.dumps({"created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "condition": args.suffix or "clean",
                    "far_budget": FAR_BUDGET,
                    "results": {t: {k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()}
                                for t, r in results.items()}},
                   indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\n[✓] {out_path}\n    {EVAL_DIR / f'model_comparison{suffix}.json'}\n    {fig_path}")


if __name__ == "__main__":
    main()
