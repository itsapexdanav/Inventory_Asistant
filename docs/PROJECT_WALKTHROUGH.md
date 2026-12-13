# Inventory Assistant: a beginner's walkthrough

This guide explains the actual application in this repository. It is a learning guide, not the final academic report. Start with the browser, then follow one question through the source.

## 1. What this project does

Inventory Assistant combines stock management, sales forecasting and purchasing recommendations. An operator can ask a business question, and a supervisor coordinates specialist agents and numerical tools.

Three different things work together:

- **The language model** chooses a relevant specialist and relevant permitted tools in live mode.
- **Python tools and services** read records and calculate stock values, forecasts and purchasing quantities.
- **The human operator** confirms imports and approves or rejects local purchasing drafts.

A prediction on a chart comes from a numerical forecasting algorithm, not from a language model guessing a number.

**Current status:** local Ollama/Qwen is integrated and verified in strict live mode. Four actual objectives exercised all six roles, different paths and shared forecast reuse. LangSmith received actual Qwen model calls and tool spans. Gemini remains selectable but its previous project still returns HTTP 403 (free tier unavailable). Fallback remains available explicitly; its deterministic behavior must not be called live intelligence.

## 2. The main building blocks

| Term | Beginner explanation | Actual source |
|---|---|---|
| Frontend | The pages and controls you see in the browser | [frontend/src/App.tsx](../frontend/src/App.tsx), [Layout.tsx](../frontend/src/Layout.tsx) |
| API | The backend's named entry points that pages call | [routes/api.py](../backend/app/routes/api.py) |
| Database | Persistent products, sales, forecasts, conversations and audit history | [models/entities.py](../backend/app/models/entities.py) |
| Agent | A role with an objective, context and a restricted set of tools | [agents/definitions.py](../backend/app/agents/definitions.py) |
| Supervisor | The role that chooses which specialist should act next | [workflows/graph.py](../backend/app/workflows/graph.py), [agents/provider.py](../backend/app/agents/provider.py) |
| Tool | A controlled function an agent can request | [tools/registry.py](../backend/app/tools/registry.py) |
| Shared state | The working information passed between graph nodes | [workflows/state.py](../backend/app/workflows/state.py) |
| LangSmith trace | A remote record of a graph, node, model or tool operation | [scripts/verify_workflows.py](../scripts/verify_workflows.py) |

```mermaid
flowchart LR
    User[You] --> UI[React page]
    UI --> API[FastAPI endpoint]
    API --> Graph[LangGraph workflow]
    Graph --> Supervisor[Supervisor]
    Supervisor --> Specialist[Relevant specialist]
    Specialist --> Tool[Allowlisted tool]
    Tool --> Service[Numerical / database service]
    Service --> DB[(Database)]
    DB --> Tool
    Tool --> State[Shared results]
    State --> Supervisor
    Supervisor --> Result[Completion or human review]
    Result --> UI
    Graph -. optional traces .-> Smith[LangSmith]
```

Ordinary actions such as editing a product or generating a chart can call deterministic APIs directly. They do not all invoke the agent graph. The **Run Inventory Analysis**, **Agent control center**, **AI assistant** and **Run Data Processing Agent** actions enter the actual workflow.

## 3. Before exploring the pages

The normal frontend is http://127.0.0.1:5173. Backend API documentation is http://127.0.0.1:8000/docs. See the root [README](../README.md) for exact setup commands.

The demonstration dataset has 60 products, six categories, four suppliers and 43,800 daily sales records. It is synthetic data generated with seed 42, ending 2026-12-11. Browser tests add separate records in their own isolated database; their screenshots can therefore show 61 products.

If your product table is empty, open **Data management**, choose **Load demo dataset**, and confirm. The seeder refuses to overwrite an existing product database. Sources: [generate_dataset.py](../scripts/generate_dataset.py), [seed_database.py](../scripts/seed_database.py).

## 4. Explore the application, page by page

### Page 1: Overview (`/`)

This is the starting dashboard. It shows product count, inventory value at unit cost, low-stock and out-of-stock counts, sales trends, category distribution, alerts and recent activity.

Try **Run Inventory Analysis**. It submits an inventory objective to the workflow API and opens its run in the control center. Inspect actual agent events rather than assuming every dashboard calculation used an LLM.

Read [Overview.tsx](../frontend/src/pages/Overview.tsx), the `dashboard()` API handler in [api.py](../backend/app/routes/api.py), and `inventory_summary()` in [inventory.py](../backend/app/services/inventory.py).

