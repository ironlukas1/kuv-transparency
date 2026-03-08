import argparse
import asyncio
import importlib
import json
import logging
from typing import Any

from app.database import AsyncSessionLocal
from app.flags.engine import FlagEngine

sqlalchemy_asyncio = importlib.import_module("sqlalchemy.ext.asyncio")
async_sessionmaker = sqlalchemy_asyncio.async_sessionmaker


async def _async_main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    session_factory: Any = AsyncSessionLocal
    async with session_factory() as session:
        summary = await FlagEngine().run(session)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.flags.run")
    _ = parser.parse_args()
    return asyncio.run(_async_main())


if __name__ == "__main__":
    raise SystemExit(main())
