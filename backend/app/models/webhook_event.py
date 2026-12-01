"""WebhookEvent: stores processed WhatsApp webhook event IDs for idempotency.

Meta can deliver the same event more than once. We record each event id and
skip duplicates so a single user action never creates duplicate orders.
"""

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin


class WebhookEvent(Base, TimestampMixin):
    __tablename__ = "webhook_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    # The Meta message/status id (or a derived stable id) — unique per event.
    event_id: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    # received / processed / failed
    status: Mapped[str] = mapped_column(String(16), default="received", nullable=False)
    payload: Mapped[str | None] = mapped_column(Text)