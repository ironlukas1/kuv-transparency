"""Person model."""
import unicodedata
from datetime import date
from typing import TYPE_CHECKING
from sqlalchemy import String, Date, Boolean, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.kuv_entry import KuvEntry


class Person(Base):
    """Person model representing individuals (KÚV members, public officials)."""
    __tablename__ = "persons"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    first_name: Mapped[str] = mapped_column(String, nullable=False)
    last_name: Mapped[str] = mapped_column(String, nullable=False)
    dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    title_prefix: Mapped[str | None] = mapped_column(String, nullable=True)
    title_suffix: Mapped[str | None] = mapped_column(String, nullable=True)
    dedup_key: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    is_public_official: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    kuv_entries: Mapped[list["KuvEntry"]] = relationship("KuvEntry", backref="person", lazy="selectin")
    
    def __init__(
        self,
        first_name: str,
        last_name: str,
        dob: date | None = None,
        title_prefix: str | None = None,
        title_suffix: str | None = None,
        is_public_official: bool = False,
        **kwargs: object
    ):
        """Initialize Person and generate dedup_key."""
        super().__init__(**kwargs)
        self.first_name = first_name
        self.last_name = last_name
        self.dob = dob
        self.title_prefix = title_prefix
        self.title_suffix = title_suffix
        self.is_public_official = is_public_official
        
        # Generate dedup_key (ignoring titles)
        dob_str = dob.isoformat() if dob else ""
        raw_key = f"{first_name.lower().strip()} {last_name.lower().strip()} {dob_str}"
        self.dedup_key = unicodedata.normalize('NFC', raw_key)
