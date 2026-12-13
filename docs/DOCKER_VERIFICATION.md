# Verified Docker handover (historical Qwen baseline)

Current active provider has since changed to Groq. See [Groq setup and actual quota-limited evidence](GROQ_SETUP.md). This document preserves the earlier Qwen Docker verification.

Verified on 2026-12-13 (Asia/Kolkata) against actual running Docker Desktop Linux
containers on Windows. This is implementation/test evidence for the university
project, not a final academic report. No images were pushed or paid services enabled.

## Architecture and addresses

Browser -> frontend nginx -> backend FastAPI -> six-agent LangGraph -> native
Windows Ollama -> existing Qwen. SQLite lives in the persistent named volume;
LangSmith receives model/node/tool traces over HTTPS.

| Component | Running name / endpoint |
|---|---|
| Frontend | `inventory-assistant-frontend-1`, `127.0.0.1:5175 -> 80` |
| Backend | `inventory-assistant-backend-1`, `127.0.0.1:8002 -> 8000` |
| Application | http://127.0.0.1:5175 |
| Same-origin API | http://127.0.0.1:5175/api/v1/health |
| Direct API | http://127.0.0.1:8002/api/v1/health |
| API documentation | http://127.0.0.1:8002/docs |
| Backend-to-Ollama | `http://host.docker.internal:11434` |
| Existing model | `qwen3:4b-instruct-2507-q4_K_M` |
| Persistent volume | `inventory-assistant_inventory-data` -> `/app/runtime` |

The native `.env` and native 5173/8000 startup remain usable. Compose selects strict
live Qwen and tracing and changes the endpoint only inside the backend container.
Ollama remains bound to Windows `127.0.0.1:11434`; no model download, firewall
opening, public binding or model container was needed. Only application containers
are included in Docker resource measurements. Native Ollama/GPU usage is separate.

## Commands (repository root, PowerShell)

```powershell
# Start / rebuild, waiting for both health checks:
docker compose up -d --build --wait --wait-timeout 120
# Show status:
docker compose ps
# Stop without removing containers or data:
docker compose stop
# Start stopped containers:
docker compose start --wait
# Remove application containers/network while retaining the database:
docker compose down
# Recreate from the same persistent data:
docker compose up -d --wait --wait-timeout 120
# Reload changed runtime env, recreating both containers:
docker compose up -d --force-recreate --wait --wait-timeout 120
# Verify HTTP features, actual live workflows and received LangSmith spans:
docker compose exec -T backend python -m scripts.verify_docker --live
# Resource snapshot:
docker stats --no-stream inventory-assistant-backend-1 inventory-assistant-frontend-1
# Browser tests against these running containers (not fallback/test servers):
cd frontend
npx playwright test --config playwright.docker.config.ts
```

Keep Docker Desktop and native Ollama running. Do not use `down -v` or delete the
volume. There is no pending configuration step on this verified machine. The full
[first-time data copy and troubleshooting instructions](DEPLOYMENT.md) include an
overwrite-refusing helper; do not rerun initial installation on the populated volume.

## Actual feature and regression results

| Check | Result |
|---|---|
| Frontend, nginx API proxy, direct API and Swagger | HTTP 200 |
| CORS for localhost/127.0.0.1 port 5175 | Allowed; unrelated origin rejected |
| Inventory CRUD | Create/read/update/audit/archive passed; explicit archive confirmation required |
| CSV import | Invalid headers rejected; preview creates no product; confirmation creates one product |
| Forecasts | Moving average, Holt-Winters and Random Forest all evaluated with real validation metrics |
| Restocking | Real numerical recommendation; missing approval confirmation rejected; explicit local approval passed |
| What-if | Demand adjustment calculated; inventory unchanged |
| Demo data | Original 60 products / 43,800 sales copied; repeated seed preserved existing records |
| Assistant | Actual live API conversation persisted; browser question also passed after recreation |
| Agent orchestration | Four distinct strict-live paths; all six roles; actual tools and shared forecast reuse |
| Linux backend regression | 49 passed in 26.42 s; two known constant-series statsmodels warnings |
| Python quality | Container Ruff check/format passed, 40 files |
| Frontend regression | Seven component tests passed (7.35 s), ESLint passed |
| Image compilation | Clean dependency installation and React/TypeScript/Vite build succeeded |
| Docker browser checks | Three passed: exam journey (56.1 s), status capture (4.3 s), post-recreation assistant (26.0 s) |
| Browser design | Light/dark views, persisted theme, mobile width and all eleven routes; zero page errors in exam journey |

Seven-day Wireless Mouse forecast: moving-average validation MAE 1.8571,
Holt-Winters MAE 1.8094, Random Forest MAE 1.9243. Selected Holt-Winters;
held-out test MAE 1.264. These are one synthetic example, not general accuracy.

