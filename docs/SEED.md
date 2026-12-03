# Demo account seed

On backend startup, create these accounts if their email is absent. Insert managers before employees so each `manager_id` references an existing manager. Restarts must not duplicate or reset existing accounts.

| Role | Email | Assignment |
| --- | --- | --- |
| MANAGER | `manager1@liberrex.test` | Supervises employee 1 |
| MANAGER | `manager2@liberrex.test` | Supervises employee 1 |
| EMPLOYEE | `employee1@liberrex.test` | Assigned to managers 1 and 2 |

The initial password for all four accounts comes from `DEMO_PASSWORD` in the local environment and is hashed before storage. Document that password in local setup instructions, not as a production credential.

Seed five tasks for employee 1, with one each in DRAFT, SUBMITTED, APPROVED, REJECTED, and CANCELLED. Give the tasks distinct, plausible titles and staggered UTC timestamps so the list looks used. Use stable seed IDs and insert only missing tasks; a restart must neither duplicate the examples nor reset changes made through the UI. Both managers will initially see all five tasks.
