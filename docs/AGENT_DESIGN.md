# Agent design

Exactly six application roles are declared in `backend/app/agents/definitions.py`. Their objectives serve as specialist system instructions. The common provider prompt treats user queries, tool results and product names as untrusted data and forbids arbitrary code, SQL, writes and approvals.

| Role | Permitted tools | Output |
|---|---|---|
| Supervisor | Structured RouteDecision, no arbitrary tools | next_agent, execution_plan, product_id, horizon, concise action_summary |
| Data Processing | inspect_dataset, inspect_imports | record counts, missing daily dates, validation errors and preview status |
| Inventory Analysis | get_inventory_summary, get_low_stock_products, get_product_details | observed stock/value, trailing-sales coverage and risks |
| Demand Forecasting | forecast_demand | model comparisons, predictions, held-out metrics, warnings, forecast references |
| Restocking and Optimization | calculate_restocking, simulate_scenario | calculated pending drafts or simulations; no approval capability |
| Insights and Reporting | build_business_report | labelled grounded findings and supporting artifact references |

```mermaid
flowchart TD
    Start --> Supervisor
    Supervisor -->|validated conditional choice| Data[Data Processing]
    Supervisor --> Inventory[Inventory Analysis]
    Supervisor --> Forecast[Demand Forecasting]
    Supervisor -->|inventory + forecasting completed| Restock[Restocking and Optimization]
    Supervisor -->|prior specialist complete| Insights[Insights and Reporting]
    Data --> Supervisor
    Inventory --> Supervisor
    Forecast --> Supervisor
    Restock --> Supervisor
    Insights --> Supervisor
    Supervisor -->|done| Finish
    Finish -->|pending drafts| Human[Review / approve / reject]
    Human --> Local[Save local decision]
```

`RouteDecision` is a Pydantic schema with literal agent names. `validate_next()` rejects invalid targets, repeated completed agents and missing dependencies. The supervisor is called again after each successful specialist and can choose the next useful role based on shared results. In auto mode, a recoverable live routing/tool-protocol failure explicitly switches the run to fallback, creates a warning/event and continues with deterministic tools. Explicit live mode instead fails with a sanitized actionable error and never substitutes fallback. Business tool errors have bounded retry attempts; exhaustion marks the run failed. Model requests have timeouts and no hidden retries. No hidden reasoning is requested or saved.

State (`workflows/state.py`) includes query, session, conversation context, product scope, horizon, plan, completed/current agent, outputs, warnings, errors, steps/retries, approval status and final report. `MAX_AGENT_STEPS` limits supervisor visits; LangGraph has a corresponding recursion bound. Each specialist can request at most three zero-argument tools bound to the validated run scope. Repeated identical tool names reuse their result. Scope arguments are not accepted from model tool calls, so the LLM cannot escape the run scope through invented arguments.

Live mode uses the selected Groq/Gemini/Ollama LangChain model with structured output for routing and `bind_tools(..., tool_choice='any')` for specialist choices. A deterministic provider double in tests verifies this protocol without making API calls. These tests are not evidence of live Gemini availability. Insights use a deterministic report tool for grounded numerical prose; there is no free-form LLM report generation.

Fallback routing is intentionally understandable: validation?data; purchasing?inventory/forecasting/restocking/insights; forecasting?forecasting/insights; inventory?inventory/insights. What-if queries invoke a simulation tool rather than create a recommendation. Broad forecasts/recommendations are explicitly scoped to the five lowest-stock active products. Prefer an explicit product for an exam demo.

Events store actual agent, tool, success, type, duration and timestamps. Local run IDs correlate with LangSmith `workflow_run_id` metadata. LangSmith tracing uses SDK environment variables loaded from the root .env; verify remote delivery separately. Stored snapshots describe the run's historical inputs and may differ from later edited stock.

Credentialed verification: LangSmith received four full fallback trace trees covering supervisor plus all five specialists. Real Gemini model discovery succeeded, but inference was denied (HTTP 403, project free tier unavailable). User selected fallback; no inference success or live routing is claimed. See service_verification.json and provider_status.json.


## Approved local Qwen provider

`create_provider()` selects `GroqProvider`, Gemini or `OllamaProvider` from validated settings. Both reuse `ModelProvider` prompts, tool validation and graph state. Local Qwen generates a complete specialist plan in a separate native JSON-schema model call; subsequent model calls select the eligible next agent. This avoids confusing a future required role with one whose dependencies permit immediate execution. The model selects plans, never fallback_plan(). All local plans include final reporting; no run executes every role by default.

`agents/context.py` bounds the model-visible context while the graph/database retain full actual tool outputs. It retains all eight recent session messages, forecast references and numerical totals, and summarizes long lists/time series with explicit counts. Native tool calls still pass the role allowlist and zero-argument schema. Model output is non-thinking; only observable action summaries are persisted.

Local verification succeeded for all six roles in strict live mode; remote LangSmith trace trees contain 32 ChatOllama LLM spans with zero LLM errors plus corresponding tools. See ollama_live_verification.json. Gemini's earlier account restriction remains a separate unresolved provider issue. Local 4B planning can add context agents; inspect actual paths and allow for measured latency. No mathematical service or human approval capability was moved into the LLM.

## Active Groq free-tier provider

`GroqProvider` uses ChatGroq with GPT-OSS 20B, strict native JSON-schema routing,
zero SDK or semantic-repair retries, and native specialist tool calls. Empty tool
argument schemas explicitly forbid additional properties; scope stays bound by
the server. Invalid actions still fail validation; arguments are never silently
removed. Provider errors are sanitized before persistence.

An in-memory limiter is shared across model instances in one process (10-second
spacing), output defaults to 512 tokens, and each workflow has a 12-call cap.
The callback blocks before dispatch when the budget is exhausted. Model responses
exclude reasoning. Once all specialists in the LLM-selected plan have completed,
the supervisor closes that validated state without an extra finish-only API call.
It still invokes the model for planning and next-specialist selection; this is
not fallback routing. See [Groq setup](GROQ_SETUP.md) for current measured evidence.
