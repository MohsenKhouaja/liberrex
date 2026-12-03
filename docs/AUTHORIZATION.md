# Task authorization

RBAC defines which actions each role can perform. ReBAC scopes a manager to tasks created by their assigned employees, and scopes an employee to their own tasks. Managers see only currently SUBMITTED tasks in their scope.

| Operation | Employee | Manager |
| --- | --- | --- |
| Create | Allowed | Forbidden |
| List | Own tasks | Subordinates' SUBMITTED tasks |
| View | Own tasks | Subordinates' SUBMITTED tasks |
| Edit | Own DRAFT or SUBMITTED tasks | Forbidden |
| Submit | Own DRAFT tasks | Forbidden |
| Approve | Forbidden | Subordinates' SUBMITTED tasks |
| Reject | Forbidden | Subordinates' SUBMITTED tasks |
| Cancel | Own SUBMITTED tasks | Subordinates' SUBMITTED tasks |

Centralize policies in `authorization.py`: `is_owner`, `is_assigned_manager`, `can_access_task_scope`, and `can_view_task`. Read actor identity and role from the authenticated user, and derive task creator and manager relationships from persistence. Never accept them from task request bodies. Filter list queries by the same relationships used for detail and lifecycle actions.

Check relationship and role authorization before the workflow transition. Return 404 outside the actor's relationship scope, 403 when an operation is forbidden inside that scope, and 409 when an otherwise authorized lifecycle transition is invalid. A manager's subordinate DRAFT is inside their relationship scope but is not viewable, so viewing it returns 403.

The README should state that manager visibility is limited to currently SUBMITTED tasks and that employee reassignment transfers responsibility for their submitted tasks. It should also answer the PDF's simultaneous-review question using the expected-status update described in [the workflow design](WORKFLOW.md).
