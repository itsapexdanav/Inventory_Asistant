# Verification evidence

All listed successful checks were executed locally on 2026-12-12 (Asia/Kolkata). Test doubles are explicitly separate from live services.

| Check | Actual outcome |
|---|---|
| Backend `python -m pytest -q` | 40 passed in 7.47s; two statsmodels constant-series AIC/BIC warnings |
| Targeted API suite after request-limit change | 5 passed in 10.53s |
| Ruff check and format check | Passed (36 Python files at the final checkpoint) |
| Vitest `npm test` | 6 passed; 1 suite (including final-event polling regression) |
| ESLint `npm run lint` | Passed |
| Strict TypeScript / Vite `npm run build` | Passed; lazy route chunks, largest chart chunk approximately 444.48 KB |
| Playwright Chromium | 1 complete real-backend exam flow passed; latest expanded run 33.4s (test 24.0s), including browser CSV confirmation |
| `npm audit --omit=dev --audit-level=high` | Found 0 vulnerabilities |
| `docker compose config --quiet` | Passed (sandbox could not read user Docker config; elevated daemon check confirmed engine stopped) |
| Actual Docker image builds / runtime | Not executed: Docker Desktop Linux engine unavailable |
| Gemini live connectivity | Attempted: model listing succeeds, inference denied with HTTP 403 (project free tier unavailable); no successful live inference |
| LangSmith remote trace delivery | Verified: authentication plus received graph, node and tool traces for four workflows covering all six roles |
| Hosted PostgreSQL / public deployment | Not executed; hosting credentials/services not configured |

## Commands

From root: `.\.venv\Scripts\python.exe -m pytest -q`, `.\.venv\Scripts\ruff.exe check backend scripts`, `.\.venv\Scripts\ruff.exe format --check backend scripts`.
From frontend: `npm test`, `npm run lint`, `npm run build`, `npm run e2e`.

The API fixtures create a fresh temporary SQLite database with one product and 120 daily observations. Graph event sessions are redirected to the same isolated DB. Browser tests use a unique ignored runtime database, run migrations, start real FastAPI and Vite servers, and explicitly disable live services. They do not reset the user's local database. Chromium is installed by `npx playwright install chromium`.

Meaningful coverage includes inventory movements and archive persistence, Decimal value, coverage/risk, chronological holdouts, no target leakage, recursive model behavior, constant/zero data, missing-date exclusion, model eligibility, typed CSV validation/duplicates/references, confirmation idempotence, explicit purchase review, non-mutating scenarios, fallback routing differences, live tool protocol through a deterministic double, tool allowlists, dependency rejection, step limits, failure events, session context, production access/CORS, request limits and oversized bodies.

Component tests cover theme persistence, invalid product forms, loading/unavailable backend, forecast metrics/limitations and measured event duration. Browser flow covers seed confirmation -> CSV preview/confirmation -> inventory persistence across reload -> evaluated forecast -> recommendation approval -> real agent timeline -> grounded assistant forecast -> scenario comparison -> theme reload -> mobile navigation -> CSV export, with no uncaught page errors.

## Observed issues and resolutions

- Host DEBUG=WARN conflicted with a generic boolean setting; removed unused DEBUG parsing (DEBUG example is informational, not a switch that exposes tracebacks).
- Windows UTF-8 BOM broke INI parsing; configuration was rewritten without a BOM.
- Git sandbox ownership and metadata writes required a repository-scoped safe.directory option plus permitted Git operations; no global trust wildcard was set.
- Initial Vite sandbox build could not read parent directories; permitted execution built successfully.
- Vitest initially collected the Playwright test; `include` now selects component tests only.
- Browser form locators initially matched both a sort option and a form label; selectors now use unambiguous semantic roles.
- Screenshot captured during chart animation, and dark/mobile captures occurred before data loaded; animations were disabled and explicit data-ready waits added.
- Expanded browser verification exposed fast-run polling returning zero events after completion. Final status/event/chat now commit atomically, and the UI refreshes the final event snapshot on terminal status; a regression component test and 13 targeted graph/session tests passed.
- Loading 43,800 rows sometimes exceeded the default five-second browser assertion; waits were adjusted for the actual operation while preserving bounded test timeouts.
- Dependency comments emit two benign Rollup annotation warnings. They do not fail builds.
- Statsmodels can emit two divide-by-zero warnings while computing unused AIC/BIC for a perfectly constant series; forecasts and evaluated MAE/RMSE remain finite. The project never uses AIC/BIC to claim accuracy.

## Measured numerical evidence

`python -m scripts.measure_demo` recorded the actual results in `benchmark_results.json`. For synthetic Wireless Mouse (product 2): 7-day selected Holt-Winters validation MAE 1.8094, test MAE 1.264, total predicted units 58.625, measured 1.2031s. At 30 days: validation MAE 3.5565, test MAE 2.6246, total 255.405, measured 1.3389s. These are one local sample, not a general accuracy claim. Re-running on a changed dataset/hardware may differ.

