import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class EngagementBase(BaseModel):
    member_id: uuid.UUID
    score: float
    date_calcul: datetime
    details: dict | None = None


class EngagementCreate(BaseModel):
    score: float
    details: dict | None = None


class EngagementUpdate(BaseModel):
    score: float | None = None
    details: dict | None = None


class EngagementResponse(EngagementBase):
    model_config = ConfigDict(from_attributes=True)
