"""Giai đoạn 6B-B1 — Chạy pipeline trên toàn bộ test set + strangers, xuất ĐIỂM SIMILARITY THÔ.

Nguyên tắc: script này KHÔNG quyết định gì cả (không chọn threshold, không kết luận
đúng/sai). Nó chỉ chạy phần TỐN KÉM (detect + align + embed) đúng MỘT lần cho mỗi cấu
hình rồi ghi ra file, để mọi phân tích sau (quét ngưỡng, ablation, histogram, t-SNE) chạy
offline trong vài giây mà không phải nạp lại model — và quan trọng hơn: mọi bảng số trong
quyển đều truy ngược được về đúng một file dữ liệu thô.

Đầu ra (`data/eval/<tag>/`):
  - embeddings.npz : embedding THÔ (chưa L2-normalize) + norm + det_score + thời gian
  - scores.csv     : mỗi ảnh probe 1 dòng × 20 cột similarity tới 20 danh tính đã enroll
  - meta.json      : cấu hình, sanity check tiền xử lý, thống kê thời gian suy luận (FR-07)

Chạy (từ thư mục gốc repo):
  conda run -n tttn python notebooks/02_evaluate.py                                   # baseline
  conda run -n tttn python notebooks/02_evaluate.py --aligner bbox --tag arcface_bboxalign
  conda run -n tttn python notebooks/02_evaluate.py --embedder adaface --tag adaface
  conda run -n tttn python notebooks/02_evaluate.py --detector yolo --aligner bbox --tag yolo_bbox
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from degradations import CONDITION_PRESETS, apply_ops, resolve, stable_seed
from eval_common import (
    ALIGNERS,
    EMBEDDERS,
    ScrfdDetector,
    YoloFaceDetector,
    ensure_eval_dir,
    gallery_codes,
    l2_normalize,
    list_split,
    pick_largest,
    sanity_check_embedder,
)

DETECTORS = {"scrfd": ScrfdDetector, "yolo": YoloFaceDetector}


def run_split(split: str, detector, aligner, embedder, batch_size: int, degrade: str | None = None) -> dict:
    """Chạy detect + align cho từng ảnh, gom lại rồi embed theo lô.

    Ảnh KHÔNG detect được mặt vẫn được giữ lại trong kết quả với cờ `detected=False` —
    không được lặng lẽ bỏ đi, vì "detect trượt" cũng là một kiểu lỗi của hệ thống và phải
    vào mẫu số khi tính recall (nếu bỏ đi thì đang tự làm đẹp số liệu).
    """
    items = list_split(split)
    aligned: list[np.ndarray] = []
    records: list[dict] = []
    detect_ms: list[float] = []

    for item in items:
        img = cv2.imread(str(item.path))
        if img is None:
            records.append({"item": item, "detected": False, "reason": "UNREADABLE", "row": None, "level": ""})
            continue
        level = ""
        if degrade:
            # Suy giảm TRƯỚC khi detect: ngoài đời camera cũng đưa ảnh xấu vào detector,
            # nên phần "detect trượt vì ảnh xấu" phải nằm trong kết quả, không được bỏ qua.
            level, ops = resolve(degrade, item.name)
            img = apply_ops(img, ops, seed=stable_seed(item.name))
        t0 = time.perf_counter()
        det = pick_largest(detector.detect(img))
        detect_ms.append((time.perf_counter() - t0) * 1000.0)
        if det is None:
            records.append({"item": item, "detected": False, "reason": "NO_FACE", "row": None, "level": level})
            continue
        aligned.append(aligner(img, det))
        records.append(
            {
                "item": item,
                "detected": True,
                "reason": None,
                "row": len(aligned) - 1,
                "level": level,
                "det_score": det.score,
                "bbox_area": det.area,
                "img_area": float(img.shape[0] * img.shape[1]),
            }
        )

    embeddings = np.zeros((len(aligned), embedder.dim), dtype=np.float32)
    embed_ms: list[float] = []
    for start in range(0, len(aligned), batch_size):
        chunk = aligned[start : start + batch_size]
        t0 = time.perf_counter()
        vecs = embedder.embed(chunk)
        elapsed = (time.perf_counter() - t0) * 1000.0
        embed_ms.extend([elapsed / len(chunk)] * len(chunk))
        embeddings[start : start + len(chunk)] = vecs

    return {"records": records, "embeddings": embeddings, "detect_ms": detect_ms, "embed_ms": embed_ms}


def build_gallery(enroll_result: dict, codes: list[str]) -> tuple[np.ndarray, list[str]]:
    """Gallery = embedding của 5 ảnh enrollment mỗi người, giữ RIÊNG từng ảnh (không lấy
    trung bình) — đúng cách hệ thống thật làm: so khớp max-similarity per user
    (`services/matching.py`, quyết định đã chốt ở docs/01-Requirement.md)."""
    vectors, owners = [], []
    normed = l2_normalize(enroll_result["embeddings"])
    for rec in enroll_result["records"]:
        if not rec["detected"]:
            continue
        vectors.append(normed[rec["row"]])
        owners.append(rec["item"].code)
    del codes
    return np.stack(vectors), owners


def identity_scores(probe_vecs: np.ndarray, gallery: np.ndarray, owners: list[str], codes: list[str]) -> np.ndarray:
    """(n_probe, n_gallery_image) -> (n_probe, n_identity) bằng MAX theo từng danh tính."""
    sims = probe_vecs @ gallery.T
    out = np.full((probe_vecs.shape[0], len(codes)), -1.0, dtype=np.float32)
    owners_arr = np.asarray(owners)
    for j, code in enumerate(codes):
        mask = owners_arr == code
        if mask.any():
            out[:, j] = sims[:, mask].max(axis=1)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Trích embedding + điểm similarity thô (Giai đoạn 6B-B1)")
    parser.add_argument("--detector", choices=list(DETECTORS), default="scrfd")
    parser.add_argument("--aligner", choices=list(ALIGNERS), default="landmark")
    parser.add_argument("--embedder", choices=list(EMBEDDERS), default="arcface")
    parser.add_argument("--tag", default=None, help="tên thư mục kết quả (mặc định: <embedder>_<detector>_<aligner>)")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--skip-sanity", action="store_true", help="bỏ qua chốt chặn tiền xử lý (KHÔNG khuyến khích)")
    parser.add_argument(
        "--degrade",
        default=None,
        help="suy giảm chất lượng ảnh PROBE (gallery luôn giữ nguyên): 'mixed' hoặc " + ", ".join(CONDITION_PRESETS),
    )
    args = parser.parse_args()

    tag = args.tag or f"{args.embedder}_{args.detector}_{args.aligner}" + (f"_{args.degrade}" if args.degrade else "")
    out_dir = ensure_eval_dir() / tag
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[i] Cấu hình: detector={args.detector} · aligner={args.aligner} · embedder={args.embedder} -> {out_dir}")
    detector = DETECTORS[args.detector]()
    aligner = ALIGNERS[args.aligner]
    embedder = EMBEDDERS[args.embedder]()

    if args.detector == "yolo" and args.aligner == "landmark":
        raise SystemExit("[x] YOLOv11n-face không trả landmark — phải dùng --aligner bbox (models/README.md §2.2)")

    # --- Chốt chặn tiền xử lý (models/README.md §3): làm TRƯỚC khi tốn công chạy cả tập ---
    sanity = None
    if not args.skip_sanity:
        sanity = sanity_check_embedder(embedder, detector, args.aligner)
        print(
            f"[i] Sanity intra={sanity['intra_mean']:.4f} inter={sanity['inter_mean']:.4f} "
            f"gap={sanity['gap']:.4f} ({sanity['n_intra']} cặp cùng người / {sanity['n_inter']} cặp khác người)"
        )
        if sanity["suspect_preprocessing"]:
            raise SystemExit(
                "[x] Cách biệt intra/inter thấp bất thường (< 0.30) -> NGHI LỖI TIỀN XỬ LÝ "
                "(thứ tự kênh RGB/BGR? template align?). Đọc models/README.md §3 và sửa TRƯỚC khi đo. "
                "Nếu chắc chắn cấu hình đúng thì chạy lại với --skip-sanity."
            )

    codes = gallery_codes()
    results = {}
    for split in ("enrollment", "test", "stranger"):
        # Gallery enrollment KHÔNG bị suy giảm: ngoài đời ảnh đăng ký được chụp có kiểm
        # soát, chỉ ảnh từ camera mới chịu điều kiện xấu (xem degradations.py).
        degrade = args.degrade if split != "enrollment" else None
        t0 = time.perf_counter()
        results[split] = run_split(split, detector, aligner, embedder, args.batch_size, degrade)
        n_ok = sum(1 for r in results[split]["records"] if r["detected"])
        print(f"    {split:<10} {n_ok}/{len(results[split]['records'])} ảnh detect được  ({time.perf_counter()-t0:.1f}s)")

    gallery, owners = build_gallery(results["enrollment"], codes)
    print(f"[i] Gallery: {gallery.shape[0]} embedding / {len(set(owners))} danh tính")

    # --- Gộp probe (test + stranger) và tính điểm ---
    probe_rows, probe_vecs = [], []
    for split in ("test", "stranger"):
        normed = l2_normalize(results[split]["embeddings"])
        for rec in results[split]["records"]:
            row = {
                "split": split,
                "code": rec["item"].code,
                "image": rec["item"].path.name,
                "detected": int(rec["detected"]),
                "reason": rec["reason"] or "",
                "degrade_level": rec.get("level", "") or "",
                "det_score": round(rec.get("det_score", 0.0), 4),
                "bbox_area_ratio": round(rec.get("bbox_area", 0.0) / rec.get("img_area", 1.0), 5),
                "emb_norm": 0.0,
            }
            if rec["detected"]:
                raw = results[split]["embeddings"][rec["row"]]
                row["emb_norm"] = round(float(np.linalg.norm(raw)), 4)
                probe_vecs.append(normed[rec["row"]])
                row["_vec_row"] = len(probe_vecs) - 1
            else:
                row["_vec_row"] = -1
            probe_rows.append(row)

    # Ma trận điểm phủ TOÀN BỘ ảnh probe, kể cả ảnh detect trượt — các ảnh đó nhận điểm -1
    # nên luôn nằm dưới mọi ngưỡng, tức bị tính là TỪ CHỐI. Đây là điểm phương pháp quan
    # trọng: nếu loại ảnh detect trượt ra khỏi mẫu số thì detector càng kém (bỏ sót càng
    # nhiều mặt khó) lại càng có chỉ số ĐẸP, vì những ca khó nhất tự biến mất khỏi phép đo.
    detected_scores = identity_scores(np.stack(probe_vecs), gallery, owners, codes)
    scores = np.full((len(probe_rows), len(codes)), -1.0, dtype=np.float32)
    for i, row in enumerate(probe_rows):
        if row["_vec_row"] >= 0:
            scores[i] = detected_scores[row["_vec_row"]]

    # --- Ghi CSV điểm thô ---
    csv_path = out_dir / "scores.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["split", "code", "image", "detected", "reason", "degrade_level", "det_score", "bbox_area_ratio", "emb_norm"]
            + codes
        )
        for i, row in enumerate(probe_rows):
            sims = [round(float(v), 6) for v in scores[i]] if row["_vec_row"] >= 0 else ["" for _ in codes]
            writer.writerow(
                [
                    row["split"], row["code"], row["image"], row["detected"], row["reason"], row["degrade_level"],
                    row["det_score"], row["bbox_area_ratio"], row["emb_norm"],
                ]
                + sims
            )

    # --- Ghi embedding thô (mọi phân tích sau dùng file này, không chạy lại model) ---
    # Các mảng probe_* phủ TẤT CẢ ảnh probe (cùng thứ tự với `scores`); `probe_vector_rows`
    # trỏ sang hàng tương ứng trong `probe_vectors` (-1 nếu ảnh đó detect trượt).
    np.savez_compressed(
        out_dir / "embeddings.npz",
        gallery=gallery,
        gallery_owners=np.array(owners),
        codes=np.array(codes),
        probe_vectors=np.stack(probe_vecs),
        probe_vector_rows=np.array([r["_vec_row"] for r in probe_rows], dtype=np.int32),
        probe_detected=np.array([r["detected"] for r in probe_rows], dtype=np.int8),
        probe_splits=np.array([r["split"] for r in probe_rows]),
        probe_codes=np.array([r["code"] for r in probe_rows]),
        probe_images=np.array([f'{r["code"]}/{r["image"]}' for r in probe_rows]),
        probe_norms=np.array([r["emb_norm"] for r in probe_rows], dtype=np.float32),
        probe_det_scores=np.array([r["det_score"] for r in probe_rows], dtype=np.float32),
        probe_area_ratios=np.array([r["bbox_area_ratio"] for r in probe_rows], dtype=np.float32),
        probe_degrade_levels=np.array([r["degrade_level"] for r in probe_rows]),
        scores=scores,
        enroll_raw=results["enrollment"]["embeddings"],
        enroll_codes=np.array([r["item"].code for r in results["enrollment"]["records"] if r["detected"]]),
        enroll_images=np.array([r["item"].path.name for r in results["enrollment"]["records"] if r["detected"]]),
    )

    # --- Thời gian suy luận (FR-07) ---
    all_detect = np.array(sum((results[s]["detect_ms"] for s in results), []))
    all_embed = np.array(sum((results[s]["embed_ms"] for s in results), []))
    timing = {
        "detect_ms_mean": round(float(all_detect.mean()), 3),
        "detect_ms_median": round(float(np.median(all_detect)), 3),
        "detect_ms_p90": round(float(np.percentile(all_detect, 90)), 3),
        "embed_ms_per_image_mean": round(float(all_embed.mean()), 3),
        "total_pipeline_ms_mean": round(float(all_detect.mean() + all_embed.mean()), 3),
        "n_images": int(len(all_detect)),
        "note": "embed đo theo LÔ (batch) rồi chia đều — thấp hơn chế độ realtime 1 ảnh/lần của webcam",
    }

    meta = {
        "tag": tag,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "detector": args.detector,
        "aligner": args.aligner,
        "embedder": embedder.name,
        "degrade": args.degrade,
        "batch_size": args.batch_size,
        "sanity_check": sanity,
        "counts": {
            split: {
                "images": len(results[split]["records"]),
                "detected": sum(1 for r in results[split]["records"] if r["detected"]),
            }
            for split in results
        },
        "gallery_vectors": int(gallery.shape[0]),
        "timing_ms": timing,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[✓] Xong. detect {timing['detect_ms_mean']:.1f} ms/ảnh · embed {timing['embed_ms_per_image_mean']:.1f} ms/ảnh")
    print(f"    {csv_path}\n    {out_dir/'embeddings.npz'}\n    {out_dir/'meta.json'}")


if __name__ == "__main__":
    main()
