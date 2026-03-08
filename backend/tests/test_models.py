"""
TDD tests for database models.
Write tests FIRST (RED state), then implement models (GREEN state).
"""
import pytest
import unicodedata
from datetime import date, datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Person, KuvEntry, Document, RedFlag
from app.models.kuv_entry import KuvType
from app.models.document import KuvTypeDetected
from app.models.red_flag import FlagType, Severity


@pytest.mark.asyncio
async def test_company_creation(db_session: AsyncSession):
    """Test Company model can be created and saved."""
    company = Company(
        ico="12345678",
        name="Test s.r.o.",
        legal_form="s.r.o.",
        address_street="Hlavná 1",
        address_city="Bratislava",
        address_zip="81101",
        rpvs_partner_id=1001,
        cislo_vlozky="XII-1234/2024"
    )
    db_session.add(company)
    await db_session.commit()
    await db_session.refresh(company)
    
    assert company.id is not None
    assert company.ico == "12345678"
    assert company.created_at is not None
    assert company.updated_at is not None


@pytest.mark.asyncio
async def test_company_ico_unique(db_session: AsyncSession):
    """Test ICO uniqueness constraint."""
    company1 = Company(ico="11111111", name="First", rpvs_partner_id=2001, cislo_vlozky="A-1")
    db_session.add(company1)
    await db_session.commit()
    
    company2 = Company(ico="11111111", name="Second", rpvs_partner_id=2002, cislo_vlozky="A-2")
    db_session.add(company2)
    
    with pytest.raises(Exception):  # Will be IntegrityError
        await db_session.commit()


@pytest.mark.asyncio
async def test_person_creation(db_session: AsyncSession):
    """Test Person model can be created with dedup_key."""
    person = Person(
        first_name="Ján",
        last_name="Novák",
        dob=date(1980, 5, 15),
        title_prefix="Ing.",
        title_suffix="PhD."
    )
    db_session.add(person)
    await db_session.commit()
    await db_session.refresh(person)
    
    assert person.id is not None
    assert person.first_name == "Ján"
    assert person.dedup_key is not None
    assert person.is_public_official is False


@pytest.mark.asyncio
async def test_person_dedup_key_generation(db_session: AsyncSession):
    """Test dedup_key is generated correctly and ignores titles."""
    person1 = Person(
        first_name="Ján",
        last_name="Novák",
        dob=date(1980, 5, 15),
        title_prefix="Ing.",
        title_suffix="PhD."
    )
    person2 = Person(
        first_name="Ján",
        last_name="Novák",
        dob=date(1980, 5, 15),
        title_prefix="Dr.",  # Different title
        title_suffix=None
    )
    
    # Both should have same dedup_key (ignoring titles)
    expected = unicodedata.normalize('NFC', "ján novák 1980-05-15")
    assert person1.dedup_key == expected
    assert person2.dedup_key == expected


@pytest.mark.asyncio
async def test_person_dedup_key_without_dob(db_session: AsyncSession):
    """Test dedup_key generation without date of birth."""
    person = Person(
        first_name="Peter",
        last_name="Čech",
        dob=None
    )
    
    expected = unicodedata.normalize('NFC', "peter čech ")
    assert person.dedup_key == expected


@pytest.mark.asyncio
async def test_person_dedup_key_unique(db_session: AsyncSession):
    """Test dedup_key uniqueness constraint."""
    person1 = Person(first_name="Test", last_name="User", dob=date(1990, 1, 1))
    db_session.add(person1)
    await db_session.commit()
    
    person2 = Person(first_name="Test", last_name="User", dob=date(1990, 1, 1))
    db_session.add(person2)
    
    with pytest.raises(Exception):  # Will be IntegrityError
        await db_session.commit()


@pytest.mark.asyncio
async def test_kuv_entry_creation(db_session: AsyncSession):
    """Test KuvEntry model with relationships and enum."""
    company = Company(ico="99999999", name="KUV Test", rpvs_partner_id=3001, cislo_vlozky="B-1")
    person = Person(first_name="Anna", last_name="Kovács", dob=date(1975, 3, 20))
    db_session.add_all([company, person])
    await db_session.commit()
    
    kuv_entry = KuvEntry(
        company_id=company.id,
        person_id=person.id,
        kuv_type=KuvType.REAL_OWNER,
        valid_from=date(2020, 1, 1),
        valid_to=None,
        confidence_score=0.95
    )
    db_session.add(kuv_entry)
    await db_session.commit()
    await db_session.refresh(kuv_entry)
    
    assert kuv_entry.id is not None
    assert kuv_entry.kuv_type == KuvType.REAL_OWNER
    assert kuv_entry.confidence_score == 0.95


