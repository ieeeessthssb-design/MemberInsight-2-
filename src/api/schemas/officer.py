import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OfficerCreate(BaseModel):
    email: str
    password: str = Field(min_length=8)
    nom: str = Field(min_length=1)
    role: str = "officer"  # "officer" | "admin"

    @field_validator("email")
    @classmethod
    def email_must_look_valid(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("invalid email format")
        return value

    @field_validator("role")
    @classmethod
    def role_must_be_known(cls, value: str) -> str:
        if value not in {"officer", "admin", "super_admin"}:
            raise ValueError("role must be 'officer', 'admin' or 'super_admin'")
        return value


class OfficerResponse(BaseModel):
    id: uuid.UUID
    email: str
    nom: str
    role: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"