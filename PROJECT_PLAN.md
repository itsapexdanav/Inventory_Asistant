# Inventory Assistant project plan

Objective: an explainable, exam-ready inventory and demand planning system with
six cooperating agents, numerical tools, human oversight and optional LangSmith.

Architecture: React strict TypeScript/Vite; FastAPI/Pydantic; SQLAlchemy/Alembic;
SQLite locally, PostgreSQL deployment; LangGraph shared state and conditional
supervisor routing; selectable Gemini/Ollama behind a provider boundary; deterministic fallback.

| Milestone | Activities | Checkpoint | Status |
|---|---|---|---|
| 1 Foundations | 1.1 inspection; 1.2 structure/docs; 1.3 frontend/backend/database | health + frontend start | Complete locally |
| 2 Data & inventory | 2.1 schema/migrations; 2.2 synthetic seed; 2.3 CRUD/import | validated persistent data | Complete locally |
| 3 Forecast & optimization | 3.1 algorithms; 3.2 evaluation; 3.3 restocking/scenarios | real metrics and formulas | Complete locally |
| 4 Agents | 4.1 provider/tools; 4.2 specialists; 4.3 supervisor/graph; 4.4 events/fallback/approval | distinct observable paths | Complete locally |
| 5 APIs | 5.1 system/inventory/data; 5.2 forecasts/reports; 5.3 runs/chat/approval | documented validated API | Complete locally |
| 6 Frontend | 6.1 layout/themes; 6.2 overview/inventory/data; 6.3 forecast/restock/alerts/scenarios; 6.4 agents/chat/reports/settings | browser workflows | Complete locally |
| 7 Verification | 7.1 backend tests; 7.2 UI/E2E; 7.3 defects/security/evidence | critical checks pass | Complete locally |
| 8 Readiness | 8.1 deployment/build; 8.2 docs/demo; 8.3 screenshots/viva | reproducible local demo | Native, Docker and Render hosting verified |

Acceptance: persistent CRUD, confirmed CSV imports, 60 products/24 months synthetic
sales, three evaluated models, safe restocking, six agents with bounded execution,
live tool selection, visible fallback, events, chat sessions, human draft approval,
11 functional pages, exports, themes, meaningful tests and reproducible setup.

Pending optional external work: eligible Gemini inference access and broader hosted LLM/capacity testing. Native/Docker Groq, actual Render publication, hosted PostgreSQL data preservation and prior real LangSmith model delivery are verified. Hosted LLM calls were not repeated during deployment to conserve quota.
No final academic report is requested. Known limitations will be updated as built.

- Verified M1 / 1.2: chore: establish modular project configuration. Evidence: Health smoke returned 200 after resolving host DEBUG=WARN collision; .env ignored; isolated dependencies installed.

- Verified M1 / 1.2: chore: establish modular project configuration. Evidence: Health 200; database SELECT 1 passed; Ruff formatted files; host DEBUG collision resolved.

- Verified M1 / 1.3: feat: verify frontend backend and database foundations. Evidence: Health and SELECT 1 passed; frontend production build executed; document sections established.

- Verified M2 / 2.1: feat(database): implement inventory audit and workflow models. Evidence: Alembic upgrade succeeded; inspected 15 tables including version table. Fixed Windows BOM in INI. M1 Vite build passed with permitted parent directory access.

- Verified M2 / 2.2: feat(data): generate reproducible synthetic retail history. Evidence: Generated 60 products and 43800 sales observations; seeded successfully; repeated seed preserved existing data.

- Verified M2 / 2.3: feat(inventory): add validated CRUD and confirmed CSV imports. Evidence: Inventory summary verified 60 persisted products; malformed CSV rejected; Ruff passed. Corrected initial migration table count evidence to 15.

- Verified M3 / 3.1: feat(forecasting): implement three numerical forecasting algorithms. Evidence: All three models forecast constant series as 4 for seven steps; nonnegative recursive forecasts verified.

- Verified M3 / 3.2: feat(forecasting): evaluate chronological models and persist results. Evidence: Product 2 seven-day forecast evaluated all models; selected Holt-Winters validation MAE 1.8094; separate test MAE 1.264; persisted forecast.

