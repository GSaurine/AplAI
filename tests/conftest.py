import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

import apps.api.db.models  # noqa: F401  (registers all tables)
from apps.api.config import get_settings
from apps.api.db import session as db_session


@pytest.fixture(autouse=True)
def _isolated_settings(tmp_path, monkeypatch):
    """Every test gets its own throwaway DB/uploads/secret-key location so
    tests never touch a real .aplai/ directory and can run in parallel. Also
    resets db/session.py's cached engine, which otherwise stays pinned to
    whichever tmp_path the first test in the process used."""
    monkeypatch.setenv("APLAI_DB_PATH", str(tmp_path / "aplai.db"))
    monkeypatch.setenv("APLAI_MASTER_KEY_PATH", str(tmp_path / "secret.key"))
    monkeypatch.setenv("APLAI_UPLOADS_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()
    db_session.reset_engine()
    yield
    get_settings.cache_clear()
    db_session.reset_engine()


@pytest_asyncio.fixture
async def session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
    await engine.dispose()


@pytest.fixture
def new_uuid() -> uuid.UUID:
    return uuid.uuid4()
