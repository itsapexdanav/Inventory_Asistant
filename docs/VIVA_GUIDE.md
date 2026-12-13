# Viva guide -> actual implemented system

**Problem and objective.** Inventory Assistant helps operators understand stock, predict observed sales and review purchasing quantities. Demonstrate the observed stock risk, forecast validation and approval gate rather than a generic chatbot.

**Why Agentic AI?** In configured live mode, `GeminiProvider.route()` returns a validated next specialist and execution plan. LangGraph's conditional edge delegates, each specialist asks Gemini to select among real typed tools, and the supervisor revisits shared results before completion. This is goal-directed delegation with tool use and a bounded feedback loop. Fallback is a deterministic workflow and should not be presented as live agent intelligence.

**Agent versus chatbot.** A generic chatbot generates text; this system calls inventory/forecasting tools, persists artifacts and exposes actions. The LLM does not invent business quantities. In this implementation even live report prose comes from a grounded deterministic report tool; the intelligence is in delegation and relevant tool selection.

**Six roles.** Inspect `agents/definitions.py`: Supervisor; Data Processing; Inventory Analysis; Demand Forecasting; Restocking and Optimization; Insights and Reporting. Describe each allowlist from AGENT_DESIGN.md. Exactly six primary roles are implemented; adding a supplier agent is a future exercise.

**Supervisor and routing.** `workflows/graph.py:build_graph()` creates nodes and conditional edges. `validate_next()` rejects invalid/repeated targets and restocking before inventory+forecast completion. Live mode uses structured outputs; fallback_plan() uses labelled keyword rules. Inventory-only queries do not execute forecasting.

**Shared state and sessions.** `workflows/state.py:WorkflowState` carries query, product/horizon, results, completed agents, plan, warnings/errors, retries and approval status. AgentRun persists the final snapshot. ChatSession/ChatMessage persist conversation messages, of which eight recent messages enter subsequent live context. Explicit fallback follow-ups can inherit prior product scope. This is application persistence, not durable LangGraph resume checkpoints.

**Tools and collaboration.** `tools/registry.py:make_tools()` closes over the run's database session and validated scope. LLM-selected calls are checked against each role's allowlist and zero-argument schema. A forecasting tool returns numerical artifacts, which the supervisor and restocking/report tools can inspect or reuse. Tool outputs are untrusted as instructions.

**Limits and errors.** Settings cap supervisor visits and retries; LangGraph also caps recursion. At most three tool calls per specialist; identical calls reuse output. Model timeout is configurable. Provider failures switch visibly to fallback; business-tool failures create measured failure events. A bounded two-thread queue accepts four in-flight runs. Restart marks interrupted jobs failed. No distributed queue is claimed.

**Human oversight.** `services/restocking.py:decide()` conditionally changes a pending draft only after `confirm=true`. The graph returns awaiting_approval while drafts are pending. REST decisions close the application gate after every draft is reviewed. This saves a local artifact, never purchases goods. Product/import changes are explicit user APIs and not model tools.

**Three forecast algorithms.** `forecasting/models.py:predict()`: moving average repeats the trailing seven-day mean; Holt-Winters fits additive trend and weekly seasonality when enough data exists; Random Forest uses lag 1/7/14, prior rolling mean/std, weekday and month. Multi-step RF forecasting appends predicted steps, never future actual sales.

**Validation and metrics.** `forecasting/evaluation.py:evaluate()` reserves chronological validation and, from sufficient history, a separate test block. All eligible models compete on validation MAE, with RMSE as tie-breaker. Only the selected model is evaluated on test, then refit on full observed history. MAE is mean absolute error; RMSE is square root of mean squared error and penalizes large misses. WAPE is undefined when total actual sales is zero. No confidence intervals are fabricated.

**Data policy.** `services/forecasting.py:prepare_series()` retains the latest contiguous complete daily segment. Missing days do not automatically become zero sales. Category data must be complete for every active member. Sales during stockouts may understate true demand; this is a documented limitation. The fixed-seed synthetic dataset spans 730 days through 2026-12-11.

**Inventory formulas.** `services/restocking.py:calculate()` uses ROP = daily expected sales -> lead time + fixed safety units. Protection period = lead time + review days. Target adds safety once; quantity is max(0, ceil(target) -> position). Incoming/backorders are assumed zero. Zero-demand coverage/stockout date are null. An expedite warning appears if coverage is shorter than lead time. Safety stock is a configurable fixed buffer, not a probabilistic service-level estimate.

**REST and database.** `routes/api.py` uses versioned routes, typed request schemas and major response contracts. `models/entities.py` provides SQLAlchemy foreign keys, unique SKU/product-day records, Numeric currency and archive preservation. Alembic revision 0001 freezes initial schema. A transaction makes CSV confirmation atomic; duplicated confirmation fails.

**Frontend and error handling.** React Query provides server state; React Hook Form/Zod validate inventory forms; Radix provides accessible dialog behavior. Eleven pages have error/empty/loading states. CSS variables persist light/dark/system themes. Real charts and measured event timelines are connected to the backend.

**LangSmith.** Root .env loads SDK tracing settings. The compiled graph has a meaningful run name and metadata workflow_run_id/session_id; LangChain tools/model invocations become nested traces. The local run/event history remains separate. Tracing is opt-in and can transmit business/query data. Do not claim remote trace delivery until you observe it in your own project.

**Security and deployment.** Read-only business tool allowlists, untrusted CSV/prompt handling, explicit write confirmations, production shared token, restricted CORS, rate/size limits and sanitized API errors provide academic safeguards. Shared-token access is not full user authentication. PostgreSQL and persistent volumes are prepared; Docker engine/public hosting were not available for runtime verification. See DEPLOYMENT.md.

**Evidence.** Point to tests rather than claiming universal accuracy: actual numerical benchmark JSON, screenshots from Chromium, frontend production build, backend/component/browser test outcomes. LangSmith root/node/tool delivery is verified. Gemini model discovery worked but inference is blocked by provider free-tier restrictions; real live delegation remains unverified.

**Suggested 8-minute demonstration.** Show overview and fallback/live label (1 min); inventory search/edit (1); CSV preview/errors (1); Wireless Mouse seven-day forecast and metrics (1.5); run two distinct agent queries and inspect timeline (1.5); approve a draft and explain formulas (1); show scenario comparison and limitations (1). Keep local fallback available if network/quota fails and say exactly which mode is running.

**Earlier Gemini-only demonstration:** user-selected fallback with real LangSmith traces. The current approved local Qwen provider is described below. Show the fallback badge honestly. Strict live mode fails explicitly when inference is denied; auto mode may fall back with a warning. Four verified graph traces cover all six roles and shared forecast reuse, but deterministic routing is not evidence of live supervisor intelligence.


**Latest local live evidence:** the user approved Ollama/Qwen. `OllamaProvider.route()` asks the local model for a full role plan, then `ModelProvider.route()` obtains model-selected next steps. Eligible next-agent masks enforce graph permissions and dependencies; they do not choose the objective's plan. Specialists issue native ChatOllama tool calls; numerical outputs stay deterministic. All six roles passed four strict-live objectives and 32 remote LangSmith LLM spans had zero errors. Inspect ollama_live_verification.json and its trace URLs. Gemini inference remains account-blocked and is not claimed as working.

Use the local Qwen live badge/model name during the exam. Explain that local LLM inference is different from deterministic fallback. Mention cold-load latency and occasional extra context agents honestly. The latest source guide is PROJECT_WALKTHROUGH.md, including provider selection and the page-by-page explanation.
