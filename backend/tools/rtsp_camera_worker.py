"""One resilient RTSP/IP-camera worker. Run one process per configured camera."""
import argparse, asyncio, json, os, time
import cv2
import websockets


async def run(source: str, camera_id: int, token: str, server: str, interval: float) -> None:
    attempt = 0
    while True:
        capture = cv2.VideoCapture(int(source) if source.isdigit() else source)
        if not capture.isOpened():
            await asyncio.sleep(min(30, 2 ** min(attempt, 5))); attempt += 1; continue
        uri = f"{server.rstrip('/')}/api/v1/ws/recognition/{camera_id}?token={token}"
        try:
            async with websockets.connect(uri, open_timeout=15, close_timeout=5) as ws:
                attempt = 0
                while capture.isOpened():
                    ok, frame = capture.read()
                    if not ok: raise RuntimeError("RTSP frame unavailable")
                    encoded_ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 82])
                    if not encoded_ok: continue
                    await ws.send(encoded.tobytes())
                    print(json.dumps(json.loads(await asyncio.wait_for(ws.recv(), 30)), ensure_ascii=False))
                    await asyncio.sleep(interval)
        except Exception as exc:
            print(f"camera={camera_id} reconnect: {type(exc).__name__}: {exc}")
            await asyncio.sleep(min(30, 2 ** min(attempt, 5))); attempt += 1
        finally: capture.release()


if __name__ == "__main__":
    p=argparse.ArgumentParser(); p.add_argument("--source",required=True); p.add_argument("--camera-id",type=int,required=True)
    p.add_argument("--server",default="ws://localhost:8000"); p.add_argument("--interval",type=float,default=.5)
    p.add_argument("--token",default=os.getenv("CAMERA_ACCESS_TOKEN")); a=p.parse_args()
    if not a.token: raise SystemExit("Set --token or CAMERA_ACCESS_TOKEN")
    asyncio.run(run(a.source,a.camera_id,a.token,a.server,a.interval))
