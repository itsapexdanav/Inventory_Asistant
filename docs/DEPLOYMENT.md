# Deployment

Local execution is verified. No public deployment, hosted PostgreSQL connection, or Docker image build is claimed. Keep a local examination option.

## Docker

Ensure Docker Desktop's Linux engine is running. Root .env must exist. Then:

```powershell
docker compose config --quiet
docker compose up --build
```

Frontend http://127.0.0.1:5173; backend http://127.0.0.1:8000. The backend runs migrations before Uvicorn, the frontend waits for health, and nginx proxies `/api` and handles SPA routes. `inventory-data` is a named persistent volume mounted at `/app/runtime`, including the SQLite DB and rotating logs. Confirm **Load demo dataset** in the UI if the database is empty. Do not remove the volume to reset data without a backup and explicit intent.

Both published ports bind to 127.0.0.1. Root .env and runtime data are excluded from image build context. Backend runs as a non-root user. Container files are supplied but build/run are not verified: Docker CLI was installed, while `docker info` could not connect to the stopped Docker Desktop Linux engine. Compose configuration validation passed.

## Vercel frontend

Import this repository after you choose to push it. Set project Root Directory `frontend`, build `npm run build`, output `dist`. Set public `VITE_API_BASE_URL=https://YOUR-BACKEND/api/v1`. `frontend/vercel.json` preserves client-side routes. Rebuild after changing a VITE variable. No Gemini/LangSmith secrets belong on the frontend. See [Vercel Vite documentation](https://vercel.com/docs/frameworks/frontend/vite).

## Render backend

Configuration example is `render.yaml`; importing it is a separate user action. It does not provision a paid database. Configure Python runtime, build `pip install -r backend/requirements.txt`, start:

```sh
python -m alembic upgrade head && python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT
```

Health path `/api/v1/health`. Run a single process without multiple Uvicorn workers. See [Render FastAPI documentation](https://render.com/docs/deploy-fastapi).

Required production environment:

```dotenv
APP_ENV=production
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DATABASE
APP_ACCESS_TOKEN=<a-long-random-shared-demo-token>
CORS_ORIGINS=https://YOUR-FRONTEND.vercel.app
AGENT_MODE=auto
GEMINI_API_KEY=<server-only>
GEMINI_MODEL=gemini-3.5-flash-lite
LANGSMITH_TRACING=false
LANGSMITH_PROJECT=inventory-assistant
```

Use a persistent hosted PostgreSQL service you choose; confirm service pricing yourself before enabling billing. Do not use SQLite on ephemeral hosting. Configure provider-required TLS (e.g. `?sslmode=require`) on PostgreSQL. Migrations are dialect compatible by construction but a real PostgreSQL deployment has not been tested. Back up the database before upgrades; archived product history should be retained.

Optional US LangSmith: set LANGSMITH_API_KEY, LANGSMITH_TRACING=true, LANGSMITH_ENDPOINT=https://api.smith.langchain.com, plus workspace/agent settings when your account needs them. Traces can transmit query and inventory data. Use synthetic data unless you have made an appropriate data-sharing decision.

Set the shared APP_ACCESS_TOKEN through the frontend Settings panel (tab session storage). All non-health versioned API routes require it when configured; production startup refuses an empty token. CORS preflight is allowed. Production uses a basic 240-request/minute/IP, per-process limiter and bounded workflow admission. Terminate HTTPS at the host. This is academic shared-token protection, not identity management or per-user authorization; use a restricted audience and do not expose an unrestricted write-enabled public app. OpenAPI docs show schemas without business records; actual API calls remain protected.

Host sleep/restart interrupts queued jobs. On startup, unfinished runs are marked failed and must be resubmitted. There is no distributed durable worker or job-resume checkpoint. Local artifacts remain in the persistent database; rotating filesystem logs on ephemeral hosts can be lost. A production system should use durable workers, centralized audit logs, proper authentication, budgets/quotas and retention rules.

## Manual deployment acceptance

Verify health; authenticate frontend; load/confirm synthetic data only into an empty demo DB; generate a forecast; run a live graph; verify trace delivery in your selected LangSmith project; approve a local draft; restart the service and confirm records persist. Only after these steps can a public deployment be described as verified.

Service status after local credential configuration: US LangSmith authentication and received root/node/tool traces are verified. Gemini inference is blocked by HTTP 403 because this project has no eligible free tier. The user selected fallback; no billing was configured. To test live AI later, resolve project inference access yourself, set AGENT_MODE=live and restart the backend. Strict live mode fails clearly instead of substituting deterministic execution.


## Local Qwen demonstration

The verified native local setup uses Ollama on 127.0.0.1:11434 and the already installed qwen3:4b-instruct-2507-q4_K_M tag. Set LLM_PROVIDER=ollama, OLLAMA_MODEL to that exact tag, OLLAMA_NUM_CTX=8192, AGENT_MODE=live and LLM_TIMEOUT_SECONDS=120. No Gemini key is needed for this selection; leave existing cloud keys private and unchanged.

Ollama is an external inference service, not bundled into the backend image. A Docker container's 127.0.0.1 is the container itself. Container/remote hosting needs an explicitly configured reachable private Ollama endpoint; do not expose an unauthenticated Ollama service publicly. This container-to-Ollama/hosted setup is unverified. The verified exam option is the native local backend plus local model. Hosted Gemini remains selectable only with working project inference access. No additional hosting or billing has been provisioned.
