import uuid
from datetime import date
from pydantic import BaseModel, ConfigDict


class TravelGrantBase(BaseModel):
    member_id: uuid.UUID
    date_soumission: date
    statut: str = "Pending"


class TravelGrantCreate(BaseModel):
    date_soumission: date


class TravelGrantUpdate(BaseModel):
    statut: str | None = None


class TravelGrantResponse(TravelGrantBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
