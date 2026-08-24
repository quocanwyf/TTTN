"""Measure MiniFASNet liveness scores for labeled local camera captures."""

import argparse
import hashlib
import json
import statistics
import time
from pathlib import Path

import cv2

from app.core.config import settings
from app.services.anti_spoof import AntiSpoofDetector, MODEL_CROP_NAME, MODEL_FULL_NAME
from app.services.face_pipeline import detect_and_embed

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def evaluate_category(name: str, directory: Path, limit: int) -> dict:
    detector = AntiSpoofDetector()
    records = []
    no_face = 0
    files = [path for path in sorted(directory.rglob("*")) if path.suffix.lower() in IMAGE_EXTENSIONS][:limit]
    for path in files:
        frame = cv2.imread(str(path))
        if frame is None:
            continue
        faces = detect_and_embed(frame)
        if not faces:
            no_face += 1
            continue
        face = max(faces, key=lambda item: (item.bbox[2] - item.bbox[0]) * (item.bbox[3] - item.bbox[1]))
        started = time.perf_counter()
        result = detector.assess(frame, face.bbox)
        elapsed_ms = (time.perf_counter() - started) * 1000
        if result.available and result.score is not None:
            records.append({"file": path.name, "score": result.score, "elapsed_ms": elapsed_ms})

    scores = [record["score"] for record in records]
    timings = [record["elapsed_ms"] for record in records]
    return {
        "category": name,
        "input_files": len(files),
        "scored": len(records),
        "no_face": no_face,
        "threshold": settings.anti_spoof_threshold,
        "pass_count": sum(score >= settings.anti_spoof_threshold for score in scores),
        "pass_rate": (sum(score >= settings.anti_spoof_threshold for score in scores) / len(scores)) if scores else None,
        "score_min": min(scores) if scores else None,
        "score_mean": statistics.fmean(scores) if scores else None,
        "score_max": max(scores) if scores else None,
        "latency_mean_ms": statistics.fmean(timings) if timings else None,
        "records": records,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--category", action="append", required=True, help="NAME=PATH")
    parser.add_argument("--max-per-category", type=int, default=30)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    settings.anti_spoof_enabled = True
    settings.anti_spoof_mode = "monitor"
    settings.anti_spoof_model_path = str(args.model.resolve())
    settings.anti_spoof_threshold = args.threshold

    results = []
    for raw_category in args.category:
        if "=" not in raw_category:
            raise ValueError("Category must use NAME=PATH")
        name, raw_path = raw_category.split("=", 1)
        results.append(evaluate_category(name, Path(raw_path), args.max_per_category))

    report = {
        "model_directory": str(args.model.resolve()),
        "model_sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (args.model / MODEL_CROP_NAME, args.model / MODEL_FULL_NAME)
            if path.is_file()
        },
        "mode": "monitor",
        "results": results,
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
