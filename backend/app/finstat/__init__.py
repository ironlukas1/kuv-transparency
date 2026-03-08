from pydantic import BaseModel


class FinStatCompany(BaseModel):
    ico: str
    name: str
    revenue: float | None = None
    employees: int | None = None


async def get_company(ico: str) -> FinStatCompany:
    raise NotImplementedError("# TODO: Integrate FinStat API when key is available (FINSTAT_API_KEY env var)")