- Verified M3 / 3.3: feat(restocking): calculate safe purchase drafts and scenarios. Evidence: Formula assertion ROP=45 target=195 order=175 passed; zero-demand coverage None verified.

- Verified M4 / 4.1: feat(agents): add Gemini provider and typed allowlisted tools. Evidence: Inspected installed Gemini APIs; provider import and typed route schema validated; eight typed tools constructed.

- Verified M4 / 4.2: feat(agents): define five specialists and supervisor contracts. Evidence: Exactly six role definitions verified; specialist prompts define objectives and dedicated allowlists.

- Verified M4 / 4.3: feat(agents): orchestrate bounded conditional LangGraph workflows. Evidence: Executed low-stock query: completed fallback inventory and insights only, ten persisted real events.

- Verified M4 / 4.4: feat(observability): persist execution events and human review outcomes. Evidence: Verified three distinct fallback paths, measured persisted events, awaiting_approval state and explicit approval of a local draft. Live Gemini and LangSmith remain untested without credentials.

- Verified M5 / 5.1: feat(api): expose inventory data and system endpoints. Evidence: Seven system/data/report smoke endpoints returned 200; generated OpenAPI has 28 paths; structured request logging and safe errors wired.

- Verified M5 / 5.2: test(api): verify forecasting exports and purchase review. Evidence: Three isolated API integration tests passed: CRUD/archive/audit, three-model forecast and CSV export, explicit approval and non-mutating scenario.

- Verified M5 / 5.3: test(api): verify assistant sessions and observable workflow polling. Evidence: Two isolated session tests passed: queued execution, real timed events, persistent grounded chat history, invalid references rejected.

- Verified M6 / 6.1: feat(ui): build responsive workspace design system and themes. Evidence: Strict TypeScript and Vite production build passed for layout, navigation, light/dark/system themes, API client, accessible dialogs and shared components.

- Verified M6 / 6.2: feat(ui): connect dashboard inventory forms and data imports. Evidence: Strict TypeScript and production build passed; pages consume actual API data with validated forms, search, pagination, archive confirmation, preview imports and sample downloads. Browser validation follows M7.

- Verified M6 / 6.3: feat(ui): implement forecasting purchasing alerts and simulations. Evidence: Strict TypeScript and production build passed for actual forecast charts, model metrics, purchase draft review, risk filters and what-if comparisons.

- Verified M6 / 6.4: feat(ui): add agent timeline assistant reports and settings. Evidence: All eleven routes compile; production build passed with lazy page splitting (largest chunk 444 KB); Prettier formatted all source. Live service delivery still pending.

- Verified M7 / 7.1: test: cover numerical forecasts imports and agent safety. Evidence: 34 backend tests passed in 6.52s; two harmless statsmodels constant-series AIC warnings observed. Tests cover leakage boundaries, missing dates, typed imports, test-double live protocol, allowlists, failures and step limits. Froze initial migration schema explicitly.

- Verified M7 / 7.2: test(ui): verify component behavior and full Chromium exam workflow. Evidence: Five UI tests and ESLint passed. Chromium end-to-end passed in 26.8s using isolated DB: demo load, persistent CRUD, forecast, approval, agents, chat, scenarios, theme persistence, mobile navigation and CSV export. Fixed test collection and ambiguous locators.

- Verified M7 / 7.3: fix: harden live fallback sessions cache and deployment access. Evidence: 37 backend tests passed (20.23s), five component tests passed, ESLint/Ruff passed, production build passed and Chromium passed again (40.0s). Production npm audit: zero vulnerabilities. Added session scope, safe scenario tool, full-series cache fingerprint, response contracts, CORS preflight, rate/size limits and current documented Gemini model.

- Verified M8 / 8.1: chore(deploy): prepare persistent container and hosting configurations. Evidence: Production frontend build passed; Docker Compose config validation passed. Docker image execution NOT tested: installed CLI cannot connect to stopped Docker Desktop Linux engine. Public hosting/PostgreSQL not tested.

## Current acceptance and limits

