from datetime import datetime, timedelta, timezone

from app.core.config import PROJECT_ROOT, settings
from app.models.enrollment_request import EnrollmentInvitation
from app.routers.invitations import invitation_state, public_payload, token_hash


def _row(**changes):
    now = datetime.now(timezone.utc)
    values = dict(token_hash=token_hash("secret"), full_name="Nguyen Van A", user_code="A001",
                  role="resident", expires_at=now + timedelta(hours=1), created_by=1,
                  is_revoked=False, used_at=None)
    values.update(changes)
    return EnrollmentInvitation(**values)


def test_invitation_hash_is_deterministic_and_does_not_store_plain_token():
    digest = token_hash("one-time-secret")
    assert len(digest) == 64
    assert digest != "one-time-secret"
    assert digest == token_hash("one-time-secret")


def test_invitation_states_cover_expired_revoked_used_and_active():
    now = datetime.now(timezone.utc)
    assert invitation_state(_row(), now) == "ACTIVE"
    assert invitation_state(_row(expires_at=now - timedelta(seconds=1)), now) == "EXPIRED"
    assert invitation_state(_row(is_revoked=True), now) == "REVOKED"
    assert invitation_state(_row(used_at=now), now) == "USED"


def test_public_verification_payload_excludes_hash_and_admin_identity():
    payload = public_payload(_row(phone="0900000000"))
    assert payload["user_code"] == "A001"
    assert "token_hash" not in payload
    assert "created_by" not in payload


def test_invitation_has_unique_hash_and_media_root_is_project_stable():
    assert EnrollmentInvitation.__table__.c.token_hash.unique is True
    assert settings.media_root == str(PROJECT_ROOT / "data")
