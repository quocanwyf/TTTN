"""Giai đoạn 6C-D5 — Làm mượt `nearest` để tách MÉO TÁI TẠO khỏi LỆCH THỐNG KÊ.

VÌ SAO CÓ THÍ NGHIỆM NÀY (không nằm trong `docs/13` §2 — phát sinh sau khi đọc kết quả D4):
D4-v2 tại 11 px cho thấy H_shift "chưa bị loại về mặt hình thức" (biên độ genuine giữa các
kernel 0.0687 > ngưỡng 0.04), NHƯNG hướng của hiệu ứng đi ngược lại chính H_shift: bơm tần số
cao vào (`linear_unsharp`) làm KẾT QUẢ TỆ ĐI thay vì tốt lên, và `cubic` lệch thống kê xa ảnh
sạch nhất trong nhóm 4 kernel còn sống nhưng lại xếp NHẤT. Đây là quan sát chưa kiểm chứng,
ghi ở `docs/14` §4.4 là "giả thuyết cho lần sau". Thí nghiệm này là phép kiểm dứt điểm đã ghi
sẵn ở đó: "so `nearest` với một cánh có cùng méo răng cưa nhưng thống kê khác — ví dụ nearest
rồi làm mượt nhẹ."

Ý tưởng — GIỮ NGUYÊN cánh `nearest` (méo khối vuông, tệ nhất nhóm), chỉ CỘNG THÊM một phép
Gaussian blur nhẹ lên trên nó. Phép cộng thêm này về nguyên lý CHỈ CÓ THỂ xoá thông tin
(blur là toán tử hạ thông qua thấp, không thể tái tạo lại chi tiết), không thể nào THÊM thông
tin thật vào ảnh. Vì vậy nó là một chốt chặn logic sạch:

  H_shift dự đoán: nếu lý do `nearest` tệ là thống kê tầng thấp "lạ" (phổ tần số cao dạng khối
      vuông mà mạng chưa từng thấy khi train) thì làm mượt nhẹ — đưa thống kê tần số cao xích
      lại gần `linear`/`cubic` — sẽ CẢI THIỆN kết quả, dù ta không hề thêm bit thông tin nào.
  H_info / "méo tái tạo" dự đoán: bản thân khối vuông của `nearest` đã PHÁ nội dung thật (răng
      cưa không phải nhiễu ngẫu nhiên mà là artefact có cấu trúc), nên làm mượt phần đã méo
      không phục hồi được gì đáng kể — kết quả gần như dán chặt ở mức của `nearest`.

Hai giả thuyết cho ra hai dự đoán khác hướng và không thể cùng đúng, giống thiết kế D4 nhưng
lần này biến thiên có LIỀU LƯỢNG (2 mức mượt), nên còn kiểm được quan hệ liều-đáp ứng thay vì
chỉ một điểm nhị phân.

Đăng ký trước (N2, ghi ở đây TRƯỚC khi chạy, không sửa sau khi thấy số):
  - `recovery = (genuine[nearest_smooth] - genuine[nearest]) / (genuine[cubic] - genuine[nearest])`
  - recovery ≥ 0.5 ở CẢ HAI mức mượt, và tăng theo liều  → H_shift còn sống, có bằng chứng thật
  - recovery < 0.2 ở CẢ HAI mức mượt                      → H_shift bị loại, nghiêng "méo tái tạo"
  - còn lại                                                → mập mờ, ghi nguyên, không làm tròn

Vận hành tại 11 px (`--target-width 11`), đúng điểm mà D4 chưa phân định được (docs/14 §4.3b).
Dùng lại hạ tầng của `notebooks/13b_diag_interp_kernel.py` (cùng gallery, cùng cách tính
high_freq_energy, cùng cách chọn ngưỡng riêng theo N6) để hai kết quả so được với nhau.

Đầu ra: data/eval/alias_vs_stat_w11.json, figures/alias_vs_stat_w11.png
Chạy:  conda run -n tttn python notebooks/13c_diag_alias_vs_stat.py
"""

from __future__ import annotations

import json
from datetime import datetime

import cv2
import numpy as np
import torch

from adaface_net import DEFAULT_CKPT, build_and_load
from eval_common import EVAL_DIR, ScrfdDetector, ensure_eval_dir, gallery_codes
from importlib import import_module

_d4 = import_module("13b_diag_interp_kernel")

FIG_DIR = EVAL_DIR / "figures"
TARGET_WIDTH = 11  # điểm vận hành mà D4-v2 chưa phân định được H_shift (docs/14 §4.3b)

# Sigma của Gaussian blur cộng thêm lên trên `nearest`. Hai liều để kiểm quan hệ liều-đáp ứng.
SMOOTH_SIGMAS = {"nearest_smooth_lo": 0.8, "nearest_smooth_hi": 1.6}