- Verified locally: persistent inventory edits/archive/audit, typed CSV preview/confirmation,
  synthetic data, three numerical models, validation/test metrics, restocking and scenarios,
  six role definitions, test-double live routing/tool protocol, distinct fallback paths,
  measured events, persisted chat/product follow-ups, explicit draft approval, eleven pages,
  theme persistence, CSV export, strict build, backend/component/browser tests.
- Verified Docker runtime: built images, healthy containers, native Windows Qwen, real LangSmith model traces and persistent data. Prepared: Vercel/Render configuration and PostgreSQL dialect support.
- NOT verified: real Gemini routing/tool calls and broad hosted LLM/capacity acceptance. PostgreSQL and Render publication are now verified; prior Groq live evidence remains valid and is distinguished from the zero-inference deployment checks.
- Numeric limitations: forecast observed sales, fixed-unit safety stock, no calibrated
  intervals, weekly models, latest complete contiguous history, five-product broad agent
  scope. Review snapshots may be stale after inventory edits.
- Operational limitations: single-process bounded local thread queue; restart fails rather
  than resumes unfinished runs. Shared deployment token is academic access protection,
  not user identity or role authorization. No external purchase actions exist.
- Next external activity: user resolves Gemini project inference access, then explicitly verifies
  strict live routing/tool selection. LangSmith delivery and fallback traces are verified.

- Verified M7 / 7.3 follow-up: fix(observability): refresh fast workflow timelines on completion. Evidence: Final backend suite 38 passed in 22.45s; six component tests including race regression passed; lint/build passed; expanded Chromium CSV/exam workflow passed in 58.9s. Final status/event/chat commit atomically. API docs links support deployment URLs.

- Verified M8 / 8.2: docs: document architecture setup API and live tracing workflow. Evidence: Verified nine populated documentation sections and 28 generated OpenAPI paths. Minimal live check correctly reports not configured without making a provider request. Setup/deployment docs distinguish prepared configs from verified hosting.

Local implementation handover: eight milestones documented, real screenshots and benchmark evidence captured; frontend/backend started on 127.0.0.1:5173/8000. This is a verified local fallback demonstration, not complete live-service acceptance.

- Verified M8 / 8.3: docs: capture real screenshots benchmarks and exam guidance. Evidence: Final local checks: 38 backend, six component and one expanded Chromium workflow passed; production build/lint passed; five real screenshots visually inspected; benchmark measured. Running local health/products/frontend/docs verified (60 products, HTTP 200). External live verification follows user credential setup.

## Credentialed verification update

- Both keys are configured locally; no values are exposed or committed.
- US LangSmith authentication and actual root/node/tool trace delivery verified for
  four fallback workflows covering all six roles, including shared forecast reuse.
- Gemini model discovery succeeded. Inference returned HTTP 403: project free tier
  unavailable. No live AI run succeeded; live routing/collaboration remains unverified.
- User explicitly chose to finish in labelled fallback mode. Root .env now selects
  fallback with tracing enabled; backend restarted and status flags verified.
- Strict live mode now fails explicitly rather than substituting fallback; auto mode
  retains labelled recovery. Deterministic test environments clear real credentials.
- Remaining external work: eligible Gemini inference access (or user-managed billing),
  then strict live tests; Docker engine, PostgreSQL and public hosting still unverified.

- Verified M7 / 7.3 credentialed-environment follow-up: fix(agents): enforce strict live mode and isolate test credentials. Evidence: 40 backend tests passed; six UI tests and ESLint passed; browser workflow passed (33.4s). Explicit live mode cannot become fallback. Optional LangSmith address config corrected and runtime errors sanitized. Offline tests clear real credentials.

- Verified M8 / 8.3 service-verification follow-up: test(observability): verify six-role fallback traces in LangSmith. Evidence: Authenticated US LangSmith; verified four full remote graph/node/tool trace trees covering all six roles, including shared forecast reuse and pending human approval. Gemini inference 403 documented; user selected fallback. Six actual screenshots retained; secret-value scan passed.

## 2026-12-13 live-inference investigation

