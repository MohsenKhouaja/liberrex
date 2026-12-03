# Task workflow API contract

All task routes require `Authorization: Bearer <access_token>`. Successful responses use `{ "data": ... }`; errors use `{ "error": { "code": "...", "message": "..." } }`. Validation errors may add `details` inside `error`. No response exposes `password_hash`.

| Method | Route | Request | Success |
| --- | --- | --- | --- |
| POST | `/api/auth/login` | `{ "email", "password" }` | 200, token and safe user summary |
| GET | `/api/tasks` | `status?`, `limit?`, `offset?` query | 200, scoped task page |
| POST | `/api/tasks` | `{ "title", "description" }` | 201, created DRAFT task |
| GET | `/api/tasks/{id}` | None | 200, scoped task details |
| PATCH | `/api/tasks/{id}` | `{ "title"?, "description"? }` | 200, edited owned DRAFT or SUBMITTED task |
| POST | `/api/tasks/{id}/actions/{action}` | None | 200, task ID and new status |

Login returns `{ "data": { "access_token": "...", "token_type": "bearer", "user": { "id": "...", "email": "...", "role": "EMPLOYEE" } } }`. The frontend uses the returned user summary instead of decoding the JWT.

Task responses include `id`, `title`, `description`, `status`, `creator_id`, `created_at`, `updated_at`, and server-computed `available_actions` (an array of `{ "id", "label" }`). The frontend renders those actions dynamically. The backend recalculates authorization and workflow validity when an action is submitted.

List results are `{ "data": [<task>, ...], "meta": { "total": 0, "limit": 20, "offset": 0 } }`, sorted by `updated_at DESC, id DESC`. Filtering and pagination apply after authenticated role and relationship scope. Use a reasonable maximum limit such as 100. TanStack Table can drive server-side pagination and status filtering.

An action result is `{ "data": { "id": "...", "status": "APPROVED" } }`. Refetch the list afterward because a manager no longer has view access once a task leaves SUBMITTED.

Use 401 for missing/invalid authentication, 403 for operations forbidden within an actor's relationship scope, 404 for resources outside scope, 409 for invalid lifecycle transitions, and 422 for request validation. Explicit request schemas reject extra fields, so ordinary updates cannot modify status, creator, manager, or timestamps.
