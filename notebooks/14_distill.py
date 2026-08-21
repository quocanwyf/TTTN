"""Giai đoạn 6D §3.1 — Chưng cất teacher (AdaFace IR-50) sang các biến thể E0-E5.

Ba mẹo gỡ nút thắt "bỏ block khỏi mạng pretrained thì hỏng, train lại từ đầu thì bất khả thi
với 4 GB VRAM" (docs/13-KeHoachNghienCuu.md §3.1):

  1. KẾ THỪA TRỌNG SỐ — `arch_variants.inherit_from_teacher()` copy input_layer, BN2d(512)
     đầu head, và mọi block body có cùng vị trí (stage, offset) với teacher. Student khởi đầu
     đã gần teacher thay vì ngẫu nhiên hoàn toàn -> hội tụ nhanh hơn nhiều.
  2. CHƯNG CẤT THAY VÌ PHÂN LOẠI — loss `1 - cos(student(x), teacher(x))`, không nhãn danh
     tính -> không head 5749 lớp (tiết kiệm VRAM), và KHÔNG có đường rò rỉ nhãn.
  3. CACHE EMBEDDING TEACHER MỘT LẦN — `data/distill_cache/` lưu ảnh đã align + embedding
     teacher, dùng chung cho cả 6 biến thể; teacher tốn 0 VRAM, 0 thời gian sau lần đầu.

N5 (chống rò rỉ bằng CODE): `assert_no_leakage()` chạy ở DÒNG ĐẦU `main()`, trước khi build
cache hay train bất cứ gì.

Chạy:
  conda run -n tttn python notebooks/14_distill.py --variant E0 --epochs 1 --n-images 64   # smoke test
  conda run -n tttn python notebooks/14_distill.py --variant all --epochs 4                # full
"""

from __future__ import annotations

import argparse
import importlib
import json
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import torch

import degradations
from adaface_net import DEFAULT_CKPT, build_and_load, load_backbone_state_dict
from arch_variants import VARIANTS, VariantSpec, build_student, inherit_from_teacher
from eval_common import REPO_ROOT, ScrfdDetector, align_landmark, pick_largest

_trainset = importlib.import_module("10_build_trainset")  # tên module bắt đầu bằng số -> import động

CACHE_DIR = REPO_ROOT / "data" / "distill_cache"
OUT_DIR = REPO_ROOT / "models" / "distilled"

# E0_aug (docs/15 §8, §2) — mức suy giảm dùng để trộn vào tập train. Lấy đúng bộ mức đã
# dùng ở eval (MIXED_LEVELS + MIXED_HARD_LEVELS, bỏ "clean" vì phần "không suy giảm" đã có
# sẵn từ những ảnh không bị chọn) -> phân bố suy giảm khi train khớp phân bố lúc đo.
AUGMENT_LEVEL_POOL: list[tuple[str, dict]] = [
    (name, ops) for name, ops in degradations.MIXED_LEVELS if name != "clean"
] + degradations.MIXED_HARD_LEVELS


def preprocess_batch(images_uint8: np.ndarray, device: str) -> torch.Tensor:
    """AdaFace ăn BGR, chuẩn hoá (x/255-0.5)/0.5 (models/README.md §3) — giống hệt eval_common."""
    arr = images_uint8.astype(np.float32)
    arr = (arr / 255.0 - 0.5) / 0.5
    return torch.from_numpy(arr.transpose(0, 3, 1, 2)).float().to(device)