### Page 2: Inventory (`/inventory`)

Search by name or SKU. Filter category and stock status; sort and paginate. Add/edit a product, inspect recorded movements, or archive it after confirmation.

Try searching **Wireless Mouse**. Change a test product's stock and reload the page to see that it persists. Archiving preserves historical sales and artifacts; it does not erase the product's past.

Read [Inventory.tsx](../frontend/src/pages/Inventory.tsx), [schemas.py:ProductInput](../backend/app/schemas.py), and [inventory.py:save_product](../backend/app/services/inventory.py). Prices are stored as fixed-precision database values. Form validation runs in both frontend and backend.

### Page 3: Data management (`/data`)

Choose inventory or sales CSV. Upload or drag a UTF-8 file into the drop area. The server validates it and shows errors plus up to ten preview rows. Only **Confirm import** writes valid staged rows into business tables.

Useful experiment: upload a sales row with a negative quantity or an unknown product ID. It should be rejected. Reimporting an existing product/day also fails. The committed synthetic sample will be rejected if its records already exist; that is duplicate protection.

**Run Data Processing Agent** asks the graph to inspect persisted completeness and recent import-validation summaries. The CSV parser itself remains deterministic and safe; an LLM does not repair or commit rows silently.

Read [DataManagement.tsx](../frontend/src/pages/DataManagement.tsx), [imports.py](../backend/app/services/imports.py), and the `inspect_dataset` / `inspect_imports` tools in [registry.py](../backend/app/tools/registry.py).

### Page 4: Demand forecasting (`/forecasting`)

Choose a product or category, then 7, 14, 30, 60 or 90 days. Generate a forecast. The page shows observed sales, a historical/forecast boundary, predicted quantities, model comparison, selected model, validation metrics, separate test metrics when possible, and limitations.

Try **Wireless Mouse**, **7 days**. Ask: which model won on validation MAE, and how did it perform on the separate test block? A result with a nonzero error is expected; it is not a software defect.

The page's Generate forecast button calls a numerical API directly. To demonstrate an LLM selecting the forecasting tool, ask the same question in the assistant or control center.

Read [Forecasting.tsx](../frontend/src/pages/Forecasting.tsx), [services/forecasting.py](../backend/app/services/forecasting.py), [forecasting/models.py](../backend/app/forecasting/models.py) and [evaluation.py](../backend/app/forecasting/evaluation.py).

### Page 5: Restocking (`/restocking`)

Choose a product and review period. Calculate a recommendation. Inspect current stock, forecasted sales, safety units, lead time, reorder point, target stock, quantity, cost, coverage and possible stockout date.

Approve or reject only after reviewing the draft. Approval saves a local decision; it never contacts a supplier or places a real order. A zero recommended quantity is a valid result when stock already covers the target.

Read [Restocking.tsx](../frontend/src/pages/Restocking.tsx) and [restocking.py:calculate/create_recommendation/decide](../backend/app/services/restocking.py).

### Page 6: Alerts & risks (`/alerts`)

Switch between stockout risk, low stock, out of stock, potential overstock and slow movement. These are calculated from recorded stock and recent observed sales.

Stockout risk means estimated coverage is shorter than supplier lead time. It is a signal to investigate, not a guaranteed future event.

Read `Alerts()` in [Planning.tsx](../frontend/src/pages/Planning.tsx) and [inventory.py:inventory_summary](../backend/app/services/inventory.py).

### Page 7: Agent control center (`/agents`)

See all six role definitions and their tool counts. Enter an objective, start a run, and follow its measured events: routing, agent start, tool completion/failure and final state. Select prior runs in execution history.

Expand **Inspect shared state and structured tool outputs** to see the actual returned values and references. The timeline displays observable action summaries, not hidden model reasoning.

Try these different objectives:

- `Which products are low in stock?`
- `Forecast Wireless Mouse demand for 7 days.`
- `Prepare a purchasing plan for Wireless Mouse for 7 days.`
- `Validate my sales dataset and inspect recent import previews.`

Fallback uses different documented keyword paths. Live mode must show genuine model calls selecting those paths; a fallback timeline alone is not sufficient evidence for the Agentic AI viva.

Read [Agents.tsx](../frontend/src/pages/Agents.tsx), [hooks.ts](../frontend/src/hooks.ts), [graph.py](../backend/app/workflows/graph.py), and `AgentRun` / `AgentEvent` in [entities.py](../backend/app/models/entities.py).

### Page 8: AI assistant (`/assistant`)

