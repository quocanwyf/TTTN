from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.core.config import settings
from app.services.retention import purge_old_unknown_logs


class FakeScalars:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeDb:
    def __init__(self, rows):
        self.rows = rows
        self.deleted = []
        self.committed = False

    def scalars(self, _query):
        return FakeScalars(self.rows)

    def delete(self, row):
        self.deleted.append(row)

    def commit(self):
        self.committed = True


def test_retention_deletes_database_record_and_image(tmp_path, monkeypatch):
    relative_path = "unknown_logs/old.jpg"
    image = tmp_path / relative_path
    image.parent.mkdir(parents=True)
    image.write_bytes(b"jpeg")
    row = SimpleNamespace(
        captured_at=datetime.now(timezone.utc) - timedelta(days=31),
        image_path=relative_path,
    )
    db = FakeDb([row])
    monkeypatch.setattr(settings, "media_root", str(tmp_path))

    assert purge_old_unknown_logs(db, days=30) == 1
    assert not image.exists()
    assert db.deleted == [row]
    assert db.committed is True
