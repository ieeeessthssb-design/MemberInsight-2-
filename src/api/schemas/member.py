import uuid
from datetime import date
from pydantic import BaseModel, EmailStr, ConfigDict


class MemberBase(BaseModel):
    nom: str
    prenom: str
    email: EmailStr
    annee: str  # 1A-5A
    specialite: str
    date_adhesion: date
    is_active: bool = True


class MemberCreate(MemberBase):
    pass


class MemberUpdate(BaseModel):
    nom: str | None = None
    prenom: str | None = None
    email: EmailStr | None = None
    annee: str | None = None
    specialite: str | None = None
    date_adhesion: date | None = None
    is_active: bool | None = None


class MemberResponse(MemberBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
