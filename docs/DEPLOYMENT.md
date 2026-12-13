# Deployment

Native and Docker execution are verified. Render full-stack hosting and approved PostgreSQL data transfer are now verified: [live deployment handover](RENDER_DEPLOYMENT.md).

## Docker with Groq (optional native Windows Ollama)

Docker Desktop runs two Linux containers. The active backend calls Groq over
HTTPS using `openai/gpt-oss-20b`; no local Ollama, model download or GPU is needed.
Keep your Groq account on the free plan. Optional Ollama/Qwen remains supported.
See [Groq setup](GROQ_SETUP.md) for the quota-limited verification and cloud configuration.

```mermaid
flowchart LR
    Browser[Browser: localhost:5175] --> Nginx[Frontend nginx:80]
    Nginx -->|/api/v1| API[Backend FastAPI:8000]
    API --> Graph[Six-agent LangGraph]
    Graph -->|HTTPS| Groq[Groq / GPT-OSS 20B]
    Graph -.->|optional host.docker.internal:11434| Ollama[Windows Ollama]
    API --> Volume[(inventory-data / SQLite)]
    Graph -->|HTTPS / real model spans| LangSmith[US LangSmith]
```

Compose reads the ignored root `.env` at container creation, then overrides only
Docker-specific settings: strict live mode, 120-second model timeout, tracing,
database path and CORS. The selected provider/model come from root `.env`, with
Groq defaults. The private Windows host endpoint applies only if you explicitly
select Ollama. Native startup remains available with the same Groq settings.
API keys are not build arguments or image layers. Only the backend receives
runtime secrets; Docker administrators can inspect runtime environment, so do
not share full `docker inspect` or `docker compose config` output.

Published ports bind only to `127.0.0.1`; the native app can remain on 5173/8000.

| Service | Container | Windows port | Internal port |
|---|---|---|---|
| Frontend | inventory-assistant-frontend-1 | 5175 | 80 |
| Backend | inventory-assistant-backend-1 | 8002 | 8000 |
| Groq | external HTTPS service | none published | 443 outbound |
| Optional native Ollama | none | 11434, existing loopback listener | n/a |

The frontend uses relative `/api/v1` URLs and nginx forwards them to
`backend:8000` on the Compose network. CORS permits the two local frontend
origins. Both services have health checks and `unless-stopped` restart policies;
nginx waits for backend health. Health checks test HTTP/database availability;
they do not assert that inference or LangSmith works. Verify those separately.
Backend uses one Uvicorn process, runs Alembic before serving, and writes SQLite
and rotating logs under `/app/runtime` in the persistent named volume
`inventory-assistant_inventory-data`. Docker JSON logs also rotate.

### Start, stop and rebuild

Run these from the repository root with Docker Desktop running and GROQ_API_KEY configured:

```powershell
docker compose config --quiet
docker compose up -d --build --wait --wait-timeout 120
docker compose ps
# Stop containers, retaining them and the data volume:
docker compose stop
# Restart stopped containers:
docker compose start --wait
# Rebuild and apply code/environment changes:
docker compose up -d --build --wait --wait-timeout 120
# Remove application containers/network, retaining the data volume:
docker compose down
# Start again with the SAME database:
docker compose up -d --wait --wait-timeout 120
```

Do not use `down -v`, volume deletion, or seed resets. After changing `.env`, use
`up -d --force-recreate --wait` because `restart` does not reload container env.
Optional `DOCKER_FRONTEND_PORT` and `DOCKER_BACKEND_PORT` override the defaults;
Compose also adjusts CORS. These do not change native startup ports.

- Application: http://127.0.0.1:5175
- Same-origin API: http://127.0.0.1:5175/api/v1/health
- Direct backend: http://127.0.0.1:8002/api/v1/health
- Swagger: http://127.0.0.1:8002/docs (also `/docs` through nginx)

### Preserve or initialize data

