# Todo API (FastAPI + PostgreSQL)

A production-structured todo API: async FastAPI, PostgreSQL via SQLAlchemy 2.0,
JWT auth with real login/logout/refresh (logout revokes the token via a
blocklist table, not just client-side deletion), Alembic migrations, Docker,
and a free-tier deploy config for Render.

Tested end-to-end locally (register → login → create/list/update/delete todo →
logout → confirm the revoked token is rejected → refresh).

## A note on "1 million users, free, production ready"

Those three don't fit together, and it's worth being upfront about that rather
than shipping something that quietly breaks under load:

- **Free hosting tiers exist to support demos and side projects.** Render's,
  Railway's, and Fly.io's free web-service allowances give you a small
  fraction of a CPU core and a few hundred MB of RAM, and free Postgres
  instances (Neon, Supabase, Render) cap connections around 20–100 and often
  pause or expire after inactivity. None of that holds up under real
  concurrent load from a million users — you'd see timeouts and connection
  exhaustion long before you got there.
- **What "production ready" *does* mean here**, and what's actually built in:
  async request handling, connection pooling with sane limits, indexed
  queries on the hot path (todos filtered by owner), stateless JWT auth with
  real revocation, schema migrations instead of ad-hoc table changes, CORS
  configuration, and no secrets hardcoded into source.
- **The path to real scale** is swapping infrastructure, not rewriting the
  app: a paid Postgres tier with read replicas and PgBouncer for connection
  pooling, running multiple app instances behind a load balancer, and
  (eventually) a cache layer like Redis for hot reads. The code here doesn't
  need to change for that — it's already async and stateless — but it does
  need real, paid infrastructure sized to the traffic.

If your actual goal is "usable app for me or a small group, deployed for
free," this gets you there directly.

## Local development

```bash
cp .env.example .env
# edit .env if you want, defaults work with Docker Compose

docker compose up --build
```

API is now at `http://localhost:8000`, interactive docs at `/docs`.

Without Docker, against your own Postgres:

```bash
pip install -r requirements.txt
export DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/tododb
export SECRET_KEY=$(openssl rand -hex 32)
alembic upgrade head
uvicorn app.main:app --reload
```

## API overview

| Method | Path            | Auth | Description                     |
|--------|-----------------|------|----------------------------------|
| POST   | /auth/register  | no   | Create an account               |
| POST   | /auth/login     | no   | Get access + refresh tokens (form fields: `username`=email, `password`) |
| POST   | /auth/refresh   | no   | Exchange a refresh token for a new pair (rotates it) |
| POST   | /auth/logout    | yes  | Revoke the current access token |
| GET    | /auth/me        | yes  | Current user                    |
| GET    | /todos          | yes  | List your todos (`?is_done=`, `?limit=`, `?offset=`) |
| POST   | /todos          | yes  | Create a todo                   |
| GET    | /todos/{id}     | yes  | Get one todo                    |
| PATCH  | /todos/{id}     | yes  | Update title/description/is_done |
| DELETE | /todos/{id}     | yes  | Delete a todo                   |

Authenticated requests use `Authorization: Bearer <access_token>`.

## Database migrations

Schema changes go through Alembic, not `create_all` (that's only there as a
quick-start convenience on first boot). To make a change:

```bash
# after editing app/models.py
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

## Deploying free

**Render (recommended — simplest path):**

1. Push this project to a GitHub repo.
2. In the Render dashboard: New → Blueprint → select the repo. Render reads
   `render.yaml` and provisions both the web service and a free Postgres
   database automatically, wiring `DATABASE_URL` between them.
3. First deploy takes a few minutes. After that, `/health` should return
   `{"status": "ok"}`.
4. Free web services spin down after inactivity — the first request after a
   quiet period will be slow (cold start). That's a free-tier limitation of
   the host, not something fixable in the app.

**Alternative: Railway or Fly.io** — both support the same `Dockerfile`
directly; point their deploy at this repo, set `DATABASE_URL` and
`SECRET_KEY` as environment variables, and use their free Postgres add-on
(Railway) or a free Neon/Supabase instance (Fly.io has no built-in free
Postgres).

**Database only, free:** if you'd rather host the app elsewhere and just need
free Postgres, [Neon](https://neon.tech) and [Supabase](https://supabase.com)
both have no-credit-card free tiers — take the connection string they give
you, convert `postgresql://` to `postgresql+asyncpg://`, and set it as
`DATABASE_URL`.

## Project layout

```
app/
  main.py         FastAPI app, CORS, router registration
  config.py       Settings from environment variables
  database.py     Async engine/session
  models.py       User, Todo, TokenBlocklist
  schemas.py      Pydantic request/response models
  security.py     Password hashing, JWT create/decode
  deps.py         get_current_user auth dependency
  routers/
    auth.py       register, login, refresh, logout, me
    todos.py      CRUD, scoped to the authenticated user
alembic/          Migration environment
Dockerfile
docker-compose.yml
render.yaml
```

## Security notes

- Set a real `SECRET_KEY` in production (`openssl rand -hex 32`) — the
  default in `.env.example` is only a placeholder.
- Set `CORS_ORIGINS` to your actual frontend's origin(s) once you have one;
  `*` is fine for local testing, not for production.
- Access tokens are short-lived (30 min default); refresh tokens are longer
  (7 days) and rotate on use.