## Remaining manual acceptance

Keys were configured locally; LangSmith is verified. User selected fallback after the Gemini project returned HTTP 403 (no eligible free tier). Real live Gemini tests require resolving project inference access first, then setting AGENT_MODE=live and explicitly running the minimal connectivity test. No billing was enabled. Verify deployment persistence and protected access only after choosing hosting. Docker image builds require starting Docker Desktop. PostgreSQL compatibility is prepared but unverified at runtime. No public deployment is claimed.

Credentialed-environment regression: strict live denial test passes without fallback; offline tests now clear real Gemini/LangSmith keys and disable tracing before app imports. `scripts/verify_workflows.py --trace` independently verified the six-role fallback paths, actual remote tool spans and shared forecast reuse through the supported LangSmith Runs API. See service_verification.json.


## Local Qwen integration verification (2026-12-13)

- Backend: 49 tests passed in 18.42s, including provider selection without a Gemini key, bounded grounded context, model-driven invalid-plan repair, scope constraints and waiting for complete shared results before insights.
- Frontend: seven component tests passed; ESLint, strict TypeScript and production build passed. The new status test caught and resolved a stale Gemini model label for local Qwen.
- Actual strict-live objectives: inventory (27.2456s), forecast (111.6011s), purchasing (37.4966s), data validation (12.6095s). All six roles covered; each run remained live with no fallback events. Purchasing referenced the forecast produced earlier in its own run and remained awaiting human approval.
- LangSmith selective Runs API verified root metadata, node/tool spans and 32 actual ChatOllama LLM spans with zero span errors. Full safe evidence: ollama_live_verification.json. These are real local model calls, not test doubles.
- Initial live regressions exposed incomplete plans, confusion between planned/eligible agents and a missing tool call. Separate model planning/next-step requests and clearer native-tool prompts resolved the tested flows; failures remain in runtime history rather than being relabelled successes.
- The browser exam flow timed out at its overall 120-second deadline while running concurrently with local model verification. Business operations had completed; a sequential rerun passed (one exam journey; approximately two minutes including startup/teardown). The browser test still explicitly uses fallback in an isolated database; actual live browser verification is separate.
- Local model timing is hardware/load dependent. The 4B model sometimes selects extra inventory/data context agents for forecasts. No claim of optimal planning or guaranteed response time is made. Gemini access remains separately blocked; no billing was enabled.

Actual running live browser verification also passed: a user-submitted inventory run remained live while queued/running, completed inventory and insights without fallback, and produced no uncaught browser errors. Settings and mobile dark screenshots show the selected Qwen model. Evidence: live_browser_verification.json and screenshots 07-09. Visual review found growing execution history stretching result rows; bounded the history scroll area and aligned the result stack to its natural content height.

Final actual live browser run took 18.567s from submission through verification, completed inventory then insights, and remained live at every checked status. Its screenshots were visually inspected. Frontend final production build passed after the history layout adjustment; seven tests and ESLint passed. Gemini remains unverified independently; local live acceptance is achieved.

## Docker runtime verification (2026-12-13)

Actual Docker Desktop Linux images built and ran with native Windows Ollama/Qwen in strict live mode. 49 Linux backend tests passed in 26.42 s, seven frontend component tests passed, and Ruff/ESLint passed. Three Docker Chromium checks passed (exam journey, raw CLI status capture, live assistant after recreation). All requested business features, four different live objectives, six roles, native tools, shared forecast reuse and 32 real received LangSmith LLM spans passed without fallback. Every table record digest survived restarts/recreation, while the original native DB stayed unchanged. See [Docker handover](DOCKER_VERIFICATION.md) for exact commands, initial failures/fixes, measurements, screenshots and limitations. These tests use actual running services; the existing isolated fallback browser test remains available independently.

## Active Groq provider checks (2026-12-13)

54 backend tests passed in the Linux image (10.99 s), including mocked Groq wire protocol, strict schema/tool calls, pre-dispatch request cap, safe one-attempt 429 failure, missing key and quota-free completed-plan closure. Eight UI tests and production TypeScript/Vite build passed; Ruff/ESLint passed. One real Groq workflow passed with actual supervisor routing, tools and four received LangSmith LLM spans, zero errors/fallback. Six total API requests were used across an initial failed attempt and the corrected run. The Docker read-only browser check passed in 3.5 s with POST requests blocked and zero extra inference. Current Groq tests/evidence and limits are documented in [GROQ_SETUP.md](GROQ_SETUP.md). Historical full Qwen browser tests now require explicit live opt-in and skip Groq; full Groq benchmark entry points refuse broad quota use. Offline fallback tests remain available.
