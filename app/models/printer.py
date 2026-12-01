"""Printer: a physical printer registered to a shop.

``printer_key`` stores a reference/identifier for a later PrintNode integration.
It is nullable and never hardcoded.
"""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.print_job import PrintJob
    from app.models.shop import Shop


class Printer(Base, TimestampMixin):
    __tablename__ = "printers"

    id: Mapped[int] = mapped_column(primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    # Opaque identifier for the external print service; populated in a later phase.
    printer_key: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), default="offline", nullable=False)

    shop: Mapped["Shop"] = relationship(back_populates="printers")
    print_jobs: Mapped[list["PrintJob"]] = relationship(
        back_populates="printer", cascade="all, delete-orphan"
    )