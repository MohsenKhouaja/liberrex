# Task Workflow ERD

PostgreSQL stores users, their manager assignments, and tasks. No task version field is planned; lifecycle writes use an expected-status condition.

```mermaid
erDiagram
    USERS ||--o{ EMPLOYEE_MANAGERS : assigned
    USERS ||--o{ EMPLOYEE_MANAGERS : manages
    USERS ||--o{ TASKS : creates

    USERS {
        uuid id PK
        text email UK
        text password_hash
        text role "EMPLOYEE or MANAGER"
        timestamptz created_at
    }

    EMPLOYEE_MANAGERS {
        uuid employee_id PK, FK
        uuid manager_id PK, FK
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

- An employee may have one or more assigned managers; a manager may supervise zero or more employees. `EMPLOYEE_MANAGERS` stores these assignments.
- Assignment rows must connect an EMPLOYEE to a MANAGER. Only employees create tasks. Every task has exactly one creator; manager access derives from that employee's current assignments.
- New tasks start in DRAFT. The server assigns creator, status, and UTC timestamps. Index `TASKS.creator_id` and `USERS.manager_id` for scoped listing.
- Python `Role` and `TaskStatus` enums define application values. The PostgreSQL columns can be `text`, keeping a future status addition from requiring a PostgreSQL enum migration. The application must still explicitly define any new transition.

See [authorization rules](AUTHORIZATION.md) for the operations allowed through these relationships.

Existing `users.manager_id` assignments are copied to `employee_managers` on startup. The legacy column is retained to preserve existing database data.

## PostgreSQL assignment constraints

The assignment table uses foreign keys to users and a composite primary key to prevent duplicate assignments:

```sql
CREATE TABLE employee_managers (
    employee_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    manager_id uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    PRIMARY KEY (employee_id, manager_id),
    CHECK (employee_id <> manager_id)
);
```

This follows PostgreSQL's [composite foreign key and unique-key rules](https://www.postgresql.org/docs/current/ddl-constraints.html).
