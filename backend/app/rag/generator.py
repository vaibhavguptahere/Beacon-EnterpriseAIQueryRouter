import logging
import os

from dotenv import load_dotenv
from openai import AzureOpenAI

from app.core.resilience import retry_sync

logger = logging.getLogger(__name__)

# ============================================================
# LOAD ENVIRONMENT
# ============================================================

load_dotenv()

OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
OPENAI_KEY = os.getenv("AZURE_OPENAI_API_KEY")
CHAT_DEPLOYMENT = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT")


# ============================================================
# CLIENT (Lazy initialization with explicit timeout)
# ============================================================

chat_client = None


def _get_chat_client():
    global chat_client
    if chat_client is None:
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT") or OPENAI_ENDPOINT
        key = os.getenv("AZURE_OPENAI_API_KEY") or OPENAI_KEY
        if not endpoint or not key:
            raise RuntimeError("Azure OpenAI chat client is not configured")
        chat_client = AzureOpenAI(
            api_key=key,
            azure_endpoint=endpoint,
            api_version="2024-10-21",
            timeout=30.0,
        )
    return chat_client


# ============================================================
# SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """You are a helpful HR/IT/Finance policy assistant for Beacon Technologies Pvt. Ltd.

Answer ONLY using the information provided in the retrieved context below.
Do NOT invent, assume, or infer any information that is not explicitly stated in the context.
If the context does not contain the answer, respond with:
"I'm sorry, the information you requested is not available in the provided documents."

Rules:
- Be concise and natural. Avoid bullet-point overload unless listing items is genuinely clearer.
- Structure your response into distinct, short paragraphs with blank lines between them to ensure excellent readability.
- Do NOT include inline citations or source references in the text (e.g. do not write "(BT-IT-002, Page 2)"). The UI already displays the sources separately below the answer.
- Do not reference the context passages directly — write as if answering naturally.
"""


# ============================================================
# GENERATE ANSWER
# ============================================================

def generate_answer(query: str, retrieved_chunks: list[dict]) -> dict:
    """
    Generate a grounded answer from gpt-4.1-mini using retrieved context chunks.
    """
    if not retrieved_chunks:
        return {
            "answer": "I'm sorry, no relevant documents were found to answer your question.",
            "sources": [],
        }

    context_parts = []
    for i, chunk in enumerate(retrieved_chunks, start=1):
        context_parts.append(
            f"[Source {i}]\n"
            f"Document: {chunk['document_name']}\n"
            f"Page: {chunk['page']}\n"
            f"Section: {chunk['section']}\n"
            f"Content:\n{chunk['content']}"
        )
    context_text = "\n\n---\n\n".join(context_parts)

    user_message = (
        f"Context:\n\n{context_text}\n\n"
        f"---\n\n"
        f"Question: {query}"
    )

    client = _get_chat_client()
    deployment = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT") or CHAT_DEPLOYMENT

    response = retry_sync(
        lambda: client.chat.completions.create(
            model=deployment,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            temperature=0.0,
            max_tokens=600,
        ),
        retries=2,
    )

    if not getattr(response, "choices", None) or not response.choices[0].message.content:
        raise RuntimeError("Azure OpenAI returned an empty or malformed response")

    answer = response.choices[0].message.content.strip()

    seen = set()
    sources = []
    for chunk in retrieved_chunks:
        key = (chunk["document_name"], chunk["page"])
        if key not in seen:
            seen.add(key)
            sources.append({
                "document": chunk["document_name"],
                "page": chunk["page"],
            })

    return {
        "answer": answer,
        "sources": sources,
    }
