"""Logging filters that prevent credentials in URL query strings from leaking."""

import logging
import re
from typing import Any

TOKEN_QUERY_PATTERN = re.compile(r"([?&]token=)[^&\s\"]+", re.IGNORECASE)


def redact_sensitive_query(value: Any) -> Any:
    if isinstance(value, str):
        return TOKEN_QUERY_PATTERN.sub(r"\1<redacted>", value)
    return value


class SensitiveQueryFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_sensitive_query(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(redact_sensitive_query(value) for value in record.args)
        elif isinstance(record.args, dict):
            record.args = {key: redact_sensitive_query(value) for key, value in record.args.items()}
        return True


def install_sensitive_query_filter() -> None:
    for logger_name in ("uvicorn.access", "uvicorn.error"):
        logger = logging.getLogger(logger_name)
        if not any(isinstance(item, SensitiveQueryFilter) for item in logger.filters):
            logger.addFilter(SensitiveQueryFilter())
