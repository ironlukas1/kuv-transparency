import importlib

from app.api.limiting import limiter
from app.database import get_db
from app.models.company import Company
from app.models.kuv_entry import KuvEntry, KuvType
from app.models.red_flag import FlagType, RedFlag
from app.schemas.stats import StatsResponse

_fastapi = importlib.import_module("fastapi")
APIRouter = _fastapi.APIRouter
Depends = _fastapi.Depends
Request = _fastapi.Request
_sqlalchemy = importlib.import_module("sqlalchemy")
case = _sqlalchemy.case
func = _sqlalchemy.func
select = _sqlalchemy.select


router = APIRouter(tags=["stats"])


@router.get("/stats", response_model=StatsResponse)
@limiter.limit("100/minute")
async def get_stats(
    request: Request,
    db=Depends(get_db),
) -> StatsResponse:
    total_companies = (await db.execute(select(func.count(Company.id)))).scalar_one()
    total_red_flags = (await db.execute(select(func.count(RedFlag.id)))).scalar_one()

    kuv_counts_stmt = select(
        func.sum(case((KuvEntry.kuv_type == KuvType.MANAGEMENT_SUBSTITUTE, 1), else_=0)),
        func.sum(case((KuvEntry.kuv_type == KuvType.REAL_OWNER, 1), else_=0)),
        func.sum(case((KuvEntry.kuv_type == KuvType.UNKNOWN, 1), else_=0)),
    )
    kuv_counts = (await db.execute(kuv_counts_stmt)).one()

    management_substitute_count = int(kuv_counts[0] or 0)
    explicit_real_owner_count = int(kuv_counts[1] or 0)
    unknown_count = int(kuv_counts[2] or 0)
    # UNKNOWN entries are companies without 6a exemption = real owners
    real_owner_count = explicit_real_owner_count + unknown_count

    red_flag_type_rows = (
        await db.execute(select(RedFlag.flag_type, func.count(RedFlag.id)).group_by(RedFlag.flag_type))
    ).all()
    red_flags_by_type = {flag_type.value: count for flag_type, count in red_flag_type_rows}
    for expected in FlagType:
        red_flags_by_type.setdefault(expected.value, 0)

    return StatsResponse(
        total_companies=total_companies,
        management_substitute_count=management_substitute_count,
        real_owner_count=real_owner_count,
        unknown_count=unknown_count,
        total_red_flags=total_red_flags,
        red_flags_by_type=red_flags_by_type,
    )