def nearest_then_smooth(img: np.ndarray, sigma: float, target_width: int = TARGET_WIDTH) -> np.ndarray:
    """`nearest` y hệt D4 (thu INTER_AREA -> phóng INTER_NEAREST), rồi CỘNG THÊM Gaussian blur.
    Blur chỉ có thể xoá thông tin, không thể tái tạo — nên đây là phép đổi THỐNG KÊ thuần tuý,
    không đổi LƯỢNG THÔNG TIN theo hướng có lợi cho H_shift (nếu có lợi thì đó chính là bằng
    chứng thống kê là nguyên nhân, không phải nguỵ biện)."""
    h, w = img.shape[:2]
    scale = target_width / w
    small = cv2.resize(img, (target_width, max(1, int(round(h * scale)))), interpolation=cv2.INTER_AREA)
    up = cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
    return cv2.GaussianBlur(up, (0, 0), sigma)


def build_smoothed_arm(sigma: float, detector, model, device: str, codes: list[str], target_width: int) -> dict:
    """Bản rút gọn của `_d4.build_arm` — chỉ khác ở hàm suy giảm (nearest_then_smooth thay vì
    `KERNELS[kernel]`). Sao chép vòng lặp thay vì tham số hoá `_d4.build_arm` để không đụng vào
    file D4 đã chốt số liệu trong `docs/14`."""
    gal_crops, gal_owners = [], []
    for item in _d4.list_split("enrollment"):
        img = cv2.imread(str(item.path))
        det = _d4.pick_largest(detector.detect(img)) if img is not None else None
        if det is None:
            continue
        gal_crops.append(_d4.align_landmark(img, det))
        gal_owners.append(item.code)

    crops, records, hf = [], [], []
    for split in ("test", "stranger"):
        for item in _d4.list_split(split):
            img = cv2.imread(str(item.path))
            if img is None:
                records.append({"code": item.code, "split": split, "row": -1})
                continue
            det = _d4.pick_largest(detector.detect(img))
            if det is None:
                records.append({"code": item.code, "split": split, "row": -1})
                continue
            crop = _d4.align_landmark(img, det)
            crop = nearest_then_smooth(crop, sigma, target_width)
            hf.append(_d4.high_freq_energy(crop))
            crops.append(crop)
            records.append({"code": item.code, "split": split, "row": len(crops) - 1})

    gal = _d4.l2_normalize(_d4.embed(model, gal_crops, device))
    probes = _d4.l2_normalize(_d4.embed(model, crops, device))
    owners = np.array(gal_owners)
    sims = probes @ gal.T
    per_id = np.stack([sims[:, owners == c].max(axis=1) for c in codes], axis=1)

    scores = np.full((len(records), len(codes)), -1.0, dtype=np.float32)
    for i, rec in enumerate(records):
        if rec["row"] >= 0:
            scores[i] = per_id[rec["row"]]
    probe_codes = [r["code"] for r in records]
    probe_splits = [r["split"] for r in records]
    detected = np.array([r["row"] >= 0 for r in records])

    base = {
        "sigma": sigma,
        "n_detected": int(detected.sum()),
        "n_probe": int(len(detected)),
        "detect_rate": round(float(detected.mean()), 4),
        "high_freq_ratio": round(float(np.mean(hf)), 4) if hf else None,
    }
    if not detected.any():
        return {**base, "genuine_mean": None, "auc": None, "macro_recall": 0.0, "macro_f1": 0.0, "threshold": None}

    gen, imp = _d4.genuine_impostor(scores, probe_codes, probe_splits, codes, detected)
    _f, _t, auc = _d4.roc_auc(gen, imp)
    grid = np.arange(0.10, 0.71, 0.005)
    f1s = [_d4.evaluate_scores(scores, probe_codes, probe_splits, codes, float(t)).macro_f1 for t in grid]
    thr = float(grid[int(np.argmax(f1s))])
    res = _d4.evaluate_scores(scores, probe_codes, probe_splits, codes, thr)

    return {
        **base,
        "genuine_mean": round(float(gen.mean()), 4),
        "auc": round(auc, 4),
        "macro_recall": round(res.macro_recall, 4),
        "macro_f1": round(res.macro_f1, 4),
        "threshold": round(thr, 4),
    }


