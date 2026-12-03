from app.models import Task, User


def is_owner(actor: User, task: Task) -> bool:
    return actor.role == "EMPLOYEE" and task.creator_id == actor.id


def is_assigned_manager(actor: User, creator: User) -> bool:
    return actor.role == "MANAGER" and any(
        manager.id == actor.id for manager in creator.managers
    )


def can_edit_task(actor: User, task: Task) -> bool:
    return is_owner(actor, task) and task.status in {"DRAFT", "SUBMITTED"}


def can_act(actor: User, task: Task, creator: User, action: str) -> bool:
    if action == "submit":
        return is_owner(actor, task)
    if action in {"approve", "reject"}:
        return is_assigned_manager(actor, creator)
    if action == "cancel":
        return is_owner(actor, task) or is_assigned_manager(actor, creator)
    return False
