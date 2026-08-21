"""Giai đoạn 6C-D1 — Bản đồ năng lượng KHÔNG GIAN của lớp fully-connected.

NGHỊCH LÝ ĐANG ĐIỀU TRA: 29.47% tham số của IR-50 nằm trong **một** lớp
`Linear(25088 -> 512)` — thứ mà dòng CNN tổng quát đã bỏ từ 2015 để thay bằng Global Average
Pooling. Dòng nhận dạng khuôn mặt vẫn giữ. Câu hỏi: giữ vì nó THẬT SỰ làm việc gì đó, hay
giữ theo quán tính?

Hai giả thuyết cạnh tranh (`data/eval/preregistered_predictions.md` §D1):
  H_spatial — FC học TRỌNG SỐ THEO VỊ TRÍ: sau align 5 điểm, mỗi ô trong lưới 7×7 ứng với
              một vùng giải phẫu cố định (mắt / mũi / miệng / nền), nên đối xử khác nhau là
              hợp lý. Đây đúng là lập luận MobileFaceNet dùng để phê phán GAP.
  H_thua    — FC đối xử gần như đều mọi vị trí, tức đang làm công việc của một phép trung
              bình nhưng tốn 12.58M tham số.

CÁCH ĐO — không cần chạy mạng, không cần GPU, không cần ảnh: `nn.Flatten()` duyệt tensor
(B, 512, 7, 7) theo thứ tự C-H-W, nên cột thứ `c*49 + h*7 + w` của ma trận trọng số
(512, 25088) chính là trọng số nối kênh `c` tại ô `(h, w)`. Reshape về (512, 512, 7, 7) rồi
lấy chuẩn Frobenius trên hai trục đầu => 49 con số = "mạng dồn bao nhiêu sức nặng vào từng
ô của lưới 7×7".

    ⚠️ Toàn bộ kết luận dựa vào ĐÚNG MỘT giả định: thứ tự của Flatten là C-H-W. Giả định này
    được KIỂM CHỨNG BẰNG CODE trong `verify_flatten_order()` chứ không phải tin vào tài liệu.

Đầu ra:
  data/eval/figures/fc_spatial_energy.png
  data/eval/fc_spatial_energy.json

Chạy:  conda run -n tttn python notebooks/11_diag_fc_spatial.py
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

from adaface_net import DEFAULT_CKPT, load_backbone_state_dict
from eval_common import EVAL_DIR, ensure_eval_dir

FIG_DIR = EVAL_DIR / "figures"


def verify_flatten_order() -> None:
    """Kiểm chứng giả định C-H-W bằng một tensor đánh dấu, thay vì tin vào tài liệu.

    Nếu PyTorch đổi quy ước (hoặc nếu tôi nhớ nhầm), phép reshape ở dưới sẽ trộn lẫn trục
    kênh với trục không gian và heatmap thu được là RÁC — nhưng vẫn trông như một heatmap
    hợp lệ. Đó là kiểu lỗi không nhìn thấy được, nên phải chặn bằng assert.
    """
    probe = torch.arange(1 * 512 * 7 * 7, dtype=torch.float32).reshape(1, 512, 7, 7)
    flat = torch.nn.Flatten()(probe)
    assert torch.equal(flat.reshape(1, 512, 7, 7), probe), "Flatten KHÔNG theo thứ tự C-H-W"
    # c=3, h=2, w=5 phải nằm ở cột 3*49 + 2*7 + 5
    assert flat[0, 3 * 49 + 2 * 7 + 5].item() == probe[0, 3, 2, 5].item()
    print("[✓] Giả định thứ tự Flatten = C-H-W đã được kiểm chứng bằng code.")


def spatial_energy(weight: np.ndarray, grid: int = 7) -> np.ndarray:
    """weight (512, 25088) -> năng lượng (grid, grid).

    Năng lượng tại ô (h, w) = chuẩn Frobenius của lát cắt (512 out × 512 kênh) tại ô đó, tức
    tổng bình phương mọi trọng số đọc từ vị trí đó. Đây là đại lượng bất biến với việc hoán
    vị kênh / hoán vị chiều đầu ra — nên nó đo đúng "vị trí", không lẫn thứ khác vào.
    """
    n_out, n_in = weight.shape
    channels = n_in // (grid * grid)
    assert channels * grid * grid == n_in, f"{n_in} không chia hết cho {grid}x{grid}"
    w4 = weight.reshape(n_out, channels, grid, grid)
    return np.sqrt((w4.astype(np.float64) ** 2).sum(axis=(0, 1)))


def plot(energy: np.ndarray, stats: dict, out_path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    norm_energy = energy / energy.mean()
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))

    im = axes[0].imshow(norm_energy, cmap="magma")
    axes[0].set_title(
        f"Năng lượng trọng số FC theo vị trí (chuẩn hoá về trung bình = 1)\n"
        f"max/min = {stats['ratio_max_min']:.2f}×   ·   std/mean = {stats['rel_std']:.3f}"
    )
    axes[0].set_xlabel("cột trong lưới 7×7"), axes[0].set_ylabel("hàng")
    axes[0].set_xticks(range(7)), axes[0].set_yticks(range(7))
    for h in range(7):
        for w in range(7):
            axes[0].text(
                w, h, f"{norm_energy[h, w]:.2f}", ha="center", va="center", fontsize=7.5,
                color="white" if norm_energy[h, w] < norm_energy.max() * 0.72 else "black",
            )
    fig.colorbar(im, ax=axes[0], fraction=0.046)

    # Biên theo hàng/cột: cho biết lệch theo chiều dọc (trán-cằm) hay chiều ngang (trái-phải).
    axes[1].plot(norm_energy.mean(axis=1), marker="o", label="trung bình theo HÀNG (trán → cằm)")
    axes[1].plot(norm_energy.mean(axis=0), marker="s", label="trung bình theo CỘT (trái → phải)")
    axes[1].axhline(1.0, color="gray", ls="--", lw=1, label="mức đều tuyệt đối (GAP)")
    axes[1].set_ylim(0, max(1.35, norm_energy.max() * 1.1))
    axes[1].set_xlabel("chỉ số trong lưới 7×7"), axes[1].set_ylabel("năng lượng tương đối")
    axes[1].set_title("Biên theo hàng / cột")
    axes[1].legend(fontsize=8), axes[1].grid(alpha=0.3)

    fig.suptitle("6C-D1 · AdaFace IR-50 · output_layer.3.weight (512 × 25088)", fontsize=11)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    verify_flatten_order()
    ensure_eval_dir()
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    state = load_backbone_state_dict(DEFAULT_CKPT)
    weight = state["output_layer.3.weight"].numpy()
    assert weight.shape == (512, 25088), f"shape lạ: {weight.shape}"
    print(f"[i] output_layer.3.weight {weight.shape} — {weight.size:,} tham số ({weight.size/43_585_600:.2%} toàn mạng)")

    energy = spatial_energy(weight)
    norm_energy = energy / energy.mean()
    flat = norm_energy.reshape(-1)
    argmax, argmin = int(flat.argmax()), int(flat.argmin())

    corners = [norm_energy[0, 0], norm_energy[0, 6], norm_energy[6, 0], norm_energy[6, 6]]
    center = norm_energy[2:5, 2:5]

    stats = {
        "ratio_max_min": float(flat.max() / flat.min()),
        "rel_std": float(flat.std() / flat.mean()),
        "max_cell": [argmax // 7, argmax % 7],
        "min_cell": [argmin // 7, argmin % 7],
        "corner_mean": float(np.mean(corners)),
        "center3x3_mean": float(center.mean()),
        "center_over_corner": float(center.mean() / np.mean(corners)),
    }

    verdict = (
        "H_thua (gần đều — FC ≈ phép trung bình có trọng số nhẹ)"
        if stats["ratio_max_min"] < 2.0
        else ("H_spatial (lệch mạnh — vị trí thật sự quan trọng)" if stats["ratio_max_min"] > 4.0 else "TRUNG GIAN")
    )

    payload = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "experiment": "6C-D1 — bản đồ năng lượng không gian của lớp FC",
        "checkpoint": str(DEFAULT_CKPT),
        "layer": "output_layer.3.weight",
        "shape": list(weight.shape),
        "n_params": int(weight.size),
        "share_of_model": round(float(weight.size) / 43_585_600, 6),
        "energy_7x7_raw": energy.round(4).tolist(),
        "energy_7x7_normalized": norm_energy.round(4).tolist(),
        "row_profile": norm_energy.mean(axis=1).round(4).tolist(),
        "col_profile": norm_energy.mean(axis=0).round(4).tolist(),
        "stats": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in stats.items()},
        "verdict": verdict,
        "note": (
            "Ngưỡng phân định (<2.0 = H_thua, >4.0 = H_spatial) đã ghi trong "
            "data/eval/preregistered_predictions.md TRƯỚC khi chạy."
        ),
    }
    json_path = EVAL_DIR / "fc_spatial_energy.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    fig_path = FIG_DIR / "fc_spatial_energy.png"
    plot(energy, stats, fig_path)

    print(f"[i] max/min       = {stats['ratio_max_min']:.3f}×   (ô cao nhất {stats['max_cell']}, thấp nhất {stats['min_cell']})")
    print(f"[i] std/mean      = {stats['rel_std']:.4f}")
    print(f"[i] tâm 3×3 / góc = {stats['center_over_corner']:.3f}×")
    print(f"[=>] {verdict}")
    print(f"[✓] {json_path}\n    {fig_path}")


if __name__ == "__main__":
    main()
