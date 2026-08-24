import numpy as np

from app.models.access_log import AccessLog
from app.models.enrollment_request import EnrollmentRequest
from app.models.face_embedding import FaceEmbedding
from app.models.visitor import Visitor
from app.services import enrollment


def _constraint_names(model) -> set[str]:
    return {constraint.name for constraint in model.__table__.constraints if constraint.name}


def test_subject_and_status_constraints_are_declared_in_sqlalchemy_metadata():
    assert "chk_embedding_subject" in _constraint_names(FaceEmbedding)
    assert "chk_accesslog_subject" in _constraint_names(AccessLog)
    assert "ck_visitor_valid_range" in _constraint_names(Visitor)
    assert "ck_enrollment_request_status" in _constraint_names(EnrollmentRequest)


def test_domain_timestamps_are_timezone_aware():
    for model, columns in (
        (FaceEmbedding, ("created_at",)),
        (AccessLog, ("event_time", "created_at")),
        (Visitor, ("valid_from", "valid_until", "created_at")),
        (EnrollmentRequest, ("created_at", "updated_at")),
    ):
        for name in columns:
            assert model.__table__.c[name].type.timezone is True


def test_evaluate_images_rejects_mime_before_face_pipeline(monkeypatch):
    called = False

    def fake_detect(_frame):
        nonlocal called
        called = True
        return []

    monkeypatch.setattr(enrollment, "detect_and_embed", fake_detect)
    result = enrollment.evaluate_images(["face.jpg"], [b"not-an-image"], ["text/plain"])

    assert result[0].reason == "UNSUPPORTED_MIME_TYPE"
    assert called is False


def test_evaluate_images_accepts_one_decoded_face(monkeypatch):
    encoded = np.zeros((8, 8, 3), dtype=np.uint8)
    import cv2

    ok, raw = cv2.imencode(".jpg", encoded)
    assert ok
    face = type("Face", (), {"embedding": np.ones(512, dtype=np.float32)})()
    monkeypatch.setattr(enrollment, "detect_and_embed", lambda _frame: [face])

    result = enrollment.evaluate_images(["face.jpg"], [raw.tobytes()], ["image/jpeg"])

    assert result[0].ok is True
    assert result[0].embedding.shape == (512,)
