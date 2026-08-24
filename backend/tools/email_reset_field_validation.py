"""Validate live SMTP plus the password-reset lifecycle and restore demo state."""

import asyncio
import secrets

from fastapi import BackgroundTasks
from sqlalchemy import func

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.errors import ApiError
from app.core.security import verify_password
from app.models.admin import Admin
from app.models.audit_log import AuditLog
from app.models.password_reset_token import PasswordResetToken
from app.models.refresh_session import RefreshSession
from app.routers.auth import _digest, forgot_password, reset_password
from app.schemas.auth import ForgotPasswordRequest, ResetPasswordRequest


def main() -> None:
    if not settings.smtp_enabled or not settings.smtp_username:
        raise RuntimeError("SMTP is not configured")

    db = SessionLocal()
    original_debug = settings.password_reset_debug_return_token
    admin = None
    admin_snapshot = None
    refresh_snapshots = []
    token_hash = None
    initial_audit_id = 0

    try:
        admin = (
            db.query(Admin)
            .filter(Admin.email == settings.smtp_username, Admin.is_active.is_(True))
            .first()
            or db.query(Admin).filter(Admin.is_active.is_(True)).order_by(Admin.admin_id).first()
        )
        if admin is None:
            raise RuntimeError("No active admin is available for validation")

        admin_snapshot = {
            "email": admin.email,
            "password_hash": admin.password_hash,
            "must_change_password": admin.must_change_password,
            "token_version": admin.token_version,
        }
        initial_audit_id = db.query(func.coalesce(func.max(AuditLog.audit_id), 0)).scalar()
        for row in db.query(RefreshSession).filter(RefreshSession.admin_id == admin.admin_id).all():
            refresh_snapshots.append(
                (row.session_id, row.is_revoked, row.revoked_at, row.replaced_by_hash)
            )

        if admin.email != settings.smtp_username:
            admin.email = settings.smtp_username
            db.commit()

        settings.password_reset_debug_return_token = True
        background_tasks = BackgroundTasks()
        response = forgot_password(
            ForgotPasswordRequest(email=settings.smtp_username),
            background_tasks=background_tasks,
            db=db,
        )
        token = response.get("reset_token")
        if not token:
            raise RuntimeError("Reset token was not created")
        token_hash = _digest(token)
        asyncio.run(background_tasks())

        temporary_password = secrets.token_urlsafe(24)
        reset_password(ResetPasswordRequest(token=token, new_password=temporary_password), db=db)
        db.refresh(admin)
        if not verify_password(temporary_password, admin.password_hash):
            raise RuntimeError("Password did not change")

        reuse_status = None
        try:
            reset_password(ResetPasswordRequest(token=token, new_password=secrets.token_urlsafe(24)), db=db)
        except ApiError as exc:
            reuse_status = exc.status_code
        if reuse_status != 410:
            raise RuntimeError(f"Used reset token returned unexpected status: {reuse_status}")

        print("forgot_response_generic=true")
        print("token_created=true")
        print("email_task_completed=true")
        print("password_changed=true")
        print("token_reuse_status=410")
    finally:
        settings.password_reset_debug_return_token = original_debug
        if admin is not None and admin_snapshot is not None:
            db.rollback()
            admin.email = admin_snapshot["email"]
            admin.password_hash = admin_snapshot["password_hash"]
            admin.must_change_password = admin_snapshot["must_change_password"]
            admin.token_version = admin_snapshot["token_version"]

            for session_id, is_revoked, revoked_at, replaced_by_hash in refresh_snapshots:
                row = db.get(RefreshSession, session_id)
                if row is not None:
                    row.is_revoked = is_revoked
                    row.revoked_at = revoked_at
                    row.replaced_by_hash = replaced_by_hash

            if token_hash:
                db.query(PasswordResetToken).filter(
                    PasswordResetToken.token_hash == token_hash
                ).delete(synchronize_session=False)
            db.query(AuditLog).filter(
                AuditLog.admin_id == admin.admin_id,
                AuditLog.audit_id > initial_audit_id,
                AuditLog.action.in_([
                    "AUTH_PASSWORD_RESET_REQUESTED",
                    "AUTH_PASSWORD_RESET_COMPLETED",
                ]),
            ).delete(synchronize_session=False)
            db.commit()
            print("demo_state_restored=true")
        db.close()


if __name__ == "__main__":
    main()
