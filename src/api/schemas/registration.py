import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RegistrationCreate(BaseModel):
    """Public application payload — an applicant's contact info + password."""

    email: str
    nom: str = Field(min_length=1, max_length=100)
    prenom: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8)
    specialite: str | None = None

    @field_validator("email")
    @classmethod
    def email_must_look_valid(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("invalid email format")
        return value


class RegistrationResponse(BaseModel):
    id: uuid.UUID
    email: str
    nom: str
    prenom: str
    status: str
    created_at: datetime
    decided_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class RegistrationDecision(BaseModel):
    decision: str  # "accept" | "reject"

    @field_validator("decision")
    @classmethod
    def decision_must_be_known(cls, value: str) -> str:
        if value not in {"accept", "reject"}:
            raise ValueError("decision must be 'accept' or 'reject'")
        return value


class AuditLogResponse(BaseModel):
    id: int
    officer_email: str
    action: str
    target: str | None = None
    detail: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SpecialtyCreate(BaseModel):
    nom: str = Field(min_length=1, max_length=50)


class SpecialtyResponse(BaseModel):
    id: int
    nom: str

    model_config = ConfigDict(from_attributes=True)


class DateRange(BaseModel):
    since: date | None = None
    until: date | None = None
