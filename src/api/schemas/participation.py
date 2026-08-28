from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ParticipationBase(BaseModel):
    member_id: str
    event_id: int
    role: str  # Participant, Volunteer, Organizer, Speaker
    date: datetime


class ParticipationCreate(BaseModel):
    event_id: int
    role: str
    date: datetime


class ParticipationUpdate(BaseModel):
    role: str | None = None
    date: datetime | None = None


class ParticipationResponse(ParticipationBase):
    model_config = ConfigDict(from_attributes=True)
