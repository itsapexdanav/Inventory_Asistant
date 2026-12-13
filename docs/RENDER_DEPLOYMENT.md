# Render deployment

This deployment uses a single full-stack Docker web service plus PostgreSQL in
Singapore. React assets are compiled in `Dockerfile.render` and served by FastAPI;
frontend requests use relative `/api/v1` URLs. No separate frontend domain, local
Ollama or GPU is required. Local native startup and the two-container Compose
setup remain available independently.

## Live application

**https://inventory-assistant-e55b.onrender.com**

Verified live on 13 December 2026. Public health: `/api/v1/health`; API docs:
`/docs`. Source commit `7893a29fa3ac7993dc6667ab7f1c3c99023bc776` deployed in
141.486 seconds, including image build and rollout. Web service and PostgreSQL
are both on the **Free** plan in Singapore; auto-deploy is off.

The demo is now intentionally open to everyone. No access token, sign-in or
Settings step is required. Visitors can read/edit demo records and run the AI
workflows using the owner's shared Groq quota. Existing rate limits, bounded
workflow admission, Groq budgets and explicit local-draft approval remain.
Provider keys and database credentials are still backend-only.

[Render service dashboard](https://dashboard.render.com/web/srv-dcfaoputlv9c73cv0iq0).

## Configuration

The web service must use:

- Runtime: Docker; Dockerfile `./Dockerfile.render`; build context repository root.
- Plan: **Free**; region: **Singapore**; one instance.
- Health path: `/api/v1/health`; container binds `0.0.0.0:$PORT` (default 10000).
- Automatic deploy trigger: off. Source/deployment updates are explicit.
- PostgreSQL: `inventory-assistant-db`, internal connection string in DATABASE_URL.
- APP_ENV=production; public demo access without APP_ACCESS_TOKEN.
- LLM_PROVIDER=groq; GROQ_MODEL=openai/gpt-oss-20b; AGENT_MODE=live.
- Groq output cap 512; per-workflow request cap 12; pacing 10 seconds; no automatic retries.
- LangSmith tracing enabled with the existing private US project configuration.
- CORS_ORIGINS can be empty for the same-origin frontend/API deployment.

Groq/LangSmith/DB/app secrets go only into the Render backend environment. The
Render control-plane API key must never be sent to the application. Local private
provider/database configuration stays in ignored `.env.render`; no access token
is generated or stored. Public HTML, APIs and workflows are accessible directly.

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
- The original protected rollout checked 401 access before the owner requested an open demo. Current anonymous checks are recorded in the open-access update below.
- All 14 cloud table digests still matched after verification. Hidden env-file
  paths and missing API/assets returned 404, never the SPA page.
- Public browser check passed in 22.3 seconds (30.1 seconds with runner): token
  entry, all eleven pages, SPA reload, Groq live flags and dark/mobile layout.
  POST requests were blocked; zero extra Groq inference calls were used.
- Groq and LangSmith are configured on Render; actual inference was deliberately
  not repeated from the hosted service to conserve quota. Existing real Groq
  model/trace evidence remains in GROQ_SETUP.md; hosted live inference is not
  misrepresented as tested.

No LLM request is needed to inspect settings or existing results. **Test
connection** and **Run workflow** each consume live Groq quota. Existing verified
Groq trace evidence is documented separately in [GROQ_SETUP.md](GROQ_SETUP.md).

## Public evidence

- [Live API verification](render_live_verification.json)
- [Actual public browser verification](render_live_browser_verification.json)
- [Resource and deployment IDs](render_resources.json)
- [Live settings screenshot](screenshots/render-live-01-settings.png)
- [Live overview screenshot](screenshots/render-live-02-overview.png)
- [Live mobile screenshot](screenshots/render-live-03-mobile.png)

The seven Docker/Groq/Render source commits and final verification documentation
were pushed only after explicit user approval. Secrets and private env files stay
ignored. The native database and prior two-container application were not reset.
Future code changes require an explicit deploy because auto-deploy is disabled;
use the Render dashboard's Manual Deploy action when ready.

## Open-access update

The owner explicitly requested removing the deployment-token requirement. The
backend gate/startup requirement, frontend token form/header handling and Render
environment variable are removed. Earlier protected-deployment JSON/screenshots
remain historical evidence; current anonymous checks are recorded separately.
Anonymous users can also mutate demo data and spend the shared Groq quota. No
provider secret is exposed, and strict live mode/rate limits/human approvals stay.

Open access was deployed on commit `9d14366`. A fresh browser with no credentials
passed all eleven pages and theme/mobile checks in 31.2 seconds; the token field
was absent. Anonymous config/products/agent definitions/chat sessions/CSV reads
returned 200. The Render token variable is absent; provider secrets and private
env-file paths remain protected. No inference requests were made during checks.

- [Anonymous public API evidence](render_public_access_verification.json)
- [Fresh-browser anonymous evidence](render_public_live_browser_verification.json)
- [Settings without the token form](screenshots/render-public-live-01-settings.png)
- [Open public overview](screenshots/render-public-live-02-overview.png)
- [Open public mobile view](screenshots/render-public-live-03-mobile.png)
