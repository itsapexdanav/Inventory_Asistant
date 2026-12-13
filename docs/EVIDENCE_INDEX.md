# Evidence index

This is implementation evidence for a future academic report, not the final report itself. Initial screenshots were captured from the real local application by Playwright against an isolated synthetic database. Later live and Docker evidence is identified separately below. That browser run confirms one synthetic sales upload and adds one test product after the initial light overview; later screenshots may show 61 products. It does not change the user's normal local database.

| Evidence | Location / reproducible check |
|---|---|
| System/data-flow diagram | ARCHITECTURE.md |
| Agent interaction and live/fallback boundaries | AGENT_DESIGN.md; workflows/graph.py; agents/provider.py |
| Relational schema and preservation policy | DATABASE_SCHEMA.md; models/entities.py; migration 0001 |
| Full milestone/activity history | ../PROJECT_PLAN.md; ../DEVELOPMENT_LOG.md; local git log |
| Setup, root .env, local ports | ../README.md; ../.env.example |
| Three forecasting implementations | ../backend/app/forecasting/models.py |
| Chronological selection and separate test | ../backend/app/forecasting/evaluation.py; tests/test_numerical.py |
| Numerical benchmark and measured times | benchmark_results.json; ../scripts/measure_demo.py |
| CSV preview and atomic confirmation | ../backend/app/services/imports.py; tests/test_imports.py |
| Human approval and scenario safeguards | ../backend/app/services/restocking.py; tests/test_api.py |
| Actual event/timing persistence | AgentRun/AgentEvent tables; Agent Control Center; tests/test_agents.py |
| Live protocol test doubles, not live API proof | ../backend/tests/test_agents.py:FakeProvider |
| Actual test/build outcomes and limitations | TESTING.md; DEVELOPMENT_LOG.md |
| Browser automation | ../frontend/e2e/exam.spec.ts |
| Actual overview, light theme | screenshots/01-overview-light.png |
| Actual numerical forecast page | screenshots/02-forecast.png |
| Actual agent timeline | screenshots/03-agent-timeline.png |
| Actual dark overview | screenshots/04-overview-dark.png |
| Actual mobile overview | screenshots/05-mobile.png |
| Deployment configuration, unverified runtime limits | DEPLOYMENT.md; ../docker-compose.yml; ../render.yaml |
| Viva/practical preparation | VIVA_GUIDE.md; EXAM_PRACTICE.md |

Numerical evidence: synthetic dataset inventory value INR 20,641,309.76, 60 active products, eight low-stock (excluding out-of-stock), five out-of-stock, sixteen at stockout risk as of 2026-12-11. These are actual recorded outputs. The 7-day Wireless Mouse sample selected Holt-Winters with validation MAE 1.8094; consult JSON for complete model/test values. Never generalize one sample to overall accuracy.

Missing external evidence is explicit: no successful Gemini inference, no hosted PostgreSQL verification and no verified public deployment. Docker runtime has since been verified in the update below. Add evidence only after executing those checks with configured services.

Credentialed service evidence: provider_status.json records successful Gemini model discovery and denied inference (403, project free tier unavailable). service_verification.json contains four remotely verified LangSmith trace URLs, actual node/tool names, role coverage and the shared-forecast check. All four executions are labelled fallback. LangSmith authentication and trace delivery are verified; live Gemini intelligence is not.

Actual running configuration screenshot: screenshots/06-settings-tracing.png confirms the reloaded backend exposes fallback mode and enabled tracing, with no key values displayed. Final automated checks: 40 backend tests, six component tests and one expanded real-browser workflow passed.

Latest live local evidence: ollama_live_verification.json contains successful strict-live role coverage, actual different paths, shared forecast-ID verification, 32 remote ChatOllama model spans and trace URLs. Gemini/fallback evidence in older files remains historical. Provider/context regression tests are in backend/tests/test_providers.py; page-by-page source explanations are in PROJECT_WALKTHROUGH.md.

Actual local live UI: live_browser_verification.json; screenshots/07-qwen-live-settings.png, screenshots/08-qwen-live-timeline.png and screenshots/09-qwen-mobile-dark.png. Verified queued/running/final live mode, correct provider/model, no fallback and no browser page errors. The growing history layout was reviewed and corrected without changing the visual system.

## Verified Docker evidence (2026-12-13)

[Docker handover](DOCKER_VERIFICATION.md) documents actual running containers, architecture, commands, measurements and limits. Raw evidence: docker_runtime_verification.json, docker_functional_verification.json, docker_browser_verification.json, docker_assistant_browser_verification.json and docker_security_verification.json. Screenshots docker-01 through docker-07 show the actual Docker application and raw CLI container status. Four live workflows include all six roles, shared forecast reuse and 32 received LangSmith model spans, zero errors or fallback. All 15 database tables survive restarts/recreation; the native database was not modified. Test-only records are explicitly labelled in the Docker copy.

## Active Groq migration evidence (2026-12-13)

[GROQ_SETUP.md](GROQ_SETUP.md) is the current provider handover. groq_smoke_verification.json records one successful strict-live stock workflow with four ChatGroq spans and no fallback; groq_initial_smoke_attempt.json retains the initial two-request validation failure. Total testing: six inference requests, 5,200 reported tokens. groq_browser_verification.json and screenshots/groq-01 through groq-03 show actual Docker status and the persisted result without any additional inference. Final regression: 54 Linux backend tests and eight UI tests passed; builds/lint passed. Historical six-role Qwen evidence is not presented as six-role Groq live proof.

## Actual Render publication (2026-12-13)

[Live Render handover](RENDER_DEPLOYMENT.md): https://inventory-assistant-e55b.onrender.com. render_live_verification.json, render_live_browser_verification.json and render_resources.json record actual public checks and deployed source. All 14 PostgreSQL record digests match the explicitly approved native snapshot; originals unchanged. Public token protection, all eleven pages, CSV export, SPA/error handling and dark/mobile views passed with zero new Groq inference calls. Screenshots render-live-01 through render-live-03 are actual public-site captures. Both hosted resources are Free; database expires 12 January 2027. Earlier unverified-hosting statements are superseded by this evidence.
