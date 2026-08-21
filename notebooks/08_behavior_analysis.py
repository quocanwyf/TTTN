"""Giai đoạn 6B-B3 — PHÂN TÍCH KHẢ NĂNG DỰ ĐOÁN, thay cho việc chỉ báo một con số accuracy.

Đây là khối việc GVHD nhấn mạnh (docs/09-DinhHuongGVHD.md §3.C): *"cứ chạy chính nó và
phân tích kĩ để thấy được khả năng dự đoán của nó"*. Đầu ra là BỨC TRANH HÀNH VI:

  1. Phân bố similarity intra-class vs inter-class + độ chồng lấn  (độc lập ngưỡng)
  2. Chỉ số theo TỪNG ĐIỀU KIỆN suy giảm  -> model sập ở ĐÂU, không phải sập BAO NHIÊU
  3. Tương quan norm embedding <-> chất lượng ảnh  -> kiểm chứng tiền đề của cải tiến B1
  4. Gallery ca sai: xuất ảnh nhận sai kèm điểm để giải thích nguyên nhân bằng kiến trúc
  5. t-SNE không gian 512 chiều -> cụm nào dính vào nhau
  6. Độ nhạy F1 theo ngưỡng -> phẳng (bền vững) hay dốc (số đẹp ăn may)

Chạy:
  conda run -n tttn python notebooks/08_behavior_analysis.py
  conda run -n tttn python notebooks/08_behavior_analysis.py --tag arcface_scrfd_landmark_mixed_hard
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

from eval_common import (  # noqa: E402
    DATA_DIR,
    EVAL_DIR,
    code_to_fullname,
    evaluate_scores,
    genuine_impostor,
    roc_auc,
)

FIG_DIR = DATA_DIR / "eval" / "figures"

# Bảng màu tương thích mù màu (2 lớp tương phản rõ cả khi in đen trắng)
C_GENUINE, C_IMPOSTOR, C_ACCENT = "#2b7bba", "#d1495b", "#4d4d4d"


def load(tag: str) -> dict:
    path = EVAL_DIR / tag / "embeddings.npz"
    if not path.is_file():
        raise SystemExit(f"[x] Thiếu {path} — chạy notebooks/02_evaluate.py trước.")
    d = np.load(path, allow_pickle=False)
    return {k: d[k] for k in d.files}


def fig_distribution(genuine, impostor, tag: str) -> Path:
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bins = np.linspace(-0.2, 1.0, 80)
    ax.hist(impostor, bins=bins, density=True, alpha=0.75, color=C_IMPOSTOR, label=f"Khác người (n={len(impostor):,})")
    ax.hist(genuine, bins=bins, density=True, alpha=0.75, color=C_GENUINE, label=f"Cùng người (n={len(genuine):,})")
    ax.axvspan(genuine.min(), impostor.max(), color=C_ACCENT, alpha=0.12,
               label=f"Vùng chồng lấn [{genuine.min():.2f}, {impostor.max():.2f}]")
    ax.set_xlabel("Cosine similarity")
    ax.set_ylabel("Mật độ")
    ax.set_title(f"Phân bố similarity cùng người / khác người — {tag}")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    path = FIG_DIR / f"{tag}_distribution.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig_roc(fpr, tpr, auc, tag: str) -> Path:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.2))
    ax1.plot(fpr, tpr, color=C_GENUINE, lw=2)
    ax1.plot([0, 1], [0, 1], "--", color=C_ACCENT, lw=1)
    ax1.set_xlabel("FPR"); ax1.set_ylabel("TPR"); ax1.set_title(f"ROC (AUC = {auc:.6f})"); ax1.grid(alpha=0.2)
    # Phóng to góc trái trên: với AUC ~0.999 thì ROC toàn thang nhìn như một góc vuông,
    # không đọc được gì — phần đáng xem nằm ở FPR rất nhỏ.
    ax2.plot(fpr, tpr, color=C_GENUINE, lw=2, marker="o", ms=2)
    ax2.set_xlim(0, 0.02); ax2.set_ylim(0.9, 1.001)
    ax2.set_xlabel("FPR (phóng to)"); ax2.set_ylabel("TPR"); ax2.set_title("Vùng FPR ≤ 2%"); ax2.grid(alpha=0.2)
    fig.suptitle(f"Đường ROC — {tag}", y=1.0)
    fig.tight_layout()
    path = FIG_DIR / f"{tag}_roc.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig_threshold_curves(thresholds, f1s, fars, frrs, chosen: float, tag: str) -> Path:
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(thresholds, f1s, color=C_GENUINE, lw=2, label="F1 macro")
    ax.plot(thresholds, fars, color=C_IMPOSTOR, lw=1.6, ls="--", label="FAR macro")
    ax.plot(thresholds, frrs, color=C_ACCENT, lw=1.6, ls=":", label="FRR macro")
    ax.axvline(chosen, color=C_ACCENT, lw=1, alpha=0.7)
    ax.annotate(f"ngưỡng chọn {chosen:.2f}", xy=(chosen, 0.5), xytext=(chosen + 0.03, 0.55), fontsize=8)
    ax.set_xlabel("Ngưỡng similarity"); ax.set_ylabel("Giá trị")
    ax.set_title(f"Độ nhạy theo ngưỡng — {tag}")
    ax.legend(fontsize=8); ax.grid(alpha=0.2)
    fig.tight_layout()
    path = FIG_DIR / f"{tag}_threshold.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig_tsne(vectors, vector_rows, probe_codes, probe_splits, tag: str) -> Path | None:
    from sklearn.manifold import TSNE

    # `vectors` chỉ chứa ảnh detect được; `vector_rows` ánh xạ từ chỉ số probe sang hàng đó.
    sel = [i for i, s in enumerate(probe_splits) if s == "test" and vector_rows[i] >= 0]
    vecs = vectors[[vector_rows[i] for i in sel]]
    labels = np.array([probe_codes[i] for i in sel])
    if len(vecs) < 30:
        return None
    # perplexity phải nhỏ hơn số mẫu; 30 là mặc định hợp lý cho vài trăm điểm.
    emb = TSNE(n_components=2, perplexity=30, init="pca", random_state=42, max_iter=1000).fit_transform(vecs)

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    uniq = sorted(set(labels))
    cmap = plt.get_cmap("tab20")
    for i, code in enumerate(uniq):
        sel = labels == code
        ax.scatter(emb[sel, 0], emb[sel, 1], s=9, color=cmap(i % 20), label=code, alpha=0.8)
        ax.annotate(code.replace("LFW", ""), (emb[sel, 0].mean(), emb[sel, 1].mean()), fontsize=7, weight="bold")
    ax.set_title(f"t-SNE không gian embedding 512-d ({len(vecs)} ảnh test) — {tag}")
    ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout()
    path = FIG_DIR / f"{tag}_tsne.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig_norm_quality(norms, det_scores, levels, tag: str) -> Path | None:
    """Kiểm chứng tiền đề của B1: norm embedding thô có thật sự đi cùng chất lượng ảnh không?"""
    if not len(levels) or all(v == "" for v in levels):
        return None
    uniq = sorted(set(str(v) for v in levels))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    data = [norms[np.array([str(v) == u for v in levels])] for u in uniq]
    ax1.boxplot(data, tick_labels=uniq, showfliers=False)
    ax1.set_ylabel("Norm embedding thô"); ax1.set_title("Norm theo mức suy giảm")
    ax1.tick_params(axis="x", rotation=30, labelsize=8); ax1.grid(alpha=0.2)

    ax2.scatter(det_scores, norms, s=6, alpha=0.35, color=C_GENUINE)
    r = float(np.corrcoef(det_scores, norms)[0, 1])
    ax2.set_xlabel("det_score (SCRFD)"); ax2.set_ylabel("Norm embedding thô")
    ax2.set_title(f"Tương quan det_score ↔ norm (Pearson r = {r:.3f})"); ax2.grid(alpha=0.2)
    fig.suptitle(f"Tín hiệu chất lượng dùng cho cải tiến B1 — {tag}", y=1.0)
    fig.tight_layout()
    path = FIG_DIR / f"{tag}_quality_signal.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Phân tích hành vi model (Giai đoạn 6B-B3)")
    parser.add_argument("--tag", default="arcface_scrfd_landmark")
    parser.add_argument("--threshold", type=float, default=None, help="mặc định: đọc từ metrics_summary.json")
    parser.add_argument("--no-tsne", action="store_true")
    args = parser.parse_args()

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    data = load(args.tag)
    out_dir = EVAL_DIR / args.tag
    codes = [str(c) for c in data["codes"]]
    probe_codes = [str(c) for c in data["probe_codes"]]
    probe_splits = [str(s) for s in data["probe_splits"]]
    probe_images = [str(s) for s in data["probe_images"]]
    levels = [str(v) for v in data.get("probe_degrade_levels", np.array([""] * len(probe_codes)))]
    scores = data["scores"]
    detected = data["probe_detected"].astype(bool)
    names = code_to_fullname()

    threshold = args.threshold
    if threshold is None:
        summary_path = out_dir / "metrics_summary.json"
        if summary_path.is_file():
            threshold = float(json.loads(summary_path.read_text(encoding="utf-8"))["chosen_threshold"]["threshold"])
        else:
            threshold = 0.35
    print(f"[i] tag={args.tag} · ngưỡng dùng để phân tích = {threshold:.2f}")

    # --- 1. Phân bố + chồng lấn ---
    genuine, impostor = genuine_impostor(scores, probe_codes, probe_splits, codes, detected)
    fpr, tpr, auc = roc_auc(genuine, impostor)
    print(f"[1] {int((~detected).sum())}/{len(detected)} ảnh probe detect TRƯỢT (bị loại khỏi phân bố dưới đây, "
          f"vẫn tính là bị từ chối ở phần chỉ số)")
    print(f"    intra {genuine.mean():.4f}±{genuine.std():.4f} (min {genuine.min():.4f}) · "
          f"inter {impostor.mean():.4f}±{impostor.std():.4f} (max {impostor.max():.4f}) · AUC {auc:.6f}")
    p1 = fig_distribution(genuine, impostor, args.tag)
    p2 = fig_roc(fpr, tpr, auc, args.tag)

    # --- 2. Chỉ số theo từng điều kiện ---
    condition_rows = []
    if any(v for v in levels):
        print("\n[2] Chỉ số theo điều kiện (chỉ tính trên ảnh test của điều kiện đó):")
        print(f"    {'điều kiện':<16}{'n':>6}{'recall':>9}{'intra_mean':>12}{'intra_min':>11}{'detect sót':>11}")
        for level in sorted(set(levels)):
            sel = [i for i, v in enumerate(levels) if v == level and probe_splits[i] == "test"]
            if not sel:
                continue
            idx = {c: i for i, c in enumerate(codes)}
            # recall tính trên TOÀN BỘ ảnh của điều kiện (ảnh detect trượt = không nhận ra);
            # intra chỉ tính trên ảnh detect được (điểm -1 giả không phải similarity thật).
            best = np.array([codes[int(np.argmax(scores[i]))] if scores[i].max() >= threshold else None for i in sel])
            recall = float(np.mean([b == probe_codes[i] for b, i in zip(best, sel)]))
            det_sel = [i for i in sel if detected[i] and probe_codes[i] in idx]
            own = np.array([scores[i, idx[probe_codes[i]]] for i in det_sel]) if det_sel else np.array([np.nan])
            miss = len(sel) - len(det_sel)
            print(f"    {level:<16}{len(sel):>6}{recall:>9.4f}{own.mean():>12.4f}{own.min():>11.4f}{miss:>10}")
            condition_rows.append({"condition": level, "n": len(sel), "recall": round(recall, 4),
                                   "intra_mean": round(float(own.mean()), 4), "intra_min": round(float(own.min()), 4),
                                   "detect_missed": miss})
        with (out_dir / "by_condition.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["condition", "n", "recall", "intra_mean", "intra_min", "detect_missed"])
            writer.writeheader()
            writer.writerows(condition_rows)

    # --- 3. Tín hiệu chất lượng (tiền đề B1) ---
    # Phép kiểm ĐÚNG cho tiền đề của B1 không phải "norm có tương quan với det_score" (hai
    # mạng khác nhau, hai thứ khác nhau), mà là: **norm có dự báo được ảnh đó sẽ khớp tốt
    # hay không**. Vì trọng số chỉ có ích khi nó tương quan với KẾT QUẢ, không phải với một
    # tín hiệu trung gian.
    det_rows = np.flatnonzero(detected)
    p3 = fig_norm_quality(data["probe_norms"][det_rows], data["probe_det_scores"][det_rows],
                          [levels[i] for i in det_rows], args.tag)
    r_norm_det = float(np.corrcoef(data["probe_det_scores"][det_rows], data["probe_norms"][det_rows])[0, 1])

    idx_map = {c: i for i, c in enumerate(codes)}
    test_rows = [i for i, s in enumerate(probe_splits) if s == "test" and probe_codes[i] in idx_map and detected[i]]
    own_sim = np.array([scores[i, idx_map[probe_codes[i]]] for i in test_rows])
    norms_test = data["probe_norms"][test_rows]
    dets_test = data["probe_det_scores"][test_rows]
    r_norm_sim = float(np.corrcoef(norms_test, own_sim)[0, 1])
    r_det_sim = float(np.corrcoef(dets_test, own_sim)[0, 1])
    r_combo_sim = float(np.corrcoef(norms_test * dets_test, own_sim)[0, 1])

    print(f"\n[3] Tín hiệu chất lượng — tiền đề của cải tiến B1:")
    print(f"    r(norm, similarity đúng người)      = {r_norm_sim:+.4f}")
    print(f"    r(det_score, similarity đúng người) = {r_det_sim:+.4f}")
    print(f"    r(det_score × norm, similarity)     = {r_combo_sim:+.4f}  <- đại lượng B1 thực dùng làm trọng số")
    print(f"    r(det_score, norm)                  = {r_norm_det:+.4f}")
    verdict = ("ỦNG HỘ" if r_combo_sim > 0.3 else "ủng hộ YẾU" if r_combo_sim > 0.15 else "KHÔNG ủng hộ")
    print(f"    -> {verdict} giả thuyết norm mang tín hiệu chất lượng (MagFace/AdaFace)")
    if any(v for v in levels):
        print(f"    Norm trung bình theo điều kiện: " + " · ".join(
            f"{lv} {float(np.mean(data['probe_norms'][[i for i, v in enumerate(levels) if v == lv and detected[i]]])):.1f}"
            for lv in sorted(set(levels))))

    # --- 4. Gallery ca sai ---
    result = evaluate_scores(scores, probe_codes, probe_splits, codes, threshold)
    errors = []
    for row, (code, split) in enumerate(zip(probe_codes, probe_splits)):
        if not detected[row]:
            # Detect trượt: hệ thống không hề nhìn thấy khuôn mặt -> với người đã enroll đây là
            # một ca BỎ SÓT thật sự, phải nằm trong gallery ca sai; với người lạ lại là kết quả đúng.
            if split == "test":
                errors.append({"image": probe_images[row], "true_code": code, "true_name": names.get(code, ""),
                               "kind": "DETECT_TRUOT", "predicted": "UNKNOWN", "best_sim": -1.0, "own_sim": "",
                               "level": levels[row], "detail": "detector không tìm thấy khuôn mặt nào",
                               "det_score": 0.0, "emb_norm": 0.0})
            continue
        best_j = int(np.argmax(scores[row]))
        best_sim = float(scores[row, best_j])
        predicted = codes[best_j] if best_sim >= threshold else None
        if split == "test":
            if predicted is None:
                kind, detail = "TU_CHOI_NHAM", f"điểm cao nhất {best_sim:.4f} < ngưỡng {threshold:.2f}"
            elif predicted != code:
                kind, detail = "NHAN_SAI_DANH_TINH", f"nhận thành {predicted} ({names.get(predicted,'')}) điểm {best_sim:.4f}"
            else:
                continue
            own = float(scores[row, codes.index(code)]) if code in codes else float("nan")
            errors.append({"image": probe_images[row], "true_code": code, "true_name": names.get(code, ""),
                           "kind": kind, "predicted": predicted or "UNKNOWN", "best_sim": round(best_sim, 4),
                           "own_sim": round(own, 4), "level": levels[row], "detail": detail,
                           "det_score": round(float(data["probe_det_scores"][row]), 4),
                           "emb_norm": round(float(data["probe_norms"][row]), 3)})
        elif predicted is not None:
            errors.append({"image": probe_images[row], "true_code": code, "true_name": "(người lạ)",
                           "kind": "NHAN_NHAM_NGUOI_LA", "predicted": predicted, "best_sim": round(best_sim, 4),
                           "own_sim": "", "level": levels[row],
                           "detail": f"người lạ bị nhận thành {predicted} ({names.get(predicted,'')})",
                           "det_score": round(float(data["probe_det_scores"][row]), 4),
                           "emb_norm": round(float(data["probe_norms"][row]), 3)})

    if errors:
        with (out_dir / "error_gallery.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(errors[0].keys()))
            writer.writeheader()
            writer.writerows(sorted(errors, key=lambda e: e["best_sim"]))
    print(f"\n[4] {len(errors)} ca sai tại ngưỡng {threshold:.2f} "
          f"(detect trượt {sum(1 for e in errors if e['kind']=='DETECT_TRUOT')}, "
          f"từ chối nhầm {sum(1 for e in errors if e['kind']=='TU_CHOI_NHAM')}, "
          f"sai danh tính {sum(1 for e in errors if e['kind']=='NHAN_SAI_DANH_TINH')}, "
          f"người lạ lọt {sum(1 for e in errors if e['kind']=='NHAN_NHAM_NGUOI_LA')}) -> error_gallery.csv")
    for e in sorted(errors, key=lambda e: e["best_sim"])[:5]:
        print(f"    {e['image']:<34}{e['kind']:<20}{e['detail']}"
              + (f" · mức suy giảm {e['level']}" if e["level"] else ""))

    # --- 5. t-SNE ---
    p4 = None if args.no_tsne else fig_tsne(data["probe_vectors"], data["probe_vector_rows"], probe_codes, probe_splits, args.tag)

    # --- 6. Độ nhạy ngưỡng ---
    grid = np.round(np.arange(0.20, 0.801, 0.01), 4)
    rows = [evaluate_scores(scores, probe_codes, probe_splits, codes, float(t)) for t in grid]
    p5 = fig_threshold_curves(grid, [r.macro_f1 for r in rows], [r.macro_far for r in rows],
                              [r.macro_frr for r in rows], threshold, args.tag)

    report = {
        "tag": args.tag, "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "threshold": threshold,
        "separation": {"intra_mean": round(float(genuine.mean()), 4), "intra_min": round(float(genuine.min()), 4),
                       "inter_mean": round(float(impostor.mean()), 4), "inter_max": round(float(impostor.max()), 4),
                       "auc": round(auc, 6)},
        "quality_signal": {
            "r_norm_vs_own_similarity": round(r_norm_sim, 4),
            "r_detscore_vs_own_similarity": round(r_det_sim, 4),
            "r_product_vs_own_similarity": round(r_combo_sim, 4),
            "r_detscore_vs_norm": round(r_norm_det, 4),
            "verdict": verdict,
        },
        "by_condition": condition_rows,
        "n_errors": len(errors),
        "error_breakdown": {k: sum(1 for e in errors if e["kind"] == k)
                            for k in ("DETECT_TRUOT", "TU_CHOI_NHAM", "NHAN_SAI_DANH_TINH", "NHAN_NHAM_NGUOI_LA")},
        "n_detect_missed": int((~detected).sum()),
        "macro_f1_at_threshold": round(result.macro_f1, 4),
        "figures": [str(p) for p in (p1, p2, p3, p4, p5) if p],
    }
    (out_dir / "behavior_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n[✓] Hình đã lưu:")
    for p in (p1, p2, p3, p4, p5):
        if p:
            print(f"    {p}")
    print(f"    {out_dir/'behavior_report.json'}")


if __name__ == "__main__":
    main()
