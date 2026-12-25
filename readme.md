# Beacon — Enterprise AI Query Router

[![Beacon CI](https://github.com/vaibhavguptahere/Beacon-EnterpriseAIQueryRouter/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/vaibhavguptahere/Beacon-EnterpriseAIQueryRouter/actions/workflows/ci.yml)

**One conversational interface for HR, IT, and Finance knowledge.**

Beacon is an enterprise AI orchestration layer that routes employee natural-language queries across HR, IT, and Finance knowledge bases from a unified chat interface. It combines two-tier intent classification, structured query routing, hybrid Retrieval-Augmented Generation (RAG) via Azure AI Search and Azure OpenAI, and Supabase authentication and persistence.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Implemented Features](#2-implemented-features)
3. [Technology Stack](#3-technology-stack)
4. [System Architecture](#4-system-architecture)
5. [AI Orchestration Workflow](#5-ai-orchestration-workflow)
6. [Engineering Decisions and Trade-offs](#6-engineering-decisions-and-trade-offs)
7. [Authentication and API Security](#7-authentication-and-api-security)
8. [Error Handling and Reliability](#8-error-handling-and-reliability)
9. [Logging and Observability](#9-logging-and-observability)
10. [Testing and Coverage](#10-testing-and-coverage)
11. [Continuous Integration and Delivery](#11-continuous-integration-and-delivery)
12. [Docker and Docker Compose](#12-docker-and-docker-compose)
13. [API Documentation](#13-api-documentation)
14. [Project Structure](#14-project-structure)
15. [Local Development Setup](#15-local-development-setup)
16. [Live Demo and Screenshots](#16-live-demo-and-screenshots)
17. [Limitations and Future Enhancements](#17-limitations-and-future-enhancements)
18. [Contributors and Individual Contribution](#18-contributors-and-individual-contribution)

---

## 1. Project Overview

In medium-to-large organizations, operational policies and support procedures are typically fragmented across separate HR, IT, and Finance documents. Employees often do not know which department owns a question—especially for cross-cutting requests (for example, requesting a laptop while asking about work-from-home or travel reimbursement policies)—leading to misrouted tickets and manual policy searching.

Beacon addresses this by acting as an **enterprise AI orchestration layer**:
1. **Intent Classification & Routing:** Automatically classifies incoming queries into `HR`, `IT`, `FINANCE`, `multi_intent`, `clarification_required`, or `out_of_scope` using a fast local classifier with zero-shot and local LLM fallbacks.
2. **Domain-Scoped Retrieval-Augmented Generation:** Retrieves relevant policy chunks from the selected department in Azure AI Search and generates concise, context-grounded answers with source citations via Azure OpenAI.
3. **Authenticated Persistence & Hardening:** Secures API endpoints with Supabase JWT verification, rate limiting, structured logging, bounded retries, and automated CI checks.

---

## 2. Implemented Features

- **Enterprise Conversational Interface (`/assistant`):** Next.js chat UI with real-time loading indicator, expandable source citations (`NexusMessage`), chat session sidebar (`ChatSidebar`), and React `ErrorBoundary` protection.
- **Two-Tier Intent Classification (`backend/app/orchestration/classifier.py`):**
  - Fast multi-label classifier using `all-MiniLM-L6-v2` sentence embeddings and a pre-trained classifier (`backend/app/models/intent_classifier.pkl`).
  - Zero-shot fallback (`facebook/bart-large-mnli`) and local Ollama (`beacon-router`) structured JSON fallback when the local model is unavailable or queries require deeper reasoning.
- **Department-Specific Query Routing (`backend/app/orchestration/router.py`):** Routes single- and multi-intent results (`HR`, `IT`, `FINANCE`) while returning controlled responses for `clarification_required` and `out_of_scope` queries.
- **Hybrid Retrieval-Augmented Generation (`backend/app/rag/`):** Combines BM25 keyword search and vector search (`contentVector`) with RRF ranking in Azure AI Search (`search.py`), followed by grounded answer generation (`temperature=0.0`, `max_tokens=600`) and source deduplication in Azure OpenAI (`generator.py`).
- **Document Ingestion (`backend/ingestion/ingest.py`):** Parses departmental PDFs under `backend/data/` (`HR`, `IT`, `Finance`), detects section headings, chunks text semantically, generates Azure OpenAI embeddings, and uploads chunks to Azure AI Search.
- **Authentication & Persistence (`/auth`, Supabase):** Email/password sign-up and sign-in via Supabase Auth, automatic profile sync (`profiles`), and persistent `chats` and `messages` history with rename/delete support.
- **Security, Reliability & Observability:** Server-side Bearer JWT enforcement on session endpoints, fixed-window rate limiting, body-size limits, HTTP security headers, centralized FastAPI exception handlers, structured JSON logging with `X-Request-Id` and latency tracking, bounded retries/timeouts, `GET /api/health`, and PII-scrubbed Sentry monitoring.

---

## 3. Technology Stack

| Category | Technologies |
|---|---|
| **Frontend** | Next.js `15.3.4+` (App Router), React `19`, TypeScript `5.8`, Tailwind CSS v4, Framer Motion, GSAP, Three.js (`@react-three/fiber`, `@react-three/drei`), Radix UI, `lucide-react`, `@supabase/ssr`, `@supabase/supabase-js` |
| **Backend** | Python `3.13`, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `python-dotenv`, `pypdf` |
| **AI & Machine Learning** | Sentence Transformers (`all-MiniLM-L6-v2`), `scikit-learn`, `numpy`, Hugging Face `transformers` (`facebook/bart-large-mnli`), `torch`, `sentencepiece`, pre-trained `intent_classifier.pkl` |
| **Large Language Models** | Ollama (`beacon-router` local structured orchestration), Azure OpenAI (`gpt-4.1-mini` chat deployment & `text-embedding-3-small` embedding deployment) |
| **Retrieval & Generation** | Azure AI Search (`azure-search-documents`, hybrid BM25 + vector search), custom RAG pipeline (`backend/app/rag/`) |
| **Database & Authentication** | Supabase (PostgreSQL database + Supabase Auth JWT verification) |
| **Testing** | Pytest, `pytest-cov`, `pytest-asyncio`, `httpx`; Vitest `3.2`, `@testing-library/react`, `@testing-library/jest-dom`, `jsdom`, `@vitest/coverage-v8`; Playwright (`@playwright/test`) |
| **Security** | Bearer JWT validation (`supabase.auth.get_user`), fixed-window rate limiter, control-character sanitization, CORS allowlists, HTTP security headers, body-size guard |
| **DevOps & Monitoring** | Docker, Docker Compose, GitHub Actions CI, Sentry (`sentry-sdk`, `@sentry/nextjs`), Vercel (Frontend), Render (Backend) |

---

## 4. System Architecture

```mermaid
flowchart TD
    User["Employee Browser"] --> Frontend["Next.js Frontend (Vercel) - Auth, Assistant UI, ErrorBoundary"]
    Frontend -->|"REST + Bearer JWT"| Middleware["FastAPI Middleware - CORS, Security Headers, Body Limit, Request ID & Latency"]
    Middleware --> Routes["API Routes - /api/chat, /api/chat/sessions, /api/health"]

    Routes --> AuthCheck["Supabase Auth JWT Verification"]
    Routes --> RateLimit["In-Memory Rate Limiter"]
    Routes --> Classifier["Intent Classifier (classifier.py)"]

    Classifier -->|"Primary Path"| LocalModel["SentenceTransformer all-MiniLM-L6-v2 + intent_classifier.pkl"]
    Classifier -->|"Fallback if local model unavailable"| Bart["BART Zero-Shot (facebook/bart-large-mnli)"]
    Bart -->|"defer_to_llm / multi_intent"| Ollama["Local Ollama LLM (beacon-router)"]

    Classifier --> Router["Query Router (router.py)"]
    Router -->|"out_of_scope / ask_clarification"| Routes
    Router -->|"route_to_domains: HR / IT / FINANCE"| RAG["RAG Pipeline (pipeline.py)"]

    RAG --> Search["Azure AI Search (Hybrid BM25 + Vector)"]
    Search --> Generator["Azure OpenAI (Grounded Answer + Sources)"]
    Generator --> Routes

    Frontend <-->|"Auth & Chat Persistence"| Supabase[("Supabase PostgreSQL & Auth")]
    Routes -.->|"Error & Trace Events (PII-Scrubbed)"| Sentry["Sentry (Opt-in via DSN)"]
    Frontend -.->|"Client/Edge Errors (PII-Scrubbed)"| Sentry
```

---

## 5. AI Orchestration Workflow

1. **Query Submission:** The authenticated user submits a question in `/assistant`, which sends `POST /api/chat` with the Supabase `Bearer` access token and a `30s` `AbortController` timeout.
2. **Input Sanitization & Auth:** FastAPI strips non-printable control characters (`sanitize_query_text`), checks rate limits, and verifies the Bearer token via `supabase.auth.get_user(token)`.
3. **Sentence Embedding & Trained Classifier:** `classify_query` encodes the query with `all-MiniLM-L6-v2` and runs `predict_proba` on `intent_classifier.pkl` using a `0.25` multi-label threshold (`THRESHOLD = 0.25`).
   - Zero labels above threshold → `out_of_scope`.
   - One label → `single_intent`.
   - Multiple labels → `multi_intent`.
4. **Fallback Conditions:** If `_get_local_model()` fails to load the `.pkl` artifact, `classify_query` falls back to `classify_zero_shot` (`facebook/bart-large-mnli` with `HIGH_CONF_THRESHOLD = 0.55`, `GAP_THRESHOLD = 0.15`, `MULTI_INTENT_THRESHOLD = 0.35`, `OUT_OF_SCOPE_THRESHOLD = 0.80`). If BART returns `multi_intent` or `defer_to_llm`, `_classify_via_ollama` calls the local `beacon-router` model with a minimal JSON schema and canonical intent normalization.
5. **Department Selection & Routing:** `route_classification` converts the `RoutingResult` into `out_of_scope`, `ask_clarification`, or `route_to_domains`. For `route_to_domains`, `chat.py` selects `primary_domain = domains[0]` and invokes `rag.pipeline.ask(query, department=primary_domain)`.
6. **Retrieval & Grounded Generation:** `search_documents` embeds the query with Azure OpenAI, executes hybrid BM25 + vector search filtered by `department eq '<domain>'`, and returns the top `5` chunks. `generate_answer` formats those chunks into the `SYSTEM_PROMPT` (`temperature=0.0`, `max_tokens=600`), deduplicates `(document_name, page)` citations, and returns the answer and sources to the UI.

---

## 6. Engineering Decisions and Trade-offs

*Note: Where historical commit messages do not record explicit design discussions, the points below reflect technical rationale observed directly in the source code.*

- **FastAPI + Pydantic v2:** Provides async request handling, automatic OpenAPI schema generation (`/docs`), and strict model validation (`RoutingResult` `@model_validator`) to prevent malformed LLM or API payloads from propagating.
- **Hybrid Intent Classification (Local `.pkl` + BART + Ollama):** Running `all-MiniLM-L6-v2` + `intent_classifier.pkl` locally avoids external API latency and per-query token costs for known patterns, while keeping BART and Ollama (`beacon-router`) as fallbacks. *Trade-off:* loading PyTorch/Transformers/SentenceTransformers increases backend memory footprint and cold-start time.
- **Local LLM Orchestration with Ollama:** Keeps query-routing inference self-hosted without sending routing prompts to an external provider. *Trade-off:* requires a running Ollama instance with `beacon-router` when the fallback path is triggered.
- **Azure AI Search (Hybrid BM25 + Vector) & Azure OpenAI:** Combines exact keyword matching (useful for policy IDs like `BT-HR-001`) with semantic vector similarity and RRF ranking, while `temperature=0.0` in `generator.py` minimizes hallucination. *Trade-off:* introduces external cloud dependencies and network latency, mitigated via `30.0s` timeouts and bounded retries.
- **Supabase for Auth & Persistence:** Offloads user management, JWT issuance, and PostgreSQL chat/message storage from the FastAPI service. *Trade-off:* backend session endpoints depend on Supabase availability and external RLS configuration.

---

## 7. Authentication and API Security

- **JWT Authentication (`backend/app/core/security.py`):**
  - `POST /api/chat` validates the `Authorization: Bearer <token>` header via `supabase.auth.get_user(token)` and preserves the existing `{"success": false, "requires_login": true}` contract for unauthenticated callers.
  - `GET /api/chat/sessions` and `GET /api/chat/sessions/{session_id}` enforce `require_authenticated_user` (`401 Unauthorized`) and filter `chats` by the verified `user_id`.
- **Input Validation & Body Size Guard (`validation.py`, `main.py`):**
  - `ChatRequest` enforces `min_length=1`, `max_length=2000`.
  - `is_valid_session_id` restricts `session_id` to `^[a-zA-Z0-9_-]{1,128}$`.
  - `sanitize_query_text` strips ASCII control characters (`\x00-\x08`, `\x0b`, `\x0c`, `\x0e-\x1f`, `\x7f`).
  - HTTP middleware rejects `Content-Length > 65536` bytes with `413 Payload Too Large`.
- **API Rate Limiting (`rate_limit.py`):** Process-local fixed-window limiter on `POST /api/chat` (`30` requests per `60s` per user or client IP), returning `429 Too Many Requests` with `Retry-After`.
- **CORS & HTTP Security Headers (`main.py`, `frontend/next.config.ts`):**
  - CORS restricts `allow_origins` to `[settings.FRONTEND_URL]`, `allow_methods` to `["GET", "POST", "OPTIONS"]`, and `allow_headers` to `["Authorization", "Content-Type", "X-Request-Id"]`.
  - Both FastAPI and Next.js attach `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy: camera=(), microphone=(), geolocation=()`.
- **Environment Variable Hygiene:** `.gitignore` excludes `.env*` while keeping `backend/.env.example` and `frontend/.env.example` tracked with placeholders only.
- **Security Limitations:**
  - **Supabase Row-Level Security (RLS):** No SQL migration or RLS policy files are stored in this repository; RLS must be verified directly in the Supabase dashboard.
  - **Department-Level Document Access Control:** Retrieval filters by inferred query domain (`HR`, `IT`, `FINANCE`) rather than enforcing per-user departmental permissions.
  - **Prompt Injection:** Control characters are stripped, but Beacon does not claim complete protection against adversarial prompt injection.

---

## 8. Error Handling and Reliability

- **Centralized Exception Handling (`backend/app/core/exceptions.py`):** Registers global handlers for `HTTPException`, `RequestValidationError` (`422`), and unhandled `Exception` (`500`), returning sanitized JSON with `request_id` and never exposing stack traces to clients.
- **External Service Failure Handling (`resilience.py`, `rag/`, `llm_service.py`):**
  - **Azure OpenAI & Azure AI Search:** Clients are initialized lazily (preventing import-time crashes when keys are absent) with `timeout=30.0` and `retry_sync(..., retries=2)` exponential backoff on transient network/timeout/`429`/`5xx` errors. `generate_answer` raises cleanly on empty/malformed completion choices, and `chat.py` returns a safe fallback message without leaking credentials.
  - **Ollama:** `LLMService` wraps `AsyncClient.chat` in `retry_async(..., retries=1)` for transient `ConnectionError`/`TimeoutError`/`OSError` and validates non-empty responses.
  - **Supabase:** Auth failures return `requires_login: true` or `401`; session query errors are logged by exception type and return empty lists safely.
- **Frontend Error Handling (`ErrorBoundary.tsx`, `app/assistant/error.tsx`, `app/assistant/page.tsx`):** Wraps `/assistant` in a React `ErrorBoundary`, applies a `30s` `AbortController` timeout on `/api/chat`, checks `!res.ok`, and renders user-friendly fallback messages.

---

## 9. Logging and Observability

- **Structured JSON Logging (`backend/app/core/logging.py`):** `JsonFormatter` emits single-line JSON containing `timestamp`, `level`, `logger`, `request_id`, and redacted metadata (`password`, `token`, `secret`, `authorization`, `api_key`, `key`, `cookie`, `credential` are masked as `[REDACTED]`). Raw user queries and raw Ollama responses are not logged at `INFO` level.
- **Request Correlation & Latency (`backend/app/main.py`):** Middleware propagates or generates `X-Request-Id` (`request_id_ctx`) and records `X-Process-Time-Ms` on every response.
- **Health-Check Endpoint (`backend/app/api/routes/health.py`):** `GET /api/health` returns service status and configuration readiness (`configured` / `not_configured`) for `supabase`, `ollama`, `azure_search`, and `azure_openai`.
- **Sentry Monitoring (`backend/app/core/monitoring.py`, `frontend/lib/sentry.ts`, `frontend/sentry.*.config.ts`):** Opt-in when `SENTRY_DSN` / `NEXT_PUBLIC_SENTRY_DSN` is set (`send_default_pii=False`, `traces_sample_rate=0.1`). `before_send` / `beforeSend` hooks scrub `request.data`, `cookies`, `query_string`, `Authorization`/`Cookie`/`X-Api-Key` headers, and `user.email`/`ip_address`.

---

## 10. Testing and Coverage

All automated tests run against isolated synthetic data with mocked external services (Supabase, Azure AI Search, Azure OpenAI, Ollama).

### Test Suites
- **Backend (`backend/tests/`):**
  - `test_api_chat.py`: `/api/chat` auth, payload validation (`422`), `out_of_scope`, `clarification_required`, RAG routing + source formatting, RAG failure fallback, and `/api/chat/sessions*`.
  - `test_classifier_and_router.py`: `RoutingResult` schema invariants, `route_classification`, local model single/multi/OOS paths, BART zero-shot and Ollama fallbacks, malformed Ollama JSON handling.
  - `test_rag_and_resilience.py`: Azure Search department filtering & failures, Azure OpenAI empty chunks & source deduplication & timeouts, `rag.pipeline.ask`, `LLMService` errors.
  - `test_security.py`: Bearer JWT enforcement (`401`), invalid `session_id` (`400`), security headers, body size guard (`413`), rate limiting (`429`), and sanitization helpers.
  - `test_observability_and_resilience.py`: `GET /api/health`, JSON log redaction, sync/async retries, malformed OpenAI response handling, `500` exception sanitization, and Sentry event scrubbing.
- **Frontend (`frontend/tests/` & `frontend/e2e/`):**
  - `assistant.test.tsx` & `auth.test.tsx`: `NexusMessage` source expansion & login prompt, `AssistantPage` query submission & network/API errors, `AuthPage` login & error state.
  - `error-boundary.test.tsx` & `sentry.test.ts`: `ErrorBoundary` recovery and `scrubSentryEvent` PII scrubbing.
  - `e2e/beacon.spec.ts`: Playwright E2E workflows for `/auth` toggle & invalid login, `/assistant` `requires_login`, HR/IT/Finance/Out-of-Scope queries, and `500` error recovery.

### Verified Results

| Metric | Result |
|---|---|
| Backend test cases | **33** (`5` test files) |
| Backend tests passed | **33/33 passed** |
| Backend test coverage | **79%** statements (`779` stmts, `164` missed across `backend/app/`) |
| Frontend test cases | **8** (`4` test files) |
| Frontend tests passed | **8/8 passed** |
| Frontend test coverage | **68.8%** statements/lines (`505/734` across tested UI modules) |
| End-to-end tests | **4/4 passed** (Playwright, Chromium) |
| Production build | **Passed** (`next build`, `6/6` static pages) |

### Test Commands

```bash
# Backend unit & integration tests + coverage
cd backend
python -m pytest --cov=app --cov-report=term-missing

# Frontend unit & component tests + coverage
cd frontend
npm run test:coverage

# Frontend E2E tests (requires production build + Playwright Chromium)
npm run build
npm run test:e2e
```

---

## 11. Continuous Integration and Delivery

### Continuous Integration (`.github/workflows/ci.yml`)
Triggered on pushes and pull requests to `main`:
- **`backend-ci`:** Installs Python `3.13` dependencies + `ruff`, runs `ruff check app tests --select E9,F63,F7,F82`, runs `pytest --cov=app --cov-report=xml --cov-report=term-missing`, and uploads `beacon-backend-coverage`.
- **`frontend-ci`:** Installs Node `22` dependencies (`npm ci`), runs `npm run lint`, `npm run test:coverage` (uploads `beacon-frontend-coverage`), and verifies `npm run build` with placeholder `NEXT_PUBLIC_*` variables.
- **`docker-ci`:** Validates `docker compose -f docker-compose.yml config --quiet` and builds both `backend` and `frontend` Docker images.
- **`e2e-ci`:** Installs Playwright Chromium, builds Next.js, runs `npm run test:e2e`, and uploads `playwright-report/` on failure.

*(Note: No external dynamic coverage badge service is configured; coverage reports are stored as GitHub Actions artifacts.)*

### Hosting / Delivery
- **Frontend:** Deployed on **Vercel** (`frontend/`).
- **Backend:** Deployed on **Render** (`backend/`).
- Automated Continuous Deployment (CD) is handled by the hosting platforms rather than a separate GitHub Actions deploy workflow.

---

## 12. Docker and Docker Compose

Container definitions preserve the existing architecture and keep Azure and Supabase external:
- **`backend/Dockerfile`:** Python `3.13-slim`, non-root `appuser`, preserves `app/models/intent_classifier.pkl`, exposes port `8000`, and defines a `/api/health` `HEALTHCHECK`.
- **`frontend/Dockerfile`:** Multi-stage Node `22-alpine` build running as non-root `nextjs` on port `3000` with `HEALTHCHECK`.
- **`docker-compose.yml`:** Orchestrates `backend` (`8000:8000`), `frontend` (`3000:3000`, `depends_on: backend` healthy), `beacon-net` bridge network, optional `env_file`s (`required: false`), host-gateway mapping (`OLLAMA_BASE_URL=http://host.docker.internal:11434`), and an optional `ollama` service (`profiles: ["local-ollama"]`, persistent `ollama_data` volume).

```bash
# Start backend and frontend containers
docker compose up --build

# Start with optional local Ollama container
docker compose --profile local-ollama up --build

# Stop containers
docker compose down
```

---

## 13. API Documentation

Interactive Swagger/OpenAPI documentation is served by FastAPI at `http://127.0.0.1:8000/docs` when the backend is running.

| Method | Path | Purpose | Auth | Request Parameters / Body | Status Codes |
|---|---|---|---|---|---|
| `GET` | `/api/health` | Service & dependency configuration readiness | Public | None | `200` |
| `POST` | `/api/chat` | Classify, route, and answer employee query | `Authorization: Bearer <jwt>` (returns `requires_login: true` if absent/invalid) | JSON: `{"message": "How many annual leaves?", "session_id": "optional"}` (`1–2000` chars) | `200`, `413`, `422`, `429`, `500` |
| `GET` | `/api/chat/sessions` | List authenticated user's chat sessions | `Authorization: Bearer <jwt>` | None | `200`, `401` |
| `GET` | `/api/chat/sessions/{session_id}` | Fetch messages for a specific chat session | `Authorization: Bearer <jwt>` | Path: `session_id` (`^[a-zA-Z0-9_-]{1,128}$`) | `200`, `400`, `401` |

---

## 14. Project Structure

```text
Beacon-EnterpriseAIQueryRouter/
├── .github/workflows/
│   └── ci.yml                       # Backend, Frontend, Docker, and Playwright CI jobs
├── docker-compose.yml               # Local multi-container orchestration
├── readme.md                        # Project documentation
├── backend/
│   ├── app/
│   │   ├── api/routes/              # chat.py, health.py
│   │   ├── core/                    # config.py, security.py, rate_limit.py, validation.py,
│   │   │                            # logging.py, exceptions.py, resilience.py, monitoring.py
│   │   ├── db/database.py           # Supabase client initialization
│   │   ├── models/intent_classifier.pkl
│   │   ├── orchestration/           # classifier.py, router.py
│   │   ├── rag/                     # search.py, generator.py, pipeline.py
│   │   ├── schemas/routing.py       # Pydantic RoutingResult & Intent contracts
│   │   └── services/                # llm_service.py, zero_shot_classifier.py
│   ├── data/                        # Sample HR, IT, Finance policy PDFs
│   ├── ingestion/ingest.py          # PDF chunking, embedding, and Azure Search upload
│   ├── tests/                       # Pytest unit & integration tests
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── .env.example
│   ├── pytest.ini
│   └── requirements.txt
└── frontend/
    ├── app/
    │   ├── auth/page.tsx            # Supabase sign-in / sign-up UI
    │   ├── assistant/page.tsx       # Conversational chat interface
    │   ├── assistant/error.tsx      # Next.js route error boundary
    │   └── page.tsx                 # Landing page
    ├── components/
    │   ├── ErrorBoundary.tsx        # Reusable React Error Boundary
    │   ├── chat/                    # ChatSidebar.tsx, NexusMessage.tsx, types.ts
    │   ├── nexus/                   # Landing & 3D visual components
    │   └── ui/                      # Radix UI primitives
    ├── e2e/beacon.spec.ts           # Playwright E2E tests
    ├── lib/                         # sentry.ts, error-capture.ts, utils.ts
    ├── tests/                       # Vitest unit/component tests & setup.ts
    ├── utils/supabase/              # client.ts, server.ts, middleware.ts
    ├── Dockerfile
    ├── .dockerignore
    ├── .env.example
    ├── next.config.ts
    ├── playwright.config.ts
    └── vitest.config.ts
```

---

## 15. Local Development Setup

### 1. Clone the Repository

```bash
git clone https://github.com/vaibhavguptahere/Beacon-EnterpriseAIQueryRouter.git
cd Beacon-EnterpriseAIQueryRouter
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure `backend/.env` with your credentials (never commit real secrets):
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`
- `FRONTEND_URL` (default `http://localhost:3000`)
- `OLLAMA_BASE_URL` (default `http://localhost:11434`), `OLLAMA_MODEL` (default `beacon-router`)
- `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_KEY`, `AZURE_SEARCH_INDEX`
- `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`, `AZURE_OPENAI_CHAT_DEPLOYMENT`
- Optional: `RATE_LIMIT_MAX_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`, `MAX_REQUEST_BODY_BYTES`, `SENTRY_DSN`, `SENTRY_ENVIRONMENT`, `SENTRY_TRACES_SAMPLE_RATE`

Start the backend:

```bash
uvicorn app.main:app --reload
```

### 3. Frontend Setup

```bash
cd frontend
npm ci
cp .env.example .env.local
```

Configure `frontend/.env.local`:
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- `NEXT_PUBLIC_BACKEND_URL` (default `http://localhost:8000`)
- Optional: `NEXT_PUBLIC_SENTRY_DSN`

Start the frontend:

```bash
npm run dev
```

Open `http://localhost:3000`.

### 4. Ollama, Azure & Supabase Prerequisites
- **Ollama:** Install from [ollama.com](https://ollama.com/) and ensure the `beacon-router` model is available if the fallback path is used.
- **Azure:** Provision Azure AI Search (with indexed chunks from `backend/ingestion/ingest.py`) and Azure OpenAI embedding + chat deployments.
- **Supabase:** Provision `public.profiles`, `public.chats`, and `public.messages` tables with appropriate RLS policies.

---

## 16. Live Demo and Screenshots

- **Hosting:** The frontend is deployed on **Vercel** and the backend is deployed on **Render** (no live deployment URL or screenshot assets are committed in the repository).
- **Runtime Note:** Full end-to-end query answering requires the deployed/running FastAPI backend, Supabase project, Azure AI Search/OpenAI services, and Ollama (when the fallback classifier is invoked).

---

## 17. Limitations and Future Enhancements

### Current Limitations
- **Process-local rate limiting:** `rate_limit.py` stores counters in memory, so limits reset on restart and do not synchronize across multiple backend instances.
- **Supabase RLS not tracked in repo:** Database RLS policies for `profiles`, `chats`, and `messages` are configured in Supabase rather than SQL migration files in this repository.
- **Primary-domain RAG on multi-intent:** `POST /api/chat` currently executes RAG retrieval against `domains[0]` when multiple domains are detected.
- **No department-level RAG RBAC:** Retrieval filters by inferred query domain rather than enforcing user-to-department access permissions.
- **ESLint warnings:** `npm run lint` passes with `0` errors and `13` pre-existing unused-variable/hook-dependency warnings.

### Future Enhancements
- Parallel multi-domain RAG retrieval and response synthesis for `multi_intent` queries.
- Shared Redis-backed rate limiting for multi-worker/multi-instance backend deployments.
- User-to-department RBAC enforcement in document retrieval and versioned Supabase RLS SQL migrations.
- Prompt-injection evaluation benchmarks and guardrails.

---

## 18. Contributors and Individual Contribution

- **Team Attribution:** Developed as a team project at **Bennett University** (`Beacon — Enterprise AI Query Router`).
- **Engineering & DevOps Hardening (Vaibhav Gupta):** Implemented API security hardening (Bearer JWT enforcement on session endpoints, rate limiting, body-size guard, sanitization, CORS/security headers), centralized error handling, bounded retries/timeouts, structured JSON logging with request IDs, `/api/health`, React `ErrorBoundary`, Pytest (`33` tests), Vitest (`8` tests), Playwright E2E (`4` tests), Docker & Docker Compose configuration, GitHub Actions CI, PII-scrubbed Sentry monitoring, and technical documentation.
