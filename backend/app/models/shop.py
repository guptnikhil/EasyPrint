"""Shop: the printing business that owns everything else."""

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.customer import Customer
    from app.models.order import Order
    from app.models.price_rule import PriceRule
    from app.models.printer import Printer


class Shop(Base, TimestampMixin):
    __tablename__ = "shops"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32))
    email: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(String(512))
    # Bcrypt-hashed password for dashboard login.
    hashed_password: Mapped[str | None] = mapped_column(String(255))
    # Maps an inbound WhatsApp message (metadata.phone_number_id) to this shop.
    whatsapp_phone_number_id: Mapped[str | None] = mapped_column(
        String(64), index=True
    )

    customers: Mapped[list["Customer"]] = relationship(
        back_populates="shop", cascade="all, delete-orphan"
    )
    orders: Mapped[list["Order"]] = relationship(
        back_populates="shop", cascade="all, delete-orphan"
    )
    price_rules: Mapped[list["PriceRule"]] = relationship(
        back_populates="shop", cascade="all, delete-orphan"
    )
    printers: Mapped[list["Printer"]] = relationship(
        back_populates="shop", cascade="all, delete-orphan"
    )