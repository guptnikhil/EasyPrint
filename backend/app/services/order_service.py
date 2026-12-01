"""Order creation, customer identification and webhook idempotency (Phase 2).

All functions operate on a SQLAlchemy session and never trust customer-supplied
identity fields: the customer is always derived from the verified WhatsApp
sender number and scoped to a shop.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer, Order, OrderFile, WebhookEvent

logger = logging.getLogger(__name__)

VALID_PAGE_SELECTIONS = {"all", "custom"}
VALID_COLORS = {"bw", "color"}
VALID_SIDES = {"single", "double"}
VALID_PAPER = {"A4", "A3", "A5"}
VALID_ORIENTATION = {"portrait", "landscape"}
VALID_BINDING = {"none", "spiral", "soft"}
VALID_FINISHING = {"none", "stapling", "lamination"}
VALID_URGENCY = {"normal", "urgent"}


def generate_order_number() -> str:
    """Generate a unique, human-readable order number."""
    return f"ORD-{datetime.now(UTC):%y%m%d}-{uuid.uuid4().hex[:6].upper()}"


def find_or_create_customer(db: Session, shop_id: int, phone: str) -> Customer:
    """Find a customer by (shop_id, verified WhatsApp number) or create one.

    No name/college/roll is requested; the WhatsApp number is the identity.
    """
    customer = db.scalar(
        select(Customer).where(
            Customer.shop_id == shop_id, Customer.phone == phone
        )
    )
    if customer is None:
        customer = Customer(shop_id=shop_id, name=phone, phone=phone)
        db.add(customer)
        db.flush()  # assign PK without committing the whole transaction
    return customer


def is_event_processed(db: Session, event_id: str) -> bool:
    """Return True if this webhook event id was already recorded."""
    return (
        db.scalar(select(WebhookEvent).where(WebhookEvent.event_id == event_id))
        is not None
    )


def record_event(
    db: Session, event_id: str, event_type: str, payload: str, status: str = "processed"
) -> WebhookEvent:
    """Persist a processed event id (idempotency marker)."""
    event = WebhookEvent(
        event_id=event_id, event_type=event_type, payload=payload, status=status
    )
    db.add(event)
    db.flush()
    return event


def _as_int(value: Any, default: int) -> int:
    try:
        result = int(str(value).strip())
        return result if result > 0 else default
    except (TypeError, ValueError):
        return default


def _as_str(value: Any, default: str) -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text or default


def validate_flow_data(data: dict[str, Any]) -> dict[str, Any]:
    """Validate/normalise Flow response data. Raises ValueError if invalid."""
    copies = _as_int(data.get("copies"), 1)
    page_selection = _as_str(data.get("page_selection"), "all").lower()
    if page_selection not in VALID_PAGE_SELECTIONS:
        raise ValueError(f"invalid page_selection: {page_selection}")
    page_range = _as_str(data.get("page_range"), "")
    if page_selection == "custom" and not page_range:
        raise ValueError("page_range required when page_selection is custom")

    colour = _as_str(data.get("color"), "bw").lower()
    if colour not in VALID_COLORS:
        raise ValueError(f"invalid color: {colour}")

    normalised = {
        "copies": copies,
        "page_selection": page_selection,
        "page_range": page_range or None,
        "color": colour,
        "sides": _as_str(data.get("sides"), "single").lower(),
        "paper_size": _as_str(data.get("paper_size"), "A4"),
        "orientation": _as_str(data.get("orientation"), "portrait").lower(),
        "binding": _as_str(data.get("binding"), "none").lower(),
        "finishing": _as_str(data.get("finishing"), "none").lower(),
        "urgency": _as_str(data.get("urgency"), "normal").lower(),
    }
    if normalised["sides"] not in VALID_SIDES:
        raise ValueError(f"invalid sides: {normalised['sides']}")
    if normalised["paper_size"] not in VALID_PAPER:
        raise ValueError(f"invalid paper_size: {normalised['paper_size']}")
    if normalised["orientation"] not in VALID_ORIENTATION:
        raise ValueError(f"invalid orientation: {normalised['orientation']}")
    if normalised["binding"] not in VALID_BINDING:
        raise ValueError(f"invalid binding: {normalised['binding']}")
    if normalised["finishing"] not in VALID_FINISHING:
        raise ValueError(f"invalid finishing: {normalised['finishing']}")
    if normalised["urgency"] not in VALID_URGENCY:
        raise ValueError(f"invalid urgency: {normalised['urgency']}")
    return normalised


def _extract_document(data: dict[str, Any]) -> dict[str, Any] | None:
    """Extract DocumentPicker metadata from a Flow response, if present.

    Flow document data differs from an ordinary WhatsApp document attachment;
    we only store metadata here (download/processing is Phase 3).
    """
    docs = data.get("document_picker") or data.get("media")
    if isinstance(docs, list) and docs:
        first = docs[0]
        if isinstance(first, dict):
            return {
                "filename": _as_str(first.get("file_name"), "document.pdf"),
                "file_type": _as_str(first.get("mime_type"), "application/pdf"),
                "media_id": first.get("id"),
            }
    return None


def create_order_from_flow(
    db: Session,
    shop_id: int,
    phone: str,
    message_id: str | None,
    flow_id: str | None,
    data: dict[str, Any],
) -> Order:
    """Create a pending order from validated Flow data within one transaction."""
    normalised = validate_flow_data(data)
    customer = find_or_create_customer(db, shop_id, phone)

    document = _extract_document(data)
    document_status = "attached" if document else "pending_upload"

    order = Order(
        shop_id=shop_id,
        customer_id=customer.id,
        status="pending",
        payment_status="unpaid",
        order_number=generate_order_number(),
        source="whatsapp",
        document_status=document_status,
        whatsapp_message_id=message_id,
        flow_id=flow_id,
        **normalised,
    )
    db.add(order)
    db.flush()  # assign order PK

    if document:
        db.add(
            OrderFile(
                order_id=order.id,
                filename=document["filename"],
                file_type=document["file_type"],
                # file_path stays null: actual download/storage is Phase 3.
            )
        )

    # Caller owns the transaction boundary (commit/rollback).
    db.flush()
    logger.info("Created order %s for shop=%s", order.order_number, shop_id)
    return order