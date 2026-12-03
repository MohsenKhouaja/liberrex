import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Task, User


DEMO_USERS = (
    ("manager1@liberrex.test", "MANAGER", None),
    ("manager2@liberrex.test", "MANAGER", None),
    ("employee1@liberrex.test", "EMPLOYEE", "manager1@liberrex.test"),
    ("employee2@liberrex.test", "EMPLOYEE", "manager2@liberrex.test"),
)


def seed_accounts(session: Session, password: str) -> None:
    users = {user.email: user for user in session.scalars(select(User)).all()}
    for email, role, manager_email in DEMO_USERS:
        if email in users:
            continue
        manager_id = users[manager_email].id if manager_email else None
        user = User(
            id=uuid.uuid4(),
            email=email,
            password_hash=bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
            role=role,
            manager_id=manager_id,
        )
        session.add(user)
        session.flush()
        users[email] = user
    session.commit()


SAMPLE_TASKS = (
    ("Draft project brief", "Outline the next project brief for review.", "DRAFT"),
    ("Review onboarding checklist", "Check the new employee onboarding steps.", "SUBMITTED"),
    ("Update team handbook", "Publish the revised team handbook.", "APPROVED"),
    ("Prepare expense summary", "Summarize this month's expenses.", "REJECTED"),
    ("Schedule planning meeting", "Arrange the next planning meeting.", "CANCELLED"),
)


def seed_tasks(session: Session) -> None:
    users = {user.email: user for user in session.scalars(select(User)).all()}
    now = datetime.now(UTC)
    for employee_number in (1, 2):
        user = users[f"employee{employee_number}@liberrex.test"]
        for index, (title, description, status) in enumerate(SAMPLE_TASKS):
            task_id = uuid.uuid5(uuid.NAMESPACE_URL, f"liberrex-seed/{user.email}/{index}")
            if session.get(Task, task_id) is not None:
                continue
            created = now - timedelta(days=12 - index * 2 + employee_number)
            session.add(
                Task(
                    id=task_id,
                    title=f"Sample: {title}",
                    description=description,
                    status=status,
                    creator_id=user.id,
                    created_at=created,
                    updated_at=created + timedelta(days=1),
                )
            )
    session.commit()
