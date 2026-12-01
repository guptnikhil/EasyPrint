"""PriceRule: a shop's pricing rule for a given print configuration."""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.shop import Shop


class PriceRule(Base, TimestampMixin):
    __tablename__ = "price_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    paper_size: Mapped[str | None] = mapped_column(String(32))
    print_type: Mapped[str | None] = mapped_column(String(32))
    color: Mapped[str | None] = mapped_column(String(32))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0, nullable=False)

    shop: Mapped["Shop"] = relationship(back_populates="price_rules")