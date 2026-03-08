import importlib

_pydantic = importlib.import_module("pydantic")
BaseModel = _pydantic.BaseModel
ConfigDict = _pydantic.ConfigDict

from app.models.red_flag import FlagType, Severity


class RedFlagListItem(BaseModel):
    id: int
    flag_type: FlagType
    severity: Severity
    details: dict[str, object]
    company_id: int
    company_name: str
    person_id: int | None = None
    person_name: str | None = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class PaginatedRedFlags(BaseModel):
    items: list[RedFlagListItem]
    total: int
    page: int
    page_size: int
