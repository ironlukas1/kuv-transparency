import importlib

from app.api.limiting import limiter
from app.database import get_db
from app.models.company import Company
from app.models.person import Person
from app.models.red_flag import FlagType, RedFlag, Severity
from app.schemas.red_flag import PaginatedRedFlags, RedFlagListItem

_fastapi = importlib.import_module("fastapi")
APIRouter = _fastapi.APIRouter
Depends = _fastapi.Depends
Query = _fastapi.Query
Request = _fastapi.Request
select = importlib.import_module("sqlalchemy").select


router = APIRouter(tags=["red-flags"])


@router.get("/red-flags", response_model=PaginatedRedFlags)
@limiter.limit("100/minute")
async def list_red_flags(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    flag_type: FlagType | None = Query(default=None),
    severity: Severity | None = Query(default=None),
    db=Depends(get_db),
) -> PaginatedRedFlags:
    filters = []
    if flag_type:
        filters.append(RedFlag.flag_type == flag_type)
    if severity:
        filters.append(RedFlag.severity == severity)

    count_stmt = select(RedFlag.id)
    if filters:
        count_stmt = count_stmt.where(*filters)
    total = len((await db.execute(count_stmt)).scalars().all())

    offset = (page - 1) * page_size
    stmt = (
        select(RedFlag, Company.name, Person.first_name, Person.last_name)
        .join(Company, Company.id == RedFlag.company_id)
        .outerjoin(Person, Person.id == RedFlag.person_id)
        .order_by(RedFlag.id)
        .offset(offset)
        .limit(page_size)
    )
    if filters:
        stmt = stmt.where(*filters)

    rows = (await db.execute(stmt)).all()
    items = []
    for red_flag, company_name, person_first_name, person_last_name in rows:
        person_name = None
        if person_first_name and person_last_name:
            person_name = f"{person_first_name} {person_last_name}"
        items.append(
            RedFlagListItem.model_validate(
                {
                    "id": red_flag.id,
                    "flag_type": red_flag.flag_type,
                    "severity": red_flag.severity,
                    "details": red_flag.details,
                    "company_id": red_flag.company_id,
                    "company_name": company_name,
                    "person_id": red_flag.person_id,
                    "person_name": person_name,
                }
            )
        )

    return PaginatedRedFlags(items=items, total=total, page=page, page_size=page_size)
