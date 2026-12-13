# Inventory Assistant

**Multi-Agent Intelligent Inventory & Demand Planning** - an Agentic AI ESE project.

React/TypeScript + FastAPI + SQLAlchemy + LangGraph + Groq (optional Ollama/Qwen and Gemini retained), with optional LangSmith tracing. Eleven pages provide inventory operations, validated data imports, evaluated forecasts, purchasing drafts, agent execution evidence, chat, scenarios, reports and settings. Synthetic data is explicitly labelled. No final academic report is included.

![Actual local application](docs/screenshots/01-overview-light.png)

## Quick start (Windows PowerShell)

Run from the repository root. Python 3.11/3.12, Node 22.12+ or 24, npm and Git are required. Development was verified with Python 3.11.9 / Node 24.15.0.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
# Only if .env does not already exist; never overwrite your configured secrets.
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_database
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

- Frontend: http://127.0.0.1:5173
- Backend health: http://127.0.0.1:8000/api/v1/health
- Interactive API documentation: http://127.0.0.1:8000/docs
- OpenAPI schema: http://127.0.0.1:8000/openapi.json

The Python environment file and SQLite URL resolve relative to the repository root. When launching Python modules from elsewhere, set the repository on PYTHONPATH; importing modules still requires Python to locate `backend`. The convenience `scripts/start.ps1` switches to the correct directory.

Linux/macOS equivalents use `.venv/bin/python`, `.venv/bin/ruff`, and forward slashes. `python -m scripts.generate_dataset` regenerates the committed fixed-seed samples; the seeder preserves existing products. Alternatively, confirm **Load demo dataset** in Data management. The seed contains 60 products, six categories, four suppliers and 43,800 daily sales records ending 2026-12-11. Seed data is synthetic observed sales, not true unconstrained demand.

## Groq free-tier LLM and LangSmith

The active provider is Groq using `openai/gpt-oss-20b`. No local Ollama service or
GPU is needed. This is an open-weight model hosted by Groq; an OpenAI API key is
not required. Keep your Groq account on its free plan. Put credentials only in
the ignored root `.env` or the deployment backend environment:

```dotenv
LLM_PROVIDER=groq
GROQ_API_KEY=<your-private-Groq-key>
GROQ_MODEL=openai/gpt-oss-20b
GROQ_MAX_TOKENS=512
GROQ_MAX_CALLS_PER_WORKFLOW=12
GROQ_REQUEST_INTERVAL_SECONDS=10
AGENT_MODE=live
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=<your-private-LangSmith-key>
LANGSMITH_PROJECT=inventory-assistant
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
```

Strict live mode fails visibly on missing credentials, quota, provider or validation
errors; it never silently substitutes fallback. Groq has zero SDK retries or route
repair calls, a shared per-process pacing limiter and a per-workflow request cap.
Limits apply across your Groq organization; use one active backend for inference
when conserving quota. No application limiter guarantees the remaining account
quota or modifies billing. **Test connection** consumes one inference request.

Most tests use offline doubles. The opt-in small live verifier is
`python -m scripts.verify_groq_smoke --confirm-live`: one stock workflow, at most
six requests, with actual LangSmith span checks. Avoid repeatedly running live
benchmarks. See [Groq setup and deployment](docs/GROQ_SETUP.md) for evidence,
free-tier limits, deployment configuration and explicit fallback options.

LangSmith remains optional; traces can contain queries and inventory/tool data.
Never expose keys in frontend variables, logs or screenshots. Restart native
backend after env changes; recreate Docker services to reload container env.
Optional Qwen: `LLM_PROVIDER=ollama` with the existing model and native endpoint;
Docker overrides that endpoint to `host.docker.internal:11434`. Optional Gemini
requires eligible project access; the previous project denied free-tier inference.
Explicit `AGENT_MODE=fallback` retains the deterministic examination backup.

## How the six agents work

