import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.auth import current_user
from app.authorization import can_act, is_assigned_manager, is_owner
from app.models import Task, User
from app.schemas import LoginRequest, TaskCreate, TaskPatch
from app.workflow import TRANSITIONS, TaskStatus

router = APIRouter()


@router.post("/api/auth/login")
def login(body: LoginRequest, request: Request):
    with Session(request.app.state.engine) as session:
        user = session.scalar(select(User).where(User.email == body.email.lower()))
        if user is None or not bcrypt.checkpw(body.password.encode(), user.password_hash.encode()):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        token = jwt.encode(
            {"sub": str(user.id), "exp": datetime.now(UTC) + timedelta(hours=1)},
            request.app.state.jwt_secret,
            algorithm="HS256",
        )
        return {
            "data": {
                "access_token": token,
                "token_type": "bearer",
                "user": {"id": str(user.id), "email": user.email, "role": user.role},
            }
        }


def task_data(task: Task, actor: User, creator: User) -> dict:
    actions = [
        {"id": action, "label": label}
        for action, (label, _) in TRANSITIONS.get(TaskStatus(task.status), {}).items()
        if can_act(actor, task, creator, action)
    ]
    return {
        "id": str(task.id),
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "creator_id": str(task.creator_id),
        "created_at": task.created_at,
        "updated_at": task.updated_at,
        "can_edit": is_owner(actor, task) and task.status == "DRAFT",
        "available_actions": actions,
    }


@router.get("/api/tasks")
def list_tasks(
    request: Request,
    status: TaskStatus | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    actor: User = Depends(current_user),
):
    with Session(request.app.state.engine) as session:
        query = select(Task, User).join(User, Task.creator_id == User.id)
        if actor.role == "EMPLOYEE":
            query = query.where(Task.creator_id == actor.id)
        else:
            query = query.where(User.manager_id == actor.id, Task.status == "SUBMITTED")
        if status is not None:
            query = query.where(Task.status == status.value)
        total = session.scalar(select(func.count()).select_from(query.subquery()))
        rows = session.execute(
            query.order_by(Task.updated_at.desc(), Task.id.desc()).limit(limit).offset(offset)
        ).all()
        return {
            "data": [task_data(task, actor, creator) for task, creator in rows],
            "meta": {
                "total": total,
                "limit": limit,
                "offset": offset,
                "statuses": [item.value for item in TaskStatus],
            },
        }


@router.post("/api/tasks", status_code=201)
def create_task(body: TaskCreate, request: Request, actor: User = Depends(current_user)):
    if actor.role != "EMPLOYEE":
        raise HTTPException(status_code=403, detail="Only employees can create tasks")
    with Session(request.app.state.engine) as session:
        task = Task(title=body.title, description=body.description, creator_id=actor.id, status="DRAFT")
        session.add(task)
        session.commit()
        session.refresh(task)
        return {"data": task_data(task, actor, actor)}


def scoped_task(session: Session, task_id: uuid.UUID, actor: User) -> tuple[Task, User]:
    row = session.execute(
        select(Task, User).join(User, Task.creator_id == User.id).where(Task.id == task_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    task, creator = row
    if not (is_owner(actor, task) or is_assigned_manager(actor, creator)):
        raise HTTPException(status_code=404, detail="Task not found")
    return task, creator


@router.get("/api/tasks/{task_id}")
def get_task(task_id: uuid.UUID, request: Request, actor: User = Depends(current_user)):
    with Session(request.app.state.engine) as session:
        task, creator = scoped_task(session, task_id, actor)
        if actor.role == "MANAGER" and task.status != "SUBMITTED":
            raise HTTPException(status_code=403, detail="Task is not submitted")
        return {"data": task_data(task, actor, creator)}


@router.patch("/api/tasks/{task_id}")
def edit_task(
    task_id: uuid.UUID,
    body: TaskPatch,
    request: Request,
    actor: User = Depends(current_user),
):
    with Session(request.app.state.engine) as session:
        task, creator = scoped_task(session, task_id, actor)
        if not is_owner(actor, task) or task.status != "DRAFT":
            raise HTTPException(status_code=403, detail="Only the creator can edit a draft")
        changes = body.model_dump(exclude_unset=True)
        if any(value is None for value in changes.values()):
            raise HTTPException(status_code=422, detail="Task fields cannot be null")
        for field, value in changes.items():
            setattr(task, field, value)
        session.commit()
        session.refresh(task)
        return {"data": task_data(task, actor, creator)}


@router.post("/api/tasks/{task_id}/actions/{action}")
def act_on_task(
    task_id: uuid.UUID,
    action: str,
    request: Request,
    actor: User = Depends(current_user),
):
    with Session(request.app.state.engine) as session:
        task, creator = scoped_task(session, task_id, actor)
        if not can_act(actor, task, creator, action):
            raise HTTPException(status_code=403, detail="Action is forbidden")
        transition = TRANSITIONS.get(TaskStatus(task.status), {}).get(action)
        if transition is None:
            raise HTTPException(status_code=409, detail="Invalid task transition")
        _, next_status = transition
        changed = session.execute(
            update(Task)
            .where(Task.id == task.id, Task.status == task.status)
            .values(status=next_status.value, updated_at=func.now())
            .returning(Task.id)
        ).first()
        if changed is None:
            session.rollback()
            raise HTTPException(status_code=409, detail="Task status changed")
        session.commit()
        return {"data": {"id": str(task.id), "status": next_status.value}}
