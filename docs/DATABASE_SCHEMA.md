# Database schema

Source: `backend/app/models/entities.py`; migration: `backend/migrations/versions/0001_initial.py`.
Fourteen business/audit tables plus `alembic_version` were inspected locally (15 total).

```mermaid
erDiagram
    categories ||--o{ products : categorizes
    suppliers ||--o{ products : supplies
    products ||--o{ historical_sales : records
    products ||--o{ inventory_movements : audits
    products ||--o{ forecast_runs : forecasts
    categories ||--o{ forecast_runs : aggregates
    forecast_runs ||--o{ forecast_predictions : contains
    products ||--o{ restocking_recommendations : recommends
    forecast_runs ||--o{ restocking_recommendations : supports
    chat_sessions ||--o{ chat_messages : contains
    chat_sessions ||--o{ agent_runs : groups
    agent_runs ||--o{ agent_events : emits
    agent_runs ||--o{ chat_messages : grounds
```

Products have unique SKU, category/supplier foreign keys, stock buffers, lead time, description, archive flag and timestamps. Prices use Numeric(12,2) and Decimal. Check constraints reject negative stock, price and lead-time values. Archived products preserve sales, movements and prior artifacts; normal lists exclude archives. Initial demo balances are snapshots, not retrospective movements.

Sales are daily observed product totals with a unique `(product_id, sale_date)` key and nonnegative units/prices. Zero-sales days are explicit rows; missing dates remain missing. A category daily total is eligible only when all active members have an observation.

Forecast runs persist full evaluation/prediction payload and the full source-series fingerprint, plus normalized daily prediction rows. Recommendations reference forecast runs and products and record immutable calculation snapshots plus a separately updated pending/approved/rejected status. Approval never alters stock or inserts an external purchase.

Agent runs persist queued/running/completed/failed/awaiting_approval state and final shared-state JSON. Events persist measured durations and concise summaries. Chat messages reference session and run. Eight recent messages can inform subsequent live routing.

Import history stores SHA-256 file checksum, type, validation report, first ten preview rows and full typed staged rows. Confirmation conditionally claims a preview in the same transaction as writes. Database uniqueness prevents repeated business records even across different file checksums. Imports create records only; no destructive bulk overwrite is provided. Old preview rows are retained locally; production needs a retention policy.

Application settings has a key/JSON value schema reserved for server settings; current user theme and default horizon are browser-local preferences. Runtime logs are rotated and ignored by Git.

Use `python -m alembic upgrade head` before starting. Future model changes require a new explicit Alembic migration; never edit applied revisions on an existing deployment. PostgreSQL URLs are normalized to the psycopg dialect. SQLite runs with foreign_keys=ON and a 10-second busy timeout. PostgreSQL runtime was not verified locally.
