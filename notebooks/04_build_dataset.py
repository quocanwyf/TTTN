"""Giai đoạn 6B (dữ liệu) — Tải LFW (Labeled Faces in the Wild) và chia thành 3 tập theo
đúng cấu trúc thư mục hệ thống đang dùng, phục vụ đo đạc/ablation (xem
docs/08-ExecutionPlan.md mục A. Dữ liệu và docs/09-DinhHuongGVHD.md).

Quyết định 30/07/2026: bỏ phương án chụp ảnh tình nguyện viên, dùng dataset công khai LFW
để có ground-truth sạch, cỡ mẫu đủ lớn, và so sánh được với số liệu công bố của
SCRFD/ArcFace. Script này KHÔNG dùng cho A2 (demo live) — enrollment demo webcam vẫn làm
qua UI như bình thường.

Chia tập:
  - data/enrollment/<user_code>/  : 20 danh tính có >= 15 ảnh (sau khi lọc chất lượng),
    mỗi người lấy 5 ảnh đầu (theo thứ tự tên file gốc LFW) làm enrollment.
  - data/test/<user_code>/        : các ảnh còn lại của đúng 20 danh tính đó (không trùng
    ảnh enrollment) — dùng đo TAR/FRR (nhận đúng người đã enroll).
  - data/strangers/<user_code>/   : 50 danh tính KHÁC, không nằm trong 20 người trên,
    1-3 ảnh/người — dùng đo FAR (từ chối đúng người lạ).
  - data/dataset_manifest.json    : seed, danh sách ảnh đầy đủ từng tập, ảnh bị loại khi
    verify-faces (và lý do), nguồn/phiên bản LFW, ngày tạo -> TÁI LẬP ĐƯỢC (chạy lại cùng
    seed phải ra đúng cùng phân chia).

Cách tải LFW: dùng bộ tải/giải nén có sẵn của sklearn.datasets._lfw (funneled, có retry +
checksum) NHƯNG không dùng API mảng ảnh của sklearn (resize/grayscale làm giảm chất lượng
detect) — sau khi tải, script đọc thẳng các file .jpg gốc đã giải nén trong
<out-dir>/raw/lfw_home/lfw_funneled/<Tên_LFW>/<Tên_LFW>_NNNN.jpg.

Chạy (từ thư mục gốc repo):
  conda run -n tttn python notebooks/04_build_dataset.py --verify-faces
  conda run -n tttn python notebooks/04_build_dataset.py --lfw-dir data/raw/.../lfw_funneled --verify-faces --force
"""

import argparse
import json
import random
import sys
import time
from collections import OrderedDict
from pathlib import Path

import cv2

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))


def ensure_lfw_downloaded(raw_dir: Path) -> Path:
    """Tải + giải nén LFW (funneled) bằng bộ tải sẵn có của sklearn (có retry + checksum
    SHA256), trả về thư mục chứa <Tên>/<Tên>_NNNN.jpg. Không dùng fetch_lfw_people() vì
    hàm đó ép ảnh qua resize/grayscale trước khi trả về mảng numpy — ta cần ảnh gốc để
    verify-faces bằng đúng pipeline detect thật của hệ thống."""
    from sklearn.datasets._lfw import _check_fetch_lfw

    raw_dir.mkdir(parents=True, exist_ok=True)
    print(f"[i] Kiểm tra/tải LFW (funneled, ~200MB) vào {raw_dir} ...")
    t0 = time.time()
    try:
        lfw_home, data_folder_path = _check_fetch_lfw(
            data_home=str(raw_dir), funneled=True, download_if_missing=True,
            n_retries=5, delay=2.0,
        )
    except Exception as e:
        raise RuntimeError(
            f"Tải/giải nén LFW thất bại ({e}). Có thể do mạng chập chờn giữa chừng — "
            "KHÔNG bỏ qua lỗi này, hãy kiểm tra kết nối rồi chạy lại (script tải dở sẽ "
            "tự resume/kiểm checksum lại từ sklearn cache)."
        )
    print(f"[i] Sẵn sàng dữ liệu LFW sau {time.time() - t0:.1f}s: {data_folder_path}")
    return Path(data_folder_path)


def list_identities(lfw_dir: Path) -> "OrderedDict[str, list[Path]]":
    """Liệt kê danh tính -> danh sách ảnh (sắp xếp theo tên file, tức theo thứ tự gốc
    LFW _0001, _0002, ...). Sắp xếp tên thư mục để có thứ tự cơ sở tất định trước khi
    shuffle bằng seed."""
    identities: "OrderedDict[str, list[Path]]" = OrderedDict()
    for person_dir in sorted(p for p in lfw_dir.iterdir() if p.is_dir()):
        images = sorted(person_dir.glob("*.jpg"))
        if images:
            identities[person_dir.name] = images
    return identities


