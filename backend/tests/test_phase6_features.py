import numpy as np
import pytest
from app.core.config import settings
from app.services.anti_spoof import AntiSpoofDetector, MODEL_CROP_NAME, MODEL_FULL_NAME, _scaled_crop
from app.services.notifications import TelegramNotifier
from app.services.email_delivery import PasswordResetEmailSender
from app.routers.hardware import enhance_esp32_image


def test_anti_spoof_is_explicitly_unavailable_when_disabled(monkeypatch):
    monkeypatch.setattr(settings, "anti_spoof_enabled", False)
    result = AntiSpoofDetector().assess(np.zeros((20, 20, 3), dtype=np.uint8), (0, 0, 10, 10))
    assert result.available is False
    assert result.passed is None


def test_anti_spoof_missing_model_never_becomes_guard(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "anti_spoof_enabled", True)
    monkeypatch.setattr(settings, "anti_spoof_model_path", str(tmp_path / "missing.onnx"))
    monkeypatch.setattr(settings, "anti_spoof_mode", "enforce")
    result = AntiSpoofDetector().assess(np.zeros((20, 20, 3), dtype=np.uint8), (0, 0, 10, 10))
    assert result.available is False
    assert result.passed is None


def test_anti_spoof_uses_scaled_bgr_crop_and_upstream_live_class(monkeypatch, tmp_path):
    for name in (MODEL_CROP_NAME, MODEL_FULL_NAME):
        (tmp_path / name).write_bytes(b"model-placeholder")

    class FakeNet:
        def setInput(self, blob):
            assert blob.shape == (1, 3, 80, 80)
            assert float(blob.max()) == 255.0

        def forward(self):
            return np.array([[-1.0, 2.0, 0.0]], dtype=np.float32)

    monkeypatch.setattr(settings, "anti_spoof_enabled", True)
    monkeypatch.setattr(settings, "anti_spoof_model_path", str(tmp_path))
    monkeypatch.setattr(settings, "anti_spoof_mode", "monitor")
    monkeypatch.setattr(settings, "anti_spoof_threshold", 0.5)
    monkeypatch.setattr("app.services.anti_spoof.cv2.dnn.readNetFromONNX", lambda _path: FakeNet())

    frame = np.full((100, 100, 3), 255, dtype=np.uint8)
    result = AntiSpoofDetector().assess(frame, (40, 40, 60, 60))
    assert result.available is True
    assert result.score == pytest.approx(0.8437947)
    assert result.passed is True


def test_scaled_crop_expands_face_box_and_clamps_to_frame():
    frame = np.zeros((100, 100, 3), dtype=np.uint8)
    centered = _scaled_crop(frame, (40, 40, 60, 60), 2.7)
    edge = _scaled_crop(frame, (0, 0, 20, 20), 2.7)
    assert centered.shape[:2] == (55, 55)
    assert edge.shape[:2] == (55, 55)


def test_telegram_disabled_does_not_queue_sensitive_message():
    notifier = TelegramNotifier()
    assert notifier.enqueue("image_path=/private embedding=secret") is False
    assert notifier.queue.empty()


def test_password_reset_email_uses_configured_smtp(monkeypatch):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            assert (host, port, timeout) == ("smtp.example.test", 587, 15)

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def starttls(self, context):
            assert context is not None

        def login(self, username, password):
            assert (username, password) == ("sender@example.test", "app-password")

        def send_message(self, message):
            sent.append(message)

    monkeypatch.setattr(settings, "smtp_enabled", True)
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.test")
    monkeypatch.setattr(settings, "smtp_port", 587)
    monkeypatch.setattr(settings, "smtp_username", "sender@example.test")
    monkeypatch.setattr(settings, "smtp_password", "app-password")
    monkeypatch.setattr(settings, "smtp_from_email", "sender@example.test")
    monkeypatch.setattr(settings, "smtp_use_tls", True)
    monkeypatch.setattr(settings, "password_reset_base_url", "https://access.example.test/reset-password")
    monkeypatch.setattr("app.services.email_delivery.smtplib.SMTP", FakeSMTP)

    assert PasswordResetEmailSender().send("admin@example.test", "one-time-token") is True
    assert len(sent) == 1
    assert sent[0]["To"] == "admin@example.test"
    assert "one-time-token" in sent[0].get_content()


def test_password_reset_email_is_disabled_without_credentials(monkeypatch):
    monkeypatch.setattr(settings, "smtp_enabled", False)
    assert PasswordResetEmailSender().send("admin@example.test", "secret-token") is False


def test_esp32_enhancement_lifts_dark_frame():
    dark = np.full((64, 64, 3), 32, dtype=np.uint8)
    enhanced = enhance_esp32_image(dark)
    assert float(enhanced.mean()) > float(dark.mean())
