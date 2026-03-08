import importlib

from app.database import get_db
from app.models.company import Company
from app.models.kuv_entry import KuvEntry, KuvType
from app.models.person import Person
from app.models.red_flag import RedFlag
from app.schemas.company import (
    CompanyDetail,
    CompanyListItem,
    PaginatedCompanies,
)

_fastapi = importlib.import_module("fastapi")
APIRouter = _fastapi.APIRouter
Depends = _fastapi.Depends
HTTPException = _fastapi.HTTPException
Query = _fastapi.Query

_sqlalchemy = importlib.import_module("sqlalchemy")
and_ = _sqlalchemy.and_
exists = _sqlalchemy.exists
func = _sqlalchemy.func
or_ = _sqlalchemy.or_
select = _sqlalchemy.select
selectinload = importlib.import_module("sqlalchemy.orm").selectinload


router = APIRouter(tags=["companies"])


@router.get("/companies", response_model=PaginatedCompanies)
async def list_companies(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    kuv_type: KuvType | None = Query(default=None),
    has_red_flag: bool | None = Query(default=None),
    sort_order: str = Query(default="desc", regex="^(asc|desc)$"),
    db=Depends(get_db),
) -> PaginatedCompanies:
    base_filters = []

    if search:
        pattern = f"%{search}%"
        base_filters.append(or_(Company.name.ilike(pattern), Company.ico.ilike(pattern)))

    if kuv_type:
        if kuv_type == KuvType.REAL_OWNER:
            matching_types = [KuvType.REAL_OWNER, KuvType.UNKNOWN]
        else:
            matching_types = [kuv_type]
        base_filters.append(
            exists(
                select(KuvEntry.id).where(
                    and_(KuvEntry.company_id == Company.id, KuvEntry.kuv_type.in_(matching_types))
                )
            )
        )

    if has_red_flag is not None:
        red_flag_exists = exists(select(RedFlag.id).where(RedFlag.company_id == Company.id))
        base_filters.append(red_flag_exists if has_red_flag else ~red_flag_exists)

    count_stmt = select(func.count(Company.id))
    if base_filters:
        count_stmt = count_stmt.where(*base_filters)
    total = (await db.execute(count_stmt)).scalar_one()

    offset = (page - 1) * page_size
    order_col = Company.registration_date if sort_order == "asc" else Company.registration_date
    order_clause = order_col.asc().nullslast() if sort_order == "asc" else order_col.desc().nullslast()
    stmt = (
        select(Company)
        .options(
            selectinload(Company.kuv_entries),
            selectinload(Company.red_flags),
        )
        .order_by(order_clause, Company.id.desc())
        .offset(offset)
        .limit(page_size)
    )
    if base_filters:
        stmt = stmt.where(*base_filters)

    companies = (await db.execute(stmt)).scalars().all()

    person_map = {}
    company_ids = [company.id for company in companies]
    if company_ids:
        person_rows = (
            await db.execute(
                select(KuvEntry.id, Person.id, Person.first_name, Person.last_name, Person.title_prefix, Person.title_suffix)
                .join(Person, Person.id == KuvEntry.person_id)
                .where(KuvEntry.company_id.in_(company_ids))
            )
        ).all()
        person_map = {
            kuv_id: {"id": person_id, "first_name": first_name, "last_name": last_name, "title_prefix": title_prefix, "title_suffix": title_suffix}
            for kuv_id, person_id, first_name, last_name, title_prefix, title_suffix in person_rows
        }

    items = [
        CompanyListItem.model_validate(
            {
                "id": company.id,
                "ico": company.ico,
                "name": company.name,
                "legal_form": company.legal_form,
                "registration_date": company.registration_date,
                "deletion_date": company.deletion_date,
                "cislo_vlozky": company.cislo_vlozky,
                "kuv_entries": [
                    {
                        "id": entry.id,
                        "kuv_type": entry.kuv_type,
                        "confidence_score": entry.confidence_score,
                        "source_document_id": entry.source_document_id,
                        "person": person_map.get(entry.id),
                    }
                    for entry in company.kuv_entries
                ],
                "red_flag_count": len(company.red_flags),
            }
        )
        for company in companies
    ]

    return PaginatedCompanies(items=items, total=total, page=page, page_size=page_size)


@router.get("/companies/{company_id}", response_model=CompanyDetail)
async def get_company(
    company_id: int,
    db=Depends(get_db),
) -> CompanyDetail:
    stmt = (
        select(Company)
        .where(Company.id == company_id)
        .options(
            selectinload(Company.kuv_entries),
            selectinload(Company.documents),
            selectinload(Company.red_flags),
        )
    )
    company = (await db.execute(stmt)).scalar_one_or_none()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    person_rows = (
        await db.execute(
            select(KuvEntry.id, Person.id, Person.first_name, Person.last_name, Person.title_prefix, Person.title_suffix)
            .join(Person, Person.id == KuvEntry.person_id)
            .where(KuvEntry.company_id == company.id)
        )
    ).all()
    person_map = {
        kuv_id: {"id": person_id, "first_name": first_name, "last_name": last_name, "title_prefix": title_prefix, "title_suffix": title_suffix}
        for kuv_id, person_id, first_name, last_name, title_prefix, title_suffix in person_rows
    }

    detail_payload = {
        "id": company.id,
        "ico": company.ico,
        "name": company.name,
        "legal_form": company.legal_form,
        "address_street": company.address_street,
        "address_city": company.address_city,
        "address_zip": company.address_zip,
        "registration_date": company.registration_date,
        "deletion_date": company.deletion_date,
        "cislo_vlozky": company.cislo_vlozky,
        "rpvs_partner_id": company.rpvs_partner_id,
        "kuv_entries": [
            {
                "id": entry.id,
                "kuv_type": entry.kuv_type,
                "confidence_score": entry.confidence_score,
                "source_document_id": entry.source_document_id,
                "person": person_map.get(entry.id),
            }
            for entry in company.kuv_entries
        ],
        "documents": company.documents,
        "red_flags": company.red_flags,
    }

    return CompanyDetail.model_validate(detail_payload)