Start a conversation, choose a suggested question, or type an inventory question. The assistant queues the same supervisor workflow; it is not a separate generic chatbot. Replies link to supporting execution history.

Example: `Forecast Wireless Mouse demand for 7 days.` Then ask `Why does this product need restocking?` The session retains messages; explicit product follow-ups can reuse prior product scope. Eight recent messages are available to subsequent live supervisor context. This is bounded session context, not unlimited memory.

Read [Assistant.tsx](../frontend/src/pages/Assistant.tsx), assistant handlers in [api.py](../backend/app/routes/api.py), and `execute_run()` in [graph.py](../backend/app/workflows/graph.py).

### Page 9: What-if scenarios (`/scenarios`)

Choose a product, demand percentage change, optional lead time and safety stock, and planning horizon. Compare the original and adjusted quantities, costs and risks.

Try **+20% demand**. This is a simulation: it does not update stock or create a purchase draft. It may generate or reuse a saved forecast artifact. In the assistant, a supported what-if query uses a simulation tool rather than an approval-capable action.

Read `Scenarios()` in [Planning.tsx](../frontend/src/pages/Planning.tsx), [restocking.py:scenario](../backend/app/services/restocking.py) and `simulate_scenario` in [registry.py](../backend/app/tools/registry.py).

### Page 10: Reports (`/reports`)

Review inventory, forecast and restocking reports. Filter by product and dates where appropriate, export CSV, or print. Recent graph runs provide grounded business summaries.

The insights report tool builds its numerical sentences deterministically from real outputs, even in live mode. The LLM selects the tool and coordinates work; it does not invent report arithmetic. Current recommendation status is separate from the historical snapshot produced by its original run.

Read `Reports()` in [Workspace.tsx](../frontend/src/pages/Workspace.tsx), report/export handlers in [api.py](../backend/app/routes/api.py), and `build_business_report` in [registry.py](../backend/app/tools/registry.py).

### Page 11: Settings (`/settings`)

Choose light, dark or system appearance and a default horizon. INR is the display currency. Inspect configured model, mode and tracing flags. API keys never appear in the frontend.

A configured key does not prove inference access. **Test connection** makes an explicit minimal provider request. An enabled tracing flag does not itself prove delivery; the separate trace verifier checks received remote spans.

Appearance/default horizon are browser preferences. The demo is publicly accessible without a deployment access token. Groq/Gemini/LangSmith keys stay only in backend configuration.

Read `Settings()` in [Workspace.tsx](../frontend/src/pages/Workspace.tsx), [Layout.tsx](../frontend/src/Layout.tsx), [styles.css](../frontend/src/styles.css), and [config.py](../backend/app/config.py).

## 5. Understand the six agents

All roles are declared in [definitions.py](../backend/app/agents/definitions.py). Specialist objectives become system instructions through [provider.py](../backend/app/agents/provider.py). Their tool implementations live in [registry.py](../backend/app/tools/registry.py).

| Agent | Its job | Permitted tools / output |
|---|---|---|
| Supervisor | Read the objective, choose the next relevant specialist, validate dependencies, inspect results and finish | Pydantic `RouteDecision`: allowed next agent, plan, scope and short action summary |
| Data Processing | Inspect persisted completeness and upload-validation summaries | `inspect_dataset`, `inspect_imports` |
| Inventory Analysis | Retrieve stock, value, movement, coverage and risk | `get_inventory_summary`, `get_low_stock_products`, `get_product_details` |
| Demand Forecasting | Request actual numerical model evaluation and predictions | `forecast_demand` |
| Restocking and Optimization | Use inventory and forecast results to calculate drafts or simulations | `calculate_restocking`, `simulate_scenario` |
| Insights and Reporting | Assemble labelled findings and artifact references from completed results | `build_business_report` |

The agent roles do not need six different foundation models. They can share one LLM while using different instructions, available tools and relevant state.

The application validates every route and tool request. The LLM cannot select arbitrary shell commands, Python, SQL, inventory writes or approvals. Tool arguments are bound to the validated run scope. A maximum of three tool requests is allowed per specialist; identical requests reuse existing results.

## 6. Follow one purchase-planning question through the code

Use: `Prepare a purchasing plan for Wireless Mouse for 7 days.`

