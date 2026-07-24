"""Giai đoạn 2 — Pipeline core: webcam capture -> SCRFD detect -> align -> ArcFace embed
-> matching max-similarity -> đo FPS thực tế (xem docs/08-ExecutionPlan.md Giai đoạn 2).

Script này dùng được cho CẢ HAI mục đích demo bảo vệ (đã chốt: chuẩn bị cả live + video
dự phòng):
  - Live: chạy trực tiếp trước hội đồng, webcam hiện khung + FPS + kết quả match.
  - Video dự phòng: quay lại màn hình lúc chạy script này (OBS / Xbox Game Bar) để có
    sẵn 1 video ngắn không phụ thuộc điều kiện phòng/mạng lúc bảo vệ.

Chạy: conda run -n tttn python notebooks/01_webcam_pipeline_demo.py [--camera 0] [--duration 30] [--headless]

Nếu DB (Docker Postgres) không chạy, script vẫn chạy được để đo FPS detect+embed —
chỉ là mọi khuôn mặt sẽ hiện "Unknown" vì chưa load được embedding cache (và cũng vì
enrollment thật sự chỉ có ở Giai đoạn 3, khi đã có dữ liệu ảnh thật).
"""

import argparse
import sys
import time
from collections import deque
from pathlib import Path

import cv2

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.face_pipeline import detect_and_embed  # noqa: E402
from app.services.matching import embedding_cache  # noqa: E402


def try_load_embedding_cache() -> None:
    try:
        from app.core.database import SessionLocal

        db = SessionLocal()
        try:
            embedding_cache.reload(db)
            print(f"[i] Đã load embedding cache: {len(embedding_cache._by_user)} user.")
        finally:
            db.close()
    except Exception as e:  # DB chưa chạy / chưa có bảng -> vẫn tiếp tục demo detect+embed
        print(f"[!] Không load được embedding cache từ DB ({e}). Tiếp tục với cache rỗng (mọi mặt = Unknown).")


def draw_face(frame, face, match) -> None:
    x1, y1, x2, y2 = (int(v) for v in face.bbox)
    label = f"Unknown ({face.det_score:.2f})"
    color = (0, 0, 255)
    if match is not None:
        label = f"user_id={match.user_id} sim={match.similarity:.2f}"
        color = (0, 200, 0)
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    cv2.putText(frame, label, (x1, max(0, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0, help="Chỉ số webcam (mặc định 0)")
    parser.add_argument("--duration", type=float, default=0, help="Tự dừng sau N giây (0 = chạy tới khi bấm q)")
    parser.add_argument("--headless", action="store_true", help="Không mở cửa sổ hiển thị, chỉ in FPS ra console")
    args = parser.parse_args()

    try_load_embedding_cache()

    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    if not cap.isOpened():
        raise RuntimeError(f"Không mở được webcam index={args.camera}")

    frame_times: deque[float] = deque(maxlen=30)
    all_frame_ms: list[float] = []
    t_start = time.time()

    print("[i] Bấm 'q' để dừng (nếu có cửa sổ hiển thị). Ctrl+C để dừng nếu chạy --headless.")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("[!] Không đọc được frame từ webcam, dừng.")
                break
            frame = cv2.flip(frame, 1)  # webcam mặc định chiếu ngược (không mirror) -> lật lại cho tự nhiên

            t0 = time.time()
            faces = detect_and_embed(frame)
            elapsed = time.time() - t0
            frame_times.append(elapsed)
            all_frame_ms.append(elapsed * 1000)

            fps = 1.0 / (sum(frame_times) / len(frame_times)) if frame_times else 0.0

            if not args.headless:
                for face in faces:
                    match = embedding_cache.match(face.embedding)
                    draw_face(frame, face, match)
                cv2.putText(
                    frame, f"FPS: {fps:.1f}  faces: {len(faces)}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2,
                )
                cv2.imshow("Giai doan 2 - Pipeline demo (q de thoat)", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            else:
                print(f"\rFPS tức thời: {fps:5.1f} | faces: {len(faces)}", end="", flush=True)

            if args.duration and (time.time() - t_start) >= args.duration:
                break
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        cv2.destroyAllWindows()

    if all_frame_ms:
        avg_ms = sum(all_frame_ms) / len(all_frame_ms)
        avg_fps = 1000.0 / avg_ms
        print(f"\n\n=== KẾT QUẢ ĐO FPS (đưa vào BCĐK2) ===")
        print(f"Số frame: {len(all_frame_ms)} | Thời gian chạy: {time.time() - t_start:.1f}s")
        print(f"Trung bình: {avg_ms:.1f}ms/frame -> {avg_fps:.1f} FPS")
        print(f"Min/Max: {min(all_frame_ms):.1f}ms / {max(all_frame_ms):.1f}ms")
        target_ok = avg_fps >= 15
        print(f"Mục tiêu >= 15 FPS: {'ĐẠT' if target_ok else 'CHƯA ĐẠT — xem docs/08-ExecutionPlan.md Giai đoạn 2 (ONNX GPU / giảm resolution / skip frame)'}")


if __name__ == "__main__":
    main()
