import importlib
import logging
from datetime import datetime
from typing import Any

_sqlalchemy = importlib.import_module("sqlalchemy")
select = _sqlalchemy.select
selectinload = importlib.import_module("sqlalchemy.orm").selectinload

from app.flags.detector import (
    FrequentKuvChangesDetector,
    KuvManyCompaniesDetector,
    Section6aDetector,
)
from app.models.company import Company
from app.models.document import Document, KuvTypeDetected
from app.models.kuv_entry import KuvEntry, KuvType
from app.models.person import Person
from app.parser.kuv_detector import KuvDetector
from app.parser.pdf_parser import _normalize_for_match, extract_company_info_from_pdf, extract_text_from_pdf
from app.rpvs.client import RpvsClient

_utcnow = getattr(datetime, "utcnow")


class FlagEngine:
    def __init__(self, logger: logging.Logger | None = None) -> None:
        self.logger: logging.Logger = logger or logging.getLogger("app.flags.engine")

    async def _link_persons_to_document(
        self,
        session: Any,
        document: Any,
        text: str,
    ) -> int:
        """Find KUV entries for this document's company, match names in text, set source_document_id."""
        kuv_entries_result = await session.execute(
            select(KuvEntry)
            .where(KuvEntry.company_id == document.company_id)
            .options(selectinload(KuvEntry.person))
        )
        kuv_entries = kuv_entries_result.scalars().all()

        normalized_text = _normalize_for_match(text)
        linked_count = 0
        for entry in kuv_entries:
            person = entry.person
            if person is None:
                continue
            first = person.first_name.strip()
            last = person.last_name.strip()
            if not first or not last:
                continue
            name_fwd = _normalize_for_match(f"{first} {last}")
            name_rev = _normalize_for_match(f"{last} {first}")
            if name_fwd in normalized_text or name_rev in normalized_text:
                entry.source_document_id = document.id
                linked_count += 1

        return linked_count

    async def _parse_unparsed_documents(self, session: Any) -> int:
        detector = KuvDetector()
        parsed_count = 0

        docs_result = await session.execute(
            select(Document).where(
                Document.kuv_type_detected.is_(None),
                Document.parsed_at.is_(None),
            )
        )
        documents = docs_result.scalars().all()
        if not documents:
            return 0

        async with RpvsClient() as client:
            for document in documents:
                try:
                    pdf_bytes = await client.fetch_document_pdf(int(document.rpvs_doc_id))
                    text = extract_text_from_pdf(pdf_bytes)
                    await self._link_persons_to_document(session, document, text)
                    detection = detector.detect(text)
                    company_info = extract_company_info_from_pdf(text)

                    detected_type = KuvTypeDetected(detection.kuv_type)
                    document.kuv_type_detected = detected_type
                    document.detected_patterns = {
                        "confidence_score": detection.confidence_score,
                        "matched_patterns": detection.matched_patterns,
                        "raw_text_snippet": detection.raw_text_snippet,
                    }
                    document.parsed_at = _utcnow()

                    kuv_type = KuvType(detection.kuv_type)
                    kuv_entries_result = await session.execute(
                        select(KuvEntry).where(KuvEntry.company_id == document.company_id)
                    )
                    for kuv_entry in kuv_entries_result.scalars().all():
                        kuv_entry.kuv_type = kuv_type

                    company_result = await session.execute(select(Company).where(Company.id == document.company_id))
                    company = company_result.scalar_one_or_none()
                    if company is not None:
                        if company_info["ico"] and (not company.ico or company.ico.startswith("rpvs-")):
                            company.ico = company_info["ico"]
                        if company_info["name"] and (not company.name or company.name.startswith("RPVS partner")):
                            company.name = company_info["name"]
                        if company_info["legal_form"] and not company.legal_form:
                            company.legal_form = company_info["legal_form"]

                    parsed_count += 1
                except Exception:
                    self.logger.exception(
                        "failed to parse document company_id=%s rpvs_doc_id=%s",
                        document.company_id,
                        document.rpvs_doc_id,
                    )

        await session.flush()
        return parsed_count

    async def run(self, session: Any) -> dict[str, int]:
        parsed_documents = await self._parse_unparsed_documents(session)
        detectors = [
            Section6aDetector(),
            KuvManyCompaniesDetector(),
            FrequentKuvChangesDetector(),
        ]
        summary: dict[str, int] = {"parsed_documents": parsed_documents}

        for detector in detectors:
            flags = await detector.detect(session)
            for flag in flags:
                session.add(flag)
            await session.flush()
            summary[detector.__class__.__name__] = len(flags)

        await session.commit()
        return summary
