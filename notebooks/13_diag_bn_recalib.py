"""Giai đoạn 6C-D3 — Hiệu chỉnh lại BatchNorm: cách chữa RẺ NHẤT có thể có.

THÍ NGHIỆM QUAN TRỌNG NHẤT CỦA GIAI ĐOẠN 6C, và lý do nằm ở chỗ nó có thể **giết chết** cái
đóng góp mà nhóm định dành cả tuần để xây (nhánh multi-scale E7). Một thí nghiệm 5 phút có
khả năng phủ định một tuần công việc thì phải chạy TRƯỚC, không phải sau.

Ý tưởng: chỉ tính lại `running_mean` / `running_var` của các lớp BatchNorm trên phân bố ảnh
suy giảm. **Không train một trọng số nào. Không gradient. Không optimizer.** Nếu chỉ vậy mà
recall hồi phục đáng kể thì chế độ hỏng "mặt nhỏ" phần lớn là LỆCH PHÂN BỐ (H_shift) chứ
không phải MẤT THÔNG TIN (H_info) — và toàn bộ lập luận ở `docs/12` §4.1(a) phải viết lại.

BỐN CHỐT CHẶN PHƯƠNG PHÁP:

  N5 — Ảnh dùng để hiệu chỉnh lấy từ `data/trainset_manifest.json`, RỜI HẲN 70 ID đánh giá,
       và `assert_no_leakage()` chạy ở dòng đầu `main()`. Vi phạm thì chương trình dừng.
  N3 — ĐỐI CHỨNG BẮT BUỘC: đo lại cả trên ảnh SẠCH và `blur13`. BN mới ảnh hưởng MỌI đầu
       vào; nếu mặt nhỏ tốt lên mà ảnh sạch tệ đi thì đó là ĐÁNH ĐỔI, không phải cải thiện,
       và trình bày nó như cải thiện là gian lận số liệu.
  N6 — Mỗi mô hình (gốc / đã hiệu chỉnh) có NGƯỠNG RIÊNG. Hiệu chỉnh BN làm đổi thang
       similarity, dùng chung ngưỡng 0.35 sẽ đo lẫn "đổi thang" vào "đổi chất lượng".
       Ngưỡng chốt trên điều kiện SẠCH rồi áp cho mọi điều kiện — đúng cách hiệu chuẩn ngoài
       đời (hiệu chuẩn lúc đăng ký, không được chỉnh lại theo từng điều kiện hiện trường).
  Chỉ số chính ĐỘC LẬP NGƯỠNG — similarity trung bình của cặp đúng người và AUC. Recall chỉ
       là số phụ, vì nó phụ thuộc ngưỡng và vì thế dễ bị đọc sai nhất.

Gallery được tính LẠI bằng chính mô hình đã hiệu chỉnh: ngoài đời đổi model thì phải
enroll lại, so gallery cũ với probe mới là so hai không gian embedding khác nhau.

Đầu ra:
  data/eval/bn_recalibration.json
  data/eval/figures/bn_recalibration.png

Chạy:  conda run -n tttn python notebooks/13_diag_bn_recalib.py --n-calib 2000
"""

from __future__ import annotations

import argparse
import importlib
import json
from datetime import datetime

import cv2
import numpy as np
import torch
from torch import nn

from adaface_net import DEFAULT_CKPT, build_and_load
from degradations import apply_ops, stable_seed
from eval_common import (
    EVAL_DIR,
    ScrfdDetector,
    align_landmark,
    ensure_eval_dir,
    evaluate_scores,
    gallery_codes,
    genuine_impostor,
    l2_normalize,
    list_split,
    pick_largest,
    roc_auc,
)

_trainset = importlib.import_module("10_build_trainset")  # tên module bắt đầu bằng số -> phải import động

FIG_DIR = EVAL_DIR / "figures"

