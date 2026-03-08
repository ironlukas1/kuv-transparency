"""RedFlag model."""
import enum
from datetime import datetime
from sqlalchemy import Integer, DateTime, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class FlagType(enum.Enum):
    """Enum for red flag types."""
    SECTION_6A_EXEMPTION = "section_6a_exemption"
    KUV_MANY_COMPANIES = "kuv_many_companies"
    FREQUENT_KUV_CHANGES = "frequent_kuv_changes"


class Severity(enum.Enum):
    """Enum for red flag severity."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RedFlag(Base):
    """RedFlag model representing suspicious patterns or compliance issues."""
    __tablename__ = "red_flags"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    person_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("persons.id"), nullable=True)
    flag_type: Mapped[FlagType] = mapped_column(Enum(FlagType), nullable=False)
    severity: Mapped[Severity] = mapped_column(Enum(Severity), nullable=False)
    details: Mapped[dict] = mapped_column(JSONB, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
