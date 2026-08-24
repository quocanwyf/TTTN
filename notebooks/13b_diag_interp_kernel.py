"""Giai đoạn 6C-D4 — Phép thử tách MẤT THÔNG TIN khỏi THỐNG KÊ NỘI SUY.

VÌ SAO CÓ THÍ NGHIỆM NÀY (không nằm trong `docs/13` §2 — thêm sau khi D3 ra kết quả âm):
D3 cho thấy hiệu chỉnh BatchNorm **không cứu được** mặt nhỏ, thậm chí làm tệ đi. Nhưng D3
chỉ bác được **một cách chữa cụ thể** cho H_shift, chưa bác được **bản thân H_shift**: vẫn
có thể lập luận rằng lệch phân bố là thật, chỉ có điều thống kê bậc 1-2 không đủ để mô tả nó.
Muốn đóng câu hỏi thì cần một phép thử tác động thẳng vào chính biến đang tranh cãi.

Ý tưởng — giữ nguyên LƯỢNG THÔNG TIN, chỉ đổi THỐNG KÊ TẦNG THẤP:
mọi biến thể dưới đây đều thu ảnh về **đúng 24 px chiều ngang bằng cùng một phép INTER_AREA**,
tức đều đi qua cùng một nút cổ chai thông tin. Chúng chỉ khác nhau ở cách **phóng ngược lên**:

    nearest   — khối vuông, cạnh nhân tạo sắc, phổ tần số cao giả
    linear    — mượt, thiếu tần số cao (chính là bản đang dùng ở 6B)
    cubic     — mượt kèm quầng nhẹ
    lanczos4  — quầng rõ, phổ gần ảnh thật nhất
    linear+unsharp — linear rồi làm nét: BƠM LẠI tần số cao mà KHÔNG thêm thông tin thật

Hai giả thuyết cho hai dự đoán **trái ngược và không thể cùng đúng**:

  H_info  → chênh lệch giữa các kernel **nhỏ** (lượng thông tin như nhau thì kết quả như nhau).
  H_shift → chênh lệch **lớn**, và `linear+unsharp` phải khá hơn `linear` rõ rệt, vì nó sửa
            đúng cái mà H_shift cho là nguyên nhân (thống kê mượt bất thường) mà không hề
            thêm một bit thông tin nào.

Đây là điều D2 và D3 chưa làm được: một can thiệp **chỉ đổi đúng biến đang tranh cãi**.

Ghi chú tái lập: hàm thu nhỏ ở đây viết riêng thay vì sửa `degradations.py`, để mọi con số
đã chốt ở 6B (`docs/12`) không bị thay đổi bởi thí nghiệm thêm vào sau.

Đầu ra:
  data/eval/interp_kernel_v2.json  (bản v2, mặc định --stage crop)
  data/eval/interp_kernel.json     (bản v1 --stage image — ĐÃ TỰ VÔ HIỆU, giữ lại để đối chiếu)

Chạy:  conda run -n tttn python notebooks/13b_diag_interp_kernel.py --suffix _v2
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime

import cv2
import numpy as np
import torch

from adaface_net import DEFAULT_CKPT, build_and_load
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

FIG_DIR = EVAL_DIR / "figures"
TARGET_WIDTH = 24  # cùng mức với `small24_blur7` của 6B — nút cổ chai thông tin giữ nguyên

KERNELS: dict[str, int | None] = {
    "nearest": cv2.INTER_NEAREST,
    "linear": cv2.INTER_LINEAR,  # bản đang dùng ở 6B (degradations.downscale)
    "cubic": cv2.INTER_CUBIC,
    "lanczos4": cv2.INTER_LANCZOS4,
    "linear_unsharp": None,  # linear rồi làm nét — bơm lại tần số cao, KHÔNG thêm thông tin
}


def shrink_then_grow(img: np.ndarray, kernel: str, target_width: int = TARGET_WIDTH) -> np.ndarray:
    """Thu về TARGET_WIDTH px bằng INTER_AREA (giống hệt mọi biến thể) rồi phóng lại kích
    thước gốc bằng `kernel`. Nút cổ chai thông tin nằm ở bước thu nhỏ — chung cho tất cả."""
    h, w = img.shape[:2]
    scale = target_width / w
    small = cv2.resize(img, (target_width, max(1, int(round(h * scale)))), interpolation=cv2.INTER_AREA)
    if kernel == "linear_unsharp":
        up = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
        blurred = cv2.GaussianBlur(up, (0, 0), 3.0)
        return cv2.addWeighted(up, 1.8, blurred, -0.8, 0)  # unsharp mask
    return cv2.resize(small, (w, h), interpolation=KERNELS[kernel])


def preprocess_batch(images: list[np.ndarray], device: str) -> torch.Tensor:
    arr = (np.stack([im.astype(np.float32) for im in images]) / 255.0 - 0.5) / 0.5
    return torch.from_numpy(arr.transpose(0, 3, 1, 2)).float().to(device)


def embed(model, images: list[np.ndarray], device: str, batch: int = 32) -> np.ndarray:
    out = np.zeros((len(images), 512), dtype=np.float32)
    for s in range(0, len(images), batch):
        chunk = images[s : s + batch]
        with torch.no_grad():
            feat, _ = model(preprocess_batch(chunk, device))
        out[s : s + len(chunk)] = feat.cpu().numpy()
    return out


def high_freq_energy(img: np.ndarray) -> float:
    """Tỉ lệ năng lượng ở nửa tần số cao của phổ — đại lượng ĐỘC LẬP với model, dùng để
    KIỂM CHỨNG rằng các kernel thật sự tạo ra thống kê tầng thấp khác nhau. Nếu chỉ số này
    gần bằng nhau giữa các kernel thì thí nghiệm không có biến độc lập, và kết quả "chênh
    lệch nhỏ" sẽ vô nghĩa (nó chỉ nói rằng ta đã không đổi gì cả)."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    spec = np.abs(np.fft.fftshift(np.fft.fft2(gray)))
    h, w = spec.shape
    cy, cx = h // 2, w // 2
    yy, xx = np.ogrid[:h, :w]
    r = np.sqrt(((yy - cy) / cy) ** 2 + ((xx - cx) / cx) ** 2)
    total = spec.sum()
    return float(spec[r > 0.5].sum() / total) if total else 0.0


