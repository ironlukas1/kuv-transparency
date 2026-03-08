"""KuvEntry model."""
import enum
from datetime import date
from typing import TYPE_CHECKING
from sqlalchemy import Integer, Date, Float, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.document import Document


class KuvType(enum.Enum):
    """Enum for KÚV entry type."""
    MANAGEMENT_SUBSTITUTE = "management_substitute"
    REAL_OWNER = "real_owner"
    UNKNOWN = "unknown"


class KuvEntry(Base):
    """KuvEntry model representing beneficial owner or management substitute relationship."""
    __tablename__: str = "kuv_entries"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    person_id: Mapped[int] = mapped_column(Integer, ForeignKey("persons.id"), nullable=False)
    kuv_type: Mapped[KuvType] = mapped_column(Enum(KuvType), nullable=False)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_document_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("documents.id"), nullable=True
    )

    source_document: Mapped["Document | None"] = relationship("Document", lazy="selectin")
