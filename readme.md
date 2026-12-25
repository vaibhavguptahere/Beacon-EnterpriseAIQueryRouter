# Beacon — Enterprise AI Orchestration Layer

[![Beacon CI](https://github.com/vaibhavguptahere/Beacon-EnterpriseAIQueryRouter/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/vaibhavguptahere/Beacon-EnterpriseAIQueryRouter/actions/workflows/ci.yml)
![Backend Coverage](https://img.shields.io/badge/backend%20coverage-79%25-brightgreen)
![Frontend Coverage](https://img.shields.io/badge/frontend%20coverage-68.8%25-yellow)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Sentry](https://img.shields.io/badge/Sentry-Observability-362D59?logo=sentry&logoColor=white)

**One conversational interface for HR, IT, and Finance knowledge.**

Beacon is an enterprise AI orchestration layer that classifies, routes, and answers employee natural-language queries across HR, IT, and Finance policy domains from a unified web interface. Rather than functioning as a generic single-prompt chatbot, Beacon combines local multi-label intent classification, zero-shot and local LLM fallbacks, deterministic query routing, hybrid Retrieval-Augmented Generation (RAG), Supabase authentication and persistence, and production-oriented API hardening.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Key Features](#2-key-features)
3. [Technology Stack](#3-technology-stack)
4. [System Architecture](#4-system-architecture)
5. [AI Orchestration Workflow](#5-ai-orchestration-workflow)
6. [Engineering Decisions and Technical Trade-offs](#6-engineering-decisions-and-technical-trade-offs)
7. [Authentication and API Security](#7-authentication-and-api-security)
8. [Error Handling and Reliability](#8-error-handling-and-reliability)
9. [Logging and Observability](#9-logging-and-observability)
10. [Automated Testing and Coverage](#10-automated-testing-and-coverage)
11. [Docker and Docker Compose](#11-docker-and-docker-compose)
12. [Continuous Integration and Deployment](#12-continuous-integration-and-deployment)
13. [API Documentation](#13-api-documentation)
14. [Project Structure](#14-project-structure)
15. [Local Installation and Development](#15-local-installation-and-development)
16. [Limitations and Future Enhancements](#16-limitations-and-future-enhancements)
17. [Contributors](#17-contributors)

---

## 1. Project Overview

In medium-to-large organizations, operational policies and support procedures are typically fragmented across separate HR, IT, and Finance documents. Employees often do not know which department owns a question—especially for cross-cutting requests (for example, requesting a laptop while asking about work-from-home or travel reimbursement policies)—leading to misrouted tickets and manual policy searching.

Beacon addresses this as an **enterprise AI orchestration platform**:

1. **Intent Classification and Routing:** Classifies incoming queries into `HR`, `IT`, `FINANCE`, `multi_intent`, `clarification_required`, or `out_of_scope` using a fast local embedding + classifier pipeline, with zero-shot BART and local Ollama fallbacks.
2. **Domain-Scoped Retrieval-Augmented Generation:** Filters Azure AI Search by the routed department and generates concise, context-grounded answers with document and page citations via Azure OpenAI.
3. **Hardened Full-Stack Delivery:** Enforces Supabase JWT authentication, input validation, rate limiting, structured logging, bounded retries, Sentry monitoring, Docker containerization, and automated CI checks.

---

## 2. Key Features

- **Enterprise Conversational Interface (`/assistant`):** Next.js App Router chat UI with loading states, expandable source citations (`NexusMessage`), session sidebar (`ChatSidebar`), and React `ErrorBoundary` protection.
- **Intent Classification and Domain-Based Routing:** Routes queries to `HR`, `IT`, or `FINANCE` knowledge bases via `backend/app/orchestration/classifier.py` and `backend/app/orchestration/router.py`.
- **Hybrid Classification and Fallback Mechanisms:** Primary `all-MiniLM-L6-v2` + pre-trained `intent_classifier.pkl` model, with automatic fallback to `facebook/bart-large-mnli` zero-shot classification and local Ollama (`beacon-router`) structured JSON orchestration.
- **Multi-Intent Query Handling:** Detects queries spanning multiple departments and preserves ordered domain routing.
- **Ambiguous Query Clarification:** Identifies underspecified queries (`clarification_required`) and prompts the user for clarification instead of guessing a department.
- **Out-of-Scope Query Detection:** Filters unrelated queries (`out_of_scope`) before invoking RAG or Azure OpenAI.
- **Retrieval-Augmented Generation & Hybrid Search:** Combines BM25 keyword search and `contentVector` semantic search in Azure AI Search (`backend/app/rag/search.py`).
- **Context-Grounded Answer Generation & Source References:** Generates low-temperature (`temperature=0.0`) answers in Azure OpenAI (`backend/app/rag/generator.py`) with deduplicated `(document_name, page)` citations.
- **Document Ingestion (`backend/ingestion/ingest.py`):** Parses departmental PDFs in `backend/data/`, detects headings, chunks text, embeds chunks with Azure OpenAI, and uploads them to Azure AI Search.
- **Authentication and Conversation Persistence (`/auth`, Supabase):** Email/password sign-up and sign-in via Supabase Auth, profile sync (`profiles`), and persistent `chats` and `messages` history.
- **API Security, Reliability, Testing & Monitoring:** Bearer JWT validation, fixed-window rate limiting, body-size limits, security headers, centralized exception handling, bounded retries, structured JSON logging, Pytest/Vitest/Playwright suites, and PII-scrubbed Sentry monitoring.

---

## 3. Technology Stack

| Category | Technologies |
|---|---|
| **Frontend** | Next.js `15.3.4+` (App Router), React `19`, TypeScript `5.8`, Tailwind CSS v4, Radix UI, Framer Motion, GSAP, Three.js (`@react-three/fiber`, `@react-three/drei`), `lucide-react`, `@supabase/ssr`, `@supabase/supabase-js` |
| **Backend** | Python `3.13`, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `python-dotenv`, `pypdf` |
| **AI and Machine Learning** | Sentence Transformers (`all-MiniLM-L6-v2`), `scikit-learn`, `numpy`, pre-trained `intent_classifier.pkl`, Hugging Face `transformers` (`facebook/bart-large-mnli`), `torch`, `sentencepiece`, Ollama (`beacon-router`) |
| **Retrieval and Generation** | Azure AI Search (`azure-search-documents`, hybrid BM25 + vector search), Azure OpenAI (`gpt-4.1-mini` chat & `text-embedding-3-small` embeddings), custom RAG pipeline (`backend/app/rag/`) |
| **Database and Authentication** | Supabase (PostgreSQL database + Supabase Auth JWT verification) |
| **Testing** | Pytest, `pytest-cov`, `pytest-asyncio`, `httpx`; Vitest `3.2`, `@testing-library/react`, `@testing-library/jest-dom`, `jsdom`, `@vitest/coverage-v8`; Playwright (`@playwright/test`) |
| **DevOps and Monitoring** | Docker, Docker Compose, GitHub Actions, Sentry (`sentry-sdk`, `@sentry/nextjs`) |
| **Deployment** | Vercel (Frontend), Render (Backend) |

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

    RAG --> Domains["HR / IT / Finance Knowledge Domains"]
    Domains --> Search["Azure AI Search (Hybrid BM25 + Vector)"]
    Search --> Generator["Azure OpenAI (Context-Grounded Answer + Sources)"]
    Generator --> Routes

    Frontend <-->|"Auth & Chat Persistence"| Supabase[("Supabase PostgreSQL & Auth")]
    Routes -.->|"Error & Trace Events (Scrubbed)"| Sentry["Sentry (Backend & Frontend)"]
    Frontend -.->|"Client & Edge Errors (Scrubbed)"| Sentry
```

---

## 5. AI Orchestration Workflow

1. **User Query Submission:** The user submits a query from `/assistant`. The frontend sends `POST /api/chat` with the Supabase `Bearer` access token and a `30s` `AbortController` timeout.
2. **Input Sanitization and Auth:** FastAPI strips non-printable control characters (`sanitize_query_text`), enforces rate limits, and verifies the Bearer token via `supabase.auth.get_user(token)`.
3. **Sentence Embedding & Trained Classifier:** `classify_query` encodes the query with `all-MiniLM-L6-v2` and runs `predict_proba` on `intent_classifier.pkl` using a `0.25` multi-label threshold (`THRESHOLD = 0.25`).
   - `0` labels above threshold → `out_of_scope`.
   - `1` label → `single_intent`.
   - `>1` labels → `multi_intent`.
4. **Fallback Mechanisms:** If `_get_local_model()` cannot load the `.pkl` artifact, `classify_query` falls back to `classify_zero_shot` (`facebook/bart-large-mnli` with `HIGH_CONF_THRESHOLD = 0.55`, `GAP_THRESHOLD = 0.15`, `MULTI_INTENT_THRESHOLD = 0.35`, `OUT_OF_SCOPE_THRESHOLD = 0.80`). When BART returns `multi_intent` or `defer_to_llm`, `_classify_via_ollama` invokes the local `beacon-router` model with structured JSON output and canonical intent normalization.
5. **Routing & Clarification/Out-of-Scope Decisions:** `route_classification` maps the validated `RoutingResult` into `out_of_scope`, `ask_clarification`, or `route_to_domains`. For `route_to_domains`, `chat.py` selects `primary_domain = domains[0]` and calls `rag.pipeline.ask(query, department=primary_domain)`.
6. **Department-Specific Retrieval & Grounded Generation:** `search_documents` embeds the query via Azure OpenAI, executes hybrid BM25 + vector search filtered by `department eq '<domain>'`, and returns up to `5` chunks. `generate_answer` runs Azure OpenAI (`temperature=0.0`, `max_tokens=600`), deduplicates `(document_name, page)` citations, and returns the answer and source list to the frontend.

---

## 6. Engineering Decisions and Technical Trade-offs

*Where historical design notes are not recorded in the repository, the points below reflect technical rationale observed directly in the codebase.*

- **FastAPI for Asynchronous Backend APIs:** Supports async Ollama/HTTP orchestration, automatic OpenAPI documentation (`/docs`), and clean middleware composition. *Trade-off:* requires explicit handling for sync SDK calls (Azure clients).
- **Pydantic v2 for Request/Response Validation:** Enforces strict runtime contracts (`ChatRequest`, `RoutingResult` `@model_validator`) so malformed LLM JSON or oversized inputs fail fast. *Trade-off:* schema strictness requires careful normalization of fallback outputs.
- **Hybrid Intent Classification vs. Pure LLM Routing:** Using `all-MiniLM-L6-v2` + `intent_classifier.pkl` as the primary path avoids external LLM latency and per-query token costs on standard queries. *Trade-off:* loading PyTorch, `transformers`, and `sentence-transformers` increases backend memory usage and cold-start time.
- **Ollama for Local LLM Orchestration:** Keeps routing fallback inference self-hosted without sending routing prompts to an external API. *Trade-off:* requires a reachable Ollama service with `beacon-router` when fallback is triggered.
- **Classification Fallbacks (BART + Ollama):** Provides resilience when the local `.pkl` model is unavailable or a query is ambiguous. *Trade-off:* multi-tier fallback adds configuration and runtime complexity.
- **Azure AI Search & Azure OpenAI:** Combines exact keyword matching (e.g., policy codes like `BT-HR-001`) with semantic vector search and deterministic (`temperature=0.0`) grounded generation. *Trade-off:* introduces external cloud dependencies, mitigated by `30s` timeouts and bounded retries.
- **Supabase for Auth & Persistence:** Offloads user management, JWT issuance, and PostgreSQL chat persistence. *Trade-off:* session endpoints depend on Supabase availability and external Row-Level Security (RLS) configuration.
- **Docker, Automated Testing, CI & Sentry:** Containerization standardizes Python/Node runtimes; Pytest, Vitest, and Playwright verify regressions against mocked services; GitHub Actions automates checks on every push/PR; and Sentry captures production exceptions with PII scrubbing.

---

## 7. Authentication and API Security

- **JWT Authentication & Protected Endpoints (`backend/app/core/security.py`):**
  - `POST /api/chat` validates `Authorization: Bearer <token>` via `supabase.auth.get_user(token)` and returns `{"success": false, "requires_login": true}` when missing or invalid.
  - `GET /api/chat/sessions` and `GET /api/chat/sessions/{session_id}` enforce `require_authenticated_user` (`401 Unauthorized`) and filter `chats` by the verified `user_id`.
- **Input Validation & Sanitization (`validation.py`):** `ChatRequest` enforces `min_length=1`, `max_length=2000`; `is_valid_session_id` enforces `^[a-zA-Z0-9_-]{1,128}$`; `sanitize_query_text` strips non-printable ASCII control characters.
- **Request Size Restrictions & Rate Limiting (`main.py`, `rate_limit.py`):** Middleware rejects `Content-Length > 65536` bytes with `413 Payload Too Large`. `POST /api/chat` enforces a process-local fixed-window limit (`30` requests / `60s` per user or client IP), returning `429 Too Many Requests` with `Retry-After`.
- **CORS & HTTP Security Headers (`main.py`, `frontend/next.config.ts`):** CORS restricts origins to `[settings.FRONTEND_URL]`, methods to `["GET", "POST", "OPTIONS"]`, and headers to `["Authorization", "Content-Type", "X-Request-Id"]`. Both services set `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy: camera=(), microphone=(), geolocation=()`.
- **Environment Variable Hygiene:** `.gitignore` excludes `.env*` files while tracking `backend/.env.example` and `frontend/.env.example` with placeholders only.
- **Security Limitations:**
  - **Supabase RLS:** Policy SQL definitions are managed in Supabase rather than tracked in this repository.
  - **Department-Level Access Control:** Retrieval filters by inferred query domain (`HR`, `IT`, `FINANCE`) rather than per-user departmental RBAC.
  - **Prompt Injection:** Control characters are stripped, but Beacon does not claim complete protection against adversarial prompt injection.

---

## 8. Error Handling and Reliability

- **Centralized FastAPI Exception Handling (`backend/app/core/exceptions.py`):** Global handlers for `HTTPException`, `RequestValidationError` (`422`), and unhandled `Exception` (`500`) return consistent JSON responses with `request_id` and no internal stack traces.
- **External Service Failure Handling (`resilience.py`, `rag/`, `llm_service.py`):**
  - **Azure OpenAI & Azure AI Search:** Clients are initialized lazily with `timeout=30.0` and `retry_sync(..., retries=2)` exponential backoff on transient network, timeout, `429`, and `5xx` errors. `generate_answer` handles empty/malformed completion choices safely, and `chat.py` returns a controlled fallback message on RAG failure.
  - **Empty Retrieval Handling:** When Azure AI Search returns no chunks, `generate_answer` returns a clear no-information message without calling the chat completion model.
  - **Ollama:** `LLMService` wraps `AsyncClient.chat` in `retry_async(..., retries=1)` on transient `ConnectionError`/`TimeoutError`/`OSError` and rejects empty responses.
  - **Supabase:** Auth failures return `requires_login: true` or `401`; session query failures are logged by exception type and degrade safely.
- **Frontend Loading & Error States (`ErrorBoundary.tsx`, `app/assistant/error.tsx`, `app/assistant/page.tsx`):** Wraps `/assistant` in a React `ErrorBoundary`, applies a `30s` `AbortController` timeout on `/api/chat`, checks `!res.ok`, and renders recoverable error states.

---

## 9. Logging and Observability

- **Structured JSON Logging (`backend/app/core/logging.py`):** `JsonFormatter` outputs single-line JSON with `timestamp`, `level`, `logger`, `request_id`, and redacted metadata (`password`, `token`, `secret`, `authorization`, `api_key`, `key`, `cookie`, `credential` → `[REDACTED]`). Raw user queries and raw Ollama responses are not logged at `INFO` level.
- **Request Correlation & Latency (`backend/app/main.py`):** Middleware propagates or generates `X-Request-Id` and attaches `X-Process-Time-Ms` to every HTTP response.
- **Health-Check Endpoint (`backend/app/api/routes/health.py`):** `GET /api/health` reports service status and configuration readiness (`configured` / `not_configured`) for `supabase`, `ollama`, `azure_search`, and `azure_openai`.
- **Sentry Monitoring & Scrubbing (`backend/app/core/monitoring.py`, `frontend/lib/sentry.ts`, `frontend/instrumentation-client.ts`, `frontend/sentry.*.config.ts`):**
  - Opt-in when `SENTRY_DSN` / `NEXT_PUBLIC_SENTRY_DSN` is configured (`tracesSampleRate: 0.1`, strict `data_collection` / `dataCollection` flags disabling default PII, cookies, headers, query params, and request bodies).
  - `scrub_sentry_event` / `scrubSentryEvent` hooks redact `request.data`, `cookies`, `query_string`, `Authorization`/`Cookie`/`X-Api-Key` headers, `user.email`, `user.ip_address`, and sensitive `extra` keys before events leave the application.

---

## 10. Automated Testing and Coverage

All automated tests run against isolated synthetic data with mocked external services (Supabase, Azure AI Search, Azure OpenAI, Ollama). Code coverage measures exercised code paths in the tested modules and is distinct from AI model classification accuracy.

### Backend Testing

| Metric | Result |
|---|---:|
| Testing Framework | Pytest |
| Backend Test Cases | 33 |
| Tests Passed | 33 |
| Tests Failed | 0 |
| Statement Coverage | 79% |
| Statements Covered | 615/779 |
| Recorded Test Execution Time | 16.16 seconds |

### Backend Test Suite Breakdown

| Test Suite | Passing Tests |
|---|---:|
| API Chat | 8/8 |
| Classifier and Router | 5/5 |
| Observability and Resilience | 7/7 |
| RAG and Resilience | 6/6 |
| Security | 7/7 |

### Frontend Testing

| Metric | Result |
|---|---:|
| Testing Framework | Vitest |
| Statement Coverage | 68.8% |
| Branch Coverage | 63.15% |
| Function Coverage | 41.66% |
| Line Coverage | 68.8% |

### End-to-End Testing

| Metric | Result |
|---|---:|
| Testing Framework | Playwright |
| Browser | Chromium |
| Test Cases | 4 |
| Tests Passed | 4 |
| Tests Failed | 0 |
| Flaky Tests | 0 |
| Skipped Tests | 0 |
| Recorded Execution Time | 8.5 seconds |

**Playwright E2E Scenarios (`frontend/e2e/beacon.spec.ts`):**
- Invalid credentials and authentication mode switching on `/auth`.
- Unauthenticated assistant request handling (`requires_login` prompt).
- HR, IT, Finance, and out-of-scope query workflows with source citation verification.
- Loading states and recovery from backend HTTP `500` errors.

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

## 11. Docker and Docker Compose

Containerization standardizes Python and Node.js runtimes while keeping Azure and Supabase external:

- **`backend/Dockerfile`:** Python `3.13-slim`, runs as non-root `appuser`, preserves `app/models/intent_classifier.pkl`, exposes port `8000`, and defines a `/api/health` `HEALTHCHECK`.
- **`frontend/Dockerfile`:** Multi-stage Node `22-alpine` build running as non-root `nextjs` on port `3000` with `HEALTHCHECK`.
- **`docker-compose.yml`:** Configures `backend` (`8000:8000`), `frontend` (`3000:3000`, `depends_on: backend` healthy), `beacon-net` bridge network, optional `env_file`s (`required: false`), host-gateway Ollama connectivity (`OLLAMA_BASE_URL=http://host.docker.internal:11434`), and an optional `ollama` service (`profiles: ["local-ollama"]`, `ollama_data` volume).

```mermaid
flowchart LR
    subgraph Compose["Docker Compose (beacon-net)"]
        FE["frontend (Next.js :3000, non-root nextjs)"] -->|"depends_on: healthy"| BE["backend (FastAPI :8000, non-root appuser)"]
        BE -.->|"Optional profile: local-ollama"| OllamaContainer["ollama (:11434, ollama_data volume)"]
    end

    BE -->|"host.docker.internal:11434"| HostOllama["Host Ollama (beacon-router)"]
    BE -->|"HTTPS"| Azure["Azure AI Search & Azure OpenAI"]
    BE -->|"HTTPS"| Supabase["Supabase Auth & PostgreSQL"]
    FE -->|"HTTPS"| Supabase
```

```bash
# Build and start containers in detached mode
docker compose up --build -d

# Check container status and health checks
docker compose ps

# Follow container logs
docker compose logs -f

# Stop containers without removing them
docker compose stop

# Stop and remove containers and network
docker compose down
```

---

## 12. Continuous Integration and Deployment

### GitHub Actions CI (`.github/workflows/ci.yml`)
Triggered on pushes and pull requests to `main`:
- **`backend-ci`:** Installs Python `3.13` dependencies + `ruff`, runs `ruff check app tests --select E9,F63,F7,F82`, runs `pytest --cov=app --cov-report=xml --cov-report=term-missing`, and uploads `beacon-backend-coverage`.
- **`frontend-ci`:** Installs Node `22` dependencies (`npm ci`), runs `npm run lint`, runs `npm run test:coverage` (uploads `beacon-frontend-coverage`), and verifies `npm run build` with placeholder `NEXT_PUBLIC_*` variables.
- **`docker-ci`:** Validates `docker compose -f docker-compose.yml config --quiet` and builds both `backend` and `frontend` Docker images.
- **`e2e-ci`:** Installs Playwright Chromium, builds Next.js, runs `npm run test:e2e`, and uploads `playwright-report/` on failure.

### Deployment Infrastructure
- **Frontend Hosting:** Vercel (`frontend/`).
- **Backend Hosting:** Render (`backend/`).
- **External Services:** Azure OpenAI, Azure AI Search, Supabase (Auth + PostgreSQL), Ollama (`beacon-router` where fallback is used), and Sentry (`beacon-frontend` and `beacon-backend`).
- **CI vs. CD:** GitHub Actions performs Continuous Integration (linting, unit/integration/E2E tests, coverage artifacts, Docker validation, and production build checks). Hosting deployments on Vercel and Render are triggered automatically by platform Git integrations rather than a CI-gated deploy job in GitHub Actions.

```mermaid
flowchart LR
    Push["Push / PR to main"] --> CI["GitHub Actions CI (.github/workflows/ci.yml)"]
    subgraph CIJobs["Automated CI Checks"]
        B["backend-ci: Ruff + Pytest + Coverage"]
        F["frontend-ci: ESLint + Vitest + Next Build"]
        D["docker-ci: Compose Config + Image Builds"]
        E["e2e-ci: Playwright Chromium"]
    end
    CI --> CIJobs

    Push -->|"Platform Auto-Deploy"| Vercel["Vercel (Next.js Frontend)"]
    Push -->|"Platform Auto-Deploy"| Render["Render (FastAPI Backend)"]
    Vercel --> Sentry["Sentry Monitoring"]
    Render --> Sentry
    Render --> Cloud["Azure AI Search / Azure OpenAI / Supabase / Ollama"]
```

---

## 13. API Documentation

Interactive Swagger/OpenAPI documentation is served by FastAPI at `http://127.0.0.1:8000/docs` when the backend is running.

All requests pass through CORS, HTTP security headers, `64 KB` body-size enforcement, and `X-Request-Id` / `X-Process-Time-Ms` middleware. Unhandled errors are sanitized by centralized exception handlers.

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
├── docker-compose.yml               # Multi-container local orchestration
├── README.md                        # Project documentation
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
│   ├── data/                        # Departmental HR, IT, Finance policy PDFs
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
    ├── instrumentation-client.ts    # Next.js client Sentry initialization
    ├── instrumentation.ts           # Next.js server/edge Sentry loader
    ├── next.config.ts
    ├── playwright.config.ts
    ├── sentry.server.config.ts
    ├── sentry.edge.config.ts
    └── vitest.config.ts
```

---

## 15. Local Installation and Development

### 1. Clone the Repository

```bash
git clone https://github.com/vaibhavguptahere/Beacon-EnterpriseAIQueryRouter.git
cd Beacon-EnterpriseAIQueryRouter
```

### 2. Configure Environment Variables

Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env.local` (never commit real secrets):

- **Backend (`backend/.env`):** `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `FRONTEND_URL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_KEY`, `AZURE_SEARCH_INDEX`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`, `AZURE_OPENAI_CHAT_DEPLOYMENT`, `RATE_LIMIT_MAX_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`, `MAX_REQUEST_BODY_BYTES`, `SENTRY_DSN`, `SENTRY_ENVIRONMENT`, `SENTRY_TRACES_SAMPLE_RATE`.
- **Frontend (`frontend/.env.local`):** `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_BACKEND_URL`, `NEXT_PUBLIC_SENTRY_DSN`.

### 3. Quick Start with Docker Compose (Recommended)

```bash
docker compose up --build -d
```

Open `http://localhost:3000` for the frontend and `http://127.0.0.1:8000/docs` for the FastAPI Swagger UI.

### 4. Manual Local Startup

**Backend:**

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

*Requires `backend/app/models/intent_classifier.pkl` (present in repo), configured Supabase (`profiles`, `chats`, `messages` tables), Azure AI Search index populated via `backend/ingestion/ingest.py`, Azure OpenAI deployments, and local Ollama (`beacon-router`) when the fallback path is triggered.*

**Frontend:**

```bash
cd frontend
npm ci
npm run dev
```

---

## 16. Limitations and Future Enhancements

### Current Limitations
- **Local Inference & Hardware:** Loading `all-MiniLM-L6-v2` and `facebook/bart-large-mnli` increases backend memory usage; the Ollama fallback (`beacon-router`) requires local/host GPU or CPU resources.
- **External Service Dependencies:** Query answering and session persistence require active Supabase, Azure AI Search, and Azure OpenAI services.
- **Multi-Intent RAG Scope:** `POST /api/chat` currently executes RAG retrieval against `domains[0]` when multiple domains are detected.
- **Process-Local Rate Limiting:** `rate_limit.py` stores counters in memory, so limits reset on restart and do not synchronize across multiple backend instances.
- **Deployment & Repo Gaps:** Supabase RLS policies are configured in Supabase rather than versioned SQL migrations in this repo; Vercel/Render deployments run on platform auto-deploy rather than a CI-gated deploy step.
- **Coverage Gaps:** Remaining uncovered lines in `backend/app/` (`21%`) and `frontend/` (`31.2%`) are primarily around live external client initialization, 3D visual components, and secondary UI helpers.

### Future Enhancements
- Parallel multi-domain RAG retrieval and response synthesis for `multi_intent` queries.
- Shared Redis-backed rate limiting for multi-worker/multi-instance backend deployments.
- User-to-department RBAC enforcement in document retrieval and versioned Supabase RLS SQL migrations.
- CI-gated production deployment workflows and prompt-injection evaluation benchmarks.

---

## 17. Contributors

Beacon was built as a collaborative project hosted under [vaibhavguptahere/Beacon-EnterpriseAIQueryRouter](https://github.com/vaibhavguptahere/Beacon-EnterpriseAIQueryRouter).

Individual software engineering hardening contributions documented in this repository include:
- **Backend & Frontend Testing:** Pytest unit/integration suites, Vitest component/utility tests, and Playwright E2E workflows with mocked external services.
- **Security & Reliability Hardening:** Bearer JWT enforcement, input sanitization, rate limiting, body-size limits, security headers, centralized exception handling, and bounded retries.
- **Observability, Containerization & CI/CD:** Structured JSON logging, `/api/health`, PII-scrubbed Sentry integration, Docker/Docker Compose setup, GitHub Actions CI workflows, and technical documentation.
