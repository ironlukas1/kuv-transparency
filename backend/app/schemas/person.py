from datetime import date
import importlib

_pydantic = importlib.import_module("pydantic")
BaseModel = _pydantic.BaseModel
ConfigDict = _pydantic.ConfigDict
Field = _pydantic.Field

from app.schemas.company import KuvEntryBrief


class PersonCompanyBrief(BaseModel):
    id: int
    ico: str
    name: str
    legal_form: str | None
    cislo_vlozky: str

    model_config = ConfigDict(from_attributes=True)


class PersonDetail(BaseModel):
    id: int
    first_name: str
    last_name: str
    dob: date | None = None
    title_prefix: str | None
    title_suffix: str | None
    is_public_official: bool
    kuv_entries: list[KuvEntryBrief] = Field(default_factory=list)
    companies: list[PersonCompanyBrief] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)
