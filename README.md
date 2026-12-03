# Liberrex Task Workflow

A small task review system with a React frontend, FastAPI backend, and PostgreSQL database. Employees create and submit tasks. Their assigned manager reviews current submissions.

## Run locally

1. Copy `.env.example` to `.env`. Replace `JWT_SECRET` with a long random value and set `POSTGRES_PASSWORD`. `DEMO_PASSWORD` is the shared initial password for the four demo accounts.
2. Run `docker compose up -d --build`. Wait for `docker compose ps` to show healthy backend and database services. The API is at `http://localhost:8000`; its OpenAPI docs are at `http://localhost:8000/docs`.
3. Run `cd frontend && npm ci && npm run dev`. Open `http://localhost:5173`.

Required environment variables: `JWT_SECRET`, `POSTGRES_PASSWORD`, and `DEMO_PASSWORD`. `POSTGRES_USER` and `POSTGRES_DB` default to `liberrex`. The backend receives `DATABASE_URL` from Compose. To use a different frontend API origin, set `VITE_API_BASE_URL` before starting Vite. The development backend allows requests from port 5173 on localhost.

### Demo users

All four accounts use the `DEMO_PASSWORD` value in your local `.env` file.

| Email | Role | Assignment |
| --- | --- | --- |
| `employee1@liberrex.test` | EMPLOYEE | Manager 1 |
| `employee2@liberrex.test` | EMPLOYEE | Manager 2 |
| `manager1@liberrex.test` | MANAGER | Employee 1 |
| `manager2@liberrex.test` | MANAGER | Employee 2 |

Each employee starts with five sample tasks, one in each status. The seed is repeatable and does not reset tasks changed through the UI.

## Tests

Run `./scripts/test-backend.sh` from the repository root. It uses a separate `liberrex_test` database so test-created tasks do not affect the demo data. The tests exercise the public HTTP API, including login, unauthorized access, expired tokens, employee isolation, manager scope, protected update fields, and lifecycle actions. Run `cd frontend && npm run build` to check the frontend bundle.

## API

The API contract is in [docs/API.md](docs/API.md). Task responses include `available_actions`, calculated for the authenticated user. The frontend uses those actions directly to render workflow buttons. `workflow.py` holds status transitions, and `authorization.py` holds role and relationship rules.

## Reasoning and edge cases

### 1. Backend structure

`app/main.py` configures startup and error handling; `app/routes.py` handles HTTP operations; `app/schemas.py` validates request bodies; `app/authorization.py` and `app/workflow.py` hold business rules; `app/models.py` and `app/database.py` define persistence. Request schemas reject extra fields. This keeps the state machine and relationship policies separate from transport and database setup so the rules can evolve without rewriting the routes.

### 2. Preventing cross-employee access

Protected routes resolve the user from a verified JWT and the database. Employee list queries filter by `creator_id`, and detail, edit, and action routes check ownership again. Request bodies cannot supply a trusted role, creator, or manager. A task outside an actor's relationship scope returns 404.

### 3. Valid status transitions

`workflow.py` maps each current status and action to a next status. The backend checks relationship scope, role permission, and current status on every action. Normal `PATCH` requests accept only title and description, so an arbitrary status cannot be sent through an ordinary edit. Invalid lifecycle changes return 409.

### 4. Two managers deciding almost simultaneously

The single-manager assignment means two managers should not both be authorized for one task at a given time. Still, repeated requests or an assignment change can race. A read-then-write implementation might overwrite the first decision. The action endpoint uses a PostgreSQL update conditioned on the expected source status, so only one update can change a SUBMITTED task; a later request gets 409. Relationship permission is checked again for each request.

### 5. Adding mandatory priority to 10,000 existing tasks

Add a nullable priority column and a default for new rows. Deploy code that accepts old rows while writing the new field. Backfill existing rows in bounded batches, verify that no nulls remain, then enforce `NOT NULL`. Update API and UI validation after the schema and backfill are safe. Use a real migration rather than rebuilding the table in place.

### 6. Adding PAUSED

Add the new status and allowed actions to `workflow.py`, update authorization policy if the new action requires a distinct permission, and add API tests for valid and invalid paths. PostgreSQL stores status as text, so no database enum change is required. The frontend displays status text and renders server-provided `available_actions`, so it does not need a hard-coded transition update.

### 7. Assumptions and first product-owner question

Each employee has exactly one manager. Managers see only their subordinates' currently SUBMITTED tasks. Reassignment transfers review responsibility. Only owned DRAFT tasks can be edited, and APPROVED, REJECTED, and CANCELLED are final. I would first confirm whether managers should retain access to reviewed tasks, since that would change authorization and the usefulness of review history.

### 8. Another half-day

Add formal database migrations, an audit trail for review decisions, more tests around reassignment and failure paths, and stronger frontend accessibility and responsive behavior. If product wants manager history, add it as an explicit feature with its own access rules.

## Known limitations

This is a time-boxed implementation. Schema creation uses SQLAlchemy `create_all` instead of versioned migrations. Users are seeded rather than registered, there is no password recovery or refresh flow, and login has no rate limiting. Managers cannot view tasks after those tasks leave SUBMITTED, so there is no manager review-history screen. Frontend session state is in memory and is lost on page reload.