def count_faces(image_path: Path) -> int:
    """Chạy pipeline detect thật (SCRFD qua insightface) trên 1 ảnh, trả số mặt phát hiện
    được. Dùng để lọc ảnh không đạt luật enrollment thật (evaluate_images trong
    backend/app/services/enrollment.py yêu cầu ĐÚNG 1 mặt)."""
    from app.services.face_pipeline import detect_and_embed

    frame = cv2.imread(str(image_path))
    if frame is None:
        return -1  # ảnh hỏng/không đọc được
    faces = detect_and_embed(frame)
    return len(faces)


def verify_images(images: list[Path], cache: dict) -> tuple[list[Path], list[dict]]:
    """Lọc ảnh còn ĐÚNG 1 khuôn mặt. Trả về (ảnh hợp lệ theo thứ tự gốc, danh sách ảnh bị
    loại kèm lý do). Dùng cache để không detect lại ảnh đã xử lý (một ảnh stranger có thể
    trùng ảnh đã xét khi thử nhiều danh tính ứng viên — thực tế hiếm nhưng để an toàn)."""
    valid, rejected = [], []
    for img in images:
        key = str(img)
        if key not in cache:
            n = count_faces(img)
            if n == -1:
                cache[key] = ("UNREADABLE_IMAGE", False)
            elif n == 0:
                cache[key] = ("NO_FACE_DETECTED", False)
            elif n > 1:
                cache[key] = ("MULTIPLE_FACES_DETECTED", False)
            else:
                cache[key] = (None, True)
        reason, ok = cache[key]
        if ok:
            valid.append(img)
        else:
            rejected.append({"file": img.name, "reason": reason})
    return valid, rejected


