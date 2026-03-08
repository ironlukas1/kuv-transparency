import importlib

from app.api.limiting import limiter
from app.database import get_db
from app.models.company import Company
from app.models.kuv_entry import KuvEntry
from app.models.person import Person
from app.schemas.person import PersonCompanyBrief, PersonDetail

_fastapi = importlib.import_module("fastapi")
APIRouter = _fastapi.APIRouter
Depends = _fastapi.Depends
HTTPException = _fastapi.HTTPException
Request = _fastapi.Request

select = importlib.import_module("sqlalchemy").select
selectinload = importlib.import_module("sqlalchemy.orm").selectinload


router = APIRouter(tags=["persons"])


@router.get("/persons/{person_id}", response_model=PersonDetail)
@limiter.limit("100/minute")
async def get_person(
    request: Request,
    person_id: int,
    db=Depends(get_db),
) -> PersonDetail:
    stmt = (
        select(Person)
        .where(Person.id == person_id)
        .options(selectinload(Person.kuv_entries))
    )
    person = (await db.execute(stmt)).scalar_one_or_none()
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")

    companies_stmt = (
        select(Company)
        .join(KuvEntry, KuvEntry.company_id == Company.id)
        .where(KuvEntry.person_id == person_id)
        .order_by(Company.id)
    )
    companies = (await db.execute(companies_stmt)).scalars().unique().all()
    unique_companies = [PersonCompanyBrief.model_validate(company) for company in companies]

    return PersonDetail.model_validate(
        {
            "id": person.id,
            "first_name": person.first_name,
            "last_name": person.last_name,
            "dob": person.dob,
            "title_prefix": person.title_prefix,
            "title_suffix": person.title_suffix,
            "is_public_official": person.is_public_official,
            "kuv_entries": person.kuv_entries,
            "companies": unique_companies,
        }
    )
