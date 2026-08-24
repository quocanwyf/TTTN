from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    """Từ Giai đoạn 5, /health không còn trả "ok" cố định mà kiểm tra kết nối DB thật
    (AC#8): status = ok | degraded tuỳ DB. Test vì vậy không khẳng định DB phải sống —
    chỉ khẳng định hai trường phải NHẤT QUÁN với nhau."""
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"status", "database", "model_loaded"}
    assert body["database"] in {"ok", "down"}
    assert body["status"] == ("ok" if body["database"] == "ok" else "degraded")
