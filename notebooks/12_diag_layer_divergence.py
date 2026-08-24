"""Giai đoạn 6C-D2 — Phân kỳ activation theo tầng: mất thông tin hay lệch phân bố?

NGHỊCH LÝ ĐANG ĐIỀU TRA (số của chính nhóm, `docs/12-KetQuaThucNghiem.md` §4.1):
`blur13` giữ recall 0.9943 nhưng `small24_blur7` chỉ còn 0.16 (AdaFace) / 0.53 (ArcFace).
Cả hai đều là phép lọc thông thấp, cả hai detector đều KHÔNG sót ảnh nào. Vậy vì sao chênh
nhau nhiều lần?

Hai giả thuyết cạnh tranh (`data/eval/preregistered_predictions.md` §D2):
  H_info  — mặt 24 px thật sự không còn chi tiết; phóng lên 112 không tạo lại được.
            Chữ ký dự đoán: phân kỳ TĂNG DẦN qua các stage. Cách chữa: multi-scale (sửa kiến trúc).
  H_shift — ảnh phóng to có thống kê tầng thấp lạ (mượt bất thường, vệt nội suy) mà dữ liệu
            train chưa từng thấy → tầng đầu phản ứng sai. Chữ ký: phân kỳ LỚN NGAY stage 1-2
            rồi đi ngang. Cách chữa: hiệu chỉnh chuẩn hoá (gần như miễn phí).

`docs/12` §4.1(a) hiện đang MẶC ĐỊNH H_info mà chưa kiểm chứng — một giả định đội lốt kết
luận. Script này là phép kiểm chứng đó.

BA QUYẾT ĐỊNH PHƯƠNG PHÁP, mỗi cái chặn một cách đọc sai số liệu:

1. **Dùng chung MỘT phép align.** Landmark lấy từ ảnh SẠCH rồi áp cho cả bản suy giảm, nên
   hai đầu vào khác nhau ĐÚNG ở phần pixel. Nếu để detector chạy lại trên ảnh xấu thì chênh
   lệch thu được lẫn cả sai số hình học của align — không tách được nữa.

2. **Có dòng đối chứng `blur13`** (N3). Ta *biết* nó vô hại. Nếu `small24_blur7` cho phân kỳ
   lớn mà `blur13` cũng lớn tương tự thì con số tuyệt đối chẳng nói lên gì; cái phân biệt
   phải là HÌNH DẠNG đường cong.

3. **Chuẩn hoá theo phân kỳ Ở ĐẦU VÀO** (cột `/input`). Hai điều kiện làm hỏng pixel ở mức
   khác nhau ngay từ đầu, nên so activation thô là so hai thứ xuất phát từ hai điểm khác
   nhau. Tỉ số `phân kỳ_stage_k / phân kỳ_đầu_vào` mới trả lời được câu hỏi thật sự quan
   trọng: mạng KHUẾCH ĐẠI hay DẬP TẮT nhiễu loạn khi đi sâu?

Đầu ra:
  data/eval/figures/layer_divergence.png
  data/eval/layer_divergence.json

Chạy:  conda run -n tttn python notebooks/12_diag_layer_divergence.py --n-images 200
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime

import cv2
import numpy as np
import torch

from adaface_net import DEFAULT_CKPT, build_and_load
from degradations import CONDITION_PRESETS, apply_ops, stable_seed
from eval_common import EVAL_DIR, ScrfdDetector, align_landmark, ensure_eval_dir, list_split, pick_largest

FIG_DIR = EVAL_DIR / "figures"

# Điều kiện đo. Thứ tự = thứ tự vẽ. `blur13` là ĐỐI CHỨNG (đã biết vô hại).
CONDITIONS = ["blur13", "small28", "small24_blur7"]
CONDITION_ROLE = {
    "blur13": "đối chứng — recall 0.9943, biết là vô hại",
    "small28": "hỏng vừa",
    "small24_blur7": "hỏng nặng — đối tượng điều tra",
}
# Ba điều kiện này nằm trong MIXED_HARD_LEVELS chứ không phải CONDITION_PRESETS — khai báo
# lại y nguyên ở đây để số của D2 so được trực tiếp với bảng recall ở `docs/12` §4.1.
EXTRA_PRESETS = {
    "blur13": {"blur": 13},
    "small28": {"downscale": 28},
    "small24_blur7": {"downscale": 24, "blur": 7},
}


def preprocess(aligned_bgr: np.ndarray, device: str) -> torch.Tensor:
    """Đúng tiền xử lý của AdaFace: giữ BGR, (x/255 - 0.5)/0.5 (models/README.md §3)."""
    arr = (aligned_bgr.astype(np.float32) / 255.0 - 0.5) / 0.5
    return torch.from_numpy(arr.transpose(2, 0, 1)[None]).float().to(device)


class StageTap:
    """Bắt output của 4 stage bằng forward hook.

    Ranh giới stage suy ra TỪ depths của chính model (không hard-code): với depths
    (3,4,14,3) thì stage kết thúc ở block 2, 6, 20, 23.
    """

    def __init__(self, model, depths=(3, 4, 14, 3)) -> None:
        self.acts: dict[str, torch.Tensor] = {}
        self.handles = []
        ends, acc = [], 0
        for d in depths:
            acc += d
            ends.append(acc - 1)
        self.names = ["stem"] + [f"stage{i+1}" for i in range(len(depths))]
        self.handles.append(model.input_layer.register_forward_hook(self._make("stem")))
        for i, end in enumerate(ends):
            self.handles.append(model.body[end].register_forward_hook(self._make(f"stage{i+1}")))

    def _make(self, name):
        def hook(_module, _inp, out):
            self.acts[name] = out.detach()

        return hook

    def close(self) -> None:
        for h in self.handles:
            h.remove()


def relative_divergence(a: torch.Tensor, b: torch.Tensor) -> float:
    return float(torch.norm(a - b) / torch.norm(a))


def main() -> None:
    parser = argparse.ArgumentParser(description="6C-D2 — phân kỳ activation theo tầng")
    parser.add_argument("--n-images", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    ensure_eval_dir()
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = build_and_load(DEFAULT_CKPT).to(device).eval()
    detector = ScrfdDetector()
    tap = StageTap(model)

    items = list_split("test")
    rng = np.random.default_rng(args.seed)
    idx = rng.permutation(len(items))[: args.n_images]
    items = [items[i] for i in sorted(idx)]
    print(f"[i] {len(items)} ảnh test · device={device} · điều kiện: {', '.join(CONDITIONS)}")

    per_cond: dict[str, dict[str, list[float]]] = {
        c: {name: [] for name in tap.names + ["input", "embedding_cos"]} for c in CONDITIONS
    }
    n_used = 0

    for item in items:
        img = cv2.imread(str(item.path))
        if img is None:
            continue
        det = pick_largest(detector.detect(img))
        if det is None:
            continue  # ảnh sạch mà detect trượt thì không có mốc so sánh -> bỏ, có ghi số lượng
        n_used += 1

        clean_in = preprocess(align_landmark(img, det), device)
        with torch.no_grad():
            feat_clean, _ = model(clean_in)
        acts_clean = {k: v.clone() for k, v in tap.acts.items()}

        for cond in CONDITIONS:
            ops = EXTRA_PRESETS.get(cond) or CONDITION_PRESETS[cond]
            degraded = apply_ops(img, ops, seed=stable_seed(item.name))
            # CÙNG landmark của ảnh sạch -> hình học giống hệt, chỉ pixel khác (quyết định 1)
            deg_in = preprocess(align_landmark(degraded, det), device)
            with torch.no_grad():
                feat_deg, _ = model(deg_in)

            per_cond[cond]["input"].append(relative_divergence(clean_in, deg_in))
            for name in tap.names:
                per_cond[cond][name].append(relative_divergence(acts_clean[name], tap.acts[name]))
            per_cond[cond]["embedding_cos"].append(float((feat_clean * feat_deg).sum()))

    tap.close()

    summary = {}
    for cond in CONDITIONS:
        d = per_cond[cond]
        stages = {name: float(np.mean(d[name])) for name in tap.names}
        inp = float(np.mean(d["input"]))
        summary[cond] = {
            "role": CONDITION_ROLE[cond],
            "input_divergence": round(inp, 4),
            "stage_divergence": {k: round(v, 4) for k, v in stages.items()},
            "stage_divergence_std": {name: round(float(np.std(d[name])), 4) for name in tap.names},
            # >1 = mạng KHUẾCH ĐẠI nhiễu loạn so với mức có sẵn ở đầu vào; <1 = dập tắt bớt
            "amplification_vs_input": {k: round(v / inp, 4) for k, v in stages.items()},
            "embedding_cos_mean": round(float(np.mean(d["embedding_cos"])), 4),
            "embedding_cos_std": round(float(np.std(d["embedding_cos"])), 4),
        }

    ctrl, target = summary["blur13"], summary["small24_blur7"]
    last = tap.names[-1]
    ratio_last = target["stage_divergence"][last] / ctrl["stage_divergence"][last]
    # Đường cong "đi lên" hay "đi ngang": so stage cuối với stage 1 SAU khi đã trừ mức đầu vào
    shape_target = target["amplification_vs_input"][last] / target["amplification_vs_input"]["stage1"]
    shape_ctrl = ctrl["amplification_vs_input"][last] / ctrl["amplification_vs_input"]["stage1"]

    if ratio_last < 1.2:
        verdict = "KHÔNG PHÂN GIẢI ĐƯỢC — hai đường cong quá giống nhau, phép đo không đủ sức phân biệt"
    elif shape_target > shape_ctrl * 1.15:
        verdict = "Nghiêng H_info — nhiễu loạn bị KHUẾCH ĐẠI theo độ sâu, khác hẳn dạng của đối chứng blur13"
    else:
        verdict = "Nghiêng H_shift — hỏng ngay tầng đầu rồi đi ngang, dạng đường cong giống đối chứng"

    payload = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "experiment": "6C-D2 — phân kỳ activation theo tầng",
        "model": "AdaFace IR-50 (MS1MV2)",
        "n_images_requested": args.n_images,
        "n_images_used": n_used,
        "seed": args.seed,
        "metric": "‖a_sạch − a_suygiảm‖_F / ‖a_sạch‖_F, trung bình trên các ảnh",
        "align_note": "landmark lấy từ ảnh SẠCH, dùng chung cho cả bản suy giảm — chỉ pixel khác nhau",
        "conditions": summary,
        "discriminators": {
            f"ratio_{last}_target_over_control": round(ratio_last, 4),
            "shape_growth_target": round(shape_target, 4),
            "shape_growth_control": round(shape_ctrl, 4),
            # Bổ sung SAU khi nhìn kết quả lần chạy đầu — xem `unanticipated_observation`.
            "input_divergence_ratio_target_over_control": round(
                target["input_divergence"] / ctrl["input_divergence"], 4
            ),
            f"amplification_{last}_target_over_control": round(
                target["amplification_vs_input"][last] / ctrl["amplification_vs_input"][last], 4
            ),
        },
        "verdict": verdict,
        "verdict_rule": (
            "Quy tắc phán định được viết TRƯỚC khi chạy và KHÔNG sửa sau khi thấy số "
            "(<1.2× = không phân giải được; shape_growth mục tiêu > 1.15× đối chứng = H_info; "
            "còn lại = H_shift)."
        ),
        "unanticipated_observation": (
            "Không nằm trong dự đoán đăng ký trước: hệ số khuếch đại ở stage cuối GẦN NHƯ BẰNG NHAU "
            "cho cả ba điều kiện, và tỉ số phân kỳ ở stage cuối gần đúng bằng tỉ số phân kỳ ngay tại "
            "ĐẦU VÀO. Nghĩa là mạng KHÔNG phản ứng đặc biệt với mặt nhỏ — nó khuếch đại mọi nhiễu "
            "loạn theo cùng một hệ số; toàn bộ chênh lệch đã có sẵn ở mức pixel. Quan sát này KHÔNG "
            "được dùng để đổi phán định ở trên; nó là dữ liệu bổ sung, và câu hỏi H_info/H_shift vẫn "
            "phải do D3 (hiệu chỉnh BN) trả lời."
        ),
    }
    json_path = EVAL_DIR / "layer_divergence.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # --- Hình ---
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    xs = range(len(tap.names))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    for cond in CONDITIONS:
        s = summary[cond]
        style = dict(marker="o", lw=2.2) if cond == "small24_blur7" else dict(marker="s", ls="--", lw=1.6)
        axes[0].plot(xs, [s["stage_divergence"][n] for n in tap.names], label=cond, **style)
        axes[1].plot(xs, [s["amplification_vs_input"][n] for n in tap.names], label=cond, **style)
    axes[1].axhline(1.0, color="gray", lw=1, ls=":", label="bằng mức nhiễu loạn ở đầu vào")
    axes[0].set_title("Phân kỳ tương đối theo tầng")
    axes[0].set_ylabel("‖Δa‖ / ‖a_sạch‖")
    axes[1].set_title("Chuẩn hoá theo phân kỳ đầu vào\n(>1 = mạng khuếch đại, <1 = dập tắt)")
    axes[1].set_ylabel("phân kỳ tầng / phân kỳ đầu vào")
    for ax in axes:
        ax.set_xticks(list(xs)), ax.set_xticklabels(tap.names)
        ax.grid(alpha=0.3), ax.legend(fontsize=8)
    fig.suptitle(f"6C-D2 · AdaFace IR-50 · {n_used} ảnh test · cùng phép align", fontsize=11)
    fig.tight_layout()
    fig_path = FIG_DIR / "layer_divergence.png"
    fig.savefig(fig_path, dpi=150)
    plt.close(fig)

    for cond in CONDITIONS:
        s = summary[cond]
        curve = " ".join(f"{n}={s['stage_divergence'][n]:.3f}" for n in tap.names)
        print(f"[i] {cond:<14} input={s['input_divergence']:.3f}  {curve}  cos_emb={s['embedding_cos_mean']:.4f}")
    print(f"[i] tỉ số {last} (mục tiêu/đối chứng) = {ratio_last:.2f}×")
    print(f"[=>] {verdict}")
    print(f"[✓] {json_path}\n    {fig_path}")


if __name__ == "__main__":
    main()
