import logging
import os

from dotenv import load_dotenv
from openai import AzureOpenAI
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery
from azure.core.credentials import AzureKeyCredential

from app.core.resilience import retry_sync

logger = logging.getLogger(__name__)

# ============================================================
# LOAD ENVIRONMENT
# ============================================================

load_dotenv()

SEARCH_ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT")
SEARCH_KEY = os.getenv("AZURE_SEARCH_KEY")
SEARCH_INDEX = os.getenv("AZURE_SEARCH_INDEX")

OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
OPENAI_KEY = os.getenv("AZURE_OPENAI_API_KEY")
EMBEDDING_DEPLOYMENT = os.getenv(
    "AZURE_OPENAI_EMBEDDING_DEPLOYMENT"
)

# ============================================================
# CLIENTS (Lazy initialization with explicit timeout)
# ============================================================

embedding_client = None
search_client = None


def _get_embedding_client():
    global embedding_client
    if embedding_client is None:
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT") or OPENAI_ENDPOINT
        key = os.getenv("AZURE_OPENAI_API_KEY") or OPENAI_KEY
        if not endpoint or not key:
            raise RuntimeError("Azure OpenAI embedding client is not configured")
        embedding_client = AzureOpenAI(
            api_key=key,
            azure_endpoint=endpoint,
            api_version="2024-10-21",
            timeout=30.0,
        )
    return embedding_client


def _get_search_client():
    global search_client
    if search_client is None:
        endpoint = os.getenv("AZURE_SEARCH_ENDPOINT") or SEARCH_ENDPOINT
        key = os.getenv("AZURE_SEARCH_KEY") or SEARCH_KEY
        index_name = os.getenv("AZURE_SEARCH_INDEX") or SEARCH_INDEX
        if not endpoint or not key or not index_name:
            raise RuntimeError("Azure AI Search client is not configured")
        search_client = SearchClient(
            endpoint=endpoint,
            index_name=index_name,
            credential=AzureKeyCredential(key),
        )
    return search_client


# ============================================================
# CREATE QUERY EMBEDDING
# ============================================================

def create_query_embedding(query):
    client = _get_embedding_client()
    deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT") or EMBEDDING_DEPLOYMENT
    response = retry_sync(
        lambda: client.embeddings.create(
            model=deployment,
            input=query,
        ),
        retries=2,
    )
    return response.data[0].embedding


# ============================================================
# HYBRID SEARCH
# ============================================================

def search_documents(query, department=None, top_k=5):
    """
    Perform hybrid search combining BM25 keyword search and vector search
    with RRF ranking and optional department filtering.
    """
    query_vector = create_query_embedding(query)

    vector_query = VectorizedQuery(
        vector=query_vector,
        k_nearest_neighbors=max(50, top_k * 5),
        fields="contentVector",
    )

    filter_expression = None
    if department:
        filter_expression = f"department eq '{department}'"

    candidate_limit = max(20, top_k * 3)
    client = _get_search_client()

    results = retry_sync(
        lambda: list(
            client.search(
                search_text=query,
                vector_queries=[vector_query],
                filter=filter_expression,
                top=candidate_limit,
                select=[
                    "content",
                    "department",
                    "document_name",
                    "document_type",
                    "section",
                    "page",
                    "source",
                ],
            )
        ),
        retries=2,
    )

    documents = []
    for result in results:
        documents.append({
            "content": result["content"],
            "department": result["department"],
            "document_name": result["document_name"],
            "document_type": result["document_type"],
            "section": result["section"],
            "page": result["page"],
            "source": result["source"],
            "score": result["@search.score"],
        })

    return documents[:top_k]
