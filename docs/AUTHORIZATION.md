# Task authorization

RBAC defines which actions each role can perform. ReBAC scopes a manager to tasks created by their assigned employees, and scopes an employee to their own tasks. Managers can view every status in their scope, while review actions require SUBMITTED.

| Operation | Employee | Manager |
| --- | --- | --- |
| Create | Allowed | Forbidden |
| List | Own tasks | Subordinates' tasks |
| View | Own tasks | Subordinates' tasks |
| Edit | Own DRAFT or SUBMITTED tasks | Forbidden |
| Submit | Own DRAFT tasks | Forbidden |
| Approve | Forbidden | Subordinates' SUBMITTED tasks |
| Reject | Forbidden | Subordinates' SUBMITTED tasks |
| Cancel | Own SUBMITTED tasks | Subordinates' SUBMITTED tasks |

Keep reusable policies in `authorization.py`: `is_owner`, `is_assigned_manager`, `can_edit_task`, and `can_act`. Read actor identity and role from the authenticated user, and derive task creator and manager relationships from persistence. Never accept them from task request bodies. Filter list queries by the same relationships used for detail and lifecycle actions.

Check relationship and role authorization before the workflow transition. Return 404 outside the actor's relationship scope, 403 when an operation is forbidden inside that scope, and 409 when an otherwise authorized lifecycle transition is invalid. A manager can view a subordinate's DRAFT or completed task but cannot review it unless it is SUBMITTED.

The README should state that managers can see all tasks from their assigned employees and that employee reassignment transfers responsibility for those tasks. It should also answer the PDF's simultaneous-review question using the expected-status update described in [the workflow design](WORKFLOW.md).
