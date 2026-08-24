"""Giai đoạn 6B-B1 — Quét ngưỡng OFFLINE từ file điểm thô của 02_evaluate.py (AC#5, FR-08).

KHÔNG chạy lại model: mọi con số ở đây suy ra từ `data/eval/<tag>/embeddings.npz`. Nhờ vậy
quét 61 ngưỡng chỉ mất vài giây và tái lập được y hệt.

Ba loại số, đừng lẫn lộn:
  1. ĐỘC LẬP NGƯỠNG (mạnh nhất về học thuật): phân bố similarity intra/inter, ROC + AUC,
     EER. Đây mới là "khả năng phân biệt của model" — docs/09 §3.C.
  2. PHỤ THUỘC NGƯỠNG: Accuracy/Precision/Recall/F1/FAR/FRR. Chỉ là CÔNG CỤ ĐO để chọn
     một điểm vận hành, không phải kết quả cuối của đồ án (docs/09 §2).
  3. ĐỘ NHẠY: F1 thay đổi ra sao quanh ngưỡng đã chọn — phẳng = bền vững, dốc = ăn may.

Mọi chỉ số MACRO-average theo danh tính (tập test LFW lệch 10-190 ảnh/người).

Chạy:
  conda run -n tttn python notebooks/06_threshold_metrics.py
  conda run -n tttn python notebooks/06_threshold_metrics.py --tag arcface_scrfd_landmark --apply
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

import numpy as np

from eval_common import EVAL_DIR, code_to_fullname, evaluate_scores, genuine_impostor, roc_auc

FAR_BUDGET_PRIMARY = 0.01
FAR_BUDGET_FALLBACK = 0.05


def load_scores(tag: str) -> dict:
    npz_path = EVAL_DIR / tag / "embeddings.npz"
    if not npz_path.is_file():
        raise SystemExit(f"[x] Thiếu {npz_path} — chạy notebooks/02_evaluate.py --tag {tag} trước.")
    data = np.load(npz_path, allow_pickle=False)
    return {
        "scores": data["scores"],
        "codes": [str(c) for c in data["codes"]],
        "probe_codes": [str(c) for c in data["probe_codes"]],
        "probe_splits": [str(s) for s in data["probe_splits"]],
        "probe_images": [str(s) for s in data["probe_images"]],
        "probe_detected": data["probe_detected"].astype(bool),
    }


def pick_threshold(rows: list, far_budget: float):
    """Chọn ngưỡng: F1 macro lớn nhất trong vùng FAR ≤ budget.

    Trên dữ liệu dễ như LFW, F1 thường ĐẠT CỰC ĐẠI TRÊN CẢ MỘT DẢI ngưỡng (plateau). Lấy
    `max()` trần sẽ rơi đúng vào MÉP TRÁI của dải — điểm vận hành tệ nhất có thể trong số
    các điểm tối ưu, vì chỉ cần phân bố điểm dịch nhẹ (đổi camera, đổi ánh sáng) là tụt
    khỏi vùng an toàn. Vì vậy chọn ĐIỂM GIỮA dải cực đại: cùng F1 nhưng cách xa cả hai mép
    nhất, tức bền vững nhất với sai lệch phân bố.
    """
    candidates = [r for r in rows if r.macro_far <= far_budget]
    if not candidates:
        return None, far_budget, None
    best_f1 = max(r.macro_f1 for r in candidates)
    plateau = [r for r in candidates if best_f1 - r.macro_f1 < 1e-9]
    chosen = plateau[len(plateau) // 2]
    return chosen, far_budget, (plateau[0].threshold, plateau[-1].threshold)


def main() -> None:
    parser = argparse.ArgumentParser(description="Quét ngưỡng + chỉ số macro (Giai đoạn 6B-B1)")
    parser.add_argument("--tag", default="arcface_scrfd_landmark")
    parser.add_argument("--start", type=float, default=0.20)
    parser.add_argument("--stop", type=float, default=0.80)
    parser.add_argument("--step", type=float, default=0.01)
    parser.add_argument("--apply", action="store_true", help="ghi ngưỡng đã chọn vào SystemConfig.matching_threshold")
    args = parser.parse_args()

    data = load_scores(args.tag)
    scores, codes = data["scores"], data["codes"]
    out_dir = EVAL_DIR / args.tag
    names = code_to_fullname()

    # --- 1. Số ĐỘC LẬP NGƯỠNG ---
    genuine, impostor = genuine_impostor(scores, data["probe_codes"], data["probe_splits"], codes, data["probe_detected"])
    fpr, tpr, auc = roc_auc(genuine, impostor)
    overlap_lo, overlap_hi = float(impostor.max()), float(genuine.min())
    # Tỉ lệ chồng lấn: phần cặp cùng người có điểm THẤP hơn cặp khác người cao nhất, và ngược lại
    overlap_genuine = float((genuine <= impostor.max()).mean())
    overlap_impostor = float((impostor >= genuine.min()).mean())

    n_missed = int((~data["probe_detected"]).sum())
    print(f"[1] Độc lập ngưỡng — genuine {len(genuine)} cặp, impostor {len(impostor)} cặp "
          f"(bỏ {n_missed} ảnh detect trượt khỏi phân bố; chúng vẫn tính là TỪ CHỐI ở nhóm chỉ số dưới)")
    print(f"    intra  mean={genuine.mean():.4f} std={genuine.std():.4f} min={genuine.min():.4f}")
    print(f"    inter  mean={impostor.mean():.4f} std={impostor.std():.4f} max={impostor.max():.4f}")
    print(f"    AUC = {auc:.6f}")
    print(f"    Vùng chồng lấn [{overlap_hi:.4f}, {overlap_lo:.4f}] — "
          f"{overlap_genuine*100:.2f}% cặp cùng người và {overlap_impostor*100:.4f}% cặp khác người rơi vào đó")

    # --- 2. Quét ngưỡng ---
    thresholds = np.round(np.arange(args.start, args.stop + 1e-9, args.step), 4)
    rows = [evaluate_scores(scores, data["probe_codes"], data["probe_splits"], codes, float(t)) for t in thresholds]

    sweep_path = out_dir / "threshold_sweep.csv"
    with sweep_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].as_row().keys()))
        writer.writeheader()
        for r in rows:
            writer.writerow(r.as_row())

    # EER từ chính bảng quét (điểm FAR ≈ FRR)
    eer_row = min(rows, key=lambda r: abs(r.macro_far - r.macro_frr))

    chosen, budget_used, plateau = pick_threshold(rows, FAR_BUDGET_PRIMARY)
    if chosen is None:
        chosen, budget_used, plateau = pick_threshold(rows, FAR_BUDGET_FALLBACK)
        note = (f"Không có ngưỡng nào đạt FAR ≤ {FAR_BUDGET_PRIMARY:.0%} -> nới lên {FAR_BUDGET_FALLBACK:.0%} "
                f"theo đúng quy tắc đã ghi trong docs/08-ExecutionPlan.md")
    else:
        note = f"F1 macro lớn nhất trong vùng FAR ≤ {FAR_BUDGET_PRIMARY:.0%}, lấy điểm GIỮA dải cực đại"
    if chosen is None:
        raise SystemExit("[x] Không ngưỡng nào đạt cả 2 mức FAR — xem lại dữ liệu.")

    print(f"\n[2] Quét {len(rows)} ngưỡng [{args.start}, {args.stop}] bước {args.step} -> {sweep_path.name}")
    print(f"    {note}")
    if plateau:
        print(f"    Dải ngưỡng cùng đạt F1 cực đại: [{plateau[0]:.2f}, {plateau[1]:.2f}]")
    print(f"    NGƯỠNG CHỌN = {chosen.threshold:.2f}")
    print(f"    macro F1={chosen.macro_f1:.4f} (±{chosen.std_f1:.4f} giữa 20 danh tính) · "
          f"P={chosen.macro_precision:.4f} · R={chosen.macro_recall:.4f}")
    print(f"    FAR={chosen.macro_far:.4f} · FRR={chosen.macro_frr:.4f} · nhận sai danh tính={chosen.misid_rate:.4f}")
    print(f"    (micro accuracy {chosen.micro_accuracy:.4f} — chỉ để đối chiếu, KHÔNG dùng làm số chính)")
    print(f"    EER ≈ {(eer_row.macro_far + eer_row.macro_frr)/2:.4f} tại ngưỡng {eer_row.threshold:.2f}")

    # --- 3. Độ nhạy quanh ngưỡng đã chọn ---
    def f1_at(t: float) -> float:
        return min(rows, key=lambda r: abs(r.threshold - t)).macro_f1

    sensitivity = {f"{d:+.2f}": round(f1_at(chosen.threshold + d) - chosen.macro_f1, 4) for d in (-0.10, -0.05, 0.05, 0.10)}
    print(f"\n[3] Độ nhạy F1 quanh ngưỡng chọn: {sensitivity}")
    flat = max(abs(v) for v in sensitivity.values()) < 0.05
    print(f"    -> đường F1 {'PHẲNG (hệ thống bền vững với sai lệch ngưỡng)' if flat else 'DỐC (số đẹp phụ thuộc mạnh vào ngưỡng)'}")

    # --- 4. Bảng chi tiết từng danh tính tại ngưỡng đã chọn ---
    per_id_path = out_dir / "per_identity.csv"
    with per_id_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["code", "full_name", "n_test", "tp", "fn_reject", "fn_misid", "fp", "precision", "recall", "f1"])
        for m in sorted(chosen.per_identity, key=lambda m: m.f1):
            writer.writerow([
                m.code, names.get(m.code, ""), m.n, m.tp, m.fn_reject, m.fn_misid, m.fp,
                round(m.precision, 4), round(m.recall, 4), round(m.f1, 4),
            ])
    worst = sorted(chosen.per_identity, key=lambda m: m.f1)[:3]
    print(f"\n[4] 3 danh tính yếu nhất: " + ", ".join(f"{m.code} {names.get(m.code,'')} F1={m.f1:.3f}" for m in worst))

    summary = {
        "tag": args.tag,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "threshold_independent": {
            "auc": round(auc, 6),
            "genuine": {"n": int(len(genuine)), "mean": round(float(genuine.mean()), 4),
                        "std": round(float(genuine.std()), 4), "min": round(float(genuine.min()), 4)},
            "impostor": {"n": int(len(impostor)), "mean": round(float(impostor.mean()), 4),
                         "std": round(float(impostor.std()), 4), "max": round(float(impostor.max()), 4)},
            "overlap_region": [round(overlap_hi, 4), round(overlap_lo, 4)],
            "overlap_genuine_ratio": round(overlap_genuine, 6),
            "overlap_impostor_ratio": round(overlap_impostor, 6),
            "eer": round((eer_row.macro_far + eer_row.macro_frr) / 2, 4),
            "eer_threshold": round(eer_row.threshold, 4),
        },
        "chosen_threshold": chosen.as_row(),
        "f1_max_plateau": [round(plateau[0], 4), round(plateau[1], 4)] if plateau else None,
        "far_budget_used": budget_used,
        "selection_note": note,
        "f1_sensitivity": sensitivity,
        "f1_curve_flat": bool(flat),
    }
    (out_dir / "metrics_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    np.savez_compressed(out_dir / "curves.npz", fpr=fpr, tpr=tpr, genuine=genuine, impostor=impostor,
                        thresholds=np.array([r.threshold for r in rows]),
                        macro_f1=np.array([r.macro_f1 for r in rows]),
                        macro_far=np.array([r.macro_far for r in rows]),
                        macro_frr=np.array([r.macro_frr for r in rows]))

    if args.apply:
        import sys

        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
        from app.core.database import SessionLocal
        from app.models.system_config import SystemConfig

        db = SessionLocal()
        try:
            cfg = db.get(SystemConfig, "matching_threshold")
            old = cfg.config_value if cfg else None
            if cfg is None:
                db.add(SystemConfig(config_key="matching_threshold", config_value=f"{chosen.threshold:.2f}"))
            else:
                cfg.config_value = f"{chosen.threshold:.2f}"
            db.commit()
            print(f"\n[✓] Đã ghi SystemConfig.matching_threshold: {old} -> {chosen.threshold:.2f} (AC#5)")
        finally:
            db.close()
    else:
        print(f"\n[i] Chưa ghi vào DB. Thêm --apply để cập nhật SystemConfig.matching_threshold = {chosen.threshold:.2f}")

    print(f"[✓] {sweep_path.name} · {per_id_path.name} · metrics_summary.json · curves.npz")


if __name__ == "__main__":
    main()
