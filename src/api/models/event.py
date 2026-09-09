from datetime import date

from sqlalchemy import Date, Integer, String, Text, event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.database import Base
from src.api.services.slugs import derive_event_slug


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    titre: Mapped[str] = mapped_column(String(300), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # Workshop, Hackathon, etc.
    # Optional long description shown on the event detail page.
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Optional banner image stored as a data URI (same approach as member photo).
    banner: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Stable URL slug (<id>-<title>) for addressable event detail pages.
    slug: Mapped[str] = mapped_column(String(200), nullable=False, unique=True, index=True)

    # Relationships
    participations: Mapped[list["EventParticipation"]] = relationship(
        "EventParticipation", back_populates="event", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Event {self.titre}>"


@event.listens_for(Event, "before_insert")
def _derive_slug(mapper, connection, target: "Event"):
    """Guarantee a slug on every insert path (CRUD, tests, scripts)."""
    if not target.slug:
        target.slug = derive_event_slug(target.titre)