1. [Assistant.tsx](../frontend/src/pages/Assistant.tsx) sends the question and session ID through the shared [API client](../frontend/src/api.ts).
2. [api.py:enqueue](../backend/app/routes/api.py) validates references, persists a queued `AgentRun`, and submits work to the bounded local thread queue.
3. [graph.py:execute_run](../backend/app/workflows/graph.py) loads the query, product, horizon and recent session messages into `WorkflowState`.
4. `build_graph()` runs the supervisor. In live mode, the selected provider requests a structured decision from the LLM. Local `OllamaProvider.route()` first obtains an LLM-generated plan, then the shared routing protocol asks the model to choose an eligible next specialist. In fallback, `fallback_plan()` supplies an explicitly labelled deterministic plan.
5. Conditional graph edges invoke the selected specialist. Live specialists call `select_tools()`; returned real tool calls must pass that role's allowlist.
6. Inventory returns observed records. Forecasting evaluates actual numerical models and persists a forecast. Their outputs enter `state['tool_results']`.
7. Restocking requires completed inventory and forecasting agents. It reuses the matching persisted forecast and calculates a pending draft. The verifier checks that the recommendation references the preceding forecast ID.
8. Insights calls the grounded report tool. The supervisor ends when the objective is complete or a bound/error stops execution.
9. Final status, final event and chat reply commit together. This prevents a completed reply from appearing before its final evidence is stored. The frontend also refreshes events when a fast run finishes.
10. Pending purchasing drafts produce `awaiting_approval`. Human approval/rejection happens through a separate explicit endpoint and local database status update.

This approval gate is an application-level human-review workflow. The graph does not use a durable suspended LangGraph interrupt/checkpointer. Restarted unfinished jobs are marked failed and must be resubmitted.

## 7. The numerical part, in plain language

### Forecast models

- **Moving average:** repeat the mean of the latest seven observed days. This is the baseline.
- **Holt-Winters:** fit additive trend and weekly seasonality when enough history exists.
- **Random Forest:** learn from lagged values, prior rolling statistics, weekday and month. Predict future steps recursively; do not feed future actual sales into later steps.

[features() and predict()](../backend/app/forecasting/models.py) implement these calculations. [evaluate()](../backend/app/forecasting/evaluation.py) uses chronological training/validation blocks and a separate test block when possible. It selects by validation MAE, using RMSE as a tie-breaker, and then refits on observed history for future predictions.

**MAE** is the average absolute prediction error. **RMSE** penalizes larger errors more strongly. **WAPE** divides total absolute error by total actual quantity and is undefined when actual total is zero.

[prepare_series()](../backend/app/services/forecasting.py) uses the latest contiguous complete daily segment. It does not silently turn missing dates into zero sales. Category forecasts require observations from every active member. Observed sales can understate true demand during stockouts. No fabricated uncertainty intervals are shown.

### Restocking example

Assume stock 20, expected daily sales 5, lead time 7 days, review period 30 days, safety stock 10 units, unit cost INR 100.

- Reorder point = `5 x 7 + 10 = 45`.
- Protection period = `7 + 30 = 37 days`.
- Target = `ceil(5 x 37 + 10) = 195`.
- Recommended order = `max(0, 195 - 20) = 175 units`.
- Estimated cost = `175 x 100 = INR 17,500`.
- Coverage = `20 / 5 = 4 days`, shorter than lead time, so expedited delivery should be reviewed.

This is a hand-calculated teaching example, not a fabricated database result. [calculate()](../backend/app/services/restocking.py) implements these rules. Incoming stock and backorders are assumed zero; safety stock is a fixed configured buffer, not a statistical service-level estimate. Lead time is counted once in the protection period.

## 8. Modes: what you can honestly demonstrate

| Mode | Behavior | What it proves |
|---|---|---|
| `fallback` | No LLM inference. Keyword routing plus real deterministic tools. | Numerical/business logic, state, persistence, events, approval and graph plumbing |
| `auto` | Attempts live when configured; failures can switch visibly to fallback. | Convenience/recovery; inspect each run's actual mode |
| `live` | Requires working inference; provider/route/tool-protocol errors fail clearly instead of switching to fallback. | Genuine AI only when the run succeeds with actual LLM/tool spans |

A real local model also qualifies as live LLM inference if integrated and verified. Local execution is different from deterministic fallback. The approved Ollama/Qwen integration has now passed full graph validation; the earlier installed-model probes alone were not sufficient.

## 9. LangSmith and proof for your examination

The root `.env` supplies opt-in tracing settings. The graph's root trace ID is correlated with the local workflow run UUID. Its metadata includes `workflow_run_id` and `session_id`; LangChain tool/model spans nest under the graph.

