import os

import pytest
from sqlalchemy import create_engine, delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Task


@pytest.fixture(scope="session", autouse=True)
def clean_test_database():
    url = os.environ.get("DATABASE_URL", "")
    if not url or make_url(url).database != "liberrex_test":
        raise RuntimeError("Backend tests require the isolated liberrex_test database")
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(delete(Task))
        session.commit()
    engine.dispose()
