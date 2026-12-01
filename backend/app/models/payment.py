"""Payment: a payment recorded against an order."""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.order import Order


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0, nullable=False)
    # cash / upi / card / other
    method: Mapped[str] = mapped_column(String(32), default="cash", nullable=False)
    # pending / paid / failed / refunded
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)

    order: Mapped["Order"] = relationship(back_populates="payments")