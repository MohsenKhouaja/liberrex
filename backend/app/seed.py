import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Task, User


DEMO_USERS = (("manager1@liberrex.test", "MANAGER"), ("manager2@liberrex.test", "MANAGER"), ("employee1@liberrex.test", "EMPLOYEE"))


def seed_accounts(session: Session, password: str) -> None:
    users = {user.email: user for user in session.scalars(select(User)).all()}
    for email, role in DEMO_USERS:
        if email in users:
            continue
        user = User(
            id=uuid.uuid4(),
            email=email,
            password_hash=bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
            role=role,
        )
        session.add(user)
        session.flush()
        users[email] = user
    employee = users["employee1@liberrex.test"]
    employee.managers = [users["manager1@liberrex.test"], users["manager2@liberrex.test"]]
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
    user = users["employee1@liberrex.test"]
    for index, (title, description, status) in enumerate(SAMPLE_TASKS):
        task_id = uuid.uuid5(uuid.NAMESPACE_URL, f"liberrex-seed/{user.email}/{index}")
        if session.get(Task, task_id) is not None:
            continue
        created = now - timedelta(days=12 - index * 2)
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
