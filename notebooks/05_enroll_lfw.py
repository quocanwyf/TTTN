"""Giai đoạn 6B-B1 — Enroll 20 danh tính LFW vào DB bằng script (không click qua UI 20 lần).

Gọi THẲNG các service của hệ thống (`services/enrollment.py` + `models/`), tức đi đúng
đường mà API `POST /users` đi (validate detect -> 1 embedding/ảnh -> lưu ảnh + DB), chỉ bỏ
tầng HTTP/RBAC. Nhờ vậy gallery dùng để đo ở Giai đoạn 6B là gallery THẬT của hệ thống,
không phải một bản sao riêng của script đo.

Nguồn ảnh: `data/enrollment/<user_code>/` do `notebooks/04_build_dataset.py` sinh ra,
tên đầy đủ lấy từ `data/dataset_manifest.json`.

Chạy (từ thư mục gốc repo):
  conda run -n tttn python notebooks/05_enroll_lfw.py            # enroll, bỏ qua user đã có
  conda run -n tttn python notebooks/05_enroll_lfw.py --force    # xoá HẲN user LFW* cũ rồi enroll lại
  conda run -n tttn python notebooks/05_enroll_lfw.py --purge    # chỉ xoá, không enroll
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))

MANIFEST = REPO_ROOT / "data" / "dataset_manifest.json"
ENROLL_DIR = REPO_ROOT / "data" / "enrollment"
MEDIA_ROOT = str(REPO_ROOT / "data")
USER_CODE_PREFIX = "LFW"


def get_seed_admin_id(db) -> int:
    """Ảnh enrollment phải gắn với một admin (cột created_by NOT NULL). Dùng super_admin
    seed sẵn ở Giai đoạn 3 — script đo không tạo admin mới."""
    from app.models.admin import Admin

    admin = db.query(Admin).order_by(Admin.admin_id).first()
    if admin is None:
        raise SystemExit(
            "[x] Không tìm thấy admin nào trong DB. Chạy seed super_admin (db/init/001_schema.sql) trước."
        )
    return admin.admin_id


def purge_lfw_users(db) -> int:
    """Xoá CỨNG các user LFW* + embedding + ảnh đã copy. Chỉ dùng cho dữ liệu đo — user
    thật của hệ thống dùng soft-delete (UC-08), không đụng tới ở đây."""
    from app.models.face_embedding import FaceEmbedding
    from app.models.user import User

    users = db.query(User).filter(User.user_code.like(f"{USER_CODE_PREFIX}%")).all()
    for user in users:
        db.query(FaceEmbedding).filter(FaceEmbedding.user_id == user.user_id).delete()
        media_dir = Path(MEDIA_ROOT) / "enrollment" / str(user.user_id)
        if media_dir.is_dir():
            shutil.rmtree(media_dir)
        db.delete(user)
    db.commit()
    return len(users)


def enroll_one(db, admin_id: int, user_code: str, full_name: str, image_paths: list[Path]) -> dict:
    from app.models.face_embedding import FaceEmbedding
    from app.models.user import User
    from app.services.enrollment import evaluate_images, save_image

    filenames = [p.name for p in image_paths]
    contents = [p.read_bytes() for p in image_paths]
    evaluations = evaluate_images(filenames, contents)
    valid = [e for e in evaluations if e.ok]
    rejected = [(e.filename, e.reason) for e in evaluations if not e.ok]

    # Giữ đúng ràng buộc tối thiểu 5 ảnh của POST /users — nếu một danh tính không đạt thì
    # bỏ qua và báo, KHÔNG hạ ràng buộc riêng cho tập đo (sẽ làm gallery đo khác gallery thật).
    if len(valid) < 5:
        return {"user_code": user_code, "status": "SKIPPED_INSUFFICIENT", "valid": len(valid), "rejected": rejected}

    user = User(user_code=user_code, full_name=full_name, email=None, created_by=admin_id)
    db.add(user)
    db.flush()
    for item in valid:
        rel_path = save_image(MEDIA_ROOT, user.user_id, item.ext, item.raw_bytes)
        db.add(
            FaceEmbedding(
                user_id=user.user_id,
                embedding_vector=item.embedding.tolist(),
                source_image_path=rel_path,
            )
        )
    db.commit()
    return {
        "user_code": user_code,
        "user_id": user.user_id,
        "status": "ENROLLED",
        "valid": len(valid),
        "rejected": rejected,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Enroll 20 danh tính LFW vào DB (Giai đoạn 6B-B1)")
    parser.add_argument("--force", action="store_true", help="xoá user LFW* cũ rồi enroll lại từ đầu")
    parser.add_argument("--purge", action="store_true", help="chỉ xoá user LFW* rồi thoát")
    args = parser.parse_args()

    if not MANIFEST.is_file():
        raise SystemExit(f"[x] Chưa có {MANIFEST} — chạy notebooks/04_build_dataset.py trước.")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    from app.core.database import SessionLocal
    from app.models.user import User
    from app.services.matching import embedding_cache

    db = SessionLocal()
    try:
        if args.force or args.purge:
            n = purge_lfw_users(db)
            print(f"[i] Đã xoá {n} user {USER_CODE_PREFIX}* cũ (kèm embedding + ảnh).")
            if args.purge:
                embedding_cache.reload(db)
                return

        admin_id = get_seed_admin_id(db)
        existing = {
            u.user_code
            for u in db.query(User).filter(User.user_code.like(f"{USER_CODE_PREFIX}%")).all()
        }

        enrolled, skipped, total_embeddings = 0, 0, 0
        for user_code, info in manifest["enrollment"].items():
            if user_code in existing:
                print(f"  - {user_code} ({info['full_name']}): đã có trong DB, bỏ qua")
                skipped += 1
                continue
            image_paths = [ENROLL_DIR / user_code / name for name in info["images"]]
            missing = [p.name for p in image_paths if not p.is_file()]
            if missing:
                print(f"  ! {user_code}: thiếu ảnh {missing} — bỏ qua")
                skipped += 1
                continue

            result = enroll_one(db, admin_id, user_code, info["full_name"], image_paths)
            if result["status"] == "ENROLLED":
                enrolled += 1
                total_embeddings += result["valid"]
                note = f" (loại {len(result['rejected'])} ảnh)" if result["rejected"] else ""
                print(
                    f"  + {user_code} ({info['full_name']}): user_id={result['user_id']}, "
                    f"{result['valid']} embedding{note}"
                )
            else:
                skipped += 1
                print(f"  ! {user_code}: {result['status']} — chỉ {result['valid']}/5 ảnh hợp lệ")

        embedding_cache.reload(db)
        print(
            f"\n[✓] Enroll xong: {enrolled} danh tính mới, {total_embeddings} embedding, "
            f"{skipped} bỏ qua. Cache hệ thống đã reload."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
