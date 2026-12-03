# Editable task workflow

Keep the finite state machine in `workflow.py`. The registry is the single source for valid status changes and action labels. Authorization remains in `authorization.py` and determines which registered actions this actor may invoke for this task.

| Current status | Action ID | Label | Next status |
| --- | --- | --- | --- |
| DRAFT | submit | Submit | SUBMITTED |
| SUBMITTED | approve | Approve | APPROVED |
| SUBMITTED | reject | Reject | REJECTED |
| SUBMITTED | cancel | Cancel | CANCELLED |

An ordinary task update accepts `title` and `description` only. The server never accepts a direct `status` update.

The API should include available actions in each task representation, filtered by the current user. For example, an assigned manager viewing a submitted task receives:

```json
{
  "id": "task-uuid",
  "status": "SUBMITTED",
  "available_actions": [
    {"id": "approve", "label": "Approve"},
    {"id": "reject", "label": "Reject"},
    {"id": "cancel", "label": "Cancel"}
  ]
}
```

The frontend renders `status` as text and each `available_actions` item as a button. It sends an action ID to a generic lifecycle endpoint, then refetches task data. The backend rechecks role, relationship, and current status on every request; the returned actions are display guidance, not authorization proof.

Adding PAUSED means adding a status and transition definitions in `workflow.py`, an authorization policy if a new action needs one, and backend tests. A generic frontend needs no new branch or button code.

No version column or explicit lock workflow is planned. A status-conditional PostgreSQL update is the simplest way to ensure a request acts only on the expected persisted state; zero updated rows means the transition is no longer valid and returns 409. The README still answers the PDF's simultaneous-review question.
