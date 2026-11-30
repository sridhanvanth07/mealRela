# Vercel deployment

## Same-origin Vercel Services setup

The root [`vercel.json`](../vercel.json) defines two services from this monorepo: `backend/` uses Vercel's FastAPI framework, and `frontend/` uses Vite. The rewrite sends `/api/...` requests to FastAPI and all other paths to the React app. The frontend's `/api/v1` base URL is same-origin, so no `VITE_API_BASE_URL`, CORS origin, or second Vercel project is required for this deployment configuration. If the backend moves to another host, configure `BACKEND_CORS_ORIGINS` with the frontend's exact origin.

`backend/main.py` exposes the FastAPI instance as `main:app` when the service root is `backend/`; Python 3.12 is selected by `backend/.python-version`. FastAPI dependencies remain in `backend/requirements.txt`.

## No-database hackathon demo

With `DATABASE_URL` absent, backend startup selects SQLite under the function's temporary directory, creates the current SQLAlchemy schema, and inserts the demo provider, donation, four kitchens, and three volunteers. These are actual database operations. The API generates a random per-process handover-code secret and `/api/v1/health` returns `storage_mode: "ephemeral_demo"`; the frontend status badge labels the data as temporary.

Vercel function storage is read-only except for temporary storage, and instances are isolated. Demo data can reset on cold starts or differ between scaled instances. This mode is for a short hackathon demonstration only; it is not durable or shared and must not be used for real donations.

## Persistent database mode

For shared, durable data, provide both variables to the backend Vercel service:

```text
DATABASE_URL=postgresql+psycopg://<user>:<password>@<host>:5432/<database>
HANDOVER_CODE_SECRET=<unique-random-secret-at-least-32-characters>
```

Use a managed PostgreSQL database reachable from Vercel and store credentials in encrypted deployment variables. The backend refuses to start if a database URL is configured without a handover secret. Apply migrations to that database with `alembic upgrade head` before switching to persistent mode. Alembic refuses to use ephemeral demo storage as a migration target.

## Environment variable reference

| Variable | Required? | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | No for demo; yes for persistent mode | SQLAlchemy connection string. |
| `HANDOVER_CODE_SECRET` | Generated for demo; required with `DATABASE_URL` | Signs provider and recipient handover codes. Keep unique and private. |
| `BACKEND_CORS_ORIGINS` | No for same-origin Vercel Services | Comma-separated explicit browser origins; defaults to local Vite origins. |
| `ALLOCATION_ACCEPTANCE_TIMEOUT_MINUTES` | No | Offer response timeout; default `30`. |
| `ALLOCATION_EXPIRY_POLL_SECONDS` | No | Local persistent-mode worker interval; default `30`. Serverless Vercel does not start that worker. |
| `VITE_API_BASE_URL` | No for root Vercel Services routing | Frontend API base URL; default `/api/v1`. |
| `BACKEND_HOST`, `BACKEND_PORT` | No | Local Uvicorn binding; Vercel owns the serverless listener. |

`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_PORT` are for local Docker Compose. `MEALRELAY_TEST_DATABASE_URL` is only for the isolated PostgreSQL test workflow. Vercel injects its own variables such as `VERCEL` and `VERCEL_URL`.

## Smoke checks

After deployment, open `/docs` and `/api/v1/health` on the Vercel project domain. Health should report `database: "connected"` and either `storage_mode: "ephemeral_demo"` or `"persistent"`. Open the homepage, confirm the API badge, then load the provider, NGO, volunteer, and admin pages. In ephemeral mode, remember that records may disappear or differ across requests routed to different function instances.

Vercel's FastAPI runtime recognizes an exported `FastAPI` application at supported entrypoints; this repository provides `backend/main.py` for the backend service root. See [Vercel FastAPI deployment](https://vercel.com/docs/frameworks/backend/fastapi), [Python runtime](https://vercel.com/docs/functions/runtimes/python), and [Vercel Services routing](https://vercel.com/docs/services/routing).
