from unittest.mock import MagicMock, AsyncMock, patch
import pytest

from app.rag import search, generator, pipeline
from app.services.llm_service import LLMService


def test_search_documents_filters_by_department_and_slices_top_k(monkeypatch):
    mock_embed_client = MagicMock()
    mock_embed_resp = MagicMock()
    mock_embed_resp.data = [MagicMock(embedding=[0.1, 0.2, 0.3])]
    mock_embed_client.embeddings.create.return_value = mock_embed_resp

    mock_search_client = MagicMock()
    mock_search_client.search.return_value = [
        {
            "content": f"Chunk {i}",
            "department": "HR",
            "document_name": f"doc-{i}.pdf",
            "document_type": "Policy",
            "section": "1. Leave",
            "page": i,
            "source": f"HR/doc-{i}.pdf",
            "@search.score": 0.9 - i * 0.1,
        }
        for i in range(5)
    ]

    monkeypatch.setattr(search, "embedding_client", mock_embed_client)
    monkeypatch.setattr(search, "search_client", mock_search_client)

    docs = search.search_documents("leave policy", department="HR", top_k=2)
    assert len(docs) == 2
    assert docs[0]["document_name"] == "doc-0.pdf"
    mock_search_client.search.assert_called_once()
    _, kwargs = mock_search_client.search.call_args
    assert kwargs["filter"] == "department eq 'HR'"


def test_search_documents_propagates_azure_search_failure(monkeypatch):
    mock_embed_client = MagicMock()
    mock_embed_client.embeddings.create.return_value = MagicMock(data=[MagicMock(embedding=[0.1])])
    mock_search_client = MagicMock()
    mock_search_client.search.side_effect = RuntimeError("Azure Search 503")

    monkeypatch.setattr(search, "embedding_client", mock_embed_client)
    monkeypatch.setattr(search, "search_client", mock_search_client)

    with pytest.raises(RuntimeError, match="Azure Search 503"):
        search.search_documents("vpn reset", department="IT")


def test_generate_answer_handles_empty_chunks():
    result = generator.generate_answer("Unknown topic", [])
    assert "no relevant documents were found" in result["answer"].lower()
    assert result["sources"] == []


def test_generate_answer_deduplicates_sources_and_handles_openai_error(monkeypatch):
    chunks = [
        {
            "content": "Annual leave is 20 days.",
            "document_name": "BT-HR-001.pdf",
            "page": 2,
            "section": "3. Leave",
        },
        {
            "content": "Carry forward up to 5 days.",
            "document_name": "BT-HR-001.pdf",
            "page": 2,
            "section": "3.1 Carry Forward",
        },
        {
            "content": "Sick leave is 10 days.",
            "document_name": "BT-HR-002.pdf",
            "page": 1,
            "section": "1. Sick Leave",
        },
    ]

    mock_chat_client = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = "  Employees get 20 annual leave days.  "
    mock_chat_client.chat.completions.create.return_value = MagicMock(choices=[mock_choice])
    monkeypatch.setattr(generator, "chat_client", mock_chat_client)

    result = generator.generate_answer("How many leave days?", chunks)
    assert result["answer"] == "Employees get 20 annual leave days."
    assert result["sources"] == [
        {"document": "BT-HR-001.pdf", "page": 2},
        {"document": "BT-HR-002.pdf", "page": 1},
    ]

    mock_chat_client.chat.completions.create.side_effect = TimeoutError("Azure OpenAI timeout")
    with pytest.raises(TimeoutError, match="Azure OpenAI timeout"):
        generator.generate_answer("How many leave days?", chunks)


def test_rag_pipeline_ask_connects_search_and_generator():
    with patch("app.rag.pipeline.search_documents", return_value=[{"content": "x"}]) as mock_s, \
         patch("app.rag.pipeline.generate_answer", return_value={"answer": "ok", "sources": []}) as mock_g:
        res = pipeline.ask("VPN setup", department="IT", top_k=3)

    assert res == {"answer": "ok", "sources": []}
    mock_s.assert_called_once_with("VPN setup", department="IT", top_k=3)
    mock_g.assert_called_once_with("VPN setup", [{"content": "x"}])


async def test_llm_service_raises_on_empty_content_and_connection_error():
    svc = LLMService()
    empty_resp = MagicMock()
    empty_resp.message.content = "   "

    with patch.object(svc.client, "chat", new_callable=AsyncMock, return_value=empty_resp):
        with pytest.raises(RuntimeError, match="empty response"):
            await svc.generate_structured("sys", "user", {})

    with patch.object(svc.client, "chat", new_callable=AsyncMock, side_effect=ConnectionError("Ollama down")):
        with pytest.raises(ConnectionError, match="Ollama down"):
            await svc.generate_structured("sys", "user", {})
