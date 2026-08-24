"""Non-destructive Phase 5 API/WebSocket rehearsal against localhost:8000."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import cv2
import httpx
import numpy as np
import websockets
from sqlalchemy import select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import PROJECT_ROOT
from app.core.database import SessionLocal
from app.core.security import create_access_token, create_refresh_token, create_token
from app.models.admin import Admin
from app.models.camera import Camera
from app.models.enrollment_request import EnrollmentInvitation
from app.models.face_embedding import FaceEmbedding
from app.models.system_config import SystemConfig
from app.models.unknown_log import UnknownLog
from app.models.user import User
from app.models.visitor import Visitor


API = "http://localhost:8000/api/v1"


def image_path(relative: str) -> Path:
    path = Path(relative)
    return path if path.is_absolute() else PROJECT_ROOT / "data" / path


def jpeg(image: np.ndarray) -> bytes:
    ok, encoded = cv2.imencode(".jpg", image)
    if not ok:
        raise RuntimeError("Cannot encode rehearsal image")
    return encoded.tobytes()


async def ws_event(token: str, camera_id: int, payload: bytes) -> dict:
    uri = f"ws://localhost:8000/api/v1/ws/recognition/{camera_id}?token={token}"
    async with websockets.connect(uri, open_timeout=30) as ws:
        await ws.send(payload)
        return json.loads(await asyncio.wait_for(ws.recv(), timeout=30))


async def unknown_track_events(token: str, camera_id: int, payload: bytes) -> list[dict]:
    uri = f"ws://localhost:8000/api/v1/ws/recognition/{camera_id}?token={token}"
    blank = jpeg(np.zeros((480, 640, 3), dtype=np.uint8))
    events = []
    async with websockets.connect(uri, open_timeout=30) as ws:
        await asyncio.sleep(1.1)
        for raw in (payload, payload, blank):
            await ws.send(raw)
            events.append(json.loads(await asyncio.wait_for(ws.recv(), timeout=30)))
        await asyncio.sleep(1.1)
        await ws.send(payload)
        events.append(json.loads(await asyncio.wait_for(ws.recv(), timeout=30)))
    return events


async def main() -> dict:
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        admin = db.scalar(select(Admin).where(Admin.is_active.is_(True)).limit(1))
        camera = db.scalar(select(Camera).limit(1))
        user_embedding = db.scalar(select(FaceEmbedding).join(User).where(
            FaceEmbedding.user_id.is_not(None), FaceEmbedding.is_active.is_(True), User.is_active.is_(True)
        ).limit(1))
        visitor_embedding = db.scalar(select(FaceEmbedding).join(Visitor).where(
            FaceEmbedding.visitor_id.is_not(None), FaceEmbedding.is_active.is_(True),
            Visitor.is_active.is_(True), Visitor.valid_from <= now, Visitor.valid_until >= now
        ).limit(1))
        active_user = db.get(User, user_embedding.user_id) if user_embedding else None
        valid_visitor = db.get(Visitor, visitor_embedding.visitor_id) if visitor_embedding else None
        valid_visitor_check = db.scalar(
            select(Visitor).where(
                Visitor.is_active.is_(True), Visitor.valid_from <= now, Visitor.valid_until >= now
            ).limit(1)
        )
        active_invites = len(db.scalars(select(EnrollmentInvitation).where(
            EnrollmentInvitation.is_revoked.is_(False),
            EnrollmentInvitation.used_at.is_(None),
            EnrollmentInvitation.expires_at > now,
        )).all())
        if not all((admin, camera, active_user, valid_visitor, valid_visitor_check)):
            raise RuntimeError("Demo DB is missing admin/camera/active user/valid visitor")
        if user_embedding is None or visitor_embedding is None:
            raise RuntimeError("Demo subjects need active embeddings")
        admin_id, role, camera_id = admin.admin_id, admin.role, camera.camera_id
        user_id, visitor_id = active_user.user_id, valid_visitor.visitor_id
        visitor_valid_until = valid_visitor.valid_until
        user_bytes = image_path(user_embedding.source_image_path).read_bytes()
        visitor_bytes = image_path(visitor_embedding.source_image_path).read_bytes()

        unknown_candidates = sorted((PROJECT_ROOT / "data" / "strangers").rglob("*.jpg"))
        if not unknown_candidates:
            unknown_candidates = sorted((PROJECT_ROOT / "data" / "test").rglob("*.jpg"))
        if not unknown_candidates:
            raise RuntimeError("No unknown rehearsal image is available")
        unknown_bytes = unknown_candidates[0].read_bytes()

    token = create_access_token(admin_id, role)
    refresh, _ = create_refresh_token(admin_id)
    expired = create_token(str(admin_id), timedelta(seconds=-1), {"type": "access", "role": role})
    checks: dict[str, object] = {"active_invitations": active_invites}

    async with httpx.AsyncClient(timeout=60) as client:
        health = (await client.get("http://localhost:8000/health")).json()
        checks["health"] = health
        expired_response = await client.get(f"{API}/users", headers={"Authorization": f"Bearer {expired}"})
        checks["expired_access_status"] = expired_response.status_code
        refreshed = await client.post(f"{API}/auth/refresh", json={"refresh_token": refresh})
        checks["refresh_status"] = refreshed.status_code
        headers = {"Authorization": f"Bearer {token}"}

        for name, raw in (("user", user_bytes), ("visitor", visitor_bytes)):
            response = await client.post(
                f"{API}/recognition/test", headers=headers,
                files={"file": (f"{name}.jpg", raw, "image/jpeg")},
            )
            response.raise_for_status()
            checks[f"recognition_{name}"] = response.json()

        first = cv2.imdecode(np.frombuffer(user_bytes, np.uint8), cv2.IMREAD_COLOR)
        second = cv2.imdecode(np.frombuffer(visitor_bytes, np.uint8), cv2.IMREAD_COLOR)
        height = max(first.shape[0], second.shape[0])
        first = cv2.copyMakeBorder(first, 0, height - first.shape[0], 0, 0, cv2.BORDER_CONSTANT)
        second = cv2.copyMakeBorder(second, 0, height - second.shape[0], 0, 0, cv2.BORDER_CONSTANT)
        two_faces = np.hstack((first, second))
        response = await client.post(
            f"{API}/recognition/test", headers=headers,
            files={"file": ("two-faces.jpg", jpeg(two_faces), "image/jpeg")},
        )
        response.raise_for_status()
        checks["two_face_count"] = response.json()["num_faces"]

        variants = {
            "dark": cv2.convertScaleAbs(first, alpha=0.35, beta=0),
            "far": cv2.copyMakeBorder(cv2.resize(first, None, fx=0.4, fy=0.4), 100, 100, 100, 100, cv2.BORDER_CONSTANT),
            "tilted": cv2.warpAffine(first, cv2.getRotationMatrix2D((first.shape[1] / 2, first.shape[0] / 2), 25, 1), (first.shape[1], first.shape[0])),
        }
        for name, variant in variants.items():
            response = await client.post(
                f"{API}/recognition/test", headers=headers,
                files={"file": (f"{name}.jpg", jpeg(variant), "image/jpeg")},
            )
            response.raise_for_status()
            checks[f"degradation_{name}_faces"] = response.json()["num_faces"]

    checks["ws_user"] = await ws_event(token, camera_id, user_bytes)

    try:
        with SessionLocal() as db:
            user = db.get(User, user_id)
            user.is_active = False
            db.commit()
        checks["ws_deactivated_user"] = await ws_event(token, camera_id, user_bytes)
    finally:
        with SessionLocal() as db:
            user = db.get(User, user_id)
            user.is_active = True
            db.commit()

    try:
        with SessionLocal() as db:
            visitor = db.get(Visitor, visitor_id)
            visitor.valid_until = datetime.now(timezone.utc) - timedelta(seconds=1)
            db.commit()
        checks["ws_expired_visitor"] = await ws_event(token, camera_id, visitor_bytes)
    finally:
        with SessionLocal() as db:
            visitor = db.get(Visitor, visitor_id)
            visitor.valid_until = visitor_valid_until
            db.commit()

    created_unknown_ids: list[int] = []
    old_config: dict[str, str] = {}
    try:
        with SessionLocal() as db:
            before_ids = set(db.scalars(select(UnknownLog.unknown_log_id)).all())
            for key, value in (("t_absence_seconds", "1"), ("unknown_cooldown_seconds", "0")):
                row = db.get(SystemConfig, key)
                old_config[key] = row.config_value
                row.config_value = value
            db.commit()
        checks["unknown_track_events"] = await unknown_track_events(token, camera_id, unknown_bytes)
        with SessionLocal() as db:
            after_ids = set(db.scalars(select(UnknownLog.unknown_log_id)).all())
            created_unknown_ids = sorted(after_ids - before_ids)
        checks["unknown_logs_created"] = len(created_unknown_ids)
    finally:
        with SessionLocal() as db:
            for key, value in old_config.items():
                db.get(SystemConfig, key).config_value = value
            for unknown_id in created_unknown_ids:
                row = db.get(UnknownLog, unknown_id)
                if row is not None:
                    path = image_path(row.image_path)
                    if path.is_file():
                        path.unlink()
                    db.delete(row)
            db.commit()

    checks["passed"] = (
        checks["health"].get("status") == "ok"
        and checks["expired_access_status"] == 401
        and checks["refresh_status"] == 200
        and checks["two_face_count"] >= 2
        and checks["ws_deactivated_user"].get("event") == "denied"
        and checks["ws_expired_visitor"].get("event") == "denied"
        and checks["unknown_logs_created"] == 2
        and active_invites >= 1
    )
    return checks


if __name__ == "__main__":
    result = asyncio.run(main())
    report = PROJECT_ROOT / "data/logs/phase5-rehearsal.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