- Reproduced Gemini project free-tier denial through direct REST on two listed models;
  discovery works. This isolates the problem from the SDK, graph and model selection.
- No billing or provider changes. Alternative-cloud keys are absent. Private AI Studio
  eligibility/project-console checks require the user.
- Researched eligible Gemini projects, Groq free tool/JSON inference, OpenRouter free-only
  limits, and already installed Ollama. Existing Qwen structured JSON probe passed;
  initial cold probe timed out. Full local-agent integration remains unverified.
- Created docs/PROJECT_WALKTHROUGH.md with eleven real pages, six role contracts,
  source references, example queries, data flow, mode distinctions and exam checklist.
- Next: obtain approval for a concrete provider option, then implement and verify actual
  strict-live routes, tools, shared state, multi-agent results, LangSmith model spans and UI.

- Verified M8 / 8.2 walkthrough and inference investigation: docs: explain project workflows and investigate free live inference options. Evidence: Verified walkthrough local references and eleven page sections. Gemini discovery succeeds but two direct REST models return project-level 403. Existing Ollama/Qwen passed isolated structured routing (15.52s) and tool-call (2.86s) probes; cold request timed out. No application provider switch, billing change or live graph success claimed. Awaiting approval.

## Approved local Qwen implementation (2026-12-13)

- User approved Ollama/Qwen. Added selectable provider factory while retaining Gemini.
- Root local configuration now requests strict live Ollama; no cloud billing enabled.
- Complete live inventory workflow succeeded with real Qwen routing/tool calls and
  received LangSmith model spans; full six-role verification is in progress.
- Bounded model-context summaries preserve full tool outputs in shared state. Native
  routing schemas constrain permissions and explicit scope; invalid plans are repaired
  through bounded additional model calls, never deterministic fallback in live mode.
- Existing suite plus provider/context tests: 46 backend tests passed. Frontend build,
  six component tests and ESLint passed; provider-specific UI regression follows.

- Verified M4 / 4.1-4.3 approved local provider: feat(agents): integrate live local Qwen planning and tool calling. Evidence: 48 backend tests passed; seven UI component tests, lint and production build passed. Actual Qwen purchase workflow succeeded with shared forecast reuse and received LangSmith model/tool spans. Gemini retained; full objective set and browser verification are in progress.

## Local live acceptance achieved (2026-12-13)

- Approved Ollama/Qwen provider is implemented and active in strict live mode; Gemini
  remains selectable and deterministic fallback remains available.
- Four live objectives succeeded with different paths and all six roles. Purchasing
  reused its run's forecast artifact and remained awaiting human approval.
- LangSmith received 32 real local-model spans, zero LLM errors in the final complete
  verification set, node/tool spans and matching run metadata.
- The previous mandatory live-inference acceptance blocker is resolved for the approved
  local provider. The Gemini project restriction remains relevant only if using Gemini.
- Backend regression suite: 49 passed. Frontend seven component tests, ESLint and
  production build passed. Sequential isolated browser exam test passed; actual live
  frontend verification passed and final evidence is recorded.
- Model latency depends on hardware, cold load and concurrent workloads; forecast
  verification selected extra context agents and took about 112 seconds in the sample.

Final running application: native local Qwen in strict live mode, LangSmith enabled, real browser mode verified through queued/running/completed states. All non-blocked local milestones complete; optional Docker/hosted PostgreSQL/public deployment and Gemini project access remain outside verified local acceptance.

- Verified M7 / 7.3 live status and browser review: fix(ui): show live Qwen status from queue and bound execution history. Evidence: 49 backend tests passed; seven frontend tests, ESLint and final production build passed. Actual live browser workflow completed inventory/insights without fallback or page errors, with live status verified while queued/running. Reviewed desktop/mobile dark views and fixed history stretching.

- Verified M8 / 8.3 actual local live evidence: docs: record verified live Qwen workflows and LangSmith model traces. Evidence: Four real strict-live objectives passed with all six roles and distinct paths, shared forecast reuse, human approval and 32 remote Qwen LLM spans with zero errors. Sequential isolated browser exam passed; actual live UI passed in 18.567s. Updated walkthrough/setup/limits, captured live screenshots and passed secret-value/link checks.