This machine's existing native database was copied into the empty volume with
SQLite's online backup API, including committed WAL data. Every table's sorted
record digest was compared after installation. The original `inventory.db` stays
untouched; Docker and native databases subsequently evolve independently.

For a NEW empty Docker volume only, take a consistent snapshot and install it
before first startup (choose an unused snapshot destination):

```powershell
.\.venv\Scripts\python.exe -m scripts.docker_database snapshot inventory.db runtime/docker-bootstrap/inventory.db
docker compose build
docker compose run --rm --no-deps --volume "${PWD}/runtime/docker-bootstrap:/bootstrap:ro" backend python -m scripts.docker_database install /bootstrap/inventory.db /app/runtime/inventory.db
docker compose up -d --wait --wait-timeout 120
```

The helper refuses any existing destination. Never run the installation against
a populated volume. For an intentionally fresh demo instead, start normally and
confirm **Load demo dataset** in Data management. Seeding preserves existing
products and never runs automatically. Samples are included in the backend image.

### Verify and troubleshoot

```powershell
docker compose exec -T backend python -m alembic current
docker compose exec -T backend python -m scripts.verify_groq_smoke --confirm-live
docker compose cp backend:/app/runtime/groq_smoke_verification.json docs/groq_smoke_verification.json
docker stats --no-stream inventory-assistant-backend-1 inventory-assistant-frontend-1
docker compose logs --tail 50 backend frontend
cd frontend
npx playwright test --config playwright.docker.config.ts groq.spec.ts
```

The Groq verifier explicitly spends up to six requests on one focused read-only
inventory workflow and verifies received LangSmith model spans. Do not repeatedly
run it. The Groq browser check reads that persisted result and makes no inference
requests. The original full Docker live benchmark is blocked for Groq to preserve
quota; historical Qwen live browser tests require explicit opt-in. Ordinary offline
tests clear real credentials and retain numerical/CRUD/import/approval coverage.

