"""Company model."""
from datetime import date, datetime
from typing import TYPE_CHECKING
from sqlalchemy import String, Integer, DateTime, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.document import Document
    from app.models.kuv_entry import KuvEntry
    from app.models.red_flag import RedFlag


def _utcnow() -> datetime:
    return datetime.utcnow()


class Company(Base):
    """Company model representing companies from RPVS."""
    __tablename__ = "companies"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ico: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    legal_form: Mapped[str | None] = mapped_column(String, nullable=True)
    address_street: Mapped[str | None] = mapped_column(String, nullable=True)
    address_city: Mapped[str | None] = mapped_column(String, nullable=True)
    address_zip: Mapped[str | None] = mapped_column(String, nullable=True)
    rpvs_partner_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    cislo_vlozky: Mapped[str] = mapped_column(String, index=True, nullable=False)
    registration_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    deletion_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    kuv_entries: Mapped[list["KuvEntry"]] = relationship("KuvEntry", backref="company", lazy="selectin")
    documents: Mapped[list["Document"]] = relationship("Document", backref="company", lazy="selectin")
    red_flags: Mapped[list["RedFlag"]] = relationship("RedFlag", backref="company", lazy="selectin")
