import os
from datetime import datetime, timezone
from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": "beacon-api",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dependencies": {
            "supabase": "configured" if (settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY) else "not_configured",
            "ollama": "configured" if settings.OLLAMA_BASE_URL else "not_configured",
            "azure_search": "configured" if (os.getenv("AZURE_SEARCH_ENDPOINT") and os.getenv("AZURE_SEARCH_KEY")) else "not_configured",
            "azure_openai": "configured" if (os.getenv("AZURE_OPENAI_ENDPOINT") and os.getenv("AZURE_OPENAI_API_KEY")) else "not_configured",
        },
    }