def copy_images(images: list[Path], dest_dir: Path) -> list[str]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for img in images:
        dest = dest_dir / img.name
        dest.write_bytes(img.read_bytes())
        saved.append(img.name)
    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=42, help="Seed random để tái lập phân chia (mặc định 42)")
    parser.add_argument("--lfw-dir", type=str, default="", help="Thư mục LFW đã giải nén (chứa <Tên>/<Tên>_NNNN.jpg); bỏ trống = tự tải")
    parser.add_argument("--out-dir", type=str, default="data", help="Thư mục gốc chứa enrollment/test/strangers/manifest (mặc định 'data')")
    parser.add_argument("--num-identities", type=int, default=20, help="Số danh tính dùng cho enrollment+test (mặc định 20)")
    parser.add_argument("--images-per-enrollment", type=int, default=5, help="Số ảnh đầu mỗi người dùng cho enrollment (mặc định 5)")
    parser.add_argument("--min-images", type=int, default=15, help="Số ảnh tối thiểu/danh tính sau lọc để được chọn (mặc định 15)")
    parser.add_argument("--num-strangers", type=int, default=50, help="Số danh tính lạ (mặc định 50)")
    parser.add_argument("--min-stranger-images", type=int, default=1, help="Số ảnh tối thiểu/người lạ (mặc định 1)")
    parser.add_argument("--max-stranger-images", type=int, default=3, help="Số ảnh tối đa/người lạ (mặc định 3)")
    parser.add_argument("--verify-faces", action="store_true", help="Chạy pipeline detect thật để loại ảnh không đúng 1 mặt trước khi chia tập")
    parser.add_argument("--force", action="store_true", help="Ghi đè nếu data/enrollment, data/test, data/strangers đã có nội dung (mặc định KHÔNG ghi đè)")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    enrollment_dir = out_dir / "enrollment"
    test_dir = out_dir / "test"
    strangers_dir = out_dir / "strangers"
    manifest_path = out_dir / "dataset_manifest.json"

    # --- Guard: không ghi đè dữ liệu đã có, trừ khi --force ---
    existing_nonempty = []
    for d in (enrollment_dir, test_dir, strangers_dir):
        if d.exists() and any(d.iterdir()):
            existing_nonempty.append(str(d))
    if existing_nonempty and not args.force:
        raise SystemExit(
            "[LỖI] Các thư mục sau đã có nội dung, dùng --force nếu muốn ghi đè "
            f"(script sẽ KHÔNG tự xoá nếu không có cờ này): {existing_nonempty}"
        )
    if args.force:
        import shutil
        for d in (enrollment_dir, test_dir, strangers_dir):
            if d.exists():
                shutil.rmtree(d)

    # --- Bước 1: đảm bảo có LFW ---
    if args.lfw_dir:
        lfw_dir = Path(args.lfw_dir)
        if not lfw_dir.exists():
            raise SystemExit(f"[LỖI] --lfw-dir không tồn tại: {lfw_dir}")
        lfw_source = f"local:{lfw_dir}"
    else:
        raw_dir = out_dir / "raw" / "lfw"
        lfw_dir = ensure_lfw_downloaded(raw_dir)
        # Ghi ĐÚNG nơi file thật sự tải về, không ghi trang chủ LFW: máy này không
        # resolve được vis-www.cs.umass.edu (NXDOMAIN), sklearn tự rơi sang mirror
        # figshare mà chính nó dùng làm nguồn chính thức. Quyển báo cáo trích nguồn
        # từ trường này nên nó phải phản ánh sự thật, không phải nguồn "lẽ ra".
        lfw_source = (
            "lfw-funneled.tgz tải qua sklearn.datasets._lfw (funneled=True, có kiểm SHA256); "
            "mirror thực tế: https://ndownloader.figshare.com/files/5976015 — "
            "bộ dữ liệu gốc: LFW, University of Massachusetts Amherst "
            "(https://vis-www.cs.umass.edu/lfw/, không truy cập được từ mạng máy này)"
        )

    import sklearn
    print(f"[i] scikit-learn {sklearn.__version__} dùng để tải/giải nén LFW.")

    print("[i] Đang liệt kê danh tính...")
    identities = list_identities(lfw_dir)
    print(f"[i] Tổng số danh tính trong LFW: {len(identities)}")

    # --- Bước 2: thứ tự ứng viên tất định theo seed ---
    rng = random.Random(args.seed)
    candidate_order = list(identities.keys())
    rng.shuffle(candidate_order)

    detect_cache: dict = {}
    rejected_log: dict = {}  # tên danh tính -> {"kept": n, "rejected": [...]}

    def get_valid_images(name: str) -> tuple[list, list]:
        raw_images = identities[name]
        if not args.verify_faces:
            return raw_images, []
        valid, rejected = verify_images(raw_images, detect_cache)
        return valid, rejected

    # --- Bước 3: chọn 20 danh tính enrollment+test ---
    chosen_ids: "OrderedDict[str, list[Path]]" = OrderedDict()
    skipped_enroll_candidates = []
    idx = 0
    while len(chosen_ids) < args.num_identities and idx < len(candidate_order):
        name = candidate_order[idx]
        idx += 1
        raw_images = identities[name]
        if len(raw_images) < args.min_images:
            continue  # chưa lọc cũng không đủ raw -> chắc chắn loại, khỏi tốn công detect
        valid, rejected = get_valid_images(name)
        if rejected:
            rejected_log[name] = {"kept": len(valid), "total_raw": len(raw_images), "rejected": rejected}
        if len(valid) >= args.min_images:
            chosen_ids[name] = valid
        else:
            skipped_enroll_candidates.append({
                "name": name, "raw_count": len(raw_images), "valid_count": len(valid),
                "reason": "còn lại < min_images sau khi verify-faces",
            })

    if len(chosen_ids) < args.num_identities:
        raise SystemExit(
            f"[LỖI] Chỉ tìm đủ {len(chosen_ids)}/{args.num_identities} danh tính đạt "
            f"min-images={args.min_images} sau lọc. Thử giảm --min-images hoặc bỏ --verify-faces."
        )

    remaining_pool_start = idx  # còn lại trong candidate_order (chưa xét) dùng cho strangers trước

    # --- Bước 4: chia enrollment / test cho 20 danh tính đã chọn ---
    user_codes = {}
    enrollment_manifest = {}
    test_manifest = {}
    for i, (name, valid_images) in enumerate(chosen_ids.items(), start=1):
        user_code = f"LFW{i:03d}"
        user_codes[name] = user_code
        enroll_imgs = valid_images[: args.images_per_enrollment]
        test_imgs = valid_images[args.images_per_enrollment :]

        enroll_saved = copy_images(enroll_imgs, enrollment_dir / user_code)
        test_saved = copy_images(test_imgs, test_dir / user_code)

        enrollment_manifest[user_code] = {
            "full_name": name.replace("_", " "),
            "lfw_name": name,
            "images": enroll_saved,
        }
        test_manifest[user_code] = {
            "full_name": name.replace("_", " "),
            "lfw_name": name,
            "images": test_saved,
        }
        assert set(enroll_saved).isdisjoint(test_saved), f"Trùng ảnh enrollment/test cho {name}!"

    # --- Bước 5: chọn 50 danh tính strangers (không giao với 20 danh tính trên) ---
    stranger_manifest = {}
    stranger_rejected = []
    stranger_idx = remaining_pool_start  # tiếp tục đúng thứ tự shuffle đã dùng, không lặp lại ứng viên đã xét cho enrollment
    stranger_count = 0
    chosen_names = set(chosen_ids.keys())
    while stranger_count < args.num_strangers and stranger_idx < len(candidate_order):
        name = candidate_order[stranger_idx]
        stranger_idx += 1
        if name in chosen_names:
            continue
        raw_images = identities[name]
        if args.verify_faces:
            valid, rejected = verify_images(raw_images, detect_cache)
            if rejected:
                stranger_rejected.append({"name": name, "rejected": rejected})
        else:
            valid = raw_images
        if len(valid) < args.min_stranger_images:
            continue
        n_pick = min(len(valid), rng.randint(args.min_stranger_images, args.max_stranger_images))
        picked = valid[:n_pick]  # thứ tự gốc, tất định theo seed đã shuffle candidate_order

        stranger_count += 1
        user_code = f"STR{stranger_count:03d}"
        saved = copy_images(picked, strangers_dir / user_code)
        stranger_manifest[user_code] = {
            "full_name": name.replace("_", " "),
            "lfw_name": name,
            "images": saved,
        }

    if stranger_count < args.num_strangers:
        raise SystemExit(
            f"[LỖI] Chỉ tìm đủ {stranger_count}/{args.num_strangers} danh tính strangers. "
            "LFW hết ứng viên phù hợp trong thứ tự shuffle hiện tại — thử --seed khác hoặc giảm --num-strangers."
        )

    # --- Kiểm tra chéo bắt buộc trước khi ghi manifest ---
    enroll_names = set(chosen_ids.keys())
    stranger_names = {v["lfw_name"] for v in stranger_manifest.values()}
    overlap = enroll_names & stranger_names
    if overlap:
        raise SystemExit(f"[LỖI NGHIÊM TRỌNG] Strangers giao với danh tính đã enroll: {overlap}")

    all_enroll_files = {(uc, f) for uc, v in enrollment_manifest.items() for f in v["images"]}
    all_test_files = {(uc, f) for uc, v in test_manifest.items() for f in v["images"]}
    dup = all_enroll_files & all_test_files
    if dup:
        raise SystemExit(f"[LỖI NGHIÊM TRỌNG] Ảnh trùng giữa enrollment và test: {dup}")

    # --- Ghi manifest ---
    manifest = {
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "seed": args.seed,
        "source": lfw_source,
        "lfw_dir_used": str(lfw_dir),
        "verify_faces": args.verify_faces,
        "params": {
            "num_identities": args.num_identities,
            "images_per_enrollment": args.images_per_enrollment,
            "min_images": args.min_images,
            "num_strangers": args.num_strangers,
            "min_stranger_images": args.min_stranger_images,
            "max_stranger_images": args.max_stranger_images,
        },
        "stats": {
            "total_lfw_identities": len(identities),
            "enrollment_identities": len(enrollment_manifest),
            "test_identities": len(test_manifest),
            "stranger_identities": len(stranger_manifest),
            "enrollment_images": sum(len(v["images"]) for v in enrollment_manifest.values()),
            "test_images": sum(len(v["images"]) for v in test_manifest.values()),
            "stranger_images": sum(len(v["images"]) for v in stranger_manifest.values()),
            "identities_rejected_by_verify": len(rejected_log),
            "images_rejected_total": sum(len(v["rejected"]) for v in rejected_log.values()) + sum(len(v["rejected"]) for v in stranger_rejected),
            "enroll_candidates_skipped_after_verify": len(skipped_enroll_candidates),
        },
        "enrollment": enrollment_manifest,
        "test": test_manifest,
        "strangers": stranger_manifest,
        "rejected_images_enrollment_pool": rejected_log,
        "rejected_images_stranger_pool": stranger_rejected,
        "enroll_candidates_skipped_after_verify": skipped_enroll_candidates,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== HOÀN TẤT ===")
    print(f"Enrollment: {manifest['stats']['enrollment_identities']} danh tính, {manifest['stats']['enrollment_images']} ảnh -> {enrollment_dir}")
    print(f"Test:       {manifest['stats']['test_identities']} danh tính, {manifest['stats']['test_images']} ảnh -> {test_dir}")
    print(f"Strangers:  {manifest['stats']['stranger_identities']} danh tính, {manifest['stats']['stranger_images']} ảnh -> {strangers_dir}")
    print(f"Ảnh bị loại khi verify-faces: {manifest['stats']['images_rejected_total']}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
