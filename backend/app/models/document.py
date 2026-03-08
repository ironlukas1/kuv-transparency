"""Document model."""
import enum
from datetime import date, datetime
from sqlalchemy import String, Integer, Date, DateTime, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class KuvTypeDetected(enum.Enum):
    """Enum for detected KÚV type in document."""
    MANAGEMENT_SUBSTITUTE = "management_substitute"
    REAL_OWNER = "real_owner"
    UNKNOWN = "unknown"


class Document(Base):
    """Document model representing RPVS documents."""
    __tablename__ = "documents"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    rpvs_doc_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    cislo_vlozky: Mapped[str] = mapped_column(String, nullable=False)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    parsed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    raw_text_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    detected_patterns: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    kuv_type_detected: Mapped[KuvTypeDetected | None] = mapped_column(
        Enum(KuvTypeDetected), nullable=True
    )
