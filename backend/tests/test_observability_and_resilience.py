import json
import logging
from unittest.mock import AsyncMock, MagicMock
import pytest

from app.core.logging import JsonFormatter, redact_value, request_id_ctx
from app.core.resilience import is_transient_error, retry_sync, retry_async
from app.rag import generator


def test_health_endpoint_returns_ok_and_request_headers(client):
    res = client.get("/api/health", headers={"X-Request-Id": "req-health-001"})
    assert res.status_code == 200
    assert res.headers.get("X-Request-Id") == "req-health-001"
    assert res.headers.get("X-Process-Time-Ms") is not None
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "beacon-api"
    assert set(body["dependencies"].keys()) == {"supabase", "ollama", "azure_search", "azure_openai"}


def test_json_formatter_redacts_sensitive_keys():
    token = request_id_ctx.set("req-log-123")
    try:
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="beacon.test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Test event",
            args=(),
            exc_info=None,
        )
        record.extra_data = {
            "user_id": "u-1",
            "authorization": "Bearer secret-jwt",
            "nested": {"api_key": "12345", "ok": True},
        }
        parsed = json.loads(formatter.format(record))
        assert parsed["request_id"] == "req-log-123"
        assert parsed["authorization"] == "[REDACTED]"
        assert parsed["nested"]["api_key"] == "[REDACTED]"
        assert parsed["nested"]["ok"] is True
        assert redact_value({"password": "abc"})["password"] == "[REDACTED]"
    finally:
        request_id_ctx.reset(token)


def test_retry_sync_retries_transient_errors_and_stops_on_permanent_error():
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise TimeoutError("transient timeout")
        return "ok"

    assert retry_sync(flaky, retries=2, base_delay=0.0, sleep_fn=lambda _: None) == "ok"
    assert attempts["n"] == 3

    perm_attempts = {"n": 0}

    def permanent():
        perm_attempts["n"] += 1
        raise ValueError("bad input")

    with pytest.raises(ValueError, match="bad input"):
        retry_sync(permanent, retries=3, sleep_fn=lambda _: None)
    assert perm_attempts["n"] == 1
    assert is_transient_error(ConnectionError("reset")) is True
    assert is_transient_error(ValueError("bad")) is False


async def test_retry_async_retries_transient_errors():
    attempts = {"n": 0}

    async def flaky_async():
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise ConnectionError("Ollama temporary disconnect")
        return "recovered"

    result = await retry_async(flaky_async, retries=2, base_delay=0.0, sleep_fn=AsyncMock())
    assert result == "recovered"
    assert attempts["n"] == 2


def test_generator_raises_on_malformed_empty_openai_response(monkeypatch):
    mock_chat_client = MagicMock()
    mock_chat_client.chat.completions.create.return_value = MagicMock(choices=[])
    monkeypatch.setattr(generator, "chat_client", mock_chat_client)

    with pytest.raises(RuntimeError, match="empty or malformed"):
        generator.generate_answer(
            "What is the policy?",
            [{"content": "Rule 1", "document_name": "doc.pdf", "page": 1, "section": "1"}],
        )


def test_centralized_unhandled_exception_handler_hides_stack_trace(client):
    from fastapi.testclient import TestClient
    from app.main import app

    @app.get("/api/_test_boom")
    async def _boom():
        raise RuntimeError("secret internal failure")

    non_raising_client = TestClient(app, raise_server_exceptions=False)
    res = non_raising_client.get("/api/_test_boom")
    assert res.status_code == 500
    body = res.json()
    assert body["detail"] == "Internal server error"
    assert "secret internal failure" not in str(body)
    assert "request_id" in body


def test_sentry_event_scrubber_strips_queries_credentials_and_pii(monkeypatch):
    from app.core.monitoring import init_sentry, scrub_sentry_event
    from app.core.config import settings

    monkeypatch.setattr(settings, "SENTRY_DSN", None)
    assert init_sentry() is False
    assert settings.SENTRY_DSN is None

    synthetic_event = {
        "request": {
            "data": {"message": "Confidential salary inquiry"},
            "cookies": {"sb-token": "secret-cookie"},
            "query_string": "token=abc",
            "headers": {
                "Authorization": "Bearer jwt-token",
                "Cookie": "session=xyz",
                "Content-Type": "application/json",
            },
        },
        "user": {"id": "u-1", "email": "employee@example.com", "ip_address": "10.0.0.1"},
        "extra": {"api_key": "secret-key", "status": "failed"},
    }

    scrubbed = scrub_sentry_event(synthetic_event)
    assert scrubbed["request"]["data"] == "[REDACTED]"
    assert scrubbed["request"]["cookies"] == "[REDACTED]"
    assert scrubbed["request"]["query_string"] == "[REDACTED]"
    assert scrubbed["request"]["headers"]["Authorization"] == "[REDACTED]"
    assert scrubbed["request"]["headers"]["Cookie"] == "[REDACTED]"
    assert scrubbed["request"]["headers"]["Content-Type"] == "application/json"
    assert "email" not in scrubbed["user"]
    assert "ip_address" not in scrubbed["user"]
    assert scrubbed["extra"]["api_key"] == "[REDACTED]"
    assert scrubbed["extra"]["status"] == "failed"