def build_arm(kernel: str | None, detector, model, device: str, codes: list[str], stage: str = "crop",
              target_width: int = TARGET_WIDTH) -> dict:
    """Một 'cánh' thí nghiệm = một kernel (hoặc None = ảnh sạch, mốc trên).

    `stage` quyết định phép suy giảm đặt Ở ĐÂU, và đây là điểm khác nhau giữa v1 và v2:

      "image" (v1) — suy giảm ảnh gốc rồi detect + align lại. Giống pipeline thật, NHƯNG phép
            align cuối cùng resize vùng mặt về 112 px và **xoá gần hết** dấu vết của kernel:
            biên độ tần số cao đo được chỉ 0.0061 => thí nghiệm mất biến độc lập và TỰ VÔ HIỆU.
      "crop" (v2) — align trên ảnh SẠCH trước, rồi thu 112→24→112 ngay trên crop bằng kernel
            đang xét. Kernel trở thành thứ cuối cùng chạm vào tensor đầu vào, nên khác biệt
            thống kê còn nguyên. Đổi lại, khâu detect bị loại khỏi phép đo — có chủ đích, vì
            câu hỏi đang xét là câu hỏi về EMBEDDER.
    """
    gal_crops = []
    gal_owners = []
    for item in list_split("enrollment"):  # gallery LUÔN sạch (xem degradations.py)
        img = cv2.imread(str(item.path))
        det = pick_largest(detector.detect(img)) if img is not None else None
        if det is None:
            continue
        gal_crops.append(align_landmark(img, det))
        gal_owners.append(item.code)

    crops, records, hf = [], [], []
    for split in ("test", "stranger"):
        for item in list_split(split):
            img = cv2.imread(str(item.path))
            if img is None:
                records.append({"code": item.code, "split": split, "row": -1})
                continue
            if kernel is not None and stage == "image":
                img = shrink_then_grow(img, kernel, target_width)
            det = pick_largest(detector.detect(img))
            if det is None:
                records.append({"code": item.code, "split": split, "row": -1})
                continue
            crop = align_landmark(img, det)
            if kernel is not None and stage == "crop":
                crop = shrink_then_grow(crop, kernel, target_width)
            hf.append(high_freq_energy(crop))
            crops.append(crop)
            records.append({"code": item.code, "split": split, "row": len(crops) - 1})

    gal = l2_normalize(embed(model, gal_crops, device))
    probes = l2_normalize(embed(model, crops, device))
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

    # Cánh có thể KHÔNG CÒN ẢNH NÀO detect được (đã xảy ra thật với `nearest`). Đó là một kết
    # quả, không phải lỗi — nhưng mọi chỉ số dựa trên embedding đều vô nghĩa khi mẫu rỗng, nên
    # trả None thay vì trả NaN đội lốt một con số.
    base = {
        "n_detected": int(detected.sum()),
        "n_probe": int(len(detected)),
        "detect_rate": round(float(detected.mean()), 4),
        "high_freq_ratio": round(float(np.mean(hf)), 4) if hf else None,
    }
    if not detected.any():
        return {**base, "genuine_mean": None, "auc": None, "macro_recall": 0.0, "macro_f1": 0.0,
                "threshold": None, "note": "detector KHÔNG tìm thấy mặt ở bất kỳ ảnh nào"}

    gen, imp = genuine_impostor(scores, probe_codes, probe_splits, codes, detected)
    _f, _t, auc = roc_auc(gen, imp)
    grid = np.arange(0.10, 0.71, 0.005)
    f1s = [evaluate_scores(scores, probe_codes, probe_splits, codes, float(t)).macro_f1 for t in grid]
    thr = float(grid[int(np.argmax(f1s))])
    res = evaluate_scores(scores, probe_codes, probe_splits, codes, thr)

    return {
        **base,
        "genuine_mean": round(float(gen.mean()), 4),
        "auc": round(auc, 4),
        "macro_recall": round(res.macro_recall, 4),
        "macro_f1": round(res.macro_f1, 4),
        "threshold": round(thr, 4),  # ngưỡng riêng từng cánh (N6)
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="6C-D4 — kernel nội suy: mất thông tin hay lệch thống kê?")
    parser.add_argument("--stage", choices=("crop", "image"), default="crop",
                        help="'image' = bản v1 (đã tự vô hiệu); 'crop' = bản v2, kernel chạm thẳng vào tensor đầu vào")
    parser.add_argument("--target-width", type=int, default=TARGET_WIDTH,
                        help="bề rộng nút cổ chai (px). 11 = mức tương đương small24_blur7 của 6B trên khung mặt")
    parser.add_argument("--suffix", default="", help="hậu tố tên file đầu ra")
    args = parser.parse_args()

    ensure_eval_dir()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    codes = gallery_codes()
    model = build_and_load(DEFAULT_CKPT).to(device).eval()
    detector = ScrfdDetector()

    arms = {"clean_reference": build_arm(None, detector, model, device, codes, args.stage, args.target_width)}
    print(f"[i] clean_reference  AUC={arms['clean_reference']['auc']:.4f}")
    for kernel in KERNELS:
        arms[kernel] = build_arm(kernel, detector, model, device, codes, args.stage, args.target_width)
        a = arms[kernel]
        gen_txt = "  —  " if a["genuine_mean"] is None else f"{a['genuine_mean']:.4f}"
        auc_txt = "  —  " if a["auc"] is None else f"{a['auc']:.4f}"
        hf_txt = "  —  " if a["high_freq_ratio"] is None else f"{a['high_freq_ratio']:.4f}"
        print(
            f"[i] {kernel:<16} genuine={gen_txt} AUC={auc_txt} recall={a['macro_recall']:.4f} "
            f"tần-số-cao={hf_txt} detect={a['detect_rate']:.3f}"
        )

    # Chỉ so các cánh CÒN ĐO ĐƯỢC. Cánh detect sập hoàn toàn được báo cáo riêng — gộp nó vào
    # biên độ bằng một số 0 giả sẽ biến "detector chết" thành "embedding kém", hai chuyện khác hẳn.
    kernel_names = [k for k in KERNELS if arms[k]["genuine_mean"] is not None]
    dead_arms = [k for k in KERNELS if arms[k]["genuine_mean"] is None]
    aucs = np.array([arms[k]["auc"] for k in kernel_names])
    gens = np.array([arms[k]["genuine_mean"] for k in kernel_names])
    hfs = np.array([arms[k]["high_freq_ratio"] for k in kernel_names])
    spread_auc = float(aucs.max() - aucs.min())
    spread_gen = float(gens.max() - gens.min())
    unsharp_gain = arms["linear_unsharp"]["genuine_mean"] - arms["linear"]["genuine_mean"]
    hf_spread = float(hfs.max() - hfs.min())

    # Điều kiện tiên quyết: các kernel PHẢI thật sự khác nhau về thống kê tầng thấp, nếu không
    # thì "chênh lệch nhỏ" chỉ chứng minh rằng ta đã không đổi biến độc lập nào cả.
    if hf_spread < 0.02:
        verdict = "VÔ HIỆU — các kernel không tạo ra khác biệt thống kê đủ lớn; thí nghiệm không có biến độc lập"
    elif spread_gen < 0.03 and abs(unsharp_gain) < 0.03:
        verdict = (
            "H_info — đổi hẳn thống kê tầng thấp (kể cả bơm lại tần số cao) gần như KHÔNG đổi kết quả; "
            "cái thiếu là THÔNG TIN, không phải kiểu thống kê"
        )
    else:
        verdict = "H_shift còn sống — kết quả phụ thuộc mạnh vào cách nội suy, tức phần lớn là chuyện thống kê"

    payload = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "experiment": "6C-D4 — cùng nút cổ chai thông tin (24 px, INTER_AREA), khác cách phóng lại",
        "model": "AdaFace IR-50 (MS1MV2)",
        "target_width": args.target_width,
        "stage": args.stage,
        "design_note": (
            "Mọi cánh dùng CHUNG một phép thu nhỏ INTER_AREA về 24 px => lượng thông tin như nhau. "
            "Chỉ khác cách phóng lại => chỉ khác thống kê tầng thấp. Đây là biến độc lập duy nhất."
        ),
        "arms": arms,
        "arms_with_no_detection": dead_arms,
        "discriminators": {
            "kernels_compared": kernel_names,
            "auc_spread_across_kernels": round(spread_auc, 4),
            "genuine_spread_across_kernels": round(spread_gen, 4),
            "unsharp_minus_linear_genuine": round(unsharp_gain, 4),
            "high_freq_ratio_spread": round(hf_spread, 4),
        },
        "verdict": verdict,
    }
    json_path = EVAL_DIR / f"interp_kernel{args.suffix}.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
    x = np.arange(len(kernel_names))
    axes[0].bar(x, gens, color="#4C72B0")
    axes[0].axhline(
        arms["clean_reference"]["genuine_mean"], color="green", ls="--", lw=1.4, label="ảnh sạch (mốc trên)"
    )
    for i, v in enumerate(gens):
        axes[0].text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    axes[0].set_title(f"Similarity cặp đúng người\nbiên độ giữa các kernel = {spread_gen:.3f}", fontsize=10)
    axes[0].legend(fontsize=8)

    axes[1].bar(x, hfs, color="#DD8452")
    for i, v in enumerate(hfs):
        axes[1].text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    axes[1].set_title(
        f"Tỉ lệ năng lượng tần số cao của ảnh vào\n(kiểm chứng biến độc lập, biên độ = {hf_spread:.3f})",
        fontsize=10,
    )
    for ax in axes:
        ax.set_xticks(x), ax.set_xticklabels(kernel_names, rotation=20, fontsize=8.5), ax.grid(alpha=0.3, axis="y")
    fig.suptitle("6C-D4 · Cùng 24 px nguồn, khác cách phóng lại — thông tin giữ nguyên, thống kê thay đổi", fontsize=11)
    fig.tight_layout()
    fig_path = FIG_DIR / f"interp_kernel{args.suffix}.png"
    fig.savefig(fig_path, dpi=150)
    plt.close(fig)

    print(f"[i] biên độ genuine = {spread_gen:.4f} · unsharp − linear = {unsharp_gain:+.4f} · biên độ tần số cao = {hf_spread:.4f}")
    print(f"[=>] {verdict}")
    print(f"[✓] {json_path}\n    {fig_path}")


if __name__ == "__main__":
    main()
