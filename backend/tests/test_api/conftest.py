import importlib

pytest_asyncio = importlib.import_module("pytest_asyncio")

from app.database import engine
from app.models.base import Base


@pytest_asyncio.fixture(scope="session", autouse=True)
async def ensure_api_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
