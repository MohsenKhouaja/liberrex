# Task Workflow ERD

PostgreSQL stores users, their manager assignments, and tasks. No task version field is planned; lifecycle writes use an expected-status condition.

```mermaid
erDiagram
    USERS o|--o{ USERS : supervises
    USERS ||--o{ TASKS : creates

    USERS {
        uuid id PK
        text email UK
        text password_hash
        text role "EMPLOYEE or MANAGER"
        uuid manager_id FK "nullable for managers"
        text required_manager_role "always MANAGER"
        timestamptz created_at
    }

    TASKS {
        uuid id PK
        text title
        text description
        text status "DRAFT, SUBMITTED, APPROVED, REJECTED, CANCELLED"
        uuid creator_id FK
        timestamptz created_at
        timestamptz updated_at
    }
```

- Each employee has exactly one assigned manager. A manager supervises zero or more employees and has `manager_id = NULL`.
- `USERS.manager_id` must point to a MANAGER and cannot equal the user's own ID. A composite foreign key enforces the referenced role in PostgreSQL; see the constraint below.
- Only employees create tasks. Every task has exactly one creator. The responsible manager is derived from the creator's current `manager_id`, so reassignment transfers responsibility without duplicating it on each task.
- New tasks start in DRAFT. The server assigns creator, status, and UTC timestamps. Index `TASKS.creator_id` and `USERS.manager_id` for scoped listing.
- Python `Role` and `TaskStatus` enums define application values. The PostgreSQL columns can be `text`, keeping a future status addition from requiring a PostgreSQL enum migration. The application must still explicitly define any new transition.

See [authorization rules](AUTHORIZATION.md) for the operations allowed through these relationships.

## PostgreSQL manager-role constraint

The relevant `users` table definition is:

```sql
CREATE TABLE users (
    id uuid PRIMARY KEY,
    email text NOT NULL UNIQUE,
    password_hash text NOT NULL,
    role text NOT NULL CHECK (role IN ('EMPLOYEE', 'MANAGER')),
    manager_id uuid,
    required_manager_role text NOT NULL DEFAULT 'MANAGER'
        CHECK (required_manager_role = 'MANAGER'),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, role),
    CHECK (
        (role = 'EMPLOYEE' AND manager_id IS NOT NULL) OR
        (role = 'MANAGER' AND manager_id IS NULL)
    ),
    CHECK (manager_id IS DISTINCT FROM id),
    FOREIGN KEY (manager_id, required_manager_role)
        REFERENCES users (id, role)
        ON UPDATE RESTRICT ON DELETE RESTRICT
);
```

For an employee, `manager_id` is required, so the composite foreign key must find a user whose `(id, role)` matches `(manager_id, 'MANAGER')`. For a manager, `manager_id` is null and the foreign key is skipped. The extra column is a constrained database constant, not an API field. The `UNIQUE (id, role)` constraint supplies the referenced key. The foreign key also prevents changing or deleting a manager who still has assigned employees. The application should still validate the assignment and return a useful error before a database constraint fails.

This follows PostgreSQL's [composite foreign key and unique-key rules](https://www.postgresql.org/docs/current/ddl-constraints.html).
