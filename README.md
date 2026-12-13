# Inventory Assistant

**Multi-Agent Intelligent Inventory & Demand Planning** - an Agentic AI ESE project.

React/TypeScript + FastAPI + SQLAlchemy + LangGraph + local Ollama/Qwen (Gemini retained), with optional LangSmith tracing. Eleven pages provide inventory operations, validated data imports, evaluated forecasts, purchasing drafts, agent execution evidence, chat, scenarios, reports and settings. Synthetic data is explicitly labelled. No final academic report is included.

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

## Local Qwen, Gemini and LangSmith

The approved live provider is your installed local Qwen model through Ollama. No cloud inference key or billing is required. Start Ollama and confirm `ollama list` contains the exact tag below. Edit only the ignored root `.env`; never paste keys into chat or frontend variables.

```dotenv
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:4b-instruct-2507-q4_K_M
OLLAMA_NUM_CTX=8192
AGENT_MODE=live
LLM_TIMEOUT_SECONDS=120
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=<your-local-key>
LANGSMITH_PROJECT=inventory-assistant
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
```

`AGENT_MODE=live` is strict: provider failures do not become deterministic fallback. Set `AGENT_MODE=fallback` explicitly for a deterministic exam backup; `auto` permits labelled recovery. Restart the backend after changing the environment.

Gemini remains selectable with `LLM_PROVIDER=gemini`, GEMINI_API_KEY and GEMINI_MODEL. The previously configured Gemini project still denies inference (403, no eligible free tier); local Qwen works independently of that restriction. No billing was enabled.

US LangSmith endpoint is preconfigured. If needed, set LANGSMITH_WORKSPACE_ID, and optional LANGSMITH_AGENT_ID / LANGSMITH_AGENT_ENVIRONMENT for named agent environments. Restart the backend after changing settings. Use **Settings -> Test connection** for one minimal request to the selected provider. Then run **Show low-stock products** and inspect your LangSmith project for **Inventory Assistant workflow**. Metadata includes `workflow_run_id` and `session_id`, correlated with the local Agent Control Center. Graph nodes, LangChain model calls and tools are instrumented through LangChain callbacks. Tracing can be used for fallback tool runs too; that does not make fallback a live AI run.

Traces may contain user queries, recent conversation messages and business/tool data. Use synthetic data for the exam. Tracing is opt-in and disabled by default. The app never returns API keys in configuration responses. LangSmith authentication and full graph/tool trace delivery were verified after local keys were configured. Gemini model discovery succeeded, but inference returned HTTP 403: the free tier is unavailable for this project. You selected labelled fallback mode; no billing was enabled. Real Gemini routing/tool selection remains unverified. Do not enable billing without deciding that separately.

The default Gemini model was checked against [Google's supported model capabilities](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite); it supports structured outputs and function calling. Model availability depends on your account. See [LangSmith's LangGraph tracing guide](https://docs.langchain.com/langsmith/trace-with-langgraph).

## How the six agents work

| Agent | Responsibility |
|---|---|
| Supervisor | Validated Gemini routing in live mode; conditional delegation and bounded completion |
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

## Verified Docker demonstration

Run `docker compose up -d --build --wait --wait-timeout 120` from the root with
Docker Desktop and native Ollama running. Open http://127.0.0.1:5175; API docs are
http://127.0.0.1:8002/docs. Stop with `docker compose down`; keep the data volume.
The existing native database was copied safely; Docker and native data are now
independent. Do not remove the volume or repeat the initial database installation.

Actual Docker tests passed: CRUD, CSV preview/confirmation, three forecast models,
approval, scenarios, assistant, six live agent roles and shared state. Four Qwen
objectives produced 32 received LangSmith LLM spans without errors or fallback.
All database tables survived restart and container recreation. Backend: 49 tests;
frontend: seven component tests and three Docker browser checks passed.
See [measured results and screenshots](docs/DOCKER_VERIFICATION.md).

## Deployment and limitations

Docker Compose runs the frontend on http://127.0.0.1:5175 and backend on http://127.0.0.1:8002, using native Windows Ollama through `host.docker.internal:11434`. Both images and container health are verified. SQLite uses a persistent named volume; the original native database is preserved separately. Run `docker compose up -d --build --wait --wait-timeout 120`; stop with `docker compose down` (retain the volume). See [deployment instructions](docs/DEPLOYMENT.md) for first-time database copying, architecture, live verification and troubleshooting. Native startup above remains available. No public deployment has been performed.

Use persistent PostgreSQL on hosting without a persistent disk. Production requires APP_ACCESS_TOKEN, exact CORS origins, HTTPS and a private demonstration audience. Set the frontend's public VITE_API_BASE_URL to the backend `/api/v1` URL; never put a Gemini/LangSmith key in a VITE variable. Enter the shared application access token under Settings when using a protected deployment. This academic shared-token access is not a multi-user authentication system.

The local queue has two threads and a four-run admission limit, is single-process, and does not resume interrupted jobs after restart; interrupted runs are marked failed. Do not run multiple workers. The local 4B model may select extra data/inventory context agents and can be slow during cold loads or resource contention. Four verified workflows took about 13-112 seconds on this machine; keep the 120-second per-request timeout and avoid simultaneous heavy workloads during the exam.

Broad agent forecasting/purchasing is deliberately limited to the five lowest-stock products and shows that scope; choose an explicit product for a focused run. API product/category forecasting has no five-product approximation. Recommendation snapshots can become stale after stock changes; review current stock before approving. See the project plan for unverified external criteria.

## Documentation

[Architecture](docs/ARCHITECTURE.md) -> [Agent design](docs/AGENT_DESIGN.md) -> [API](docs/API_REFERENCE.md) -> [Database](docs/DATABASE_SCHEMA.md) -> [Evidence](docs/EVIDENCE_INDEX.md) -> [Viva](docs/VIVA_GUIDE.md) -> [Exam practice](docs/EXAM_PRACTICE.md).

Development history: [PROJECT_PLAN.md](PROJECT_PLAN.md), [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md), [CHANGELOG.md](CHANGELOG.md). Local commits follow numbered activities; nothing is automatically pushed.


Earlier service verification: all six application roles were exercised through four explicitly labelled fallback graph paths. LangSmith received their root traces, node spans and tool calls; the purchasing path reused the preceding forecast and stopped for human approval. Reproduce with `python -m scripts.verify_workflows --trace` (creates analytical artifacts and pending local drafts). The verifier uses the supported selective LangSmith Runs API and records no credentials. See [service evidence](docs/service_verification.json) and [provider status](docs/provider_status.json).

Beginner guide: [Project walkthrough](docs/PROJECT_WALKTHROUGH.md), with all eleven pages, six agents and a source-level purchase-planning example. Current provider access investigation and options: [Live inference options](docs/LIVE_INFERENCE_OPTIONS.md).


Live local evidence: [ollama_live_verification.json](docs/ollama_live_verification.json) records four successful strict-live objectives covering all six roles, different paths, shared forecast reuse, 32 received Qwen LLM spans and zero LLM span errors. Run `python -m scripts.verify_workflows --trace` to repeat; this creates analytical artifacts and pending local drafts, never purchases or automatic approvals. Scoped diagnostics use `--case inventory` or `--case purchasing`. Historical Gemini/fallback evidence remains in the earlier files; it is not overwritten by local-model verification.