| Agent | Responsibility |
|---|---|
| Supervisor | Validated selected-provider routing in live mode; conditional delegation and bounded completion |
| Data Processing | Database completeness, date gaps and upload validation summaries |
| Inventory Analysis | Actual stock, value, coverage, movement and risks |
| Demand Forecasting | Invoke numerical forecast evaluation and model selection |
| Restocking and Optimization | Calculate purchase drafts or what-if simulations |
| Insights and Reporting | Select a grounded report tool to summarize referenced results |

Live specialists select real allowlisted LangChain tools. Local Qwen first generates a specialist plan in one model call, then chooses each eligible next agent in subsequent calls. Planning is separated from dependency-limited next-step decisions; it is not a deterministic routing template. Structured state is shared through LangGraph; the supervisor inspects prior results on each visit. The LLM does not calculate forecasts, write inventory, execute code/SQL or approve drafts. Explanations are deliberately generated by a deterministic report tool from numerical outputs, even in live mode; the model controls delegation and tool selection, not report arithmetic.

In `AGENT_MODE=auto`, missing keys or provider failures switch visibly to fallback. `AGENT_MODE=fallback` never invokes Gemini. `AGENT_MODE=live` is strict: missing access, provider errors or invalid model actions fail the run clearly and never substitute fallback. Fallback uses documented keyword routing and the same numerical tools, with no claim of live model reasoning. Purchase plans pause at a persisted application approval gate (`awaiting_approval`); explicit human decisions save local approved/rejected drafts. There is no supplier communication or external purchasing.

## Forecasting and purchasing

Moving average is the baseline. Holt-Winters evaluates additive weekly seasonality and trend. Random Forest uses lag 1/7/14, lagged rolling features and calendar features; future steps recursively consume predictions. Model selection uses chronological validation MAE, then RMSE. A separate test block is evaluated when history permits. All eligible models are evaluated; no fabricated accuracy or uncertainty intervals are shown.

Missing dates are not filled with zero. Forecasting uses the latest contiguous complete daily segment and reports exclusions. Category forecasts require a complete daily observation from every active member. Forecasts start after the latest observed sales date, not automatically today.

