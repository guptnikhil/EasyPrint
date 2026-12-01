"""PrintJob: a job sent to a printer for an order.

Actual sending logic (PrintNode) is out of scope for Phase 1.
"""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.printer import Printer


class PrintJob(Base, TimestampMixin):
    __tablename__ = "print_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    printer_id: Mapped[int] = mapped_column(
        ForeignKey("printers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # queued / printing / done / failed
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False)
    # Opaque payload / reference produced by the print service in a later phase.
    payload: Mapped[str | None] = mapped_column(Text)

    order: Mapped["Order"] = relationship(back_populates="print_jobs")
    printer: Mapped["Printer"] = relationship(back_populates="print_jobs")