def main() -> None:
    ensure_eval_dir()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    codes = gallery_codes()
    model = build_and_load(DEFAULT_CKPT).to(device).eval()
    detector = ScrfdDetector()

    # Ba mốc tham chiếu lấy TRỰC TIẾP từ D4 (cùng infra, cùng seed dữ liệu) để không cần chạy
    # lại `nearest`/`linear`/`cubic` gốc — chỉ chạy hai cánh mới (nearest_smooth_lo/hi).
    arms = {
        "clean_reference": _d4.build_arm(None, detector, model, device, codes, "crop", TARGET_WIDTH),
        "nearest": _d4.build_arm("nearest", detector, model, device, codes, "crop", TARGET_WIDTH),
        "linear": _d4.build_arm("linear", detector, model, device, codes, "crop", TARGET_WIDTH),
        "cubic": _d4.build_arm("cubic", detector, model, device, codes, "crop", TARGET_WIDTH),
    }
    for name, sigma in SMOOTH_SIGMAS.items():
        arms[name] = build_smoothed_arm(sigma, detector, model, device, codes, TARGET_WIDTH)

    for name, a in arms.items():
        gen_txt = "  —  " if a["genuine_mean"] is None else f"{a['genuine_mean']:.4f}"
        auc_txt = "  —  " if a["auc"] is None else f"{a['auc']:.4f}"
        hf_txt = "  —  " if a["high_freq_ratio"] is None else f"{a['high_freq_ratio']:.4f}"
        print(f"[i] {name:<20} genuine={gen_txt} AUC={auc_txt} tần-số-cao={hf_txt} detect={a['detect_rate']:.3f}")

    gen_nearest = arms["nearest"]["genuine_mean"]
    gen_cubic = arms["cubic"]["genuine_mean"]
    hf_nearest = arms["nearest"]["high_freq_ratio"]
    hf_linear = arms["linear"]["high_freq_ratio"]
    denom = gen_cubic - gen_nearest

    recoveries = {}
    for name in SMOOTH_SIGMAS:
        a = arms[name]
        if a["genuine_mean"] is None or denom == 0:
            recoveries[name] = None
            continue
        recoveries[name] = round((a["genuine_mean"] - gen_nearest) / denom, 4)

    vals = [v for v in recoveries.values() if v is not None]
    # Điều kiện tiên quyết: làm mượt phải thực sự xê dịch thống kê tầng thấp về phía linear,
    # nếu không thí nghiệm không có biến độc lập (giống chốt chặn hf_spread của D4).
    hf_lo = arms["nearest_smooth_lo"]["high_freq_ratio"]
    hf_hi = arms["nearest_smooth_hi"]["high_freq_ratio"]
    stat_shifted = (hf_nearest is not None and hf_lo is not None and hf_hi is not None
                     and hf_hi < hf_lo < hf_nearest)

    if not stat_shifted:
        verdict = "VÔ HIỆU — làm mượt không dịch chuyển thống kê tần số cao theo đúng hướng dự kiến"
    elif all(v >= 0.5 for v in vals) and recoveries["nearest_smooth_hi"] >= recoveries["nearest_smooth_lo"]:
        verdict = "H_shift còn sống — làm mượt thuần thống kê (không thêm thông tin) đã phục hồi phần lớn khoảng cách tới cubic, theo đúng liều lượng"
    elif all(v < 0.2 for v in vals):
        verdict = "H_shift bị loại — làm mượt gần như không phục hồi được gì dù thống kê đã dịch chuyển; méo tái tạo (H_info) là nguyên nhân chính"
    else:
        verdict = "MẬP MỜ — kết quả không rơi rõ vào ô nào đã đăng ký trước, ghi nguyên không làm tròn"

    payload = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "experiment": "6C-D5 — làm mượt nearest (chỉ xoá thông tin, không thêm) để tách méo tái tạo khỏi lệch thống kê",
        "model": "AdaFace IR-50 (MS1MV2)",
        "target_width": TARGET_WIDTH,
        "preregistered_rule": (
            "recovery=(gen_smooth-gen_nearest)/(gen_cubic-gen_nearest); "
            ">=0.5 ca hai muc va tang theo lieu => H_shift con song; "
            "<0.2 ca hai muc => H_shift bi loai; con lai => map mo"
        ),
        "arms": arms,
        "recoveries": recoveries,
        "stat_shifted_precondition": bool(stat_shifted),
        "verdict": verdict,
    }
    json_path = EVAL_DIR / "alias_vs_stat_w11.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    order = ["nearest", "nearest_smooth_lo", "nearest_smooth_hi", "linear", "cubic"]
    gens = [arms[n]["genuine_mean"] for n in order]
    hfs = [arms[n]["high_freq_ratio"] for n in order]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    x = np.arange(len(order))
    axes[0].bar(x, gens, color="#4C72B0")
    axes[0].axhline(arms["clean_reference"]["genuine_mean"], color="green", ls="--", lw=1.2, label="ảnh sạch")
    for i, v in enumerate(gens):
        axes[0].text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    axes[0].set_title("Similarity cặp đúng người", fontsize=10)
    axes[0].legend(fontsize=8)

    axes[1].bar(x, hfs, color="#DD8452")
    for i, v in enumerate(hfs):
        axes[1].text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    axes[1].set_title("Tỉ lệ năng lượng tần số cao", fontsize=10)

    for ax in axes:
        ax.set_xticks(x), ax.set_xticklabels(order, rotation=20, fontsize=8.5), ax.grid(alpha=0.3, axis="y")
    fig.suptitle(f"6C-D5 · nearest làm mượt dần (11 px) — recovery={recoveries}", fontsize=10)
    fig.tight_layout()
    fig_path = FIG_DIR / "alias_vs_stat_w11.png"
    fig.savefig(fig_path, dpi=150)
    plt.close(fig)

    print(f"[i] recovery = {recoveries}  (stat_shifted precondition: {stat_shifted})")
    print(f"[=>] {verdict}")
    print(f"[✓] {json_path}\n    {fig_path}")


if __name__ == "__main__":
    main()