Docker Desktop's `host.docker.internal` reaches the Windows host
([Docker networking](https://docs.docker.com/desktop/features/networking/networking-how-tos/)).
The actual container probe reached this machine's loopback-bound Ollama without
changing `OLLAMA_HOST` or firewall rules. Keep that binding; do not set
`0.0.0.0`, publish Ollama, or download the model again. If a different machine
cannot reach it, inspect Docker networking/firewall privately before changing
bindings. When Ollama is explicitly selected, a stopped native service causes live requests to fail explicitly. Groq does not depend on that native service. Neither provider silently falls back in strict live mode.

## Vercel frontend

Import this repository after you choose to push it. Set project Root Directory `frontend`, build `npm run build`, output `dist`. Set public `VITE_API_BASE_URL=https://YOUR-BACKEND/api/v1`. `frontend/vercel.json` preserves client-side routes. Rebuild after changing a VITE variable. No Groq/Gemini/LangSmith secrets belong on the frontend. See [Vercel Vite documentation](https://vercel.com/docs/frameworks/frontend/vite).

## Render full-stack service

The current deployment uses `render.yaml` and `Dockerfile.render` to build React
and serve it from FastAPI on one HTTPS origin. Select Docker runtime, repository
root context, `./Dockerfile.render`, Free plan and Singapore region. Docker's CMD
runs Alembic then one Uvicorn process on `$PORT`; no Python build/start override
is needed. The existing `inventory-assistant-db` PostgreSQL database is referenced
by name. Private keys and the app token are runtime backend variables only.

Current URL, access instructions, expiry and actual evidence are in
[RENDER_DEPLOYMENT.md](RENDER_DEPLOYMENT.md). A separate Vercel frontend remains
optional; the deployed same-origin site does not require it or cross-origin CORS.

Required production environment:

```dotenv
APP_ENV=production
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DATABASE
APP_ACCESS_TOKEN=<a-long-random-shared-demo-token>
CORS_ORIGINS=
# For an optional separate frontend, set its exact HTTPS origin instead.
LLM_PROVIDER=groq
GROQ_API_KEY=<server-only>
GROQ_MODEL=openai/gpt-oss-20b
GROQ_MAX_TOKENS=512
GROQ_MAX_CALLS_PER_WORKFLOW=12
GROQ_REQUEST_INTERVAL_SECONDS=10
AGENT_MODE=live
LANGSMITH_TRACING=false
LANGSMITH_PROJECT=inventory-assistant
```

Use a persistent hosted PostgreSQL service you choose; confirm service pricing yourself before enabling billing. Do not use SQLite on ephemeral hosting. Configure provider-required TLS (e.g. `?sslmode=require`) on PostgreSQL. Real PostgreSQL migrations, approved record transfer and authenticated public API access have now been verified on Render. Back up the database before upgrades; archived product history should be retained.

Optional US LangSmith: set LANGSMITH_API_KEY, LANGSMITH_TRACING=true, LANGSMITH_ENDPOINT=https://api.smith.langchain.com, plus workspace/agent settings when your account needs them. Traces can transmit query and inventory data. Use synthetic data unless you have made an appropriate data-sharing decision.

Set the shared APP_ACCESS_TOKEN through the frontend Settings panel (tab session storage). All non-health versioned API routes require it when configured; production startup refuses an empty token. CORS preflight is allowed. Production uses a basic 240-request/minute/IP, per-process limiter and bounded workflow admission. Terminate HTTPS at the host. This is academic shared-token protection, not identity management or per-user authorization; use a restricted audience and do not expose an unrestricted write-enabled public app. OpenAPI docs show schemas without business records; actual API calls remain protected.

Host sleep/restart interrupts queued jobs. On startup, unfinished runs are marked failed and must be resubmitted. There is no distributed durable worker or job-resume checkpoint. Local artifacts remain in the persistent database; rotating filesystem logs on ephemeral hosts can be lost. A production system should use durable workers, centralized audit logs, proper authentication, budgets/quotas and retention rules.

## Manual deployment acceptance

This rollout verified actual public hosting, access protection, preserved PostgreSQL
records, exports, all eleven browser pages and theme/mobile behavior. Numerical
CRUD/import/forecast/approval/scenario mutations were verified on the same Render
image under 512 MB / 0.1 CPU locally. Hosted inference and service-restart jobs
were deliberately not repeated; no extra Groq quota or production-capacity claim
is made. Existing live Groq/LangSmith proof is documented separately. For future
full acceptance tests, explicitly budget LLM calls, use an appropriate test dataset
and verify traces/persistence for the selected environment. Do not seed/reset the
already-populated live database.

Current selection: Groq in strict live mode. Current Groq verification is recorded in
[GROQ_SETUP.md](GROQ_SETUP.md); historical native/Docker Qwen verification is retained separately.
The historical Gemini project still rejects inference with HTTP 403 (free tier
unavailable). No billing was enabled; Gemini remains an optional provider.
See [Docker verification](DOCKER_VERIFICATION.md) for measured results and limits.

## Local Qwen demonstration

The verified native local setup uses Ollama on 127.0.0.1:11434 and the already installed qwen3:4b-instruct-2507-q4_K_M tag. Set LLM_PROVIDER=ollama, OLLAMA_MODEL to that exact tag, OLLAMA_NUM_CTX=8192, AGENT_MODE=live and LLM_TIMEOUT_SECONDS=120. No Gemini key is needed for this selection; leave existing cloud keys private and unchanged.

Ollama is an external inference service, not bundled into the backend image. A Docker container's 127.0.0.1 is the container itself. Container/remote hosting needs an explicitly configured reachable private Ollama endpoint; do not expose an unauthenticated Ollama service publicly. The container-to-Windows Ollama endpoint has been probed successfully; Docker workflow evidence is recorded separately. Remote hosted Ollama is unverified. Hosted Gemini remains selectable only with working project inference access. This historical local-provider verification enabled no billing; the later Groq Render deployment is documented above.
