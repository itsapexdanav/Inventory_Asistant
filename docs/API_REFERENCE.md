# API reference

Base URL: `http://127.0.0.1:8000/api/v1`. Interactive OpenAPI: `/docs`.

All request bodies are validated by Pydantic. Product pages, forecasts, import previews and queued/run responses have explicit response schemas. Configuration returns availability flags only. The current demo APIs are public and require no access token or Authorization header. Provider keys remain backend-only; request/size limits, workflow bounds and explicit purchase approval still apply.

| Method | Path | Behavior |
|---|---|---|
| GET | `/api/v1/health` | Health |
| GET | `/api/v1/config` | Config Status |
| POST | `/api/v1/system/llm-check` | Llm Check |
| GET | `/api/v1/catalog` | Catalog |
| GET | `/api/v1/dashboard` | Dashboard |
| GET | `/api/v1/products` | Products |
| POST | `/api/v1/products` | Add Product |
| GET | `/api/v1/products/{pid}` | Product |
| PUT | `/api/v1/products/{pid}` | Edit Product |
| DELETE | `/api/v1/products/{pid}` | Archive Product |
| GET | `/api/v1/products/{pid}/movements` | Movements |
| POST | `/api/v1/data/seed` | Seed Data |
| POST | `/api/v1/data/preview/{kind}` | Import Preview |
| POST | `/api/v1/data/imports/{identifier}/confirm` | Import Confirm |
| GET | `/api/v1/data/imports` | Imports |
| GET | `/api/v1/data/sample/{kind}` | Sample |
| GET | `/api/v1/forecasts` | Forecasts |
| POST | `/api/v1/forecasts` | Forecast |
| GET | `/api/v1/forecasts/{identifier}` | Get Forecast |
| GET | `/api/v1/forecasts/{identifier}/metrics` | Forecast Metrics |
| GET | `/api/v1/restocking` | Recommendations |
| POST | `/api/v1/restocking` | Restock |
| POST | `/api/v1/restocking/{identifier}/decision` | Decision |
| POST | `/api/v1/scenarios` | What If |
| GET | `/api/v1/agents/definitions` | Definitions |
| GET | `/api/v1/agents/runs` | Runs |
| POST | `/api/v1/agents/runs` | Run Agents |
| GET | `/api/v1/agents/runs/{identifier}` | Run Status |
| GET | `/api/v1/agents/runs/{identifier}/events` | Events |
| GET | `/api/v1/assistant/sessions` | Sessions |
| POST | `/api/v1/assistant/sessions` | New Session |
| GET | `/api/v1/assistant/sessions/{identifier}/messages` | Messages |
| POST | `/api/v1/assistant/query` | Chat |
| GET | `/api/v1/reports/{kind}` | Report |
| GET | `/api/v1/reports/{kind}/csv` | Export Csv |

## Common flows

Product create/update body:

```json
{"sku":"NEW-001","name":"New product","category_id":1,"supplier_id":1,"current_stock":10,"minimum_stock":5,"safety_stock":3,"unit_cost":"100.25","selling_price":"150.50","supplier_lead_time_days":7}
```

`POST /forecasts`: `{"product_id":2,"horizon":7}`; choose exactly one product_id or category_id. Horizons: 7/14/30/60/90. Returns 201 with historical values, forecast points, real model comparisons, separate test metrics where available, warnings and limitations.

`POST /restocking`: `{"product_id":2,"horizon":30}`. Returns a pending draft. `POST /restocking/{id}/decision`: `{"decision":"approved","confirm":true}` or rejected. A second decision is rejected. Approval does not modify stock.

`POST /scenarios`: `{"product_id":2,"horizon":30,"demand_change":20,"lead_time":7,"safety_stock":15}`. Returns baseline, adjusted calculations and cost difference; no inventory movement or purchase draft. Forecast artifacts may be generated.

CSV: multipart file to `/data/preview/inventory` or `/data/preview/sales`; inspect errors and up to ten preview rows; `POST /data/imports/{id}/confirm?confirm=true`. UTF-8, 5 MB, 50,000 rows maximum. Missing fields, invalid types/dates, negative quantities, duplicates and unknown references are rejected. Validated previews are staged in import_history; no inventory/sales is written before confirmation.

`POST /data/seed?confirm=true` only loads synthetic data into an empty product table. Existing records are preserved. Inventory delete is an archive operation and requires `?confirm=true`. Sales history remains.

Agent execution: `POST /agents/runs` with `{"query":"Show low-stock products"}` returns 202/id. Optional product_id, horizon and session_id constrain scope. Poll `/agents/runs/{id}` and `/agents/runs/{id}/events`. Status progresses queued -> running -> completed/failed/awaiting_approval. The two-thread local queue accepts four in-flight runs. Persistent event history is available even after completion.

Chat: create session with `POST /assistant/sessions`, then `POST /assistant/query` with `{"query":"Forecast Wireless Mouse demand for 7 days","session_id":"<id>"}`. Poll the run, retrieve session messages and inspect supporting tool output. Eight recent messages feed live context; fallback retains a prior product only for explicit product follow-ups.

Reports support CSV download with optional `product_id`, `start`, `end` filters where relevant. Forecast filters apply to prediction dates; restocking filters apply to calculation reference date. Inventory reports use current records. CSV formula-prefix characters are escaped for spreadsheet safety.

## Errors and operational limits

- 401: missing/invalid shared deployment token.
- 404: requested referenced artifact/session not found.
- 409: uniqueness or referential database conflict; no SQL details exposed.
- 413: body Content-Length exceeds 6 MB.
- 422: typed input, unsupported horizon, business validation or missing confirmation.
- 429: workflow admission full or production per-IP request limiter exceeded.
- 500: sanitized service failure.

Forecasting runs in a synchronous worker handler; long graph runs are queued. The local graph queue is not a durable task broker. Restart marks queued/running runs failed; submit again. Use one process only. API defaults are designed for an academic local demo, not untrusted high-volume public use.