- Verified M8 / 8.1a Docker runtime and data preservation: feat(docker): run app with native Qwen and preserve existing data. Evidence: Both images built; both services healthy; Windows Ollama and existing Qwen reachable; all 15 copied table digests match; Alembic 0001 head; startup timing recorded.

## Docker acceptance update (2026-12-13)
- M8 / 8.1a complete: actual image builds, healthy services, private Windows Ollama connectivity, strict live settings, runtime-only secrets, non-root backend and all-table database bootstrap verification.
- M7 / 7.3 Docker workflow checks complete: HTTP CRUD/import/forecast/approval/scenarios; four live paths covering six roles, actual tools, shared forecast and 32 received LangSmith LLM spans with zero LLM errors.
- Linux regression: 49 tests; frontend: seven component tests and actual Docker browser exam journey passed.
- M8 / 8.1b persistence and handover evidence in final verification. Historical earlier entries saying Docker is unverified are superseded by this update.

- Verified M7 / 7.3 Docker live workflows and browser checks: test(docker): verify live Qwen workflows and persistent Linux runtime. Evidence: All Docker feature checks passed; four live routes cover six roles and shared forecast; 32 real LangSmith LLM spans, zero errors; 49 Linux tests and seven UI tests passed; Chromium journey passed; all 15 tables survive restart and recreation; graceful SIGTERM shutdown verified.

- M8 / 8.1b complete: 15-table persistence comparisons passed after restart, down/up recreation and clean stop/start; non-root PID 1 verified, native DB unchanged, no image metadata/history secrets.
- M8 / 8.3 Docker evidence complete: actual light/dark/mobile/live screenshots, raw CLI container/resource screenshot, post-recreation assistant query, measured timings and final handover. No additional manual configuration is required on this machine while Docker Desktop and native Ollama are running.
- All non-blocked Docker milestones complete. Public hosting, PostgreSQL and Gemini project eligibility remain optional external work. No push authorized for this task.

- Verified M8 / 8.1b and 8.3 Docker final handover: docs(docker): record runtime evidence and complete deployment handover. Evidence: Three actual Docker browser checks passed; final HTTP/CORS and loopback checks passed; 15-table persistence and native-data preservation verified; 32 real LangSmith LLM spans; seven reviewed screenshots; secret and documentation-link checks passed; clean shutdown/startup measured.

## Approved Groq migration (2026-12-13)
- M4 / 4.1: add Groq structured supervisor routing, native specialist tool calls, quota controls and safe provider errors; retain Gemini/Ollama alternatives and fallback.
- M6 / 6.4: show actual Groq provider/key status and explain connection-test quota use.
- M7 / 7.3: offline provider/strict failure/budget regressions; existing numerical/UI suites; one six-request-maximum live smoke after private replacement key confirmation.
- M8 / 8.1-8.2: update Docker/Render/env/docs, rebuild runtime, preserve databases, verify real trace and browser status without further inference; no automatic push or paid service.

- Verified M4 / 4.1 and M6 / 6.4 Groq provider migration: feat(agents): switch active LLM to quota-conscious Groq provider. Evidence: 53 offline backend tests and eight frontend tests passed; lint and production build passed; native Groq wire protocol and strict 429/no-retry behavior verified using mocked HTTP only. Docker build and capped live smoke continue.

- Groq M4 / 4.1 and M6 / 6.4 complete: active cloud provider, generic status UI, native tool schemas and strict no-retry/no-fallback behavior.
- Groq M7 / 7.3 complete: 54 Linux tests, eight UI tests, lint/build, one corrected live inventory/insights workflow and real LangSmith trace proof; six total inference requests including initial validation failure. No broader Groq live-role benchmark was claimed.
- Groq M8 / 8.1-8.2: rebuilt healthy Docker images, restarted native backend, cloud template updated and Groq setup/evidence documentation prepared. No push or paid service; user must configure hosting secrets, persistent DB and exact CORS when choosing to deploy.