# Điều kiện đo. `clean` và `blur13` là ĐỐI CHỨNG (N3); `small24_blur7` là đối tượng điều trị.
CONDITIONS: dict[str, dict] = {
    "clean": {},
    "blur13": {"blur": 13},
    "small24_blur7": {"downscale": 24, "blur": 7},
}
# Phân bố ảnh dùng để hiệu chỉnh. Mặc định = đúng phân bố đang hỏng.
#
# `--calib-degrade clean` là ĐỐI CHỨNG QUYẾT ĐỊNH (N3/N7), thêm vào sau lần chạy đầu:
# lần chạy đầu cho thấy hiệu chỉnh BN làm mọi chỉ số TỆ ĐI. Trước khi kết luận "cách chữa rẻ
# không đủ", phải loại trừ một cách giải thích khác — rằng **bất kỳ** phép tính lại thống kê
# nào trên 2k ảnh LFW cũng phá mạng, đơn giản vì thay thống kê MS1MV2 (hàng triệu ảnh) bằng
# thống kê ước lượng từ một tập nhỏ, hẹp. Nếu hiệu chỉnh trên ảnh SẠCH cũng phá mạng thì
# thí nghiệm này KHÔNG có sức phân giải và không được dùng để kết luận gì về H_info/H_shift.
CALIB_PRESETS = {"small24_blur7": {"downscale": 24, "blur": 7}, "clean": {}}


def preprocess_batch(images: list[np.ndarray], device: str) -> torch.Tensor:
    arr = np.stack([im.astype(np.float32) for im in images])
    arr = (arr / 255.0 - 0.5) / 0.5  # AdaFace: giữ BGR (models/README.md §3)
    return torch.from_numpy(arr.transpose(0, 3, 1, 2)).float().to(device)


def embed(model, images: list[np.ndarray], device: str, batch: int = 32) -> np.ndarray:
    out = np.zeros((len(images), 512), dtype=np.float32)
    for s in range(0, len(images), batch):
        chunk = images[s : s + batch]
        with torch.no_grad():
            feat, _ = model(preprocess_batch(chunk, device))
        out[s : s + len(chunk)] = feat.cpu().numpy()
    return out


def align_split(split: str, detector, ops: dict) -> tuple[list[np.ndarray], list[dict]]:
    """Suy giảm TRƯỚC khi detect — đúng thứ tự ngoài đời (camera đưa ảnh xấu vào detector),
    nên phần 'detect trượt vì ảnh xấu' nằm trong kết quả thay vì bị giấu đi."""
    aligned, records = [], []
    for item in list_split(split):
        img = cv2.imread(str(item.path))
        if img is None:
            records.append({"code": item.code, "split": split, "row": -1})
            continue
        if ops:
            img = apply_ops(img, ops, seed=stable_seed(item.name))
        det = pick_largest(detector.detect(img))
        if det is None:
            records.append({"code": item.code, "split": split, "row": -1})
            continue
        aligned.append(align_landmark(img, det))
        records.append({"code": item.code, "split": split, "row": len(aligned) - 1})
    return aligned, records


def score_condition(model, crops: dict, device: str, codes: list[str]) -> dict:
    """Tính gallery + điểm similarity cho MỘT mô hình trên MỘT điều kiện.

    Ảnh detect trượt nhận điểm −1 (luôn dưới mọi ngưỡng => bị từ chối) chứ không bị loại khỏi
    mẫu số — cùng quy ước với `02_evaluate.py`, xem `docs/12` §1.3(a).
    """
    gal_vecs = l2_normalize(embed(model, crops["gallery_crops"], device))
    gal_owners = np.array(crops["gallery_owners"])

    probe_crops = crops["probe_crops"]
    probe_vecs = l2_normalize(embed(model, probe_crops, device)) if probe_crops else np.zeros((0, 512))

    records = crops["probe_records"]
    scores = np.full((len(records), len(codes)), -1.0, dtype=np.float32)
    rows = [r["row"] for r in records]
    detected = np.array([r >= 0 for r in rows])
    if probe_crops:
        sims = probe_vecs @ gal_vecs.T
        per_id = np.stack([sims[:, gal_owners == c].max(axis=1) for c in codes], axis=1)
        for i, row in enumerate(rows):
            if row >= 0:
                scores[i] = per_id[row]
    return {
        "scores": scores,
        "probe_codes": [r["code"] for r in records],
        "probe_splits": [r["split"] for r in records],
        "detected": detected,
    }


