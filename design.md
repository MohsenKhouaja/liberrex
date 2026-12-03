# Liberrex Task Workflow — Design Brief

## Product scope

Build the task workflow system described in `Liberrex_Technical_Test_V2_FS.pdf`. Employees create tasks and submit them for review. Each employee has one assigned manager. The assigned manager reviews that employee's submitted tasks. The interface must support login, task listing, creation and editing, task details, and permitted lifecycle actions.

This document describes the Liberrex technical test only. Do not introduce other product areas, user roles, or workflows.

## Stack and delivery

- Frontend: React with TanStack Table for the task list.
- Backend: Python/FastAPI.
- Database: PostgreSQL.
- Run backend and database as Docker services. The frontend and backend belong in one deliverable ZIP.
- Seed one employee account and two manager accounts. Document their credentials in the README.
- [Demo account seed](docs/SEED.md): one employee assigned to manager 1, manager 2 available for relationship-scope checks, a configurable shared initial password, and five varied-status sample tasks for the employee.
- Keep the implementation focused on the technical test's logic, security, clarity, and reasoning criteria.

## Domain model

- Roles: `EMPLOYEE` and `MANAGER`.
- Task statuses: `DRAFT`, `SUBMITTED`, `APPROVED`, `REJECTED`, `CANCELLED`.
- A task has an ID, title, description, status, creator, creation time, and update time.
- An employee may have multiple assigned managers; a manager may supervise multiple employees. Task visibility and review access follow the creator's current assignments.
- The PostgreSQL manager-role constraint and complete entity diagram are in [docs/ERD.md](docs/ERD.md).

## Access and workflow

- Employees create and view their own tasks. They edit title and description on their own DRAFT or SUBMITTED tasks, submit their own DRAFT tasks, and cancel their own SUBMITTED tasks.
- Managers list and view tasks in every status from their assigned employees. They may approve, reject, or cancel only SUBMITTED tasks. They cannot create or edit tasks.
- The backend enforces role and relationship checks on every operation. Client-provided role, creator, manager, or status fields are never trusted.
- The transition registry in `workflow.py` defines valid actions and next statuses. Keep authorization policy in `authorization.py`.
- Task API responses include `available_actions`, computed by the server for the authenticated user. The frontend renders these actions dynamically and never contains its own transition table. Status remains visible as text even if a new value is added later.
- See [docs/AUTHORIZATION.md](docs/AUTHORIZATION.md), [docs/WORKFLOW.md](docs/WORKFLOW.md), and [docs/API.md](docs/API.md) for the detailed rules and API contract.

## Frontend pages

### Login

A compact email/password form. On success, keep the one-hour access token in memory and render the task workspace using the safe user summary returned by login. Logout clears the in-memory token and returns to login. No registration or password recovery UI.

### Task list

One clear page headed “Tasks.” Show the current user's role and a logout action. Use TanStack Table for title, status, creator or owner context, and last updated time. Drive server-side pagination and optional status filtering from the scoped `/api/tasks` endpoint. Employees see a “Create task” action. Managers see all tasks from their assigned employees. Row selection opens task details.

### Create and edit

Use a short form with title and description. Creating a task always starts it as DRAFT; the server assigns creator and timestamps. Show edit when the authenticated employee owns a DRAFT or SUBMITTED task. Never include status, creator, manager, or timestamps in the form payload.

### Task details

Show title, description, status, creator, created time, and updated time. Render buttons directly from the task's `available_actions` array. After an action, refetch the list and details as appropriate. A manager can continue viewing the task after approval, rejection, or cancellation.

## Visual direction

Use a restrained, readable work dashboard: light background, clear typography, modest spacing, obvious primary actions, and text labels alongside status colors. Prioritize scanability and keyboard usability. On small screens, keep the task list readable with horizontal scrolling or a compact stacked presentation. Show loading, empty, validation, forbidden, and network-error states without elaborate decoration.

## Backend and API behavior

- Signed JWT login, hashed passwords, one-hour token lifetime, and a required secret from environment variables. Verify with an explicit accepted algorithm and resolve the user from persistence on protected requests.
- API successes use a `data` envelope; errors use an `error` envelope. Lists also include pagination metadata.
- Use the six routes in [docs/API.md](docs/API.md). Ordinary task updates accept only title and description. Lifecycle actions use the generic action route and recheck permissions and current status server-side.
- Use 401 for unauthenticated, 403 for forbidden in-scope operations, 404 for tasks outside relationship scope, 409 for invalid transitions, and 422 for invalid input.
- Do not add a separate version field or elaborate concurrency feature. A status-conditional update keeps each transition tied to its expected current status.

## README

Answer all eight reasoning questions from the PDF. Include setup steps, required environment variables, demo credentials, assumptions, and known limitations. Multiple assigned managers may review the same task, so concurrent decisions must be handled safely.
