from unittest.mock import MagicMock, AsyncMock, patch
from app.schemas.routing import RoutingResult


def _mock_supabase_auth(mock_create_client, user=None, error=None):
    client = MagicMock()
    if error:
        client.auth.get_user.side_effect = error
    else:
        resp = MagicMock()
        resp.user = user
        client.auth.get_user.return_value = resp
    mock_create_client.return_value = client
    return client


def test_chat_requires_authentication_when_no_token(client):
    with patch("app.api.routes.chat.create_client") as mock_cc:
        _mock_supabase_auth(mock_cc, user=None)
        res = client.post("/api/chat", json={"message": "How many leaves do I have?"})

    assert res.status_code == 200
    body = res.json()
    assert body["success"] is False
    assert body["requires_login"] is True


def test_chat_rejects_invalid_token(client):
    with patch("app.api.routes.chat.create_client") as mock_cc:
        _mock_supabase_auth(mock_cc, error=RuntimeError("Invalid JWT"))
        res = client.post(
            "/api/chat",
            json={"message": "How many leaves do I have?"},
            headers={"Authorization": "Bearer bad-token"},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["success"] is False
    assert body["requires_login"] is True


def test_chat_validates_empty_and_oversized_payloads(client):
    res_empty = client.post("/api/chat", json={"message": ""})
    assert res_empty.status_code == 422

    res_long = client.post("/api/chat", json={"message": "a" * 2001})
    assert res_long.status_code == 422

    res_missing = client.post("/api/chat", json={})
    assert res_missing.status_code == 422


def test_chat_out_of_scope_query(client, mock_supabase_user):
    with patch("app.api.routes.chat.create_client") as mock_cc, \
         patch("app.api.routes.chat.classify_query", new_callable=AsyncMock) as mock_classify:
        _mock_supabase_auth(mock_cc, user=mock_supabase_user.user)
        mock_classify.return_value = RoutingResult.make_out_of_scope()

        res = client.post(
            "/api/chat",
            json={"message": "Tell me a joke"},
            headers={"Authorization": "Bearer valid-token"},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["domain"] == "0"
    assert "HR, IT" in body["answer"]
    assert body["sources"] == []


def test_chat_clarification_required_query(client, mock_supabase_user):
    with patch("app.api.routes.chat.create_client") as mock_cc, \
         patch("app.api.routes.chat.classify_query", new_callable=AsyncMock) as mock_classify:
        _mock_supabase_auth(mock_cc, user=mock_supabase_user.user)
        mock_classify.return_value = RoutingResult(
            status="clarification_required",
            clarification_question="Which department is this ticket for?",
        )

        res = client.post(
            "/api/chat",
            json={"message": "Check my ticket status"},
            headers={"Authorization": "Bearer valid-token"},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["answer"] == "Which department is this ticket for?"
    assert body["sources"] == []


def test_chat_routes_to_rag_pipeline_and_returns_sources(client, mock_supabase_user):
    with patch("app.api.routes.chat.create_client") as mock_cc, \
         patch("app.api.routes.chat.classify_query", new_callable=AsyncMock) as mock_classify, \
         patch("app.rag.pipeline.ask") as mock_ask:
        _mock_supabase_auth(mock_cc, user=mock_supabase_user.user)
        mock_classify.return_value = RoutingResult.make_single(
            domain="HR",
            intent="leave_balance",
            query="How many annual leaves do I have?",
        )
        mock_ask.return_value = {
            "answer": "Employees receive 20 days of annual leave.",
            "sources": [{"document": "BT-HR-001 Employee Leave Policy.pdf", "page": 3}],
        }

        res = client.post(
            "/api/chat",
            json={"message": "How many annual leaves do I have?"},
            headers={"Authorization": "Bearer valid-token"},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["domain"] == "HR"
    assert "20 days" in body["answer"]
    assert body["sources"] == [
        {"title": "BT-HR-001 Employee Leave Policy.pdf (Page 3)", "url": "#"}
    ]
    mock_ask.assert_called_once_with("How many annual leaves do I have?", department="HR")


def test_chat_handles_rag_pipeline_failure_gracefully(client, mock_supabase_user):
    with patch("app.api.routes.chat.create_client") as mock_cc, \
         patch("app.api.routes.chat.classify_query", new_callable=AsyncMock) as mock_classify, \
         patch("app.rag.pipeline.ask", side_effect=RuntimeError("Azure Search timeout")):
        _mock_supabase_auth(mock_cc, user=mock_supabase_user.user)
        mock_classify.return_value = RoutingResult.make_single(
            domain="IT",
            intent="vpn_troubleshooting",
            query="VPN is down",
        )

        res = client.post(
            "/api/chat",
            json={"message": "VPN is down"},
            headers={"Authorization": "Bearer valid-token"},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["success"] is False
    assert body["domain"] == "IT"
    assert body["sources"] == []


def test_get_sessions_and_messages_with_mocked_supabase(client, mock_supabase_user):
    with patch("app.core.security.create_supabase_client") as mock_sec_factory, \
         patch("app.api.routes.chat.create_client") as mock_cc:
        sec_db = MagicMock()
        sec_db.auth.get_user.return_value = mock_supabase_user
        mock_sec_factory.return_value = sec_db

        db = MagicMock()
        db.table.return_value.select.return_value.eq.return_value.order.return_value.execute.return_value.data = [
            {"id": "chat-1", "title": "Leave policy"}
        ]
        mock_cc.return_value = db

        sessions_res = client.get(
            "/api/chat/sessions",
            headers={"Authorization": "Bearer valid-token"},
        )
        assert sessions_res.status_code == 200
        assert sessions_res.json()["sessions"] == [{"id": "chat-1", "title": "Leave policy"}]

        db.table.return_value.select.return_value.eq.return_value.order.return_value.execute.return_value.data = [
            {"id": "msg-1", "role": "user", "content": "Hi"}
        ]
        msgs_res = client.get(
            "/api/chat/sessions/chat-1",
            headers={"Authorization": "Bearer valid-token"},
        )
        assert msgs_res.status_code == 200
        assert msgs_res.json()["messages"] == [{"id": "msg-1", "role": "user", "content": "Hi"}]
