# Architecture

```mermaid
flowchart LR
    User[Student / operator] --> UI[React TypeScript SPA]
    UI -->|REST and polling| API[FastAPI /api/v1]
    API --> Services[Inventory / import / forecast / restock services]
    API --> Queue[Bounded local run queue]
    Queue --> Graph[LangGraph shared state]
    Graph --> Supervisor[Supervisor Agent]
    Supervisor --> Specialists[Five specialist agents]
    Specialists --> Tools[Allowlisted typed tools]
    Tools --> Services
    Services --> DB[(SQLAlchemy SQLite / PostgreSQL)]
    Supervisor --> Gemini[Selected Gemini / local Ollama provider]
    Specialists --> Gemini
    Graph -. opt-in callbacks .-> Smith[LangSmith US]
    Graph --> Events[Persistent execution events]
    Events --> DB
    DB -->|polling| UI
    UI --> Approval[Human approval API]
    Approval --> Drafts[Local purchase drafts only]
```

Frontend is `frontend/src`: layout, API client, shared UI, typed data and lazy-loaded pages. Query cache owns server state; forms validate with Zod and React Hook Form. Native controls and Radix dialogs support keyboards and focus management. CSS variables drive persisted light/dark/system themes; charts use the same surface/foreground tokens.

Backend `routes/api.py` handles transport and delegates to separate services. `models/entities.py` defines persistence; frozen Alembic revision 0001 creates the schema. Numerical forecasting is separate from LLM orchestration. Synchronous FastAPI handlers run in worker threads, and queued graph work runs in two dedicated threads. The queue rejects admission above four runs; forecasting does not run on the async event loop. SQLite busy timeout and foreign keys are enabled.

Graph control, schemas and tools live in `workflows/`, `agents/` and `tools/`. The supervisor returns to a conditional edge after each specialist. Bounded steps, retries and dependency validation prevent arbitrary routing. A persisted recommendation approval gate implements human oversight; this is an application-level gate, not a suspended LangGraph interrupt.

Root environment resolution is independent of working directory. Secret-bearing settings never serialize to the client. API configuration exposes only availability flags, model and project names. Rotating runtime logs omit bodies and credentials; local events contain concise action summaries. LangSmith can contain query/tool data and is separately opt-in.

Persistence includes final graph state, event history, forecast details, import previews and chat messages. Eight recent conversation messages enter subsequent live supervisor context. Fallback resolves a prior product scope for explicit follow-ups such as "this product". There is no durable distributed queue or checkpoint-resume support: restart marks unfinished runs failed. Use one backend process.

Security boundaries: read-only business tools except creation of forecast and pending recommendation artifacts; no inventory mutations or approval tools. User writes use explicit APIs, schema validation and confirmation gates. CSV values are untrusted; exports escape formula prefixes. Production uses a shared bearer token and a per-process 240-request/minute/IP limiter. Request size headers cap at 6 MB; CSV reads cap at 5 MB. Reverse proxies should impose body and connection limits too.

Explicit live mode fails on provider errors; auto mode permits labelled fallback. Backend tests and isolated browser servers explicitly clear real provider keys and disable tracing so configured developer credentials cannot be consumed by deterministic tests. Current credentialed verification confirmed LangSmith graph/tool delivery for all six roles in fallback; Gemini inference was blocked by project free-tier access and is not verified.

Current local provider is Ollama/Qwen, with Gemini retained behind create_provider(). Full native local model calls are traced through ChatOllama/LangChain. The local provider first asks the model for its required-role plan, then uses separate model next-step decisions subject to graph dependencies. Small-model context is bounded by agents/context.py without deleting full shared results. Strict live execution, all six roles and remote model/tool traces are now verified.

## Active Groq deployment path

The provider factory now selects Groq by default. FastAPI/LangGraph call the hosted
Groq API over HTTPS; Docker and cloud deployments no longer require a Windows
host or Ollama model server. Gemini/Ollama remain optional provider choices.
The graph, database contracts, six agents, numerical tools, approval gate and
LangSmith instrumentation are unchanged. Quota controls are process-local and
must not be treated as distributed account-wide enforcement.
See [Groq configuration](GROQ_SETUP.md).
