import importlib
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, override

_sqlalchemy = importlib.import_module("sqlalchemy")

select = _sqlalchemy.select
func = _sqlalchemy.func
and_ = _sqlalchemy.and_

from app.models.document import Document, KuvTypeDetected
from app.models.kuv_entry import KuvEntry
from app.models.red_flag import FlagType, RedFlag, Severity

_utcnow = getattr(datetime, "utcnow")


class BaseDetector(ABC):
    @abstractmethod
    async def detect(self, session: Any) -> list[RedFlag]:
        ...


class Section6aDetector(BaseDetector):
    @override
    async def detect(self, session: Any) -> list[RedFlag]:
        flags: list[RedFlag] = []
        flagged_company_ids: set[int] = set()
        docs_result = await session.execute(
            select(Document).where(Document.kuv_type_detected == KuvTypeDetected.MANAGEMENT_SUBSTITUTE)
        )
        documents = docs_result.scalars().all()

        for document in documents:
            company_id = int(document.company_id)
            if company_id in flagged_company_ids:
                continue

            exists_result = await session.execute(
                select(RedFlag.id).where(
                    RedFlag.company_id == company_id,
                    RedFlag.flag_type == FlagType.SECTION_6A_EXEMPTION,
                )
            )
            if exists_result.scalar_one_or_none() is not None:
                flagged_company_ids.add(company_id)
                continue

            details = {
                "document_id": document.id,
                "rpvs_doc_id": document.rpvs_doc_id,
            }
            if document.detected_patterns and "confidence_score" in document.detected_patterns:
                details["confidence_score"] = document.detected_patterns["confidence_score"]

            flags.append(
                RedFlag(
                    company_id=company_id,
                    flag_type=FlagType.SECTION_6A_EXEMPTION,
                    severity=Severity.HIGH,
                    details=details,
                    detected_at=_utcnow(),
                )
            )
            flagged_company_ids.add(company_id)

        return flags


class KuvManyCompaniesDetector(BaseDetector):
    @staticmethod
    def _entries_overlap(a: Any, b: Any) -> bool:
        """NULL valid_to = open-ended (active), NULL valid_from = always overlaps."""
        if a.company_id == b.company_id:
            return False
        a_from = a.valid_from
        a_to = a.valid_to
        b_from = b.valid_from
        b_to = b.valid_to
        if a_from is None or b_from is None:
            return True
        if a_to is None and b_to is None:
            return True
        if a_to is None:
            return b_to >= a_from
        if b_to is None:
            return a_to >= b_from
        return a_from <= b_to and b_from <= a_to

    @override
    async def detect(self, session: Any) -> list[RedFlag]:
        flags: list[RedFlag] = []

        persons_result = await session.execute(
            select(KuvEntry.person_id)
            .group_by(KuvEntry.person_id)
            .having(func.count(func.distinct(KuvEntry.company_id)) >= 3)
        )
        person_ids = [int(person_id) for person_id in persons_result.scalars().all()]

        for person_id in person_ids:
            exists_result = await session.execute(
                select(RedFlag.id).where(
                    RedFlag.person_id == person_id,
                    RedFlag.flag_type == FlagType.KUV_MANY_COMPANIES,
                )
            )
            if exists_result.scalar_one_or_none() is not None:
                continue

            entries_result = await session.execute(
                select(KuvEntry)
                .where(KuvEntry.person_id == person_id)
                .order_by(KuvEntry.company_id.asc())
            )
            entries = entries_result.scalars().all()

            overlapping_company_ids: set[int] = set()
            for i, entry_a in enumerate(entries):
                for entry_b in entries[i + 1 :]:
                    if self._entries_overlap(entry_a, entry_b):
                        overlapping_company_ids.add(int(entry_a.company_id))
                        overlapping_company_ids.add(int(entry_b.company_id))

            if len(overlapping_company_ids) < 3:
                continue

            sorted_ids = sorted(overlapping_company_ids)
            flags.append(
                RedFlag(
                    company_id=sorted_ids[0],
                    person_id=person_id,
                    flag_type=FlagType.KUV_MANY_COMPANIES,
                    severity=Severity.MEDIUM,
                    details={
                        "person_id": person_id,
                        "company_count": len(sorted_ids),
                        "company_ids": sorted_ids,
                    },
                    detected_at=_utcnow(),
                )
            )

        return flags


class FrequentKuvChangesDetector(BaseDetector):
    WINDOW_YEARS: int = 2

    @override
    async def detect(self, session: Any) -> list[RedFlag]:
        flags: list[RedFlag] = []
        window_span = timedelta(days=365 * self.WINDOW_YEARS)

        company_ids_result = await session.execute(select(KuvEntry.company_id).group_by(KuvEntry.company_id))
        company_ids = [int(company_id) for company_id in company_ids_result.scalars().all()]

        for company_id in company_ids:
            exists_result = await session.execute(
                select(RedFlag.id).where(
                    RedFlag.company_id == company_id,
                    RedFlag.flag_type == FlagType.FREQUENT_KUV_CHANGES,
                )
            )
            if exists_result.scalar_one_or_none() is not None:
                continue

            entries_result = await session.execute(
                select(KuvEntry)
                .where(and_(KuvEntry.company_id == company_id, KuvEntry.valid_from.is_not(None)))
                .order_by(KuvEntry.valid_from.asc(), KuvEntry.id.asc())
            )
            entries = entries_result.scalars().all()
            if len(entries) < 3:
                continue

            max_count = 0
            max_ids: list[int] = []
            for anchor in entries:
                anchor_date = anchor.valid_from
                if anchor_date is None:
                    continue
                window_end = anchor_date + window_span
                window_entries = [
                    entry
                    for entry in entries
                    if entry.valid_from is not None and anchor_date <= entry.valid_from <= window_end
                ]
                if len(window_entries) > max_count:
                    max_count = len(window_entries)
                    max_ids = [int(entry.id) for entry in window_entries]

            if max_count >= 3:
                flags.append(
                    RedFlag(
                        company_id=company_id,
                        flag_type=FlagType.FREQUENT_KUV_CHANGES,
                        severity=Severity.LOW,
                        details={
                            "change_count": max_count,
                            "window_years": self.WINDOW_YEARS,
                            "kuv_entry_ids": max_ids,
                        },
                        detected_at=_utcnow(),
                    )
                )

        return flags
