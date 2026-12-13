# Render deployment

This deployment uses a single full-stack Docker web service plus PostgreSQL in
Singapore. React assets are compiled in `Dockerfile.render` and served by FastAPI;
frontend requests use relative `/api/v1` URLs. No separate frontend domain, local
Ollama or GPU is required. Local native startup and the two-container Compose
setup remain available independently.

## Current publication status

The free PostgreSQL database has been created and the explicitly approved native
records copied with matching digests. Render validated `render.yaml`. The actual
public web service is pending an approved source push and live runtime checks;
no public application URL is claimed yet. This document will be updated after
publication.

## Configuration

The web service must use:

- Runtime: Docker; Dockerfile `./Dockerfile.render`; build context repository root.
- Plan: **Free**; region: **Singapore**; one instance.
- Health path: `/api/v1/health`; container binds `0.0.0.0:$PORT` (default 10000).
- Automatic deploy trigger: off. Source/deployment updates are explicit.
- PostgreSQL: `inventory-assistant-db`, internal connection string in DATABASE_URL.
- APP_ENV=production; a private APP_ACCESS_TOKEN is mandatory.
- LLM_PROVIDER=groq; GROQ_MODEL=openai/gpt-oss-20b; AGENT_MODE=live.
- Groq output cap 512; per-workflow request cap 12; pacing 10 seconds; no automatic retries.
- LangSmith tracing enabled with the existing private US project configuration.
- CORS_ORIGINS can be empty for the same-origin frontend/API deployment.

Groq/LangSmith/DB/app secrets go only into the Render backend environment. The
Render control-plane API key must never be sent to the application. Local private
configuration is stored in ignored `.env.render`; the app access token is there
as APP_ACCESS_TOKEN. Do not paste keys into chat or commit these files.

On the hosted application, open **Settings**, enter the APP_ACCESS_TOKEN value
(without dotenv quotes) under **Deployment access token**, and select **Save tab
access**. The token stays in that tab's session storage. The public HTML/health/docs
are available without it; business API requests require it. This is existing
shared-token academic access protection, not multi-user identity management.

## Data preservation

The native `inventory.db` was copied through SQLite's online backup API into an
immutable ignored snapshot, then transferred to an EMPTY PostgreSQL database.
Source records remain intact. All 14 mapped application table digests matched,
including 60 products, 43,800 sales records, 40 forecasts, 26 recommendations,
43 agent runs, their events, and existing chat history.

`scripts/migrate_to_postgres.py` applies real Alembic migrations through the
explicit target connection, uses a transaction, refuses populated targets,
verifies all copied digests and repairs PostgreSQL serial sequences. It does not
reset, merge or overwrite records. Never rerun a transfer against this populated
cloud database. Local Docker/native copies and the cloud copy evolve independently.

## Free-tier limitations

The selected database expires **12 January 2027 at 14:10 UTC**. The user explicitly
selected this 30-day exam option. Back up any NEW hosted records before expiry;
the existing local copies do not automatically receive cloud edits. No paid
upgrade, persistent disk or autoscaling was enabled.

Free Render web services idle after 15 minutes and have an ephemeral filesystem;
this is why SQLite is refused on Render. Expect cold starts and limited CPU.
The local 512 MB / 0.1 CPU test successfully evaluated all three forecast models;
the seven-day example took 58.2105 seconds under those limits. After limiting
numerical-library threads, measured local cold startup was 87.788 seconds.
These are local constrained measurements, not hosted capacity guarantees.

See [Render free-tier documentation](https://render.com/docs/free). Free resources
still count toward the workspace's included bandwidth/build usage. No paid plan
or billing configuration is changed by this setup.

The queue remains single-process and interrupted jobs fail rather than resume.
Open the exam application ahead of the demonstration and prefer focused queries.
Groq organization quotas are shared with other apps; no extra inference tests
were used for this Render deployment preparation.

## Verification and evidence

- [Render Blueprint validation](render_blueprint_verification.json)
- [Approved cloud data transfer](render_data_transfer_verification.json)
- [Predeployment API/PostgreSQL checks](render_predeployment_verification.json)
- Backend regression: 56 tests passed; frontend: eight tests and lint passed.
- Local API checks passed for CRUD, CSV validation/confirmation, all three
  forecasting models, explicit human approval, non-mutating scenario and
  preservation on repeated demo seed.
- The migration helper's refusal of a populated PostgreSQL target was verified.
- Public browser/API verification is pending deployment; no success is fabricated.

No LLM request is needed to inspect settings or existing results. **Test
connection** and **Run workflow** each consume live Groq quota. Existing verified
Groq trace evidence is documented separately in [GROQ_SETUP.md](GROQ_SETUP.md).
