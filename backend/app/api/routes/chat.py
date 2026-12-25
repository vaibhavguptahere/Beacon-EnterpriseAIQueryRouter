from fastapi import APIRouter, Depends, HTTPException, Header, Request
from pydantic import BaseModel, Field
from typing import Optional
import logging
from supabase import create_client

from app.core.rate_limit import enforce_chat_rate_limit
from app.core.security import require_authenticated_user, verify_bearer_token
from app.core.validation import is_valid_session_id, sanitize_query_text
from app.db.database import url, key
from app.orchestration.classifier import classify_query
from app.orchestration.router import route_classification

logger = logging.getLogger(__name__)

router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: Optional[str] = None


@router.get("/chat/sessions")
async def get_sessions(auth: tuple[str, str] = Depends(require_authenticated_user)):
    user_id, token = auth
    db_client = create_client(url, key) if url and key else None
    if not db_client:
        return {"sessions": []}
    db_client.postgrest.auth(token)
    try:
        resp = (
            db_client.table("chats")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return {"sessions": resp.data}
    except Exception as exc:
        logger.error("Error fetching sessions: %s", type(exc).__name__)
        return {"sessions": []}


@router.get("/chat/sessions/{session_id}")
async def get_session_messages(
    session_id: str,
    auth: tuple[str, str] = Depends(require_authenticated_user),
):
    if not is_valid_session_id(session_id):
        raise HTTPException(status_code=400, detail="Invalid session ID format")

    _, token = auth
    db_client = create_client(url, key) if url and key else None
    if not db_client:
        return {"messages": []}
    db_client.postgrest.auth(token)
    try:
        resp = (
            db_client.table("messages")
            .select("*")
            .eq("chat_id", session_id)
            .order("created_at", desc=False)
            .execute()
        )
        return {"messages": resp.data}
    except Exception as exc:
        logger.error("Error fetching messages: %s", type(exc).__name__)
        return {"messages": []}


@router.post("/chat")
async def chat_endpoint(
    request_body: ChatRequest,
    request: Request,
    authorization: Optional[str] = Header(None),
):
    try:
        sanitized_message = sanitize_query_text(request_body.message)
        if not sanitized_message:
            raise HTTPException(status_code=422, detail="Message must not be empty")

        logger.info("Received chat request (length=%d)", len(sanitized_message))

        user_id, _, auth_error = verify_bearer_token(
            authorization,
            client_factory=create_client if (url and key) else None,
        )

        enforce_chat_rate_limit(request, user_id=user_id)

        if not user_id:
            return {
                "success": False,
                "error": f"You must be signed in to ask a message. {auth_error if auth_error else ''}",
                "requires_login": True,
            }

        classification = await classify_query(sanitized_message)
        logger.info("Classification result: %s", classification.status)

        routing = route_classification(classification)

        if routing.get("action") == "out_of_scope":
            return {
                "success": True,
                "domain": "0",
                "answer": routing.get("message", "I cannot help with that query."),
                "sources": [],
            }

        elif routing.get("action") == "ask_clarification":
            return {
                "success": True,
                "domain": "0",
                "answer": routing.get("message", "Please clarify your query."),
                "sources": [],
            }

        elif routing.get("action") == "route_to_domains":
            domains = [r["domain"] for r in routing.get("routes", [])]
            primary_domain = domains[0] if domains else "UNKNOWN"

            try:
                from app.rag.pipeline import ask
                rag_result = ask(sanitized_message, department=primary_domain)

                return {
                    "success": True,
                    "domain": primary_domain,
                    "answer": rag_result.get("answer", "No answer could be generated."),
                    "sources": [
                        {
                            "title": f"{src.get('document', 'Document')} (Page {src.get('page', 'unknown')})",
                            "url": "#",
                        }
                        for src in rag_result.get("sources", [])
                    ],
                }
            except Exception as exc:
                logger.error("Error calling Azure RAG pipeline: %s", type(exc).__name__)
                return {
                    "success": False,
                    "domain": primary_domain,
                    "answer": "An error occurred while fetching information from our knowledge base.",
                    "sources": [],
                }

        return {
            "success": False,
            "error": "Unable to process your request right now.",
        }

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error processing chat request: %s", type(exc).__name__)
        return {
            "success": False,
            "error": "An internal error occurred while processing your request.",
        }
