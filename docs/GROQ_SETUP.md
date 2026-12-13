# Groq setup and deployment

The active provider is **Groq**, using `openai/gpt-oss-20b`. It is hosted by Groq;
an OpenAI API key, Windows Ollama and a local GPU are not required. Existing
Qwen/Gemini integrations remain optional alternatives. All six LangGraph roles,
business tools, shared state, human approval, frontend pages and fallback remain.

## Private configuration

Keep the Groq account on its free plan. The exposed chat key was not embedded in
source; the user confirmed a replacement was added privately. Never paste keys in
chat, frontend code, screenshots or `VITE_*` variables. Configure the root ignored
`.env` locally, or environment variables on the deployed backend:

```dotenv
LLM_PROVIDER=groq
GROQ_API_KEY=<your-backend-only-Groq-key>
GROQ_MODEL=openai/gpt-oss-20b
GROQ_MAX_TOKENS=512
GROQ_MAX_CALLS_PER_WORKFLOW=12
GROQ_REQUEST_INTERVAL_SECONDS=10
AGENT_MODE=live
LLM_TIMEOUT_SECONDS=120
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=<your-backend-only-LangSmith-key>
LANGSMITH_PROJECT=inventory-assistant
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
```

Restart the native backend after env changes. For Docker, recreate containers;
`restart` alone does not reload their environment. Root `.env` is loaded only into
the backend at runtime and excluded from image build context. No billing or paid
plan configuration was enabled. The app cannot guarantee account eligibility or
remaining organization quota; check Groq Console rather than assuming access.

## Free-tier controls

| Control | Default behavior |
|---|---|
| Groq SDK retries | Zero |
| Additional LLM route-repair requests | Zero |
| Pacing | One request per 10 seconds, shared within one backend process |
| Output budget | At most 512 completion tokens per request, including internal model reasoning tokens |
| Workflow request budget | At most 12 requests; blocked before dispatch beyond the cap |
| Returned reasoning | Excluded from responses/traces |
| Completed plan | Close validated state without another finish-only inference |
| Quota/provider/validation failure in live mode | Fail clearly; no silent fallback or automatic provider switch |
| Connection button | One real inference request each click |

The supervisor still calls the model to plan and choose each next specialist;
the final completed-plan check is a state invariant, not fallback reasoning.
Specialists use native model tool calls and empty argument schemas with
`additionalProperties: false`. Product and horizon are already bound by the
server; unsupported arguments are rejected rather than removed. Numerical
forecasting and purchasing calculations stay in backend tools.

