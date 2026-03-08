from datetime import date
import importlib

pytest = importlib.import_module("pytest")

sqlalchemy = importlib.import_module("sqlalchemy")
select = sqlalchemy.select

from app.models.company import Company
from app.models.person import Person
from app.models.document import Document, KuvTypeDetected
from app.models.kuv_entry import KuvEntry, KuvType
from app.models.red_flag import RedFlag, FlagType, Severity
from app.flags.detector import (
    Section6aDetector,
    KuvManyCompaniesDetector,
    FrequentKuvChangesDetector,
)


@pytest.mark.asyncio
async def test_section6a_detector_creates_flag_for_management_substitute_doc(db_session):
    company = Company(ico="11110001", name="Alpha s.r.o.", rpvs_partner_id=91001, cislo_vlozky="A-1001")
    db_session.add(company)
    await db_session.flush()

    document = Document(
        company_id=company.id,
        rpvs_doc_id=501001,
        cislo_vlozky=company.cislo_vlozky,
        kuv_type_detected=KuvTypeDetected.MANAGEMENT_SUBSTITUTE,
        detected_patterns={"confidence_score": 0.9, "matched_patterns": ["pattern_6a"]},
    )
    db_session.add(document)
    await db_session.commit()

    detector = Section6aDetector()
    flags = await detector.detect(db_session)
    db_session.add_all(flags)
    await db_session.commit()

    result = await db_session.execute(select(RedFlag).where(RedFlag.company_id == company.id))
    all_flags = result.scalars().all()

    assert len(flags) == 1
    assert len(all_flags) == 1
    assert all_flags[0].flag_type == FlagType.SECTION_6A_EXEMPTION
    assert all_flags[0].severity == Severity.HIGH
    assert all_flags[0].details["document_id"] == document.id


@pytest.mark.asyncio
async def test_section6a_detector_skips_real_owner_docs(db_session):
    company = Company(ico="11110002", name="Beta s.r.o.", rpvs_partner_id=91002, cislo_vlozky="A-1002")
    db_session.add(company)
    await db_session.flush()

    document = Document(
        company_id=company.id,
        rpvs_doc_id=501002,
        cislo_vlozky=company.cislo_vlozky,
        kuv_type_detected=KuvTypeDetected.REAL_OWNER,
        detected_patterns={"confidence_score": 0.95},
    )
    db_session.add(document)
    await db_session.commit()

    detector = Section6aDetector()
    flags = await detector.detect(db_session)
    db_session.add_all(flags)
    await db_session.commit()

    result = await db_session.execute(select(RedFlag).where(RedFlag.company_id == company.id))
    all_flags = result.scalars().all()

    assert len(flags) == 0
    assert all_flags == []


@pytest.mark.asyncio
async def test_kuv_many_companies_detector_flags_person_in_3_plus_companies(db_session):
    person = Person(first_name="Jozef", last_name="Tester", dob=date(1980, 1, 1))
    c1 = Company(ico="11110011", name="C1", rpvs_partner_id=91101, cislo_vlozky="B-1")
    c2 = Company(ico="11110012", name="C2", rpvs_partner_id=91102, cislo_vlozky="B-2")
    c3 = Company(ico="11110013", name="C3", rpvs_partner_id=91103, cislo_vlozky="B-3")
    db_session.add_all([person, c1, c2, c3])
    await db_session.flush()

    entries = [
        KuvEntry(company_id=c1.id, person_id=person.id, kuv_type=KuvType.REAL_OWNER, valid_from=date(2021, 1, 1)),
        KuvEntry(company_id=c2.id, person_id=person.id, kuv_type=KuvType.REAL_OWNER, valid_from=date(2021, 6, 1)),
        KuvEntry(company_id=c3.id, person_id=person.id, kuv_type=KuvType.REAL_OWNER, valid_from=date(2022, 1, 1)),
    ]
    db_session.add_all(entries)
    await db_session.commit()

    detector = KuvManyCompaniesDetector()
    flags = await detector.detect(db_session)
    db_session.add_all(flags)
    await db_session.commit()

    result = await db_session.execute(
        select(RedFlag).where(
            RedFlag.person_id == person.id,
            RedFlag.flag_type == FlagType.KUV_MANY_COMPANIES,
        )
    )
    person_flags = result.scalars().all()

    assert len(flags) == 1
    assert len(person_flags) == 1
    assert person_flags[0].severity == Severity.MEDIUM
    assert person_flags[0].details["company_count"] == 3


