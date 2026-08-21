import numpy as np
from app.core.config import settings
from app.services.anti_spoof import AntiSpoofDetector
from app.services.notifications import TelegramNotifier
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


def test_telegram_disabled_does_not_queue_sensitive_message():
    notifier = TelegramNotifier()
    assert notifier.enqueue("image_path=/private embedding=secret") is False
    assert notifier.queue.empty()


def test_esp32_enhancement_lifts_dark_frame():
    dark = np.full((64, 64, 3), 32, dtype=np.uint8)
    enhanced = enhance_esp32_image(dark)
    assert float(enhanced.mean()) > float(dark.mean())