def build_or_load_cache(device: str, n_images: int, seed: int, rebuild: bool) -> tuple[np.ndarray, np.ndarray]:
    """Trả (crops uint8 (N,112,112,3) BGR, teacher_embeddings float32 (N,512) đã L2-normalize).

    Cache theo `n_images` cụ thể (0 = toàn bộ) — smoke test dùng cache nhỏ riêng, không đụng
    cache full để không phải build lại 12k ảnh mỗi lần thử.
    """
    tag = f"n{n_images}" if n_images else "full"
    crops_path = CACHE_DIR / f"aligned_crops_{tag}.npy"
    emb_path = CACHE_DIR / f"teacher_embeddings_{tag}.npy"
    meta_path = CACHE_DIR / f"cache_meta_{tag}.json"

    if not rebuild and crops_path.is_file() and emb_path.is_file():
        crops = np.load(crops_path)
        embeddings = np.load(emb_path)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        print(f"[i] Dùng cache có sẵn ({tag}): {len(crops)} ảnh, tạo lúc {meta['created_at']}")
        return crops, embeddings

    paths = _trainset.train_image_paths(max_images=n_images or None, seed=seed)
    print(f"[i] Xây cache mới ({tag}): align + embed {len(paths)} ảnh train...")

    detector = ScrfdDetector()
    teacher = build_and_load(DEFAULT_CKPT).to(device).eval()

    crops: list[np.ndarray] = []
    n_failed = 0
    for i, path in enumerate(paths):
        img = cv2.imread(str(path))
        if img is None:
            n_failed += 1
            continue
        det = pick_largest(detector.detect(img))
        if det is None:
            n_failed += 1
            continue
        crops.append(align_landmark(img, det))
        if (i + 1) % 2000 == 0:
            print(f"    align {i + 1}/{len(paths)}...")
    crops_arr = np.stack(crops).astype(np.uint8)
    print(f"[i] Align xong: {len(crops_arr)}/{len(paths)} dùng được ({n_failed} detect trượt)")

    embeddings = np.zeros((len(crops_arr), 512), dtype=np.float32)
    batch = 64
    for s in range(0, len(crops_arr), batch):
        chunk = crops_arr[s : s + batch]
        with torch.no_grad():
            feat, _ = teacher(preprocess_batch(chunk, device))
        embeddings[s : s + len(chunk)] = feat.cpu().numpy()
    print(f"[i] Cache embedding teacher xong ({len(embeddings)} vector 512-d, đã L2-normalize)")

    del teacher
    if device == "cuda":
        torch.cuda.empty_cache()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    np.save(crops_path, crops_arr)
    np.save(emb_path, embeddings)
    meta_path.write_text(
        json.dumps(
            {
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "n_images_requested": len(paths),
                "n_images_used": len(crops_arr),
                "n_detect_failed": n_failed,
                "seed": seed,
                "teacher_ckpt": str(DEFAULT_CKPT),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return crops_arr, embeddings


def _pick_augment_level(idx: int) -> tuple[str, dict]:
    seed = degradations.stable_seed(f"mix_level_{idx}")
    return AUGMENT_LEVEL_POOL[seed % len(AUGMENT_LEVEL_POOL)]


def build_or_load_mixed_cache(
    crops: np.ndarray,
    teacher_emb: np.ndarray,
    device: str,
    tag: str,
    rebuild: bool,
) -> tuple[np.ndarray, np.ndarray, dict]:
    """E0_aug (docs/15 §8, §2) — thay ĐÚNG MỘT NỬA ảnh train (chọn cố định theo seed suy ra
    từ chỉ số ảnh) bằng bản suy giảm của CHÍNH ảnh đó, target = embedding teacher tính TRÊN
    ẢNH SUY GIẢM (không phải ảnh sạch) -> dạy student bắt chước đúng hành vi teacher khi ảnh
    xấu, không ép bất biến nhân tạo với embedding sạch.

    N3: giữ nguyên TỔNG SỐ ảnh/epoch bằng hệt E0 (chỉ đổi THÀNH PHẦN, không đổi SỐ LƯỢNG) ->
    biến độc lập duy nhất so với E0 là "có thấy ảnh suy giảm lúc train hay không", không lẫn
    với biến "nhiều dữ liệu hơn".
    """
    crops_path = CACHE_DIR / f"aligned_crops_mixedaug50_{tag}.npy"
    emb_path = CACHE_DIR / f"teacher_embeddings_mixedaug50_{tag}.npy"
    meta_path = CACHE_DIR / f"cache_meta_mixedaug50_{tag}.json"

    if not rebuild and crops_path.is_file() and emb_path.is_file():
        mixed_crops = np.load(crops_path)
        mixed_emb = np.load(emb_path)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        print(f"[i] Dùng cache mixed-aug có sẵn ({tag}): {len(mixed_crops)} ảnh, tạo lúc {meta['created_at']}")
        return mixed_crops, mixed_emb, meta

    n = len(crops)
    mask = np.array([degradations.stable_seed(f"mix_assign_{i}") % 2 == 0 for i in range(n)])
    idx_degrade = np.nonzero(mask)[0]
    print(
        f"[i] Xây cache mixed-aug ({tag}): suy giảm {len(idx_degrade)}/{n} ảnh "
        f"({len(idx_degrade) / n:.1%}), giữ nguyên phần còn lại..."
    )

    mixed_crops = crops.copy()
    level_counts: dict[str, int] = {}
    for i in idx_degrade:
        name, ops = _pick_augment_level(int(i))
        seed = degradations.stable_seed(f"mix_degrade_{i}")
        mixed_crops[i] = degradations.apply_ops(crops[i], ops, seed=seed)
        level_counts[name] = level_counts.get(name, 0) + 1

    teacher = build_and_load(DEFAULT_CKPT).to(device).eval()
    mixed_emb = teacher_emb.copy()
    degraded_subset = mixed_crops[idx_degrade]
    new_targets = np.zeros((len(idx_degrade), 512), dtype=np.float32)
    batch = 64
    for s in range(0, len(idx_degrade), batch):
        chunk = degraded_subset[s : s + batch]
        with torch.no_grad():
            feat, _ = teacher(preprocess_batch(chunk, device))
        new_targets[s : s + len(chunk)] = feat.cpu().numpy()
    mixed_emb[idx_degrade] = new_targets
    print(f"[i] Cache embedding teacher-trên-ảnh-suy-giảm xong ({len(idx_degrade)} vector)")

    del teacher
    if device == "cuda":
        torch.cuda.empty_cache()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    np.save(crops_path, mixed_crops)
    np.save(emb_path, mixed_emb)
    meta = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "n_total": n,
        "n_degraded": int(len(idx_degrade)),
        "degraded_fraction": round(len(idx_degrade) / n, 4),
        "level_counts": level_counts,
        "levels_pool": [name for name, _ in AUGMENT_LEVEL_POOL],
        "note": (
            "Target cho ảnh suy giảm = embedding teacher TÍNH TRÊN ẢNH SUY GIẢM (không phải "
            "embedding sạch trên ảnh gốc) -> không ép bất biến nhân tạo. Tổng số ảnh/epoch "
            "giữ nguyên bằng E0 (N3) -> biến độc lập DUY NHẤT là có/không thấy ảnh suy giảm "
            "lúc train, không phải 'nhiều dữ liệu hơn'."
        ),
    }
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[i] Cache mixed-aug xong: {level_counts}")
    return mixed_crops, mixed_emb, meta


def train_variant(
    spec: VariantSpec,
    crops: np.ndarray,
    teacher_emb: np.ndarray,
    teacher_state: dict[str, torch.Tensor],
    device: str,
    epochs: int,
    batch: int,
    lr: float,
    seed: int,
    extra_meta: dict | None = None,
) -> dict:
    student = build_student(spec)
    n_inherited = inherit_from_teacher(student, teacher_state)
    student = student.to(device)

    n = len(crops)
    optimizer = torch.optim.AdamW(student.parameters(), lr=lr, weight_decay=1e-4)
    steps_per_epoch = max(1, (n + batch - 1) // batch)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs * steps_per_epoch)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    teacher_emb_t = torch.from_numpy(teacher_emb).to(device)

    rng = np.random.default_rng(seed)
    idx = np.arange(n)
    student.train()
    loss_history: list[float] = []
    t0 = time.time()
    for epoch in range(epochs):
        rng.shuffle(idx)
        epoch_losses = []
        for s in range(0, n, batch):
            batch_idx = idx[s : s + batch]
            if len(batch_idx) < 2:
                continue  # BatchNorm cần >= 2 mẫu
            inputs = preprocess_batch(crops[batch_idx], device)
            target = teacher_emb_t[batch_idx]
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                feat, _ = student(inputs)
                loss = (1.0 - (feat * target).sum(dim=1)).mean()
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
            epoch_losses.append(loss.item())
        mean_loss = float(np.mean(epoch_losses)) if epoch_losses else float("nan")
        loss_history.append(mean_loss)
        print(f"  [{spec.name}] epoch {epoch + 1}/{epochs} loss={mean_loss:.4f}")
    elapsed = time.time() - t0
    student.eval()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ckpt_path = OUT_DIR / f"{spec.name}.pt"
    torch.save(student.state_dict(), ckpt_path)

    meta = {
        "variant": spec.name,
        "depths": list(spec.depths),
        "head_type": spec.head_type,
        "question": spec.question,
        "param_count": student.param_count(),
        "n_inherited_tensors": n_inherited,
        "teacher_ckpt": str(DEFAULT_CKPT),
        "train_images_used": n,
        "epochs": epochs,
        "batch_size": batch,
        "lr": lr,
        "seed": seed,
        "loss_history": [round(x, 5) for x in loss_history],
        "final_loss": round(loss_history[-1], 5) if loss_history else None,
        "elapsed_seconds": round(elapsed, 1),
        "device": device,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "checkpoint": str(ckpt_path),
    }
    if extra_meta:
        meta.update(extra_meta)
    meta_path = OUT_DIR / f"{spec.name}_meta.json"
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[✓] {spec.name} -> {ckpt_path.name} (loss cuối {meta['final_loss']}, {elapsed:.0f}s)")

    del student
    if device == "cuda":
        torch.cuda.empty_cache()
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="6D §3.1 — chưng cất AdaFace IR-50 sang biến thể E0-E5")
    parser.add_argument("--variant", default="all", choices=[*VARIANTS.keys(), "all"])
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--n-images", type=int, default=0, help="0 = toàn bộ tập train (~12017 ảnh)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--rebuild-cache", action="store_true")
    parser.add_argument(
        "--augment",
        action="store_true",
        help="E0_aug (docs/15 §8) — thay 50%% ảnh train bằng bản suy giảm, target = teacher trên ảnh suy giảm",
    )
    args = parser.parse_args()

    # --- N5: chốt chặn rò rỉ, DÒNG ĐẦU, trước khi tốn bất kỳ công gì --------------------
    trainset_meta = _trainset.load_trainset()
    _trainset.assert_no_leakage(trainset_meta["identities"].keys())

    names = list(VARIANTS.keys()) if args.variant == "all" else [args.variant]
    augment_names = [n for n in names if n.startswith("E0_aug")]
    if augment_names and not args.augment:
        raise SystemExit(f"[x] {augment_names} phải chạy kèm --augment (nếu không thì giống hệt E0, tốn công vô ích).")
    if args.augment and names != augment_names:
        raise SystemExit(
            "[x] --augment chỉ dùng với --variant bắt đầu bằng E0_aug (tránh lỡ tay ghi đè checkpoint E0-E5 sạch bằng dữ liệu suy giảm)."
        )
    extra_meta = {"augmented": True, "augment_fraction_target": 0.5} if args.augment else None

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[i] device={device}")

    crops, teacher_emb = build_or_load_cache(device, args.n_images, args.seed, args.rebuild_cache)
    if args.augment:
        tag = f"n{args.n_images}" if args.n_images else "full"
        crops, teacher_emb, _ = build_or_load_mixed_cache(crops, teacher_emb, device, tag, args.rebuild_cache)
    teacher_state = load_backbone_state_dict(DEFAULT_CKPT)

    results = []
    for name in names:
        spec = VARIANTS[name]
        print(f"\n=== {spec.name} — depths={spec.depths} head={spec.head_type} ({spec.question}) ===")
        results.append(
            train_variant(
                spec, crops, teacher_emb, teacher_state, device, args.epochs, args.batch, args.lr, args.seed,
                extra_meta=extra_meta,
            )
        )

    print("\nvariant  params        final_loss  elapsed_s")
    for r in results:
        print(f"{r['variant']:<8} {r['param_count']:>12,}  {r['final_loss']:>10}  {r['elapsed_seconds']:>9}")


if __name__ == "__main__":
    main()
