"""Tách quyết định quyền truy cập khỏi độ giống khuôn mặt."""

from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.visitor import Visitor
from app.services.matching import EmbeddingCache, MatchResult


@dataclass(frozen=True)
class RecognitionDecision:
    outcome: str  # GRANTED | DENIED | UNKNOWN
    match: MatchResult | None
    reason: str | None = None
    full_name: str | None = None


def _comparable_now(now: datetime, value: datetime) -> datetime:
    """SQLite test có thể trả naive datetime; production TIMESTAMPTZ trả aware."""
    if value.tzinfo is None:
        return now.replace(tzinfo=None)
    return now if now.tzinfo is not None else now.replace(tzinfo=timezone.utc)


def authorize_match(db: Session, match: MatchResult, now: datetime) -> RecognitionDecision:
    if match.subject_type == "user":
        user = db.get(User, match.subject_id)
        if user is None:
            return RecognitionDecision("DENIED", match, "SUBJECT_NOT_FOUND")
        if not user.is_active:
            return RecognitionDecision("DENIED", match, "USER_INACTIVE", user.full_name)
        return RecognitionDecision("GRANTED", match, full_name=user.full_name)

    if match.subject_type == "visitor":
        visitor = db.get(Visitor, match.subject_id)
        if visitor is None:
            return RecognitionDecision("DENIED", match, "SUBJECT_NOT_FOUND")
        if not visitor.is_active:
            return RecognitionDecision("DENIED", match, "VISITOR_INACTIVE", visitor.full_name)
        compare_now = _comparable_now(now, visitor.valid_from)
        if not (visitor.valid_from <= compare_now <= visitor.valid_until):
            return RecognitionDecision("DENIED", match, "VISITOR_EXPIRED", visitor.full_name)
        host = db.get(User, visitor.host_user_id)
        if host is None or not host.is_active:
            return RecognitionDecision("DENIED", match, "HOST_INACTIVE", visitor.full_name)
        return RecognitionDecision("GRANTED", match, full_name=visitor.full_name)

    return RecognitionDecision("DENIED", match, "UNSUPPORTED_SUBJECT_TYPE")


def recognize_and_authorize(
    db: Session,
    cache: EmbeddingCache,
    embedding: np.ndarray,
    now: datetime,
) -> RecognitionDecision:
    candidates = cache.rank_candidates(embedding)
    if not candidates:
        return RecognitionDecision("UNKNOWN", None, "NO_CANDIDATE")

    first_denied: RecognitionDecision | None = None
    for candidate in candidates:
        decision = authorize_match(db, candidate, now)
        if decision.outcome == "GRANTED":
            return decision
        if first_denied is None:
            first_denied = decision
    return first_denied or RecognitionDecision("UNKNOWN", None, "NO_CANDIDATE")
