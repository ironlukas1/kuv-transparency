from datetime import date, datetime
import importlib

_pydantic = importlib.import_module("pydantic")
BaseModel = _pydantic.BaseModel
ConfigDict = _pydantic.ConfigDict
Field = _pydantic.Field

from app.models.document import KuvTypeDetected
from app.models.kuv_entry import KuvType
from app.models.red_flag import FlagType, Severity


class PersonBrief(BaseModel):
    id: int
    first_name: str
    last_name: str
    title_prefix: str | None = None
    title_suffix: str | None = None

    model_config = ConfigDict(from_attributes=True)


class KuvEntryBrief(BaseModel):
    id: int
    kuv_type: KuvType
    confidence_score: float | None
    source_document_id: int | None = None
    person: PersonBrief | None = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class CompanyListItem(BaseModel):
    id: int
    ico: str
    name: str
    legal_form: str | None
    registration_date: date | None = None
    deletion_date: date | None = None
    cislo_vlozky: str
    kuv_entries: list[KuvEntryBrief] = Field(default_factory=list)
    red_flag_count: int = 0

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class PaginatedCompanies(BaseModel):
    items: list[CompanyListItem]
    total: int
    page: int
    page_size: int


class DocumentDetail(BaseModel):
    id: int
    rpvs_doc_id: int
    cislo_vlozky: str
    valid_from: date | None = None
    valid_to: date | None = None
    parsed_at: datetime | None = None
    kuv_type_detected: KuvTypeDetected | None = None
    detected_patterns: dict[str, object] | None = None

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class RedFlagBrief(BaseModel):
    id: int
    flag_type: FlagType
    severity: Severity
    details: dict[str, object]

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class CompanyDetail(BaseModel):
    id: int
    ico: str
    name: str
    legal_form: str | None
    address_street: str | None
    address_city: str | None
    address_zip: str | None
    registration_date: date | None = None
    deletion_date: date | None = None
    cislo_vlozky: str
    rpvs_partner_id: int
    kuv_entries: list[KuvEntryBrief] = Field(default_factory=list)
    documents: list[DocumentDetail] = Field(default_factory=list)
    red_flags: list[RedFlagBrief] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)
