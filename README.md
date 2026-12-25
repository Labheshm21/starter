# Invoice starter

FastAPI + Pydantic API, Postgres in Docker, and a Next.js TypeScript page.

Needs Docker, [uv](https://docs.astral.sh/uv/) and Node.js 22+.

## Run

Start each part from the repository root, the API and the page in their own terminals.

**1. Database** (host port 5433, seeded with 5 invoices on first start)

```
docker compose up -d --wait
```

**2. API** at http://127.0.0.1:8000 (interactive docs at `/docs`)

Get an API key at https://build.nvidia.com. Copy `backend/.env.example` to `backend/.env` and put the
key in it as `NVIDIA_API_KEY`. Only the analyze endpoint needs the key.

```
cd backend
uv sync
uv run --env-file .env uvicorn app.main:app --reload
```

Restart the API after changing `.env`.

**3. Page** at http://localhost:3000

```
cd frontend
npm install
npm run dev
```

**Analyze** on a row calls the analyze endpoint and shows the result there.

http://localhost:3000/replies takes a customer's reply about an invoice. The LLM labels each part of it
and `backend/app/rules.py` decides the action and whether a person is needed. A payment counts as found
when the reply names exactly one invoice, such as "invoice 4", and its status is `paid`. If anything
fails, the page shows "Needs review". Nothing is sent or saved.

http://localhost:3000/drafts checks draft invoices against their work orders and contracts. The checks
are plain Python in `backend/app/checks.py`. The data is in `db/drafts.sql`. A database created before
that file existed needs it loaded once, after `docker compose up -d --wait`:

```
docker compose exec -T db psql -U starter -v ON_ERROR_STOP=1 --single-transaction -f /docker-entrypoint-initdb.d/drafts.sql
```

## Endpoints

| Endpoint | Returns |
|---|---|
| `GET /invoices` | All invoices |
| `POST /invoices/{id}/analyze` | `summary`, `category`, `needs_review`, `review_reasons` |
| `POST /replies/analyze` with `{"message": "..."}` | A list of `type`, `quote`, `action`, `needs_person` |
| `GET /drafts` | Each draft invoice's status, checks and notes |

```
curl -X POST http://127.0.0.1:8000/invoices/5/analyze
```

In Windows PowerShell, use `curl.exe`.

Both analyze endpoints use a model on NVIDIA's hosted API and validate its output with Pydantic. Each attempt
times out after 30 seconds. Timeouts, connection errors, rate limits, 5xx responses and invalid
output are retried once; if there is still no valid answer, the API returns 502. The timeout
and prompts are at the top of `backend/app/llm.py`.

## Check

```
cd backend
uv run pytest     # fake LLM response; needs no database or API key
uv run mypy

cd ../frontend
npm run typecheck
```

The first `pytest` run can take a minute or two while Python compiles the dependencies.

## Settings

| Variable | Used by | Default |
|---|---|---|
| `NVIDIA_API_KEY` | API | none |
| `LLM_MODEL` | API | `nvidia/nemotron-3.5-lightning-30b-a3b` |
| `DATABASE_URL` | API | `postgresql://starter:starter@127.0.0.1:5433/starter` |
| `API_URL` | Page | `http://127.0.0.1:8000` |

The files in `db/` run only on an empty database. To reapply them, deleting all data:
`docker compose down -v`, then `docker compose up -d --wait`.