- Verified M7 / 7.3 Groq schema correction and capped live proof: fix(agents): constrain Groq tool arguments and avoid redundant inference. Evidence: 54 Linux backend tests passed; corrected live inventory/insights run completed in 40.8342s with four real ChatGroq spans, zero LLM errors/fallback. Initial invalid tool argument was rejected honestly. Six total test requests; read-only Docker browser passed with zero extra inference.

- Groq migration handover complete: final native and Docker endpoints report Groq/live/tracing; both containers healthy; successful run survived final rebuild; native records and nine Docker business-table digests unchanged; image secret checks passed. Public deployment remains user-configured, not claimed complete.

- Verified M8 / 8.1-8.2 Groq deployment and documentation handover: docs(groq): document free-tier deployment and verified request usage. Evidence: Final native/Docker health and Groq/live/tracing flags passed; containers healthy; preserved run and database record digests verified; no image/source secrets; 54 Linux and eight UI tests, builds/lint, four-span live proof and zero-inference browser evidence recorded. Exactly six total inference requests; no push or billing.

## Render publication activities (2026-12-13)
- M8 / 8.1c full-stack Render image, production API protection, SPA routing and persistent PostgreSQL guard prepared. Render Blueprint accepted by API.
- M8 / 8.1d local/Render PostgreSQL migrations and approved record copy verified: all 14 application-table digests match; originals preserved and populated-target refusal verified. Free Singapore database expires 2027-01-12.
- M7 / 7.3 Render follow-up: 56 backend tests, eight UI tests and lint passed; local 512 MB/0.1 CPU feature checks passed (three-model forecast 58.2105 s). Optimized cold-start/browser verification in progress.
- M8 / 8.2 actual public service awaits explicitly approved Git push; user requested deployment but earlier no-auto-push restriction remains in force. No Groq requests added.

- Verified M8 / 8.1c-8.1d Render package and approved PostgreSQL transfer: feat(render): prepare protected full-stack deployment with persistent records. Evidence: Render Blueprint validated; full-stack image built; 56 backend and eight UI tests passed; local 512MB/0.1CPU API/browser checks passed without inference; approved cloud PostgreSQL transfer matched all 14 application tables; overwrite refusal and source preservation verified; secrets excluded.

- M8 / 8.2 Render publication complete: approved push through 7893a29, free Singapore Docker service live at https://inventory-assistant-e55b.onrender.com, free PostgreSQL with all approved records, actual API/browser checks passed; all 14 cloud table digests unchanged afterward. Hosted source deployed in 141.486 seconds. No extra Groq calls or paid resources.
- Public hosting/PostgreSQL are now verified; historical earlier unverified entries are superseded. Hosted LLM inference was intentionally not repeated to conserve quota. User must use private APP_ACCESS_TOKEN in Settings and back up new hosted data before the 12 January 2027 database expiry.

- Verified M8 / 8.2 Render public deployment verified: docs(render): record live deployment and public browser verification. Evidence: Approved source7893a29 live at inventory-assistant-e55b.onrender.com in141.486s; public API/auth/export checks and all11 browser pages passed; all14 hosted digests match; actual public screenshots retained; no extra Groq inference or paid resource; private credentials excluded.

## Open public demo update
- User explicitly authorized public access for sharing. Remove app token requirement/UI/config while keeping private provider keys, existing rate/quota controls, six agents and human approval. Anonymous production GET/POST regression and clean-browser public checks required before handover.

- Verified M8 / 8.2 owner-requested open demo access: feat(demo): remove deployment-token requirement for public access. Evidence: 56 backend and eight frontend tests passed; production anonymous reads and writes verified in isolation; lint/production build passed; provider secrets, rate/size limits, Groq budgets and human approval preserved. Public redeployment and clean-browser proof follow.

- Open-access update complete:9d14366 live on existing Render URL; clean-browser and anonymous API checks passed, no token field/config remains. Provider keys and rate/quota/approval controls retained. Zero inference calls added.

- Verified M8 / 8.2 anonymous public demo verified: docs(demo): record verified token-free public access. Evidence: Live anonymous API reads return200; token environment absent; fresh browser passed all11 pages/mobile in31.2s with no token form and zero inference calls; private provider secrets/env paths protected.