Groq limits are per organization, vary by model/account, and include both request
and token limits. Process-local pacing does not coordinate multiple deployments
or other applications using the same organization. Use one active backend for
inference when conserving quota. Prefer focused objectives and avoid repeated
connection tests or broad benchmarks. See [Groq rate-limit documentation](https://console.groq.com/docs/rate-limits)
and your account's Limits page for exact current allowances.

GPT-OSS 20B currently supports tool use and native JSON schema on Groq; model
availability can change. See [model capabilities](https://console.groq.com/docs/model/openai/gpt-oss-20b),
[structured output](https://console.groq.com/docs/structured-outputs) and
[reasoning controls](https://console.groq.com/docs/reasoning).

## Start the existing application

Docker (preserves the existing named data volume):

```powershell
docker compose up -d --build --wait --wait-timeout 120
docker compose ps
# Stop and retain data:
docker compose down
```

- Docker application: http://127.0.0.1:5175
- Docker API documentation: http://127.0.0.1:8002/docs
- Native application: http://127.0.0.1:5173
- Native API documentation: http://127.0.0.1:8000/docs

Native startup is unchanged: run `scripts/start.ps1` in one terminal and
`cd frontend; npm run dev` in another. Docker and native SQLite copies remain
independent. Do not remove the volume or repeat the initial database installation.

## Deployment preparation

The Render template now uses `LLM_PROVIDER=groq`, the selected model, conservative
quota settings and strict live mode. Add GROQ_API_KEY privately in the backend
hosting dashboard; local `.env` does not upload automatically. Keep LangSmith
keys/project in backend environment variables if tracing is desired.

For a Vercel frontend, use root `frontend`, build `npm run build`, output `dist`,
and public `VITE_API_BASE_URL=https://YOUR-BACKEND/api/v1`. Set backend CORS_ORIGINS
to the exact frontend origin. The current Render demonstration is intentionally public and requires no access
token. LLM keys remain backend-only; public requests consume the shared quota.

The Render full-stack Docker deployment now uses the approved free exam PostgreSQL database; see [actual hosted handover](RENDER_DEPLOYMENT.md). Additional deployments require a persistent
DATABASE_URL. Preserve existing records with a backup/migration plan. Do not use
SQLite on ephemeral hosting; select a persistent database/service whose plan you
have checked. No database, paid disk, billing account, public deployment or GitHub
push has been provisioned by this migration. See [deployment details](DEPLOYMENT.md).

## Actual verification (2026-12-13)

Most checks consumed no Groq quota: **54 Linux backend tests passed in 10.99 s**,
eight frontend component tests passed, Ruff/ESLint passed, TypeScript/Vite production
build passed, and both Docker images built and became healthy. Native backend
was restarted with Groq selected. The initial full image build took 105.67 s;
subsequent source-only rebuild reused dependency layers.

Live test quota was capped at **six total requests**, including a failed first
attempt. The first attempt used two requests: supervisor routing succeeded but
the specialist added an unsupported horizon argument. Validation correctly stopped
the run with zero fallback events. The schema/prompt correction was verified
offline before the remaining four requests were used.

The corrected run completed **inventory -> insights** in **40.8342 seconds**
including conservative request pacing. It made four real Groq calls: initial
supervisor routing, inventory tool selection, next-specialist routing and insights
tool selection. The completion guard used no extra inference. Actual tools:
`get_low_stock_products`, `build_business_report`. LangSmith received four
ChatGroq LLM spans, matching graph/tool spans, zero LLM errors and zero fallback.

Total usage across both attempts: **4,891 input tokens + 309 output tokens =
5,200 tokens**, as reported by the SDK. No more inference tests were made.
This is a limited focused proof, not a live Groq benchmark of all six roles or all
objectives. Earlier complete Qwen evidence remains historical, distinctly labelled.
The unchanged graph and all role contracts retain offline regression coverage.

Successful trace: [LangSmith workflow](https://smith.langchain.com/o/3fc2e5e1-52c2-4fe0-9276-93ed77418968/projects/p/00971b77-67f1-41e1-a342-ee4d21bac778/trace/6d1a34f7-0310-4d5b-8dc8-eaac2a4f905e/run/6d1a34f7-0310-4d5b-8dc8-eaac2a4f905e).

The Docker browser check read the already-completed result, blocked all POST
requests, and made **zero additional inference calls**. It verified Groq live
status, configured-key status without exposing its value, persisted tools/result,
and dark/mobile rendering. Browser test: 3.5 s (5.2 s including runner).

- [Successful live evidence](groq_smoke_verification.json)
- [Initial failed attempt, retained honestly](groq_initial_smoke_attempt.json)
- [Read-only browser evidence](groq_browser_verification.json)
- [Final native/Docker configuration, data preservation and image-secret checks](groq_deployment_verification.json)
- [Groq settings screenshot](screenshots/groq-01-settings.png)
- [Actual live workflow screenshot](screenshots/groq-02-live-result.png)
- [Mobile dark screenshot](screenshots/groq-03-mobile-dark.png)

## Repeat verification only when needed

Offline tests are safe for quota. The following live command explicitly spends
up to six requests on ONE workflow; avoid repeatedly running it:

```powershell
docker compose exec -T backend python -m scripts.verify_groq_smoke --confirm-live
# Optional narrower budget, such as four requests:
docker compose exec -T backend python -m scripts.verify_groq_smoke --confirm-live --request-limit 4
```

The full Groq benchmark is disabled by default. Historical Qwen browser live tests
are opt-in and skip Groq. To inspect existing evidence without new inference:

```powershell
cd frontend
npx playwright test --config playwright.docker.config.ts groq.spec.ts
```

That browser test requires the existing successful `docs/groq_smoke_verification.json`.
If collecting a fresh report, copy it out of the container first. A rate-limit
error should be allowed to recover with time; do not repeatedly retry tests.

## Optional alternatives and limitations

Set `LLM_PROVIDER=ollama` to explicitly reuse the previously installed Qwen model,
or `gemini` with eligible credentials. No automatic failover exists in strict
live mode. Explicit `AGENT_MODE=fallback` retains the labelled deterministic
backup for offline demonstrations.

Render public hosting and a real PostgreSQL connection have since been verified in [RENDER_DEPLOYMENT.md](RENDER_DEPLOYMENT.md); hosted inference was not repeated during those checks. The
queue is single-process and does not resume interrupted jobs. Free-tier quotas
can stop workflows and are not a guarantee of production capacity. LangSmith
traces can transmit queries and inventory/tool data; use synthetic exam data.
