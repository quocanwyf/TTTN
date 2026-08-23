import logging

from app.core.logging_security import SensitiveQueryFilter, redact_sensitive_query


def test_redacts_websocket_token_without_removing_other_query_values():
    raw = '/api/v1/ws/recognition/2?token=secret.jwt.value&camera=2'
    assert redact_sensitive_query(raw) == '/api/v1/ws/recognition/2?token=<redacted>&camera=2'


def test_filter_redacts_uvicorn_positional_log_arguments():
    record = logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='%s - "WebSocket %s" [accepted]',
        args=("127.0.0.1:1234", "/api/v1/ws/recognition/2?token=top-secret"),
        exc_info=None,
    )
    assert SensitiveQueryFilter().filter(record) is True
    assert "top-secret" not in record.getMessage()
    assert "token=<redacted>" in record.getMessage()
