"""Giai đoạn 6B-B2 — BẢNG ABLATION: đóng góp của nhóm, cộng dồn từng bước.

    baseline (frame cuối)  ->  +B1 gộp đều  ->  +B1 gộp theo chất lượng  ->  +B1+B2 cohort

Điểm quan trọng về phương pháp: script này gọi THẲNG hàm production
`app.services.matching.fuse_embeddings` / `cohort_normalize` — nghĩa là bảng ablation đo
đúng đoạn mã đang chạy trong hệ thống, không phải một bản cài lại riêng cho báo cáo.

Cách mô phỏng chuỗi n-frame trên ảnh tĩnh (nêu rõ trong quyển, đây là hạn chế cần thành thật):
guard n-frame ngoài đời gom 3 KHUNG HÌNH LIÊN TIẾP của cùng một người. LFW là ảnh tĩnh
nên script gom 3 ẢNH KHÁC NHAU của cùng danh tính thành một "chuỗi". Đây là phép thử KHẮT
KHE HƠN thực tế: 3 ảnh LFW chụp ở 3 bối cảnh/thời điểm khác nhau, biến thiên lớn hơn nhiều
so với 3 frame cách nhau ~40 ms từ một webcam. Nếu hợp nhất có lợi ở đây thì ngoài đời còn
lợi hơn — chiều sai lệch của phép mô phỏng nằm về phía an toàn.

Nhóm ĐỐI CHỨNG bắt buộc: "+B1 gộp đều" (trung bình cộng không trọng số). Không có dòng này
thì không tách được phần lợi do *có nhiều frame hơn* với phần lợi do *biết chọn frame tốt* —
mà đóng góp thật sự của nhóm nằm ở vế thứ hai.

Chạy:
  conda run -n tttn python notebooks/07_ablation.py
  conda run -n tttn python notebooks/07_ablation.py --burst 3 --tag arcface_scrfd_landmark
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

from eval_common import EVAL_DIR, evaluate_predictions, genuine_impostor, l2_normalize, roc_auc

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.services.matching import cohort_normalize, fuse_embeddings, quality_weights  # noqa: E402

FAR_BUDGET = 0.01


def load(tag: str) -> dict:
    path = EVAL_DIR / tag / "embeddings.npz"
    if not path.is_file():
        raise SystemExit(f"[x] Thiếu {path} — chạy notebooks/02_evaluate.py trước.")
    d = np.load(path, allow_pickle=False)
    return {k: d[k] for k in d.files}


def build_bursts(codes_arr: np.ndarray, splits_arr: np.ndarray, images_arr: np.ndarray, burst: int) -> list[list[int]]:
    """Gom probe thành các chuỗi `burst` ảnh của CÙNG một danh tính, không chồng lấn.
    Giữ nguyên thứ tự tên file để lần chạy nào cũng ra đúng cùng cách gom."""
    groups: dict[tuple[str, str], list[int]] = {}
    for i, (split, code) in enumerate(zip(splits_arr, codes_arr)):
        groups.setdefault((str(split), str(code)), []).append(i)

    bursts: list[list[int]] = []
    for key in sorted(groups):
        rows = sorted(groups[key], key=lambda i: str(images_arr[i]))
        for start in range(0, len(rows), burst):
            bursts.append(rows[start : start + burst])
    return bursts


def identity_scores(vectors: np.ndarray, gallery: np.ndarray, owners: np.ndarray, codes: list[str]) -> np.ndarray:
    sims = vectors @ gallery.T
    out = np.full((vectors.shape[0], len(codes)), -1.0, dtype=np.float32)
    for j, code in enumerate(codes):
        mask = owners == code
        if mask.any():
            out[:, j] = sims[:, mask].max(axis=1)
    # Chuỗi rỗng (vector 0) cho similarity 0 với mọi người — ép về -1 để chắc chắn nằm dưới
    # mọi ngưỡng dương, tức luôn được tính là "bị từ chối" chứ không phải "điểm 0 hợp lệ".
    dead = ~np.any(vectors, axis=1)
    out[dead] = -1.0
    return out


def separation_stats(scores: np.ndarray, burst_codes: list[str], burst_splits: list[str], codes: list[str]) -> dict:
    """Hai con số ĐỘC LẬP NGƯỠNG, cần có vì F1 chạm trần rất sớm trên dữ liệu này:
      - `intra_mean`: similarity trung bình với ĐÚNG danh tính -> đo trực tiếp chất lượng
        vector đại diện, tức đúng thứ mà cải tiến B1 tác động vào.
      - `auc`: khả năng phân biệt tổng thể.
    Khi F1 của hai cấu hình đều bằng 1.0000, hai cột này vẫn còn phân biệt được cái nào tốt hơn.
    """
    # Chuỗi rỗng (mọi điểm = -1) không phải similarity thật -> loại khỏi phân bố, nhưng vẫn
    # nằm trong nhóm chỉ số nhận dạng dưới dạng "bị từ chối".
    alive = np.asarray([bool(np.any(scores[r] > -1.0)) for r in range(scores.shape[0])])
    genuine_arr, impostor_arr = genuine_impostor(scores, burst_codes, burst_splits, codes, alive)
    _fpr, _tpr, auc = roc_auc(genuine_arr, impostor_arr)
    return {
        "intra_mean": float(genuine_arr.mean()),
        "intra_min": float(genuine_arr.min()),
        "inter_max": float(impostor_arr.max()),
        "margin": float(genuine_arr.mean() - impostor_arr.mean()),
        "auc": auc,
    }


def sweep_threshold(scores: np.ndarray, burst_codes, burst_splits, codes, grid) -> tuple[float, object]:
    """Chọn ngưỡng theo đúng quy tắc của 06_threshold_metrics.py (F1 macro lớn nhất trong
    vùng FAR ≤ 1%, lấy GIỮA dải cực đại). Mỗi biến thể phải có ngưỡng RIÊNG vì thang điểm
    của chúng khác nhau — dùng chung một ngưỡng là lỗi phương pháp, không phải tiết kiệm."""
    rows = []
    for t in grid:
        best_idx = np.argmax(scores, axis=1)
        best = scores[np.arange(len(scores)), best_idx]
        predicted = [codes[i] if s >= t else None for i, s in zip(best_idx, best)]
        rows.append((float(t), evaluate_predictions(predicted, burst_codes, burst_splits, codes, float(t))))
    ok = [r for r in rows if r[1].macro_far <= FAR_BUDGET] or rows
    best_f1 = max(r[1].macro_f1 for r in ok)
    plateau = [r for r in ok if best_f1 - r[1].macro_f1 < 1e-9]
    return plateau[len(plateau) // 2]


def main() -> None:
    parser = argparse.ArgumentParser(description="Bảng ablation B1/B2 (Giai đoạn 6B)")
    parser.add_argument("--tag", default="arcface_scrfd_landmark")
    parser.add_argument("--burst", type=int, default=3, help="số frame mỗi chuỗi (mặc định 3 = guard n-frame)")
    parser.add_argument("--power", type=float, default=4.0, help="số mũ độ nhọn của trọng số chất lượng (B1)")
    parser.add_argument("--power-sweep", action="store_true", help="quét số mũ để chọn độ nhọn hợp lý")
    # Mặc định `det_x_norm` + p = 4.0 khớp đúng cấu hình production (matching.py::QUALITY_POWER).
    # Đây là kết luận rút ra từ chính phép quét bên dưới: nguồn `norm` đơn thuần nâng được
    # intra_mean nhưng LÀM XẤU ca tệ nhất (intra_min 0.2181 -> 0.1857 khi p tăng), còn
    # `det_x_norm` nâng đồng thời cả F1 (0.9882 -> 0.9953) lẫn intra_min (-> 0.2534). Lý do
    # hợp lý: det_score thấp báo hiệu chính detector cũng thấy khuôn mặt mơ hồ — đúng những
    # frame mà embedding dễ rác nhất — nên nhân thêm nó bảo vệ được trường hợp xấu nhất.
    parser.add_argument("--weight-source", choices=("norm", "det", "det_x_norm"), default="det_x_norm",
                        help="tín hiệu chất lượng dùng làm trọng số B1")
    args = parser.parse_args()

    data = load(args.tag)
    codes = [str(c) for c in data["codes"]]
    gallery, owners = data["gallery"], data["gallery_owners"]
    vector_rows = data["probe_vector_rows"]  # probe row -> hàng trong probe_vectors (-1 = detect trượt)
    all_vectors = data["probe_vectors"]  # đã L2-normalize
    norms, det_scores = data["probe_norms"], data["probe_det_scores"]

    def vec(i: int) -> np.ndarray | None:
        return all_vectors[vector_rows[i]] if vector_rows[i] >= 0 else None

    bursts = build_bursts(data["probe_codes"], data["probe_splits"], data["probe_images"], args.burst)
    burst_codes = [str(data["probe_codes"][b[0]]) for b in bursts]
    burst_splits = [str(data["probe_splits"][b[0]]) for b in bursts]
    sizes = np.array([len(b) for b in bursts])
    n_dead = sum(1 for b in bursts if all(vector_rows[i] < 0 for i in b))
    print(f"[i] {len(vector_rows)} ảnh probe -> {len(bursts)} chuỗi (kích thước trung bình {sizes.mean():.2f}, "
          f"{int((sizes == args.burst).sum())} chuỗi đủ {args.burst} ảnh, "
          f"{n_dead} chuỗi KHÔNG detect được frame nào -> luôn tính là bị từ chối)")

    # --- Bốn cách sinh vector đại diện cho một chuỗi ---
    # Chuỗi không detect được frame nào -> vector 0, mọi similarity thành 0 và luôn nằm dưới
    # ngưỡng, tức bị tính là TỪ CHỐI. Không được bỏ chuỗi đó ra khỏi mẫu số (xem 02_evaluate.py).
    dim = all_vectors.shape[1]
    zero = np.zeros(dim, dtype=np.float32)

    def last_detected(b: list[int]) -> np.ndarray:
        """Hành vi code cũ: dùng embedding của frame CUỐI — chính xác hơn là frame cuối CÓ
        detect được, vì frame không detect được thì luồng WS không sinh embedding nào cả."""
        for i in reversed(b):
            v = vec(i)
            if v is not None:
                return v
        return zero

    def fused(b: list[int], weights_fn) -> np.ndarray:
        rows = [i for i in b if vector_rows[i] >= 0]
        if not rows:
            return zero
        return fuse_embeddings([vec(i) for i in rows], weights_fn(rows))

    variants: dict[str, np.ndarray] = {}
    variants["baseline"] = np.stack([last_detected(b) for b in bursts])
    variants["b1_mean"] = np.stack([fused(b, lambda rows: None) for b in bursts])
    # Ba nguồn tín hiệu chất lượng khả dĩ. Phân tích B3 (08_behavior_analysis.py) đo được
    # r(norm, similarity đúng người) = +0.42 nhưng r(det_score, ...) chỉ +0.14 -> nhân thêm
    # det_score có thể đang PHA LOÃNG tín hiệu tốt bằng một tín hiệu kém. Không đoán, đo luôn.
    QUALITY_SOURCES = {
        "norm": lambda i: float(norms[i]),
        "det": lambda i: float(det_scores[i]),
        "det_x_norm": lambda i: float(det_scores[i] * norms[i]),
    }

    def fuse_with(power: float, source: str = "norm") -> np.ndarray:
        signal = QUALITY_SOURCES[source]
        return np.stack(
            [fused(b, lambda rows: quality_weights([signal(i) for i in rows], power)) for b in bursts]
        )

    def fuse_with_power(power: float) -> np.ndarray:
        return fuse_with(power, args.weight_source)

    variants["b1_quality"] = fuse_with_power(args.power)
    variants["b1_quality_b2"] = variants["b1_quality"]  # cùng vector, KHÁC luật quyết định

    grid = np.round(np.arange(0.20, 0.801, 0.01), 4)
    results, table = {}, []

    # --- Quét độ nhọn của trọng số ---
    # `det_score × norm` dao động khá hẹp giữa các frame, nên trọng số tuyến tính (mũ 1)
    # gần như là trung bình đều. Nâng lên luỹ thừa p làm khoảng cách giữa frame tốt và frame
    # xấu giãn ra: p = 0 chính là trung bình đều, p -> ∞ là "chỉ lấy frame tốt nhất". Quét p
    # để thấy rõ phần đóng góp thật sự đến từ TRỌNG SỐ chứ không phải từ việc gộp.
    if args.power_sweep:
        print("\n=== Quét NGUỒN tín hiệu chất lượng × độ nhọn p (chỉ số intra_mean) ===")
        print(f"{'p':>6}" + "".join(f"{src:>14}" for src in QUALITY_SOURCES))
        for p in (0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0):
            cells = []
            for src in QUALITY_SOURCES:
                sc = identity_scores(l2_normalize(fuse_with(p, src)), gallery, owners, codes)
                cells.append(separation_stats(sc, burst_codes, burst_splits, codes)["intra_mean"])
            marker = "  <- p = 0: mọi nguồn đều thành trung bình đều (dòng đối chứng)" if p == 0 else ""
            print(f"{p:>6.1f}" + "".join(f"{c:>14.4f}" for c in cells) + marker)

        print(f"\n=== Chi tiết theo p với nguồn đang chọn ('{args.weight_source}') ===")
        print(f"{'p':>6}{'intra_mean':>12}{'intra_min':>11}{'AUC':>11}{'F1 macro':>11}")
        for p in (0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0):
            sc = identity_scores(l2_normalize(fuse_with_power(p)), gallery, owners, codes)
            st = separation_stats(sc, burst_codes, burst_splits, codes)
            _t, r = sweep_threshold(sc, burst_codes, burst_splits, codes, grid)
            print(f"{p:>6.1f}{st['intra_mean']:>12.4f}{st['intra_min']:>11.4f}{st['auc']:>11.6f}{r.macro_f1:>11.4f}")

    for name in ("baseline", "b1_mean", "b1_quality"):
        scores = identity_scores(l2_normalize(variants[name]), gallery, owners, codes)
        threshold, res = sweep_threshold(scores, burst_codes, burst_splits, codes, grid)
        stats = separation_stats(scores, burst_codes, burst_splits, codes)
        results[name] = {"threshold": threshold, "result": res, "scores": scores, "stats": stats}
        table.append((name, threshold, res))

    # --- B2: giữ vector của B1, đổi LUẬT quyết định (thêm điều kiện cohort z-score) ---
    scores_b1 = results["b1_quality"]["scores"]
    t_raw = results["b1_quality"]["threshold"]
    z_matrix = np.zeros_like(scores_b1)
    for row in range(scores_b1.shape[0]):
        z = cohort_normalize({j: float(scores_b1[row, j]) for j in range(len(codes))})
        if z:
            z_matrix[row] = [z[j] for j in range(len(codes))]

    best_z_choice = None
    for t_z in np.round(np.arange(0.0, 10.01, 0.25), 3):
        best_idx = np.argmax(scores_b1, axis=1)
        predicted = [
            codes[i] if (scores_b1[r, i] >= t_raw and z_matrix[r, i] >= t_z) else None
            for r, i in enumerate(best_idx)
        ]
        res = evaluate_predictions(predicted, burst_codes, burst_splits, codes, t_raw)
        if res.macro_far <= FAR_BUDGET and (best_z_choice is None or res.macro_f1 > best_z_choice[1].macro_f1):
            best_z_choice = (float(t_z), res)
    if best_z_choice is None:
        raise SystemExit("[x] B2: không mức z nào đạt FAR ≤ 1% — xem lại dữ liệu.")
    t_z, res_b2 = best_z_choice
    results["b1_quality_b2"] = {
        "threshold": t_raw,
        "z_threshold": t_z,
        "result": res_b2,
        "stats": separation_stats(z_matrix, burst_codes, burst_splits, codes),  # trên THANG z, không so trực tiếp với 3 dòng trên
    }
    table.append(("b1_quality_b2", t_raw, res_b2))

    labels = {
        "baseline": "Baseline — chỉ dùng embedding frame CUỐI của chuỗi (code Giai đoạn 4)",
        "b1_mean": "+B1 (đối chứng) — gộp trung bình ĐỀU cả chuỗi",
        "b1_quality": "+B1 — gộp có TRỌNG SỐ chất lượng (det_score × norm)",
        "b1_quality_b2": f"+B1+B2 — thêm chuẩn hoá cohort (z ≥ {t_z:.2f})",
    }

    print("\n=== BẢNG ABLATION (macro-average theo 20 danh tính) ===")
    for name in labels:
        print(f"  {name:<14} {labels[name]}")
    header = (f"\n{'Cấu hình':<15}{'ngưỡng':>8}{'F1':>9}{'±std':>8}{'P':>8}{'R':>8}{'FAR':>7}{'FRR':>7}"
              f"{'sai ID':>8}{'intra':>9}{'intra_min':>11}{'AUC':>10}")
    print(header)
    print("-" * (len(header) - 1))
    base_f1 = None
    for name, threshold, res in table:
        if base_f1 is None:
            base_f1 = res.macro_f1
        st = results[name]["stats"]
        z_note = " (thang z)" if name == "b1_quality_b2" else ""
        print(
            f"{name:<15}{threshold:>8.2f}{res.macro_f1:>9.4f}{res.std_f1:>8.4f}"
            f"{res.macro_precision:>8.4f}{res.macro_recall:>8.4f}{res.macro_far:>7.4f}"
            f"{res.macro_frr:>7.4f}{res.misid_rate:>8.4f}{st['intra_mean']:>9.4f}{st['intra_min']:>11.4f}"
            f"{st['auc']:>10.6f}{z_note}"
        )

    print("\nChênh lệch so với baseline:")
    base_stats = results["baseline"]["stats"]
    for name, _t, res in table[1:]:
        st = results[name]["stats"]
        extra = (
            f" · intra {(st['intra_mean']-base_stats['intra_mean'])*100:+.2f} pp"
            f" · intra_min {(st['intra_min']-base_stats['intra_min'])*100:+.2f} pp"
            if name != "b1_quality_b2"
            else " · (thang điểm khác, không so intra trực tiếp)"
        )
        print(f"  {name:<16} F1 {(res.macro_f1 - base_f1)*100:+.3f} pp{extra}")

    out_dir = EVAL_DIR / args.tag
    csv_path = out_dir / "ablation.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["config", "mo_ta", "threshold", "z_threshold", "macro_f1", "std_f1", "macro_precision",
                         "macro_recall", "macro_far", "macro_frr", "misid_rate", "intra_mean", "intra_min",
                         "auc", "delta_f1_pp"])
        for name, threshold, res in table:
            st = results[name]["stats"]
            writer.writerow([
                name, labels[name], round(threshold, 4),
                round(results[name].get("z_threshold", float("nan")), 4) if name == "b1_quality_b2" else "",
                round(res.macro_f1, 4), round(res.std_f1, 4), round(res.macro_precision, 4),
                round(res.macro_recall, 4), round(res.macro_far, 4), round(res.macro_frr, 4),
                round(res.misid_rate, 4), round(st["intra_mean"], 4), round(st["intra_min"], 4),
                round(st["auc"], 6), round((res.macro_f1 - base_f1) * 100, 3),
            ])

    summary = {
        "tag": args.tag,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "burst_size": args.burst,
        "n_bursts": len(bursts),
        "burst_size_mean": round(float(sizes.mean()), 3),
        "far_budget": FAR_BUDGET,
        "rows": {
            name: {"label": labels[name], "threshold": round(threshold, 4), **res.as_row(),
                   **{k: round(v, 6) for k, v in results[name]["stats"].items()},
                   "delta_f1_pp": round((res.macro_f1 - base_f1) * 100, 3)}
            for name, threshold, res in table
        },
        "b2_z_threshold": t_z,
        "b1_weight_source": args.weight_source,
        "b1_power": args.power,
    }
    (out_dir / "ablation.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[✓] {csv_path}\n    {out_dir/'ablation.json'}")


if __name__ == "__main__":
    main()
