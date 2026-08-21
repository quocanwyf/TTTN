from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np

from app.models.user import User
from app.models.visitor import Visitor
from app.services.authorization import authorize_match, recognize_and_authorize
from app.services.matching import EmbeddingCache, MatchResult


class FakeDb:
    def __init__(self, rows):
        self.rows = rows

    def get(self, model, row_id):
        return self.rows.get((model, row_id))


def unit(values):
    vector = np.asarray(values, dtype=np.float32)
    return vector / np.linalg.norm(vector)


def test_inactive_user_is_denied_not_unknown():
    db = FakeDb({(User, 1): SimpleNamespace(is_active=False, full_name="Inactive")})
    decision = authorize_match(db, MatchResult("user", 1, 0.91), datetime.now(timezone.utc))
    assert (decision.outcome, decision.reason) == ("DENIED", "USER_INACTIVE")


def test_visitor_requires_active_window_and_active_host():
    now = datetime.now(timezone.utc)
    visitor = SimpleNamespace(
        is_active=True,
        full_name="Guest",
        valid_from=now - timedelta(hours=1),
        valid_until=now + timedelta(hours=1),
        host_user_id=7,
    )
    db = FakeDb(
        {
            (Visitor, 2): visitor,
            (User, 7): SimpleNamespace(is_active=False),
        }
    )
    decision = authorize_match(db, MatchResult("visitor", 2, 0.88), now)
    assert (decision.outcome, decision.reason) == ("DENIED", "HOST_INACTIVE")


def test_expired_high_score_candidate_does_not_hide_active_user():
    now = datetime.now(timezone.utc)
    cache = EmbeddingCache()
    cache.threshold = 0.55
    cache._by_subject = {
        "visitor_2": [unit([1.0, 0.0])],
        "user_1": [unit([0.9, 0.1])],
    }
    db = FakeDb(
        {
            (Visitor, 2): SimpleNamespace(
                is_active=True,
                full_name="Expired",
                valid_from=now - timedelta(days=2),
                valid_until=now - timedelta(days=1),
                host_user_id=7,
            ),
            (User, 7): SimpleNamespace(is_active=True),
            (User, 1): SimpleNamespace(is_active=True, full_name="Resident"),
        }
    )

    decision = recognize_and_authorize(db, cache, unit([1.0, 0.0]), now)

    assert decision.outcome == "GRANTED"
    assert decision.match is not None
    assert (decision.match.subject_type, decision.match.subject_id) == ("user", 1)


def test_no_candidate_above_threshold_is_unknown():
    cache = EmbeddingCache()
    cache.threshold = 0.8
    cache._by_subject = {"user_1": [unit([1.0, 0.0])]}
    decision = recognize_and_authorize(FakeDb({}), cache, unit([0.0, 1.0]), datetime.now(timezone.utc))
    assert decision.outcome == "UNKNOWN"
    assert decision.match is None
