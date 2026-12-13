# Changelog

## 0.1.0 ? 2026-12-12 (local implementation)
- M1: empty workspace inspection, root configuration, isolated dependencies, verified health and React build.
- M2: migrated relational schema, synthetic 60-product / 43,800-sale dataset, archive-safe inventory and confirmed CSV imports.
- M3: moving average, Holt-Winters and Random Forest, chronological evaluation, purchase formulas and scenarios.
- M4: six roles, conditional supervisor graph, Gemini tool protocol, visible fallback, measured events and human draft review.
- M5: versioned REST API, queued workflows, persistent chat and CSV reports.
- M6: eleven responsive React pages, light/dark/system themes, data-connected charts and forms.
- M7: 38 backend tests, six component tests, Chromium exam flow, quality checks and production build passed.

- M8: deployment configs, setup/API/architecture docs, viva exercises and actual screenshots prepared.

Milestone entries were consolidated during verification. Live service connectivity and public deployment are not yet verified.

## Credentialed follow-up ? 2026-12-12
- Verified US LangSmith authentication and full graph/node/tool trace delivery for all six roles in fallback.
- Diagnosed Gemini inference HTTP 403: project free tier unavailable; user selected fallback, no billing enabled.
- Added strict live failure semantics, safe provider diagnostics and correlated workflow/trace IDs.
- Prevented offline tests from using locally configured credentials; backend suite now 40 tests.
- Added reusable supported-API trace verifier and credential-free service evidence.

## 2026-12-13
- Reinvestigated Gemini free-tier access using model discovery and two direct REST probes; both inference calls remain project-denied.
- Documented supported free inference options without changing providers or enabling billing.
- Added a beginner walkthrough of all eleven pages, six agents and real source-level workflows.

## Local Qwen live integration - 2026-12-13
- Added approved Ollama/Qwen provider and factory; retained selectable Gemini and explicit fallback.
- Added separate LLM planning/next-step decisions, native tool calls, bounded context and plan/dependency safeguards.
- Verified all six roles, different strict-live paths, shared forecast reuse and actual LangSmith LLM/tool spans.
- Added provider/model-aware frontend status without changing layout/themes; backend 48 tests and frontend seven component tests pass, with production build verified.

## Docker runtime implementation (2026-12-13)
- Built frontend/backend images; both containers reached healthy status on loopback ports 5175/8002.
- Connected to existing native Windows Qwen without exposing Ollama or downloading models.
- Pinned strict live Qwen and tracing, added frontend health checks and rotating container logs.
- Installed a consistent copy of the native database into a new persistent volume; verified all 15 table record digests match and Alembic is at head.
- Added overwrite-refusing snapshot/install helper and Docker startup/deployment instructions.

- Docker functional verification: all three forecast models, inventory CRUD, confirmed CSV import, scenario non-mutation and human draft approval passed through nginx.
- Four strict-live Docker objectives verified six agent roles, dynamic paths, shared forecast reuse, actual Qwen tools and 32 received LangSmith LLM spans without errors.
- Added repeatable Docker HTTP and browser verifiers; isolated CORS regression settings and included repository tooling config in Linux images.
- Changed backend startup to exec Uvicorn for clean signal delivery; persistent records survive restart and down/up recreation.

- Final Docker handover includes seven actual screenshots, three browser checks, post-recreation live assistant proof and measured resources. Clean stop/start measured 3.18/18.72 seconds; native Ollama remains loopback-only and the native database is unchanged.
- Corrected a documentation encoding issue while preserving the full historical development log. No GitHub push performed.

## Groq free-tier provider migration (2026-12-13)
- Added Groq GPT-OSS 20B structured routing and native tool calls through pinned LangChain/Groq SDKs.
- Added zero automatic provider/route-repair retries, process-local request pacing, per-workflow request cap, output cap and no returned reasoning. Strict live errors never become silent fallback.
- Updated UI provider status, Docker selection, Render free-plan template and backend-only env placeholders. Existing database records, six roles, numerical tools, LangSmith, fallback and optional Qwen/Gemini are preserved.
- Offline verification: 53 backend and eight frontend tests passed, lint and production build passed. Live Groq smoke remains pending; no full live benchmark was run.

- Corrected Groq zero-argument tool schemas after the first real attempt was rejected for an extra horizon argument; preserved strict validation rather than stripping arguments. Completed-plan closure now avoids a redundant API call.
- Final verification: 54 Linux tests passed; eight UI tests/build/lint passed; live Groq stock workflow completed with four real LangSmith LLM spans and no fallback. Six total inference requests including the initial failed attempt; 5,200 reported tokens. Read-only Docker browser proof added with zero extra calls.

## Render hosting preparation (2026-12-13)
- Added a single-service React/FastAPI Render Docker image with runtime PORT, same-origin API, SPA route handling, unprivileged runtime and small-instance numerical thread limits. Existing native/Compose methods retained.
- Added PostgreSQL-only startup guard on Render and a snapshot-to-empty-PostgreSQL migration helper with real Alembic migrations, atomic inserts, serial sequence repair and per-table digest checks.
- User approved copying existing records to free Render PostgreSQL in Singapore; transfer matched all 14 table digests. Database expires 12 January 2027.
- 56 backend and eight UI tests passed; Render Blueprint API validation passed. Public application deployment still pending source push approval and runtime verification.

## Render publication verified (2026-12-13)
- Deployed the approved source to https://inventory-assistant-e55b.onrender.com on a free Singapore Docker service with free PostgreSQL. User explicitly approved source and verification pushes.
- Verified actual public health, token protection, preserved records, exports, six role definitions, all eleven browser pages and dark/mobile layout; zero extra Groq inference requests.
- All 14 copied application table digests still match; native records remain intact. Added public screenshots and measured deployment/API/browser evidence. Database expires 12 January 2027.

## Open public demo (2026-12-13)
- Removed deployment-token middleware, production token requirement, Settings token form, browser authorization-header handling and Blueprint token generation at the owner request.
- Public visitors can read/edit demo data and run AI workflows; provider keys, API request/size limits, Groq pacing/budgets and human purchase approval remain.

- Verified the live open-access deployment from an anonymous browser: all eleven pages, CSV/API reads and mobile theme passed; token environment/UI removed, credentials remain private, no additional Groq calls.
