import importlib

BaseModel = importlib.import_module("pydantic").BaseModel


class StatsResponse(BaseModel):
    total_companies: int
    management_substitute_count: int
    real_owner_count: int
    unknown_count: int
    total_red_flags: int
    red_flags_by_type: dict[str, int]
