from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.api.database import Base


class Specialty(Base):
    """A predefined member specialty (managed by the super admin)."""

    __tablename__ = "specialties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nom: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)

    def __repr__(self) -> str:
        return f"<Specialty {self.nom}>"
