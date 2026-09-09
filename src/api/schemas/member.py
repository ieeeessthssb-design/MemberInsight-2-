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
    photo: str | None = None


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
    photo: str | None = None


class ExtendedMemberQuery(BaseModel):
    """Combinable filters for GET /members/ (Phase E). All are optional and
    combined with AND semantics."""

    annee: str | None = None  # e.g. 2A
    specialite: str | None = None  # exact match (case-insensitive)
    search: str | None = None  # matches name/email, prefix-insensitive
    status: str | None = None  # Active | Inactive
    skills: str | None = None  # comma-separated, e.g. Python,SQL

    # Deprecated: kept for backward compatibility with existing clients.
    active_only: bool = False


class MemberExportRow(BaseModel):
    """One row of the CSV export (latest score included)."""

    id: uuid.UUID

    nom: str

    prenom: str

    email: str

    annee: str

    specialite: str

    date_adhesion: date

    is_active: bool

    skills: str  # comma-separated

    score: float | None

    def to_csv_row(self) -> list[str]:
        return [
            str(self.id),
            self.nom,
            self.prenom,
            self.email,
            self.annee,
            self.specialite,
            self.date_adhesion.isoformat(),
            str(self.is_active),
            self.skills,
            "" if self.score is None else f"{self.score:.2f}",
        ]


class MemberResponse(MemberBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
