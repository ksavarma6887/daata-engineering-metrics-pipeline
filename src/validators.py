from pydantic import BaseModel, Field, ValidationError
from typing import Any, Dict

class GithubRecord(BaseModel):
    tech: str
    repo: str
    as_of_date: str
    stars: int = Field(ge=0)
    forks: int = Field(ge=0)
    open_issues: int = Field(ge=0)
    watchers: int = Field(ge=0)
    subscribers_count: int = Field(ge=0)
    releases: int = Field(ge=0)

class PypiRecord(BaseModel):
    tech: str
    package: str
    as_of_date: str
    downloads_last_day: int = Field(ge=0)
    downloads_last_week: int = Field(ge=0)
    downloads_last_month: int = Field(ge=0)
    downloads_rolling_180d: int = Field(ge=0)

def validate_or_raise(model, payload: Dict[str, Any]):
    return model(**payload)
