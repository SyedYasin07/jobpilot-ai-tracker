import os
import tempfile
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.pool import NullPool
from sqlmodel import Session, SQLModel, create_engine, delete

import app.api.deps as deps_module
import app.core.db as db_module
from app.core.config import settings
from app.core.db import init_db
from app.main import app
from app.models import (
    Company,
    Item,
    JobApplication,
    JobApplicationTag,
    Reminder,
    Resume,
    ResumeVersion,
    StatusHistory,
    Tag,
    User,
)
from tests.utils.user import authentication_token_from_email
from tests.utils.utils import get_superuser_token_headers

_TEMP_DB_DIR: tempfile.TemporaryDirectory[str] | None = None


def _build_test_engine() -> Any:
    global _TEMP_DB_DIR
    test_db_url = os.getenv("TEST_DATABASE_URL")
    if test_db_url and test_db_url.startswith("sqlite"):
        if test_db_url in {"sqlite://", "sqlite:///:memory:"}:
            _TEMP_DB_DIR = tempfile.TemporaryDirectory()
            db_file = Path(_TEMP_DB_DIR.name) / "test.db"
            test_db_url = f"sqlite:///{db_file.as_posix()}"

        sqlite_engine = create_engine(
            test_db_url,
            connect_args={"check_same_thread": False, "timeout": 15},
            poolclass=NullPool,
        )

        @event.listens_for(sqlite_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

        SQLModel.metadata.create_all(sqlite_engine)
        db_module.engine = sqlite_engine
        deps_module.engine = sqlite_engine
        return sqlite_engine
    return db_module.engine


test_engine = _build_test_engine()


@pytest.fixture(scope="session", autouse=True)
def db() -> Generator[Session]:
    with Session(test_engine) as session:
        init_db(session)
        session.commit()
        yield session
        for model in (
            Reminder,
            StatusHistory,
            JobApplicationTag,
            JobApplication,
            Tag,
            Company,
            ResumeVersion,
            Resume,
            Item,
            User,
        ):
            session.execute(delete(model))
        session.commit()
    if _TEMP_DB_DIR is not None:
        test_engine.dispose()
        _TEMP_DB_DIR.cleanup()


@pytest.fixture(scope="module")
def client() -> Generator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def superuser_token_headers(client: TestClient) -> dict[str, str]:
    return get_superuser_token_headers(client)


@pytest.fixture(scope="module")
def normal_user_token_headers(client: TestClient, db: Session) -> dict[str, str]:
    return authentication_token_from_email(
        client=client, email=settings.EMAIL_TEST_USER, db=db
    )
