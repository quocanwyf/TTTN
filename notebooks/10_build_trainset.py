"""Giai đoạn 6C-0 — Chia tập TRAIN rời hẳn tập đánh giá + chốt chặn rò rỉ bằng CODE.

VÌ SAO TỒN TẠI (nguyên tắc N5, docs/13-KeHoachNghienCuu.md §0): mọi thí nghiệm từ 6C-D3
(hiệu chỉnh BatchNorm) tới 6D (chưng cất) đều phải "học" một thứ gì đó từ ảnh. Nếu ảnh đó
trùng danh tính với 70 ID dùng để đánh giá (20 người đã enroll + 50 người lạ) thì toàn bộ
con số sau đó vô giá trị — và điều tệ nhất: RÒ RỈ KHÔNG NHÌN THẤY ĐƯỢC BẰNG MẮT, kết quả
chỉ đơn giản đẹp lên một cách khó giải thích.

Nên chống rò rỉ ở đây không phải bằng ghi chú "nhớ đừng dùng ID eval" mà bằng hàm
`assert_no_leakage()` — mọi script có học/thống kê BẮT BUỘC gọi ở dòng đầu, vi phạm thì
CHƯƠNG TRÌNH DỪNG.

Đầu ra: `data/trainset_manifest.json` (seed cố định, danh sách ID, số ảnh).

Chạy:
  conda run -n tttn python notebooks/10_build_trainset.py
  conda run -n tttn python notebooks/10_build_trainset.py --max-images-per-id 5
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
MANIFEST_PATH = DATA_DIR / "dataset_manifest.json"
TRAINSET_PATH = DATA_DIR / "trainset_manifest.json"
DEFAULT_SEED = 42


def eval_lfw_names(manifest: dict | None = None) -> set[str]:
    """70 danh tính CẤM dùng để học: 20 người đã enroll (enrollment + test là cùng người,
    khác ảnh) và 50 người lạ dùng đo FAR."""
    manifest = manifest or json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    names: set[str] = set()
    for section in ("enrollment", "test", "strangers"):
        for info in manifest.get(section, {}).values():
            names.add(info["lfw_name"])
    return names


def assert_no_leakage(train_names, manifest_path: Path = MANIFEST_PATH) -> None:
    """CHỐT CHẶN N5 — gọi ở DÒNG ĐẦU của mọi script có học/ước lượng thống kê.

    `train_names` là tập tên thư mục LFW sẽ được dùng. Nếu giao với 70 ID đánh giá khác
    rỗng thì ném lỗi và dừng — không cảnh báo, không tự lọc giúp, vì tự lọc giúp sẽ che mất
    lỗi logic ở phía gọi.
    """
    banned = eval_lfw_names(json.loads(Path(manifest_path).read_text(encoding="utf-8")))
    overlap = sorted(set(train_names) & banned)
    if overlap:
        raise SystemExit(
            f"[x] RÒ RỈ DỮ LIỆU: {len(overlap)} danh tính vừa nằm trong tập học vừa nằm trong "
            f"tập đánh giá — {overlap[:10]}{' ...' if len(overlap) > 10 else ''}\n"
            "    Kết quả sinh ra từ tập này KHÔNG dùng được. Sửa phía gọi, đừng lọc ở đây."
        )
    print(f"[✓] N5 OK — {len(set(train_names))} ID học, giao rỗng với {len(banned)} ID đánh giá.")


def load_trainset(path: Path = TRAINSET_PATH) -> dict:
    if not path.is_file():
        raise SystemExit(f"[x] Thiếu {path} — chạy notebooks/10_build_trainset.py trước.")
    return json.loads(path.read_text(encoding="utf-8"))


def train_image_paths(max_images: int | None = None, seed: int = DEFAULT_SEED) -> list[Path]:
    """Đường dẫn ảnh train theo thứ tự XÁO TRỘN CỐ ĐỊNH theo seed.

    Xáo trộn (thay vì duyệt theo thứ tự bảng chữ cái) là bắt buộc khi chỉ lấy N ảnh đầu:
    LFW xếp theo tên nên N ảnh đầu sẽ toàn người có tên bắt đầu bằng 'A' — một mẫu thiên
    lệch không đại diện.
    """
    meta = load_trainset()
    lfw_dir = Path(meta["lfw_dir"])
    if not lfw_dir.is_absolute():
        lfw_dir = REPO_ROOT / lfw_dir
    assert_no_leakage(meta["identities"].keys())

    paths = [lfw_dir / name / img for name, files in meta["identities"].items() for img in files]
    random.Random(seed).shuffle(paths)
    return paths[:max_images] if max_images else paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Chia tập train LFW rời hẳn 70 ID đánh giá (6C-0)")
    parser.add_argument("--max-images-per-id", type=int, default=0, help="0 = lấy tất cả ảnh của mỗi ID")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    lfw_dir = Path(manifest["lfw_dir_used"])
    if not lfw_dir.is_absolute():
        lfw_dir = REPO_ROOT / lfw_dir
    if not lfw_dir.is_dir():
        raise SystemExit(f"[x] Không thấy thư mục LFW {lfw_dir} — chạy notebooks/04_build_dataset.py trước.")

    banned = eval_lfw_names(manifest)
    rng = random.Random(args.seed)

    identities: dict[str, list[str]] = {}
    n_total_dirs = 0
    for person_dir in sorted(p for p in lfw_dir.iterdir() if p.is_dir()):
        n_total_dirs += 1
        if person_dir.name in banned:
            continue
        images = sorted(p.name for p in person_dir.glob("*.jpg"))
        if not images:
            continue
        if args.max_images_per_id and len(images) > args.max_images_per_id:
            images = sorted(rng.sample(images, args.max_images_per_id))
        identities[person_dir.name] = images

    assert_no_leakage(identities.keys())  # tự kiểm chính đầu ra của mình

    n_images = sum(len(v) for v in identities.values())
    payload = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "seed": args.seed,
        "purpose": "Tập học cho 6C-D3 (hiệu chỉnh BN) và 6D (chưng cất). Rời hẳn 70 ID đánh giá (N5).",
        "lfw_dir": str(lfw_dir),
        "max_images_per_id": args.max_images_per_id or None,
        "excluded_eval_identities": sorted(banned),
        "stats": {
            "lfw_identities_total": n_total_dirs,
            "eval_identities_excluded": len(banned),
            "train_identities": len(identities),
            "train_images": n_images,
        },
        "identities": identities,
    }
    TRAINSET_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"[✓] {len(identities)} ID / {n_images} ảnh "
        f"(LFW có {n_total_dirs} ID, loại {len(banned)} ID đánh giá) -> {TRAINSET_PATH}"
    )


if __name__ == "__main__":
    main()
