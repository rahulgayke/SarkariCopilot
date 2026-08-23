from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class Qualification(BaseModel):
    level: str = Field(description="Example: 10th, 12th, Diploma, Bachelor's, Master's")
    name: str = Field(description="Example: B.E. Mechanical Engineering")
    institution: str | None = None
    passing_year: int | None = Field(default=None, ge=1950, le=2100)


class CandidateProfileUpsert(BaseModel):
    date_of_birth: date | None = None
    category: str | None = Field(default=None, max_length=32)
    domicile_state: str | None = Field(default=None, max_length=80)
    is_pwd: bool = False
    qualifications: list[Qualification] = Field(default_factory=list)
    experience_months: int = Field(default=0, ge=0, le=720)
    preferred_states: list[str] = Field(default_factory=list)
    preferred_departments: list[str] = Field(default_factory=list)


class CandidateProfileRead(CandidateProfileUpsert):
    model_config = ConfigDict(from_attributes=True)

    created_at: datetime
    updated_at: datetime
