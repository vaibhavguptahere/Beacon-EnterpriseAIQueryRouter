# Beacon — Enterprise AI Query Router

[![Beacon CI](https://github.com/vaibhavguptahere/Beacon-EnterpriseAIQueryRouter/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/vaibhavguptahere/Beacon-EnterpriseAIQueryRouter/actions/workflows/ci.yml)

**One conversational interface for HR, IT, and Finance knowledge.**

Beacon is an AI-powered enterprise assistant that routes employee natural-language queries across HR, IT, and Finance knowledge bases through a single chat interface. It combines **two-tier intent classification**, **domain-based query routing**, **hybrid Retrieval-Augmented Generation (RAG)** via Azure AI Search and Azure OpenAI, and **Supabase** authentication and chat persistence.

---

## Key Features

- **Unified AI Chat Interface:** Ask questions across HR, IT, and Finance from one Next.js conversational UI (`/assistant`).
- **Two-Tier Intent Classification:** Uses a local Sentence Transformer (`all-MiniLM-L6-v2`) + trained `intent_classifier.pkl` fast path, with BART zero-shot (`facebook/bart-large-mnli`) and local Ollama (`beacon-router`) fallbacks for ambiguous or multi-intent queries.
- **Domain-Based Routing & Grounded RAG:** Routes queries to HR, IT, or Finance, retrieves relevant chunks from Azure AI Search (hybrid keyword + vector search), and generates grounded answers with deduplicated source citations via Azure OpenAI.
- **Authentication & Persistence:** Supabase Auth (`/auth`) and PostgreSQL-backed `profiles`, `chats`, and `messages` tables.
- **Security, Resilience & Observability:** Bearer JWT enforcement, rate limiting, request size guards, HTTP security headers, structured JSON logging with `X-Request-Id` and latency tracking, bounded retries/timeouts, `GET /api/health`, React `ErrorBoundary`, and PII-scrubbed Sentry monitoring.
- **Containerization, Automated Testing & CI:** Dockerfiles, `docker-compose.yml`, Pytest (`33/33`), Vitest (`8/8`), Playwright E2E (`4/4`), and GitHub Actions CI (`ci.yml`).

---

## How Beacon Works

```text
                  USER
                    |
                    v
       Next.js Chat Interface (Vercel)
       (ErrorBoundary + Fetch Timeout)
                    |
                    v
         FastAPI Backend (Render)
   (Security Headers, Rate Limit, Request ID)
                    |
                    v
           Intent Classification
                    |
          +---------+----------+
          |                    |
          v                    v
    Fast Classifier    BART / Ollama Fallback
  (intent_classifier.pkl)  (beacon-router)
          |                    |
          +---------+----------+
                    |
                    v
              Query Router
                    |
          +---------+---------+
          |         |         |
          v         v         v
         HR         IT      Finance
          |         |         |
          +---------+---------+
                    |
                    v
            Azure AI Search
          (Hybrid Retrieval)
                    |
                    v
          Azure OpenAI Generation
          (Grounded Answer + Sources)
                    |
                    v
             Chat Interface
```

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS v4, Framer Motion, GSAP, Three.js (`@react-three/fiber`, `@react-three/drei`), Radix UI, Supabase SSR |
| **Backend** | Python 3.13, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings` |
| **AI & Retrieval** | Sentence Transformers (`all-MiniLM-L6-v2`), scikit-learn (`intent_classifier.pkl`), Transformers (`facebook/bart-large-mnli`), Ollama (`beacon-router`), Azure AI Search, Azure OpenAI |
| **Database & Auth** | Supabase (PostgreSQL + JWT Authentication) |
| **Monitoring & Testing** | Sentry (`sentry-sdk`, `@sentry/nextjs`), Pytest + `pytest-cov`, Vitest + React Testing Library, Playwright |
| **DevOps & Hosting** | Docker, Docker Compose, GitHub Actions CI, Vercel (Frontend), Render (Backend) |

---

## Security & Reliability Improvements

### API Security (`backend/app/core/`)
- **JWT Authentication Enforcement (`security.py`):** `GET /api/chat/sessions` and `GET /api/chat/sessions/{session_id}` enforce Bearer JWT verification via `require_authenticated_user` (`401` on missing/invalid tokens) and scope session queries to the authenticated `user_id`.
- **Rate Limiting (`rate_limit.py`):** In-memory fixed-window rate limiter on `POST /api/chat` (default `30` requests / `60s`, returning `429` with `Retry-After`).
- **Request Validation & Sanitization (`validation.py`, `main.py`):** Enforces `1–2000` character bounds on `ChatRequest`, `session_id` regex validation, control-character stripping (`sanitize_query_text`), and a `65536`-byte `Content-Length` body-size guard (`413 Payload Too Large`).
- **CORS & HTTP Security Headers (`main.py`, `frontend/next.config.ts`):** Restricts CORS to `FRONTEND_URL` with explicit methods (`GET`, `POST`, `OPTIONS`) and headers (`Authorization`, `Content-Type`, `X-Request-Id`), disables `X-Powered-By`, and attaches `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Permissions-Policy`.
- **Environment Variable Hygiene:** Added `backend/.env.example` and `frontend/.env.example` templates with placeholders only; `.gitignore` keeps `.env*` ignored while tracking `.env.example`.

### Error Handling, Resilience & Observability
- **Centralized Exception Handling (`exceptions.py`):** Global FastAPI handlers for `HTTPException`, `RequestValidationError`, and unhandled `Exception` return sanitized JSON responses with `request_id` (no stack traces exposed to clients).
- **Structured Logging (`logging.py`, `main.py`):** JSON logs include `timestamp`, `level`, `logger`, `request_id` (`X-Request-Id`), and `latency_ms` (`X-Process-Time-Ms`), redacting sensitive keys (`password`, `token`, `secret`, `authorization`, `api_key`, `cookie`, `credential`). Raw user queries and raw Ollama outputs are not logged at `INFO` level.
- **Bounded Retries & Timeouts (`resilience.py`, `rag/`, `llm_service.py`):** Lazy Azure client initialization with `30.0s` timeouts and bounded exponential-backoff retries (`retry_sync`, `retry_async`) on transient errors; guards against empty/malformed Azure OpenAI responses.
- **Health Check (`routes/health.py`):** `GET /api/health` reports service status and configuration readiness for Supabase, Ollama, Azure AI Search, and Azure OpenAI.
- **Frontend Resilience (`ErrorBoundary.tsx`, `app/assistant/error.tsx`, `app/assistant/page.tsx`):** Wraps the chat UI in a React `ErrorBoundary` and adds a `30s` `AbortController` timeout + safe `!res.ok` error handling.

---

## Testing Methodology & Verified Results

All automated tests run against **isolated synthetic test data** with mocked Supabase, Azure AI Search, Azure OpenAI, and Ollama services—no production credentials or confidential enterprise documents are used.

| Suite | Command | Result | Coverage |
|---|---|---|---|
| **Backend Unit & Integration** | `python -m pytest --cov=app --cov-report=term-missing` | **33/33 passed** (5 test files) | **79%** statements (`780` stmts, `164` missed across `backend/app/`) |
| **Frontend Unit & Component** | `npm run test:coverage` | **8/8 passed** (4 test files) | **68.8%** statements/lines (`505/734` across tested UI modules: `assistant/page.tsx`, `auth/page.tsx`, `NexusMessage.tsx`) |
| **Frontend E2E (Playwright)** | `npm run test:e2e` | **4/4 passed** (Chromium) | Covers `/auth` login error & toggle, `/assistant` `requires_login`, HR (with sources), IT, Finance, Out-of-Scope, loading & `500` error states |

---

## Docker & Docker Compose Setup

Container configurations are provided in `backend/Dockerfile`, `frontend/Dockerfile`, and `docker-compose.yml` (with `.dockerignore` files excluding `.env*`, caches, and test artifacts). Hosted Azure and Supabase services remain external.

```bash
# Ensure backend/.env and frontend/.env are populated from .env.example
docker compose up --build
```

- **Backend container (`beacon-backend`):** Python `3.13-slim` running as non-root `appuser` on port `8000` with `app/models/intent_classifier.pkl` preserved and `/api/health` `HEALTHCHECK`. Defaults `OLLAMA_BASE_URL` to `http://host.docker.internal:11434`.
- **Frontend container (`beacon-frontend`):** Multi-stage Node `22-alpine` build running as non-root `nextjs` user on port `3000`.
- **Optional local Ollama container:** Run `docker compose --profile local-ollama up` to start `ollama/ollama:latest` with a persistent `ollama_data` volume.

---

## Continuous Integration & Deployment

### GitHub Actions CI (`.github/workflows/ci.yml`)
Runs on pushes and pull requests to `main`:
1. **`backend-ci`:** Installs `backend/requirements.txt` + `ruff`, runs `ruff check app tests --select E9,F63,F7,F82`, executes `pytest --cov=app --cov-report=xml --cov-report=term-missing`, and uploads `beacon-backend-coverage`.
2. **`frontend-ci`:** Runs `npm ci`, `npm run lint`, `npm run test:coverage` (uploads `beacon-frontend-coverage`), and `npm run build` using synthetic `NEXT_PUBLIC_*` placeholders.
3. **`docker-ci`:** Validates `docker compose -f docker-compose.yml config --quiet` and builds both backend and frontend Docker images.
4. **`e2e-ci`:** Installs Playwright Chromium, builds Next.js, runs `npm run test:e2e`, and uploads `playwright-report/` on failure.

*(Note: Coverage reports are uploaded as GitHub Actions build artifacts; no external dynamic coverage badge service is configured.)*

### Hosting & Deployment
- **Frontend:** Deployed on **Vercel** (`frontend/`).
- **Backend:** Deployed on **Render** (`backend/`).

---

## Sentry Monitoring

Sentry integration is opt-in and activates only when `SENTRY_DSN` (backend) or `NEXT_PUBLIC_SENTRY_DSN` (frontend) is configured:
- **Backend (`backend/app/core/monitoring.py`):** `send_default_pii=False` with `scrub_sentry_event` redacting `request.data`, `cookies`, `query_string`, auth/cookie headers, `user.email`/`ip_address`, and sensitive `extra` keys.
- **Frontend (`frontend/lib/sentry.ts`, `sentry.{client,server,edge}.config.ts`):** `sendDefaultPii: false` with `scrubSentryEvent` applying equivalent scrubbing before transmission.

---

## Project Structure

```text
Beacon-EnterpriseAIQueryRouter/
├── .github/workflows/ci.yml
├── docker-compose.yml
├── backend/
│   ├── app/
│   │   ├── api/routes/         # chat.py, health.py
│   │   ├── core/               # config.py, security.py, rate_limit.py, validation.py,
│   │   │                       # logging.py, exceptions.py, resilience.py, monitoring.py
│   │   ├── db/database.py
│   │   ├── models/intent_classifier.pkl
│   │   ├── orchestration/      # classifier.py, router.py
│   │   ├── rag/                # search.py, generator.py, pipeline.py
│   │   ├── schemas/routing.py
│   │   └── services/           # llm_service.py, zero_shot_classifier.py
│   ├── data/                   # Sample HR, IT, Finance policy PDFs
│   ├── ingestion/ingest.py
│   ├── tests/                  # Pytest unit & integration suites
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── .env.example
│   ├── pytest.ini
│   └── requirements.txt
└── frontend/
    ├── app/                    # page.tsx, auth/page.tsx, assistant/page.tsx, assistant/error.tsx
    ├── components/             # ErrorBoundary.tsx, chat/, nexus/, ui/
    ├── e2e/beacon.spec.ts      # Playwright E2E tests
    ├── lib/                    # sentry.ts, error-capture.ts, utils.ts
    ├── tests/                  # Vitest component & flow tests
    ├── utils/supabase/         # client.ts, server.ts, middleware.ts
    ├── Dockerfile
    ├── .dockerignore
    ├── .env.example
    ├── next.config.ts
    ├── playwright.config.ts
    └── vitest.config.ts
```

---

## Local Development Setup

### 1. Backend Setup

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate | macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill in your SUPABASE_*, AZURE_*, and OLLAMA_* values in .env
uvicorn app.main:app --reload
```

### 2. Frontend Setup

```bash
cd frontend
npm ci
cp .env.example .env.local
# Fill in NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY, NEXT_PUBLIC_BACKEND_URL
npm run dev
```

Open `http://localhost:3000`.

### 3. Running Tests Locally

```bash
# Backend
cd backend
python -m pytest --cov=app --cov-report=term-missing

# Frontend unit tests & coverage
cd frontend
npm run test:coverage

# Frontend E2E tests (requires build + Chromium)
npm run build
npm run test:e2e
```

---

## Known Limitations

- **Process-local rate limiting:** `rate_limit.py` uses an in-memory dictionary, so limits reset on restart and are not shared across multiple backend instances.
- **Supabase RLS not defined in repo:** Row-Level Security policies for `profiles`, `chats`, and `messages` are managed in the Supabase dashboard and are not tracked as SQL migrations in this repository.
- **Multi-intent retrieval:** When a query maps to multiple domains, `POST /api/chat` currently executes RAG retrieval against the primary domain (`domains[0]`) rather than synthesizing parallel multi-domain RAG calls.
- **Department-level RAG access control:** Document retrieval filters by inferred query domain rather than enforcing user-to-department RBAC.
- **Frontend ESLint warnings:** `npm run lint` passes with `0` errors and `13` pre-existing unused-variable/hook-dependency warnings.

---

## Team

**Beacon — Enterprise AI Query Router**  
Developed as a team project at Bennett University.