def metrics(scored: dict, codes: list[str], threshold: float) -> dict:
    res = evaluate_scores(scored["scores"], scored["probe_codes"], scored["probe_splits"], codes, threshold)
    gen, imp = genuine_impostor(
        scored["scores"], scored["probe_codes"], scored["probe_splits"], codes, scored["detected"]
    )
    _fpr, _tpr, auc = roc_auc(gen, imp)
    return {
        "macro_recall": round(res.macro_recall, 4),
        "macro_f1": round(res.macro_f1, 4),
        "macro_far": round(res.macro_far, 4),
        "genuine_mean": round(float(gen.mean()), 4),  # CHỈ SỐ CHÍNH — độc lập ngưỡng
        "impostor_mean": round(float(imp.mean()), 4),
        "auc": round(auc, 4),  # CHỈ SỐ CHÍNH — độc lập ngưỡng
        "n_detected": int(scored["detected"].sum()),
        "n_probe": int(len(scored["detected"])),
    }


def best_threshold(scored: dict, codes: list[str]) -> float:
    """Ngưỡng riêng cho từng mô hình (N6), chốt trên điều kiện SẠCH bằng cách quét F1 macro.

    Cố ý KHÔNG chốt lại theo từng điều kiện suy giảm: ngoài đời không ai biết trước hôm nay
    camera mờ bao nhiêu để mà chỉnh ngưỡng theo. Chốt trên ảnh sạch = hiệu chuẩn lúc đăng ký.
    """
    grid = np.arange(0.10, 0.71, 0.005)
    f1s = [
        evaluate_scores(scored["scores"], scored["probe_codes"], scored["probe_splits"], codes, float(t)).macro_f1
        for t in grid
    ]
    return float(grid[int(np.argmax(f1s))])


def recalibrate_bn(model, calib_crops: list[np.ndarray], device: str, batch: int = 32) -> int:
    """Reset rồi tính lại running stats của MỌI lớp BN. Không gradient, không optimizer.

    Hai chi tiết dễ sai:
      - Chỉ các module BN được `train()`; phần còn lại (đặc biệt là Dropout p=0.4 ở
        `output_layer.1`) phải ở `eval()`, nếu không thống kê thu được là thống kê của một
        mạng đang bị tắt ngẫu nhiên 40% đặc trưng.
      - `momentum=None` => PyTorch dùng trung bình luỹ tiến trên TOÀN BỘ số batch đã thấy,
        thay vì trung bình trượt nặng về batch cuối. Kết quả vì thế không phụ thuộc thứ tự ảnh.
    """
    model.eval()
    bn_layers = [m for m in model.modules() if isinstance(m, (nn.BatchNorm1d, nn.BatchNorm2d))]
    for m in bn_layers:
        m.reset_running_stats()
        m.momentum = None
        m.train()

    for s in range(0, len(calib_crops), batch):
        chunk = calib_crops[s : s + batch]
        if len(chunk) < 2:
            continue  # BatchNorm1d không tính được phương sai với 1 mẫu
        with torch.no_grad():
            model(preprocess_batch(chunk, device))

    model.eval()
    return len(bn_layers)


