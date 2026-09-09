import uuid
from datetime import date
from pydantic import BaseModel, ConfigDict


class CertificationBase(BaseModel):
    member_id: uuid.UUID
    nom: str
    date_obtention: date
    validee: bool = False


class CertificationCreate(BaseModel):
    member_id: str
    nom: str
    date_obtention: date
    validee: bool = False


class CertificationUpdate(BaseModel):
    nom: str | None = None
    date_obtention: date | None = None
    validee: bool | None = None


class CertificationResponse(CertificationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
