# Demo account seed

On backend startup, create these accounts if their email is absent. Insert managers before employees so each `manager_id` references an existing manager. Restarts must not duplicate or reset existing accounts.

| Role | Email | Assignment |
| --- | --- | --- |
| MANAGER | `manager1@liberrex.test` | Supervises employee 1 |
| MANAGER | `manager2@liberrex.test` | Supervises employee 2 |
| EMPLOYEE | `employee1@liberrex.test` | Assigned to manager 1 |
| EMPLOYEE | `employee2@liberrex.test` | Assigned to manager 2 |

The initial password for all four accounts comes from `DEMO_PASSWORD` in the local environment and is hashed before storage. Document that password in local setup instructions, not as a production credential.

Seed five tasks for each employee, with one each in DRAFT, SUBMITTED, APPROVED, REJECTED, and CANCELLED. Give the tasks distinct, plausible titles and staggered UTC timestamps so the list looks used. Use stable seed IDs and insert only missing tasks; a restart must neither duplicate the examples nor reset changes made through the UI. Each manager will initially see the one SUBMITTED task owned by their assigned employee.