@pytest.mark.asyncio
async def test_kuv_many_companies_detector_ignores_person_in_2_companies(db_session):
    person = Person(first_name="Milan", last_name="Dvojka", dob=date(1981, 2, 2))
    c1 = Company(ico="11110021", name="D1", rpvs_partner_id=91201, cislo_vlozky="C-1")
    c2 = Company(ico="11110022", name="D2", rpvs_partner_id=91202, cislo_vlozky="C-2")
    db_session.add_all([person, c1, c2])
    await db_session.flush()

    db_session.add_all(
        [
            KuvEntry(company_id=c1.id, person_id=person.id, kuv_type=KuvType.REAL_OWNER, valid_from=date(2023, 1, 1)),
            KuvEntry(company_id=c2.id, person_id=person.id, kuv_type=KuvType.REAL_OWNER, valid_from=date(2023, 3, 1)),
        ]
    )
    await db_session.commit()

    detector = KuvManyCompaniesDetector()
    flags = await detector.detect(db_session)
    db_session.add_all(flags)
    await db_session.commit()

    result = await db_session.execute(select(RedFlag).where(RedFlag.person_id == person.id))
    person_flags = result.scalars().all()

    assert len(flags) == 0
    assert person_flags == []


@pytest.mark.asyncio
async def test_frequent_changes_detector_flags_3_changes_in_2_years(db_session):
    person = Person(first_name="Change", last_name="Watcher", dob=date(1979, 9, 9))
    company = Company(ico="11110031", name="Churn s.r.o.", rpvs_partner_id=91301, cislo_vlozky="D-1")
    db_session.add_all([person, company])
    await db_session.flush()

    db_session.add_all(
        [
            KuvEntry(company_id=company.id, person_id=person.id, kuv_type=KuvType.UNKNOWN, valid_from=date(2021, 1, 1)),
            KuvEntry(company_id=company.id, person_id=person.id, kuv_type=KuvType.UNKNOWN, valid_from=date(2021, 8, 1)),
            KuvEntry(company_id=company.id, person_id=person.id, kuv_type=KuvType.UNKNOWN, valid_from=date(2022, 5, 1)),
        ]
    )
    await db_session.commit()

    detector = FrequentKuvChangesDetector()
    flags = await detector.detect(db_session)
    db_session.add_all(flags)
    await db_session.commit()

    result = await db_session.execute(
        select(RedFlag).where(
            RedFlag.company_id == company.id,
            RedFlag.flag_type == FlagType.FREQUENT_KUV_CHANGES,
        )
    )
    company_flags = result.scalars().all()

    assert len(flags) == 1
    assert len(company_flags) == 1
    assert company_flags[0].severity == Severity.LOW
    assert company_flags[0].details["change_count"] >= 3


@pytest.mark.asyncio
async def test_frequent_changes_detector_ignores_2_changes(db_session):
    person = Person(first_name="Low", last_name="Change", dob=date(1990, 10, 10))
    company = Company(ico="11110041", name="Stable s.r.o.", rpvs_partner_id=91401, cislo_vlozky="E-1")
    db_session.add_all([person, company])
    await db_session.flush()

    db_session.add_all(
        [
            KuvEntry(company_id=company.id, person_id=person.id, kuv_type=KuvType.UNKNOWN, valid_from=date(2021, 1, 1)),
            KuvEntry(company_id=company.id, person_id=person.id, kuv_type=KuvType.UNKNOWN, valid_from=date(2022, 1, 1)),
        ]
    )
    await db_session.commit()

    detector = FrequentKuvChangesDetector()
    flags = await detector.detect(db_session)
    db_session.add_all(flags)
    await db_session.commit()

    result = await db_session.execute(select(RedFlag).where(RedFlag.company_id == company.id))
    company_flags = result.scalars().all()

    assert len(flags) == 0
    assert company_flags == []