`ROP = expected daily sales -> lead time + fixed safety units`.
`Target = daily sales -> (lead time + review period) + safety units`.
`Order = max(0, ceil(target) -> inventory position)`.
Incoming stock/backorders are assumed zero. The protection period counts lead time once. Stockout dates and coverage use mean forecasted daily sales and an explicit data reference date. Scenarios change no inventory and create no purchasing draft.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check backend scripts
.\.venv\Scripts\ruff.exe format --check backend scripts
cd frontend
npm test
npm run lint
npm run build
npx playwright install chromium
npm run e2e
```

The browser test creates a unique ignored SQLite database, disables live services, starts backend port 8001 and frontend port 5174, then exercises the real application. Screenshots under `docs/screenshots/` are from that run. See [test evidence](docs/TESTING.md) for actual results and remaining manual checks.

## Verified Docker demonstration (Qwen evidence before Groq migration)

Run `docker compose up -d --build --wait --wait-timeout 120` from the root with
Docker Desktop and native Ollama running. Open http://127.0.0.1:5175; API docs are
http://127.0.0.1:8002/docs. Stop with `docker compose down`; keep the data volume.
The existing native database was copied safely; Docker and native data are now
independent. Do not remove the volume or repeat the initial database installation.

Actual Docker tests passed: CRUD, CSV preview/confirmation, three forecast models,
approval, scenarios, assistant, six live agent roles and shared state. Four historical Qwen
objectives produced 32 received LangSmith LLM spans without errors or fallback.
Current Groq evidence and quota-limited testing are recorded in [Groq setup](docs/GROQ_SETUP.md).
All database tables survived restart and container recreation. Backend: 49 tests;
frontend: seven component tests and three Docker browser checks passed.
See [measured results and screenshots](docs/DOCKER_VERIFICATION.md).

## Render deployment

**Live application: https://inventory-assistant-e55b.onrender.com**. The demonstration is open to everyone; no sign-in or access token is required. See [Render deployment instructions](docs/RENDER_DEPLOYMENT.md) for verified public/browser checks, data preservation and the **12 January 2027** free PostgreSQL expiry. Groq/LangSmith are configured; no additional hosted LLM calls were spent during deployment checks.

## Deployment and limitations

Docker Compose runs the frontend on http://127.0.0.1:5175 and backend on http://127.0.0.1:8002, using the selected Groq provider (optional Windows Ollama uses `host.docker.internal:11434`). Both images and container health are verified. SQLite uses a persistent named volume; the original native database is preserved separately. Run `docker compose up -d --build --wait --wait-timeout 120`; stop with `docker compose down` (retain the volume). See [deployment instructions](docs/DEPLOYMENT.md) for first-time database copying, architecture, live verification and troubleshooting. Native startup above remains available. Render publication is now verified; see the current Render handover.

Use persistent PostgreSQL on hosting without a persistent disk. The deployed demo is intentionally public, including inventory edits and AI workflows. Use HTTPS and exact CORS origins when hosting a separate frontend. Set the frontend's public VITE_API_BASE_URL to the backend `/api/v1` URL; never put a Gemini/LangSmith key in a VITE variable. API rate/size limits, bounded workflow admission, Groq pacing/budgets and explicit purchase approval remain. Provider API keys stay backend-only.

The local queue has two threads and a four-run admission limit, is single-process, and does not resume interrupted jobs after restart; interrupted runs are marked failed. Do not run multiple workers. The local 4B model may select extra data/inventory context agents and can be slow during cold loads or resource contention. Four verified workflows took about 13-112 seconds on this machine; keep the 120-second per-request timeout and avoid simultaneous heavy workloads during the exam.

Broad agent forecasting/purchasing is deliberately limited to the five lowest-stock products and shows that scope; choose an explicit product for a focused run. API product/category forecasting has no five-product approximation. Recommendation snapshots can become stale after stock changes; review current stock before approving. See the project plan for unverified external criteria.

## Documentation

[Architecture](docs/ARCHITECTURE.md) -> [Agent design](docs/AGENT_DESIGN.md) -> [API](docs/API_REFERENCE.md) -> [Database](docs/DATABASE_SCHEMA.md) -> [Evidence](docs/EVIDENCE_INDEX.md) -> [Viva](docs/VIVA_GUIDE.md) -> [Exam practice](docs/EXAM_PRACTICE.md).

Development history: [PROJECT_PLAN.md](PROJECT_PLAN.md), [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md), [CHANGELOG.md](CHANGELOG.md). Local commits follow numbered activities; nothing is automatically pushed.


Earlier service verification: all six application roles were exercised through four explicitly labelled fallback graph paths. LangSmith received their root traces, node spans and tool calls; the purchasing path reused the preceding forecast and stopped for human approval. Reproduce with `python -m scripts.verify_workflows --trace` (creates analytical artifacts and pending local drafts). The verifier uses the supported selective LangSmith Runs API and records no credentials. See [service evidence](docs/service_verification.json) and [provider status](docs/provider_status.json).

Beginner guide: [Project walkthrough](docs/PROJECT_WALKTHROUGH.md), with all eleven pages, six agents and a source-level purchase-planning example. Current provider access investigation and options: [Live inference options](docs/LIVE_INFERENCE_OPTIONS.md).


Live local evidence: [ollama_live_verification.json](docs/ollama_live_verification.json) records four successful strict-live objectives covering all six roles, different paths, shared forecast reuse, 32 received Qwen LLM spans and zero LLM span errors. Run `python -m scripts.verify_workflows --trace` to repeat; this creates analytical artifacts and pending local drafts, never purchases or automatic approvals. Scoped diagnostics use `--case inventory` or `--case purchasing`. Historical Gemini/fallback evidence remains in the earlier files; it is not overwritten by local-model verification.
