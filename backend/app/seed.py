import argparse
import asyncio
import importlib
import json
import logging

from app.database import AsyncSessionLocal
from app.rpvs.pipeline import RpvsPipeline
from app.flags.engine import FlagEngine

sqlalchemy_asyncio = importlib.import_module("sqlalchemy.ext.asyncio")
async_sessionmaker = sqlalchemy_asyncio.async_sessionmaker

sqlalchemy = importlib.import_module("sqlalchemy")
select = sqlalchemy.select
func = sqlalchemy.func


async def seed(count: int = 500) -> dict[str, int]:
    """
    Seed the database with RPVS data and run the red flag engine.
    
    Steps:
    1. Run RPVS pipeline to fetch and store company/KUV/document data
    2. Run FlagEngine to parse documents and detect red flags
    3. Query final counts from database
    4. Return summary dictionary
    """
    from app.models import Company, KuvEntry, Document, RedFlag
    from app.models.document import KuvTypeDetected
    
    logging.info("Step 1: Running RPVS pipeline with count=%d", count)
    pipeline = RpvsPipeline(session_factory=AsyncSessionLocal)
    await pipeline.run(count=count)
    
    logging.info("Step 2: Running FlagEngine to parse documents and detect red flags")
    async with AsyncSessionLocal() as session:
        await FlagEngine().run(session)
    
    logging.info("Step 3: Querying final database counts")
    async with AsyncSessionLocal() as session:
        # Count companies
        companies_count = (await session.execute(select(func.count()).select_from(Company))).scalar_one()
        
        # Count KUV entries
        kuv_entries_count = (await session.execute(select(func.count()).select_from(KuvEntry))).scalar_one()
        
        # Count parsed documents (where parsed_at is not null)
        documents_parsed_count = (
            await session.execute(
                select(func.count()).select_from(Document).where(Document.parsed_at.isnot(None))
            )
        ).scalar_one()
        
        # Count management substitute documents
        management_substitute_count = (
            await session.execute(
                select(func.count())
                .select_from(Document)
                .where(Document.kuv_type_detected == KuvTypeDetected.MANAGEMENT_SUBSTITUTE)
            )
        ).scalar_one()
        
        # Count total red flags
        red_flags_count = (await session.execute(select(func.count()).select_from(RedFlag))).scalar_one()
    
    summary = {
        "companies": int(companies_count),
        "kuv_entries": int(kuv_entries_count),
        "documents_parsed": int(documents_parsed_count),
        "management_substitute": int(management_substitute_count),
        "red_flags": int(red_flags_count),
    }
    
    return summary


async def _async_main(count: int) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    summary = await seed(count=count)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.seed")
    parser.add_argument("--count", type=int, default=500, help="Number of companies to seed (default: 500)")
    args = parser.parse_args()
    return asyncio.run(_async_main(count=args.count))


if __name__ == "__main__":
    raise SystemExit(main())