[scripts/verify_workflows.py](../scripts/verify_workflows.py) runs four objectives and checks remote root, node and tool evidence through the selective LangSmith Runs API. [service_verification.json](service_verification.json) records actual earlier fallback traces. A successful fallback trace is useful observability evidence, but it is not proof of an LLM's routing intelligence.

For a genuine live exam demonstration, verify all of the following after inference access/provider setup:

1. The app reports the actual configured provider/model and **live** run mode.
2. A strict-live inventory query succeeds and selects an inventory tool.
3. A forecast query follows a different path and invokes the numerical forecast tool.
4. Purchasing includes inventory, forecasting, restocking and insights, reuses shared forecast results and pauses for human review.
5. Dataset validation reaches the data agent. Together, the cases exercise all six roles.
6. LangSmith contains actual model-call spans plus node/tool spans, with no fallback events.
7. The assistant displays real referenced results, and protected approvals remain human-controlled.

Do not call a fake provider test or keyword routing 'live AI'. Do not publish hidden reasoning or API keys. Traces can include questions and business data; use synthetic exam data.

## 10. Source-reading order and demonstration checklist

Read in this order: [App.tsx](../frontend/src/App.tsx) -> [api.py](../backend/app/routes/api.py) -> [state.py](../backend/app/workflows/state.py) -> [graph.py](../backend/app/workflows/graph.py) -> [definitions.py](../backend/app/agents/definitions.py) -> [provider.py](../backend/app/agents/provider.py) -> [registry.py](../backend/app/tools/registry.py) -> relevant [services](../backend/app/services) and [forecasting algorithms](../backend/app/forecasting/models.py) -> [database models](../backend/app/models/entities.py).

For a short demo: show the mode badge; search inventory; preview an invalid CSV; forecast Wireless Mouse for seven days; run two different objectives; inspect events/shared state; review a draft; simulate +20% demand; switch theme; show a matching trace and explain exactly whether it contains live model calls.

Tests are in [backend/tests](../backend/tests), [frontend/tests](../frontend/tests) and [frontend/e2e/exam.spec.ts](../frontend/e2e/exam.spec.ts). The backend suite covers numerical correctness, import safety, agent routing/allowlists and strict-live failure. Browser tests use an isolated database and disable real credentials/tracing.

Known practical limits: one backend process, a two-thread/four-admission local queue, no durable job resume, broad agent forecasting/purchasing limited to five lowest-stock products, fixed-unit safety stock, and forecast snapshots that can become stale after record edits. See [TESTING.md](TESTING.md), [AGENT_DESIGN.md](AGENT_DESIGN.md) and [VIVA_GUIDE.md](VIVA_GUIDE.md) for more detail.

## 11. Local live demonstration now available

Root `.env` selects LLM_PROVIDER=ollama and AGENT_MODE=live. Settings identifies local Qwen and no cloud key is required for inference. See [ollama_live_verification.json](ollama_live_verification.json) for actual model-call counts, timings and trace URLs. Local planning and next-agent selection are separate model calls; eligible next choices obey dependencies, while full numerical outputs remain in shared state and bounded summaries enter the model context. Invalid plans have bounded model-driven repair; strict mode never substitutes a keyword plan.

On this machine the four verified runs took approximately 27 seconds (inventory), 112 seconds (forecast with extra context agents), 37 seconds (purchasing) and 13 seconds (data). These are measured examples, not latency guarantees. Keep Ollama running, allow cold-load time, and avoid concurrent model generation and browser tests during the demonstration. Fallback mode is the offline deterministic backup; local Qwen itself is genuine LLM inference.

## Running the same project in Docker

The verified Docker version uses the same six agents, API routes and React pages. Frontend: http://127.0.0.1:5175; API docs: http://127.0.0.1:8002/docs. The backend calls Windows Ollama at `host.docker.internal:11434`; native model weights stay on Windows. SQLite persists in a Docker volume, independently from the preserved native database. See [Docker handover](DOCKER_VERIFICATION.md) for startup commands, actual live traces, measured tests and screenshots.

## Current provider: Groq

Groq is now selected instead of local Qwen. The six agents and all pages described
above stay the same. The supervisor sends structured routing requests to Groq;
specialists select the existing safe tools using Groq native tool calling. The
backend performs all calculations and preserves shared state. Settings and the
top badge show **Groq - Live mode**; a configured key is separate from verified
connectivity. No OpenAI key, Ollama install or GPU is needed for the selected
Groq-hosted open-weight model. See [Groq setup and limits](GROQ_SETUP.md).
Historical Qwen screenshots/traces describe earlier verified runs, not Groq tests.
