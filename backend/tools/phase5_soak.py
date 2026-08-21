"""Phase 5 soak test against a running local backend.

The script keeps a recognition WebSocket busy with a real enrolled image, checks
health periodically, and deliberately reconnects the socket.  It writes a JSON
report that can be attached to the demo rehearsal log.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import websockets
from sqlalchemy import select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import PROJECT_ROOT
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.admin import Admin
from app.models.camera import Camera
from app.models.face_embedding import FaceEmbedding


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def runtime_inputs() -> tuple[str, int, bytes]:
    with SessionLocal() as db:
        admin = db.scalar(select(Admin).where(Admin.is_active.is_(True)).limit(1))
        camera = db.scalar(select(Camera).limit(1))
        embedding = db.scalar(
            select(FaceEmbedding).where(FaceEmbedding.is_active.is_(True)).limit(1)
        )
        if admin is None or camera is None or embedding is None:
            raise RuntimeError("Demo DB must contain an active admin, camera and embedding")
        token = create_access_token(admin.admin_id, admin.role)
        source = Path(embedding.source_image_path)
        if not source.is_absolute():
            source = PROJECT_ROOT / "data" / source
        if not source.is_file():
            raise RuntimeError(f"Enrollment image does not exist: {source}")
        return token, camera.camera_id, source.read_bytes()


async def run(duration_seconds: int, frame_interval: float, reconnect_seconds: int) -> dict:
    token, camera_id, frame = runtime_inputs()
    started_at = utc_now()
    started = time.monotonic()
    deadline = started + duration_seconds
    next_health = started
    next_reconnect = started + reconnect_seconds
    frames = health_checks = reconnects = 0
    events: dict[str, int] = {}
    errors: list[str] = []

    async with httpx.AsyncClient(timeout=15) as client:
        while time.monotonic() < deadline:
            uri = f"ws://localhost:8000/api/v1/ws/recognition/{camera_id}?token={token}"
            try:
                async with websockets.connect(uri, open_timeout=30, close_timeout=10) as ws:
                    reconnects += 1
                    while time.monotonic() < deadline and time.monotonic() < next_reconnect:
                        now = time.monotonic()
                        if now >= next_health:
                            response = await client.get("http://localhost:8000/health")
                            response.raise_for_status()
                            payload = response.json()
                            if payload.get("status") != "ok" or payload.get("database") != "ok":
                                raise RuntimeError(f"Unhealthy response: {payload}")
                            health_checks += 1
                            next_health = now + 30
                        await ws.send(frame)
                        message = json.loads(await asyncio.wait_for(ws.recv(), timeout=30))
                        event = str(message.get("event", "missing"))
                        events[event] = events.get(event, 0) + 1
                        frames += 1
                        await asyncio.sleep(frame_interval)
                next_reconnect = time.monotonic() + reconnect_seconds
            except Exception as exc:  # keep soaking and record transient failures
                errors.append(f"{utc_now()} {type(exc).__name__}: {exc}")
                await asyncio.sleep(min(frame_interval, 5))

    elapsed = time.monotonic() - started
    return {
        "started_at": started_at,
        "finished_at": utc_now(),
        "requested_seconds": duration_seconds,
        "elapsed_seconds": round(elapsed, 2),
        "frames": frames,
        "health_checks": health_checks,
        "websocket_connections": reconnects,
        "events": events,
        "errors": errors,
        "passed": elapsed >= duration_seconds and frames > 0 and health_checks > 0 and not errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--minutes", type=float, default=30)
    parser.add_argument("--frame-interval", type=float, default=5)
    parser.add_argument("--reconnect-seconds", type=int, default=300)
    parser.add_argument("--report", type=Path, default=PROJECT_ROOT / "data/logs/phase5-soak.json")
    args = parser.parse_args()
    report = asyncio.run(
        run(max(1, round(args.minutes * 60)), args.frame_interval, args.reconnect_seconds)
    )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
