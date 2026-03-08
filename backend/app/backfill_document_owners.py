import asyncio
import importlib
import logging

_sqlalchemy = importlib.import_module("sqlalchemy")
select = _sqlalchemy.select

from app.database import AsyncSessionLocal
from app.flags.engine import FlagEngine
from app.models.document import Document
from app.parser.pdf_parser import extract_text_from_pdf
from app.rpvs.client import RpvsClient


async def backfill() -> int:
    logger = logging.getLogger("app.backfill")
    engine = FlagEngine(logger=logger)
    total_linked = 0

    async with AsyncSessionLocal() as session:
        docs_result = await session.execute(
            select(Document).where(Document.parsed_at.isnot(None))
        )
        documents = docs_result.scalars().all()
        logger.info("Found %d parsed documents to backfill", len(documents))

        async with RpvsClient() as client:
            for i, document in enumerate(documents, 1):
                try:
                    pdf_bytes = await client.fetch_document_pdf(int(document.rpvs_doc_id))
                    text = extract_text_from_pdf(pdf_bytes)
                    linked = await engine._link_persons_to_document(session, document, text)
                    total_linked += linked
                    if linked > 0:
                        logger.info(
                            "[%d/%d] doc rpvs_id=%s: linked %d person(s)",
                            i, len(documents), document.rpvs_doc_id, linked,
                        )
                except Exception:
                    logger.exception(
                        "[%d/%d] Failed to process doc rpvs_id=%s",
                        i, len(documents), document.rpvs_doc_id,
                    )

        await session.commit()

    logger.info("Backfill complete: linked %d total entries", total_linked)
    return total_linked


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    result = asyncio.run(backfill())
    print(f"Backfill complete: {result} entries linked to documents")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