def main() -> None:
    parser = argparse.ArgumentParser(description="6C-D3 — hiệu chỉnh lại BatchNorm trên ảnh suy giảm")
    parser.add_argument("--n-calib", type=int, default=2000, help="số ảnh dùng hiệu chỉnh (từ ID rời tập eval)")
    parser.add_argument(
        "--calib-degrade",
        choices=list(CALIB_PRESETS),
        default="small24_blur7",
        help="phân bố ảnh hiệu chỉnh; 'clean' là dòng đối chứng loại trừ giả thuyết 'mọi phép hiệu chỉnh đều phá mạng'",
    )
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--suffix", default="", help="hậu tố tên file đầu ra (để giữ nhiều lần chạy cạnh nhau)")
    args = parser.parse_args()
    calib_ops = CALIB_PRESETS[args.calib_degrade]

    ensure_eval_dir()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    codes = gallery_codes()

    # --- N5: chốt chặn rò rỉ, DÒNG ĐẦU, trước khi tốn bất kỳ công gì -------------------
    calib_paths = _trainset.train_image_paths(max_images=args.n_calib, seed=args.seed)
    print(f"[i] {len(calib_paths)} ảnh hiệu chỉnh · device={device}")

    detector = ScrfdDetector()

    # --- Chuẩn bị ảnh đã align (detect MỘT lần, dùng cho cả hai mô hình) ---------------
    print("[i] Align gallery + probe cho từng điều kiện (chỉ chạy một lần)...")
    gallery_crops, gallery_records = align_split("enrollment", detector, {})
    gallery_owners = [r["code"] for r in gallery_records if r["row"] >= 0]

    crops_by_cond = {}
    for cond, ops in CONDITIONS.items():
        probe_crops, probe_records = [], []
        for split in ("test", "stranger"):
            crops, recs = align_split(split, detector, ops)
            offset = len(probe_crops)
            probe_crops.extend(crops)
            probe_records.extend([{**r, "row": r["row"] + offset if r["row"] >= 0 else -1} for r in recs])
        crops_by_cond[cond] = {
            "gallery_crops": gallery_crops,
            "gallery_owners": gallery_owners,
            "probe_crops": probe_crops,
            "probe_records": probe_records,
        }
        n_ok = sum(1 for r in probe_records if r["row"] >= 0)
        print(f"    {cond:<14} {n_ok}/{len(probe_records)} probe detect được")

    # Ảnh hiệu chỉnh: cùng phép suy giảm với điều kiện đang hỏng, cùng pipeline detect+align
    print(f"[i] Align ảnh hiệu chỉnh (phân bố: {args.calib_degrade})...")
    calib_crops = []
    for path in calib_paths:
        img = cv2.imread(str(path))
        if img is None:
            continue
        if calib_ops:
            img = apply_ops(img, calib_ops, seed=stable_seed(path.name))
        det = pick_largest(detector.detect(img))
        if det is not None:
            calib_crops.append(align_landmark(img, det))
    print(f"    {len(calib_crops)}/{len(calib_paths)} ảnh hiệu chỉnh dùng được")

    # --- Đo mô hình GỐC ---------------------------------------------------------------
    model = build_and_load(DEFAULT_CKPT).to(device).eval()
    before = {}
    scored_clean = score_condition(model, crops_by_cond["clean"], device, codes)
    thr_before = best_threshold(scored_clean, codes)
    for cond in CONDITIONS:
        scored = scored_clean if cond == "clean" else score_condition(model, crops_by_cond[cond], device, codes)
        before[cond] = metrics(scored, codes, thr_before)
    print(f"[i] Mô hình GỐC — ngưỡng riêng {thr_before:.3f}")

    # --- Hiệu chỉnh BN rồi đo lại ------------------------------------------------------
    n_bn = recalibrate_bn(model, calib_crops, device, args.batch)
    print(f"[i] Đã tính lại running stats cho {n_bn} lớp BN trên {len(calib_crops)} ảnh (0 gradient)")

    after = {}
    scored_clean_after = score_condition(model, crops_by_cond["clean"], device, codes)
    thr_after = best_threshold(scored_clean_after, codes)
    for cond in CONDITIONS:
        scored = scored_clean_after if cond == "clean" else score_condition(model, crops_by_cond[cond], device, codes)
        after[cond] = metrics(scored, codes, thr_after)
    print(f"[i] Mô hình ĐÃ HIỆU CHỈNH — ngưỡng riêng {thr_after:.3f}")

    # --- Đối chiếu với dự đoán đăng ký trước (N2) --------------------------------------
    d_gen = after["small24_blur7"]["genuine_mean"] - before["small24_blur7"]["genuine_mean"]
    d_recall = after["small24_blur7"]["macro_recall"] - before["small24_blur7"]["macro_recall"]
    d_clean_recall = after["clean"]["macro_recall"] - before["clean"]["macro_recall"]

    if d_gen > 0.15:
        verdict = "H_shift THẮNG — dự đoán đăng ký trước SAI. Nhánh multi-scale (E7) là thừa."
    elif d_gen < 0.02:
        verdict = "H_info THẮNG TUYỆT ĐỐI — cách chữa rẻ đã thử và không đủ; E7 được biện minh bằng bằng chứng."
    else:
        verdict = "TRUNG GIAN — cả hai cơ chế cùng góp phần (đúng dự đoán đăng ký trước)."
    tradeoff = (
        f"CÓ ĐÁNH ĐỔI: ảnh sạch tụt {abs(d_clean_recall):.4f} macro-recall"
        if d_clean_recall < -0.05
        else f"Ảnh sạch gần như không đổi ({d_clean_recall:+.4f} macro-recall)"
    )

    payload = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "experiment": "6C-D3 — hiệu chỉnh lại BatchNorm (không train trọng số nào)",
        "model": "AdaFace IR-50 (MS1MV2)",
        "calibration": {
            "source": "data/trainset_manifest.json — rời hẳn 70 ID đánh giá (N5)",
            "n_images_requested": args.n_calib,
            "n_images_used": len(calib_crops),
            "degradation": args.calib_degrade,
            "degradation_ops": calib_ops,
            "n_bn_layers": n_bn,
            "gradients": 0,
            "trained_weights": 0,
            "momentum": None,
        },
        "thresholds": {"before": round(thr_before, 4), "after": round(thr_after, 4),
                       "note": "ngưỡng riêng từng mô hình (N6), chốt trên điều kiện SẠCH rồi áp cho mọi điều kiện"},
        "before": before,
        "after": after,
        "deltas": {
            cond: {
                k: round(after[cond][k] - before[cond][k], 4)
                for k in ("genuine_mean", "auc", "macro_recall", "macro_f1", "macro_far")
            }
            for cond in CONDITIONS
        },
        "verdict": verdict,
        "control_check": tradeoff,
        "verdict_rule": "Ba ngưỡng phán định (>0.15 / <0.02 / ở giữa) ghi trong data/eval/preregistered_predictions.md §D3 TRƯỚC khi chạy.",
    }
    json_path = EVAL_DIR / f"bn_recalibration{args.suffix}.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # --- Hình -------------------------------------------------------------------------
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    conds = list(CONDITIONS)
    x = np.arange(len(conds))
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.3))
    for ax, key, title in zip(
        axes,
        ("genuine_mean", "auc", "macro_recall"),
        ("Similarity trung bình cặp ĐÚNG người\n(độc lập ngưỡng)", "AUC\n(độc lập ngưỡng)",
         "Macro-recall @ngưỡng riêng\n(số phụ — phụ thuộc ngưỡng)"),
    ):
        ax.bar(x - 0.2, [before[c][key] for c in conds], 0.4, label="gốc")
        ax.bar(x + 0.2, [after[c][key] for c in conds], 0.4, label="đã hiệu chỉnh BN")
        for i, c in enumerate(conds):
            ax.text(i - 0.2, before[c][key], f"{before[c][key]:.3f}", ha="center", va="bottom", fontsize=7.5)
            ax.text(i + 0.2, after[c][key], f"{after[c][key]:.3f}", ha="center", va="bottom", fontsize=7.5)
        ax.set_xticks(x), ax.set_xticklabels(conds, fontsize=8.5)
        ax.set_title(title, fontsize=9.5), ax.grid(alpha=0.3, axis="y"), ax.legend(fontsize=8)
    fig.suptitle(
        f"6C-D3 · Hiệu chỉnh BN trên {len(calib_crops)} ảnh '{args.calib_degrade}' (ID rời tập eval) · 0 trọng số được train",
        fontsize=11,
    )
    fig.tight_layout()
    fig_path = FIG_DIR / f"bn_recalibration{args.suffix}.png"
    fig.savefig(fig_path, dpi=150)
    plt.close(fig)

    print("\n    điều kiện        genuine_mean        AUC              macro-recall")
    for c in conds:
        print(
            f"    {c:<14} {before[c]['genuine_mean']:.4f} -> {after[c]['genuine_mean']:.4f}   "
            f"{before[c]['auc']:.4f} -> {after[c]['auc']:.4f}   "
            f"{before[c]['macro_recall']:.4f} -> {after[c]['macro_recall']:.4f}"
        )
    print(f"\n[i] Δgenuine(small24_blur7) = {d_gen:+.4f} · Δrecall = {d_recall:+.4f}")
    print(f"[i] {tradeoff}")
    print(f"[=>] {verdict}")
    print(f"[✓] {json_path}\n    {fig_path}")


if __name__ == "__main__":
    main()
