import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Ensure backend root is on sys.path
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

# Provide isolated synthetic environment variables before importing app modules
os.environ.setdefault("SUPABASE_URL", "https://test-project.supabase.co")
os.environ.setdefault("SUPABASE_ANON_KEY", "test-anon-key-not-real")
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("OLLAMA_BASE_URL", "http://localhost:11434")
os.environ.setdefault("OLLAMA_MODEL", "beacon-router")
os.environ.setdefault("AZURE_SEARCH_ENDPOINT", "https://test-search.search.windows.net")
os.environ.setdefault("AZURE_SEARCH_KEY", "test-search-key-not-real")
os.environ.setdefault("AZURE_SEARCH_INDEX", "test-index")
os.environ.setdefault("AZURE_OPENAI_ENDPOINT", "https://test-openai.openai.azure.com")
os.environ.setdefault("AZURE_OPENAI_API_KEY", "test-openai-key-not-real")
os.environ.setdefault("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "test-embedding")
os.environ.setdefault("AZURE_OPENAI_CHAT_DEPLOYMENT", "test-chat")


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    from app.core.rate_limit import chat_rate_limiter
    chat_rate_limiter.reset()
    yield
    chat_rate_limiter.reset()


@pytest.fixture
def client(monkeypatch):
    """FastAPI TestClient."""
    from fastapi.testclient import TestClient
    from app.main import app

    return TestClient(app)


@pytest.fixture
def mock_supabase_user():
    user = MagicMock()
    user.id = "user-test-123"
    user.email = "employee@example.com"
    resp = MagicMock()
    resp.user = user
    return resp
