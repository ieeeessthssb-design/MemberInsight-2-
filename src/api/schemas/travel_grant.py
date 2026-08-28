from datetime import date
from pydantic import BaseModel, ConfigDict


class TravelGrantBase(BaseModel):
    member_id: str
    date_soumission: date
    statut: str = "Pending"  # Pending, Approved, Rejected


class TravelGrantCreate(BaseModel):
    date_soumission: date


class TravelGrantUpdate(BaseModel):
    statut: str | None = None


class TravelGrantResponse(TravelGrantBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