@pytest.mark.asyncio
async def test_kuv_entry_enum_values(db_session: AsyncSession):
    """Test all KuvType enum values."""
    assert KuvType.MANAGEMENT_SUBSTITUTE.value == "management_substitute"
    assert KuvType.REAL_OWNER.value == "real_owner"
    assert KuvType.UNKNOWN.value == "unknown"


@pytest.mark.asyncio
async def test_document_creation_with_jsonb(db_session: AsyncSession):
    """Test Document model with JSONB fields."""
    company = Company(ico="88888888", name="Doc Test", rpvs_partner_id=4001, cislo_vlozky="C-1")
    db_session.add(company)
    await db_session.commit()
    
    document = Document(
        company_id=company.id,
        rpvs_doc_id=123456,
        cislo_vlozky="C-1",
        valid_from=date(2021, 6, 1),
        valid_to=None,
        parsed_at=datetime.utcnow(),
        raw_text_hash="abc123def456",
        detected_patterns={"names": ["Ján Novák"], "dates": ["01.06.2021"]},
        kuv_type_detected=KuvTypeDetected.REAL_OWNER
    )
    db_session.add(document)
    await db_session.commit()
    await db_session.refresh(document)
    
    assert document.id is not None
    assert document.detected_patterns == {"names": ["Ján Novák"], "dates": ["01.06.2021"]}
    assert document.kuv_type_detected == KuvTypeDetected.REAL_OWNER


@pytest.mark.asyncio
async def test_document_rpvs_doc_id_unique(db_session: AsyncSession):
    """Test rpvs_doc_id uniqueness constraint."""
    company = Company(ico="77777777", name="Unique Doc Test", rpvs_partner_id=5001, cislo_vlozky="D-1")
    db_session.add(company)
    await db_session.commit()
    
    doc1 = Document(company_id=company.id, rpvs_doc_id=999, cislo_vlozky="D-1")
    db_session.add(doc1)
    await db_session.commit()
    
    doc2 = Document(company_id=company.id, rpvs_doc_id=999, cislo_vlozky="D-2")
    db_session.add(doc2)
    
    with pytest.raises(Exception):  # Will be IntegrityError
        await db_session.commit()


@pytest.mark.asyncio
async def test_red_flag_creation(db_session: AsyncSession):
    """Test RedFlag model with enums and JSONB details."""
    company = Company(ico="66666666", name="Flag Test", rpvs_partner_id=6001, cislo_vlozky="E-1")
    person = Person(first_name="Michal", last_name="Horák", dob=date(1985, 7, 10))
    db_session.add_all([company, person])
    await db_session.commit()
    
    red_flag = RedFlag(
        company_id=company.id,
        person_id=person.id,
        flag_type=FlagType.KUV_MANY_COMPANIES,
        severity=Severity.HIGH,
        details={"company_count": 15, "threshold": 10},
        detected_at=datetime.utcnow()
    )
    db_session.add(red_flag)
    await db_session.commit()
    await db_session.refresh(red_flag)
    
    assert red_flag.id is not None
    assert red_flag.flag_type == FlagType.KUV_MANY_COMPANIES
    assert red_flag.severity == Severity.HIGH
    assert red_flag.details["company_count"] == 15


@pytest.mark.asyncio
async def test_red_flag_enum_values(db_session: AsyncSession):
    """Test all RedFlag enum values."""
    assert FlagType.SECTION_6A_EXEMPTION.value == "section_6a_exemption"
    assert FlagType.KUV_MANY_COMPANIES.value == "kuv_many_companies"
    assert FlagType.FREQUENT_KUV_CHANGES.value == "frequent_kuv_changes"
    
    assert Severity.HIGH.value == "high"
    assert Severity.MEDIUM.value == "medium"
    assert Severity.LOW.value == "low"


@pytest.mark.asyncio
async def test_relationships(db_session: AsyncSession):
    """Test relationships between models."""
    company = Company(ico="55555555", name="Rel Test", rpvs_partner_id=7001, cislo_vlozky="F-1")
    person = Person(first_name="Eva", last_name="Szabó", dob=date(1992, 11, 5))
    db_session.add_all([company, person])
    await db_session.commit()
    
    kuv = KuvEntry(
        company_id=company.id,
        person_id=person.id,
        kuv_type=KuvType.MANAGEMENT_SUBSTITUTE,
        valid_from=date(2022, 1, 1)
    )
    db_session.add(kuv)
    await db_session.commit()
    
    # Query with relationships
    result = await db_session.execute(
        select(KuvEntry).where(KuvEntry.company_id == company.id)
    )
    found_kuv = result.scalar_one()
    
    assert found_kuv.company_id == company.id
    assert found_kuv.person_id == person.id
