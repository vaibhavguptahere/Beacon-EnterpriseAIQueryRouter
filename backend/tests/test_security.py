from unittest.mock import MagicMock, AsyncMock, patch

from app.core.rate_limit import FixedWindowRateLimiter, chat_rate_limiter
from app.core.validation import sanitize_query_text, is_valid_session_id, escape_odata_string
from app.schemas.routing import RoutingResult


def test_sessions_endpoints_require_valid_bearer_token(client):
    res_sessions = client.get("/api/chat/sessions")
    assert res_sessions.status_code == 401

    res_msgs = client.get("/api/chat/sessions/chat-1")
    assert res_msgs.status_code == 401

    with patch("app.core.security.create_supabase_client") as mock_factory:
        mock_db = MagicMock()
        mock_db.auth.get_user.side_effect = RuntimeError("Bad token")
        mock_factory.return_value = mock_db

        res_bad = client.get(
            "/api/chat/sessions",
            headers={"Authorization": "Bearer tampered"},
        )
        assert res_bad.status_code == 401


def test_get_session_messages_rejects_invalid_session_id(client, mock_supabase_user):
    with patch("app.core.security.create_supabase_client") as mock_factory:
        mock_db = MagicMock()
        mock_db.auth.get_user.return_value = mock_supabase_user
        mock_factory.return_value = mock_db

        res = client.get(
            "/api/chat/sessions/bad$session!id",
            headers={"Authorization": "Bearer valid-token"},
        )
        assert res.status_code == 400


def test_get_sessions_authorized_uses_verified_user_and_returns_data(client, mock_supabase_user):
    with patch("app.core.security.create_supabase_client") as mock_sec_factory, \
         patch("app.api.routes.chat.create_client") as mock_cc:
        sec_db = MagicMock()
        sec_db.auth.get_user.return_value = mock_supabase_user
        mock_sec_factory.return_value = sec_db

        data_db = MagicMock()
        data_db.table.return_value.select.return_value.eq.return_value.order.return_value.execute.return_value.data = [
            {"id": "chat-1", "title": "HR Query"}
        ]
        mock_cc.return_value = data_db

        res = client.get(
            "/api/chat/sessions",
            headers={"Authorization": "Bearer valid-token"},
        )
        assert res.status_code == 200
        assert res.json()["sessions"] == [{"id": "chat-1", "title": "HR Query"}]


def test_security_headers_are_attached_on_responses(client):
    res = client.get("/api/chat/sessions")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"


def test_oversized_request_body_returns_413(client):
    res = client.post(
        "/api/chat",
        content=b"x" * 70000,
        headers={"Content-Type": "application/json"},
    )
    assert res.status_code == 413


def test_rate_limiter_enforces_limit_and_returns_429(client, mock_supabase_user, monkeypatch):
    limiter = FixedWindowRateLimiter(max_requests=2, window_seconds=60)
    assert limiter.check("k1", now=100.0)[0] is True
    assert limiter.check("k1", now=101.0)[0] is True
    allowed, retry_after = limiter.check("k1", now=102.0)
    assert allowed is False
    assert retry_after >= 1

    monkeypatch.setattr(chat_rate_limiter, "max_requests", 1)
    with patch("app.api.routes.chat.create_client") as mock_cc, \
         patch("app.api.routes.chat.classify_query", new_callable=AsyncMock) as mock_classify:
        db = MagicMock()
        db.auth.get_user.return_value = mock_supabase_user
        mock_cc.return_value = db
        mock_classify.return_value = RoutingResult.make_out_of_scope()

        r1 = client.post(
            "/api/chat",
            json={"message": "hello"},
            headers={"Authorization": "Bearer valid-token"},
        )
        assert r1.status_code == 200

        r2 = client.post(
            "/api/chat",
            json={"message": "hello again"},
            headers={"Authorization": "Bearer valid-token"},
        )
        assert r2.status_code == 429
        assert "Retry-After" in r2.headers


def test_sanitization_and_validation_helpers():
    assert sanitize_query_text("  hello\x00world\x07  ") == "helloworld"
    assert is_valid_session_id("abc-123_XYZ") is True
    assert is_valid_session_id("bad id with spaces") is False
    assert escape_odata_string("HR' or '1'='1") == "HR'' or ''1''=''1"
