"""Order: a print order placed by a customer at a shop."""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.customer import Customer
    from app.models.order_file import OrderFile
    from app.models.order_item import OrderItem
    from app.models.payment import Payment
    from app.models.print_job import PrintJob
    from app.models.shop import Shop


class Order(Base, TimestampMixin):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Simple string status for Phase 1: pending / in_progress / completed / cancelled.
    status: Mapped[str] = mapped_column(
        String(32), default="pending", nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=0, nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text)

    # --- Phase 2: WhatsApp order fields ---
    order_number: Mapped[str | None] = mapped_column(String(32), unique=True, index=True)
    source: Mapped[str] = mapped_column(String(16), default="whatsapp", nullable=False)
    # pending_upload / attached / processing / done
    document_status: Mapped[str] = mapped_column(
        String(32), default="pending_upload", nullable=False
    )
    copies: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    page_selection: Mapped[str] = mapped_column(String(16), default="all", nullable=False)
    page_range: Mapped[str | None] = mapped_column(String(64))
    color: Mapped[str] = mapped_column(String(16), default="bw", nullable=False)
    sides: Mapped[str] = mapped_column(String(16), default="single", nullable=False)
    paper_size: Mapped[str] = mapped_column(String(8), default="A4", nullable=False)
    orientation: Mapped[str] = mapped_column(String(16), default="portrait", nullable=False)
    binding: Mapped[str] = mapped_column(String(16), default="none", nullable=False)
    finishing: Mapped[str] = mapped_column(String(16), default="none", nullable=False)
    urgency: Mapped[str] = mapped_column(String(16), default="normal", nullable=False)
    # unpaid / paid / refunded
    payment_status: Mapped[str] = mapped_column(
        String(16), default="unpaid", nullable=False
    )
    # WhatsApp traceability (never customer-supplied identity).
    whatsapp_message_id: Mapped[str | None] = mapped_column(String(64), index=True)
    flow_id: Mapped[str | None] = mapped_column(String(64))

    shop: Mapped["Shop"] = relationship(back_populates="orders")
    customer: Mapped["Customer"] = relationship(back_populates="orders")
    files: Mapped[list["OrderFile"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    print_jobs: Mapped[list["PrintJob"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )