from datetime import date as DateType
from pydantic import BaseModel, ConfigDict


class EventBase(BaseModel):
    titre: str
    date: DateType
    type: str  # Workshop, Hackathon, Conference, Training, Competition


class EventCreate(EventBase):
    description: str | None = None
    banner: str | None = None


class EventUpdate(BaseModel):
    titre: str | None = None
    date: DateType | None = None
    type: str | None = None
    description: str | None = None
    banner: str | None = None


class EventResponse(EventBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    description: str | None = None
    banner: str | None = None
