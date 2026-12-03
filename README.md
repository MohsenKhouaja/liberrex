# Liberrex Task Workflow

A small task review system with a React frontend, FastAPI backend, and PostgreSQL database. Employees create and submit tasks. Their assigned managers review current submissions.

## Run locally

1. Copy `.env.example` to `.env`. Replace `JWT_SECRET` with a long random value and set `POSTGRES_PASSWORD`. `DEMO_PASSWORD` is the shared initial password for the three demo accounts.
2. Run `docker compose up -d --build`. Wait for `docker compose ps` to show healthy backend and database services. The API is at `http://localhost:8000`; its OpenAPI docs are at `http://localhost:8000/docs`.
3. Run `cd frontend && npm ci && npm run dev`. Open `http://localhost:5173`.

Required environment variables: `JWT_SECRET`, `POSTGRES_PASSWORD`, and `DEMO_PASSWORD`. `POSTGRES_USER` and `POSTGRES_DB` default to `liberrex`. The backend receives `DATABASE_URL` from Compose. To use a different frontend API origin, set `VITE_API_BASE_URL` before starting Vite. The development backend allows requests from port 5173 on localhost.

### Demo users

All three accounts use the `DEMO_PASSWORD` value in your local `.env` file.

| Email | Role | Assignment |
| --- | --- | --- |
| `employee1@liberrex.test` | EMPLOYEE | Managers 1 and 2 |
| `manager1@liberrex.test` | MANAGER | Employee 1 |
| `manager2@liberrex.test` | MANAGER | Employee 1 |

The employee starts with five sample tasks, one in each status. Both managers can see and review employee 1's submitted task. The seed is repeatable and does not reset tasks changed through the UI.

## Tests

Run `./scripts/test-backend.sh` from the repository root. It uses a separate `liberrex_test` database so test-created tasks do not affect the demo data. The tests exercise the public HTTP API, including login, unauthorized access, expired tokens, employee isolation, manager scope, protected update fields, and lifecycle actions. Run `cd frontend && npm test` to check session persistence, and `cd frontend && npm run build` to check the frontend bundle.

## API

The API contract is in [docs/API.md](docs/API.md). Task responses include `available_actions`, calculated for the authenticated user. The frontend uses those actions directly to render workflow buttons. `workflow.py` holds status transitions, and `authorization.py` holds role and relationship rules.

## Reasoning and edge cases

### 1. Backend structure

`main.py` configures the app; `routes.py` handles HTTP; `schemas.py` validates input; `authorization.py` and `workflow.py` hold business rules; `models.py` and `database.py` define persistence. This keeps the changing access and transition rules in focused modules. For this small test, route handlers still execute SQL queries directly.

### 2. Preventing cross-employee access

Protected routes resolve the user from a verified JWT and the database. Employee list queries filter by `creator_id`, and detail, edit, and action routes check ownership again. Request bodies cannot supply a trusted role, creator, or manager. A task outside an actor's relationship scope returns 404.

### 3. Valid status transitions

`workflow.py` maps each current status and action to a next status. The backend checks relationship scope, role permission, and current status on every action. Normal `PATCH` requests accept only title and description, so an arbitrary status cannot be sent through an ordinary edit. Invalid lifecycle changes return 409.

### 4. Two managers deciding almost simultaneously

Without a guarded write, the later decision could overwrite the earlier one. The action endpoint updates only a row whose persisted status is still SUBMITTED; PostgreSQL lets one request change it, and the other receives 409. Authorization is rechecked for each request. Both assigned managers can review the same employee's submission, so the expected-status update is important.

### 5. Adding mandatory priority to 10,000 existing tasks

Use a versioned migration: add a nullable priority column and set a default for new rows; deploy code that tolerates old nulls while writing priority; backfill the 10,000 rows in batches; verify no nulls remain; then enforce `NOT NULL`. Update API and UI validation after the backfill. Keep the old code compatible until the rollout completes.

### 6. Adding PAUSED

Add PAUSED to the `TaskStatus` enum and transition registry in `workflow.py`; update action permissions and tests. PostgreSQL stores status as text, so no database enum migration is needed. Managers see all statuses in their relationship scope.

### 7. Assumptions and first product-owner question

An employee may have multiple assigned managers, and each assigned manager can see the employee's tasks. Employees can edit the title and description of their own DRAFT or SUBMITTED tasks; APPROVED, REJECTED, and CANCELLED are read-only final states. I would first confirm whether edits to SUBMITTED tasks should remain allowed after a manager has started reviewing them.

### 8. Another half-day

Separate services from routers so route handlers only handle HTTP while service modules own task queries and writes, and introduce an ORM mapping instead of raw SQL. Centralize the duplicated edit and visibility checks, add versioned migrations and an audit trail, then test reassignment and failure paths. Improve frontend accessibility and responsive behavior. Add dedicated history filters if reviewers need to find past decisions quickly.

## Known limitations

This is a time-boxed implementation. Schema creation uses SQLAlchemy `create_all` instead of versioned migrations. Users are seeded rather than registered, there is no password recovery or refresh flow, and login has no rate limiting. Managers can view completed tasks from their assigned employees, but there is no audit trail of past decisions. The frontend stores the access token in `localStorage` so a page reload keeps the session; expired tokens are discarded on load, and there is no refresh flow, so users sign in again after one hour.