The first Linux regression exposed inherited CORS settings (48 passed, one failed)
and missing Ruff configuration. Both were corrected and the final checks passed.
No provider, graph, business calculation or frontend design change was required.

## Actual live Qwen and LangSmith evidence

Strict live mode stayed live while queued/running/completed; no fallback events
occurred. Supervisor planning and next-agent choices are real Qwen calls. Each
specialist invokes its allowed tools through native model tool calling; numerical
calculations and final grounded reporting remain implemented tools.

| Objective | Actual execution path | Measured seconds | LLM calls |
|---|---|---:|---:|
| inventory | inventory -> insights | 19.4800 | 6 |
| forecast | data -> forecasting -> inventory -> insights | 25.8193 | 10 |
| purchasing | inventory -> forecasting -> restocking -> insights | 34.0338 | 10 |
| data | data -> insights | 13.4799 | 6 |

All six roles (including supervisor) were covered. Purchasing reused the same
forecast ID between forecasting and restocking and remained `awaiting_approval`.
The assistant inventory objective used the real queued HTTP chat endpoint. All
four remote trace trees were retrieved and correlated with their workflow IDs:
**32 actual ChatOllama LLM spans, zero LLM errors**, matching node/tool spans.
Exact IDs, plans, tools, timings and trace URLs are in
[docker_functional_verification.json](docker_functional_verification.json).

The additional post-recreation browser assistant took 25.486 seconds
and stayed live; see [its evidence](docker_assistant_browser_verification.json).
The earlier browser exam evidence labels the interval spanning its workflow plus
follow-up UI checks separately from total test time; it is not pure inference latency.

## Persistence, shutdown and secrets

- SQLite online backup copied the native DB without moving or overwriting it.
  Integrity and foreign-key checks passed; sorted record digests matched for all
  15 tables after installation, restart, down/up recreation and final stop/start.
- All original native table record digests still match the pre-Docker snapshot.
  Docker data is now an independent copy. Labelled verification products, imports,
  forecasts and local approved drafts were added only to Docker data.
- Alembic reports `0001 (head)`. Demo seeding is never automatic.
- Initial startup to healthy: **18.08 s**. Recreated services to healthy: **18.04 s**.
  After fixing shell signal forwarding, stop: **3.18 s**; start to healthy: **18.72 s**.
  Uvicorn is PID 1, graceful shutdown logs were verified, backend UID is 1000.
- Both containers are healthy. HTTP/database health does not substitute for live
  inference tests; those were verified separately above.
- `.env`, databases, logs and nested env files are excluded from image context.
  Keys are loaded at runtime into the backend only; no frontend keys, build args
  or configured secret values in image metadata/history were found.
- Post-start resource sample: backend **239.1 MiB / 0.29% CPU**, frontend
  **15.36 MiB / 0% CPU**. These are point-in-time measurements, not capacity bounds.
  The separate raw CLI screenshot sampled different moments and can differ.

Raw evidence: [runtime/persistence/resources](docker_runtime_verification.json),
[image/native-data checks](docker_security_verification.json),
[browser journey](docker_browser_verification.json).

## Actual screenshots

- [Light Docker overview](screenshots/docker-01-overview-light.png)
- [Three-model forecasting](screenshots/docker-02-forecast.png)
- [Live six-role workspace and executed tool timeline](screenshots/docker-03-live-agents.png)
- [Dark settings](screenshots/docker-04-settings-dark.png)
- [Mobile dark overview](screenshots/docker-05-mobile-dark.png)
- [Healthy containers and resource usage](screenshots/docker-06-running-containers.png)
- [Live assistant after recreation](screenshots/docker-07-assistant-live.png)

The container screenshot is Chromium displaying the actual, unedited Docker CLI
output captured from running services, not a Docker Desktop screenshot. All other
images are Playwright screenshots of the real Docker application.

## Readiness and limitations

Ready for a local university demonstration using this Windows machine, Docker
Desktop and native Ollama. No additional manual action is currently required.
Native and Docker SQLite copies do not synchronize. Model latency varies with
cold loading and hardware; avoid concurrent heavy model workloads during exams.
No test established production capacity or unrestricted internet readiness.

This remains a single-process local queue; unfinished jobs fail after restart
rather than resume. Application access uses the existing optional shared token,
not per-user authentication. SQLite and unauthenticated Ollama are kept local.
Public hosting, hosted PostgreSQL and Gemini project eligibility are unverified
optional work. Do not publish this stack publicly without deployment-specific
authentication, TLS, storage and private inference configuration. No Git push was
performed for this Docker task.
