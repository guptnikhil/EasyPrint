"""WhatsApp Cloud API webhook: verification (GET) and event receiver (POST).

Security:
- GET verifies the Meta subscription challenge.
- POST verifies ``X-Hub-Signature-256`` (HMAC-SHA256 of the raw body).
- Customer identity is always the verified WhatsApp sender number.
- Duplicate event ids are ignored (idempotent).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models import Order, OrderFile, Shop, WebhookEvent
from app.services.order_service import (
    create_order_from_flow,
    find_or_create_customer,
    is_event_processed,
)
from app.services.whatsapp_service import WhatsAppAPIError, whatsapp_service

logger = logging.getLogger(__name__)
router = APIRouter()

WELCOME_TRIGGERS = {"hi", "hello", "start", "print", "order"}
WELCOME_TEXT = (
    "Welcome to our Printing Shop!\n\n"
    "Place your printing order directly through WhatsApp.\n\n"
    "Tap the button below to upload your PDF and select your printing requirements."
)
FLOW_START_SCREEN = "DOCUMENT_DETAILS"
START_BUTTON_ID = "START_PRINTING_ORDER"


# --------------------------------------------------------------------------
# Signature + verification helpers
# --------------------------------------------------------------------------
def _verify_signature(raw_body: bytes, signature: str | None) -> bool:
    """Validate X-Hub-Signature-256. Skips only when no secret is configured."""
    secret = get_settings().meta_app_secret
    if not secret:
        logger.warning("META_APP_SECRET not set; skipping signature verification.")
        return True
    if not signature or not signature.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.split("=", 1)[1])


@router.get("/webhook/whatsapp")
def verify_webhook(request: Request) -> PlainTextResponse:
    """Meta webhook subscription verification (GET)."""
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge", "")

    if mode == "subscribe" and token == get_settings().whatsapp_verify_token:
        return PlainTextResponse(challenge, status_code=status.HTTP_200_OK)

    logger.warning("Webhook verification failed (mode=%s).", mode)
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Verification failed")


@router.post("/webhook/whatsapp", status_code=status.HTTP_200_OK)
async def receive_webhook(
    request: Request, background_tasks: BackgroundTasks
) -> dict[str, str]:
    """Receive WhatsApp events (POST). Always 200 for valid, signed events."""
    raw_body = await request.body()

    if not _verify_signature(raw_body, request.headers.get("X-Hub-Signature-256")):
        logger.warning("Rejected webhook with invalid signature.")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid signature")

    try:
        payload = json.loads(raw_body)
    except ValueError:
        logger.warning("Rejected webhook with invalid JSON.")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON"
        )

    # Process asynchronously so Meta gets a prompt 200.
    background_tasks.add_task(_process_payload, payload)
    return {"status": "accepted"}


# --------------------------------------------------------------------------
# Background processing
# --------------------------------------------------------------------------
def _process_payload(payload: dict) -> None:
    """Entry point for background processing (runs in a fresh session)."""
    db = SessionLocal()
    try:
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                phone_number_id = value.get("metadata", {}).get("phone_number_id")

                for message in value.get("messages", []):
                    _process_message(db, message, phone_number_id)

                for status_update in value.get("statuses", []):
                    _process_status(db, status_update)
        db.commit()
    except Exception:  # noqa: BLE001 - never crash the background worker
        db.rollback()
        logger.exception("Background webhook processing failed.")
    finally:
        db.close()


def _claim_event(db: Session, event_id: str | None, event_type: str, raw: str) -> WebhookEvent | None:
    """Atomically claim an event id. Returns None if already processed."""
    if not event_id:
        return None
    if is_event_processed(db, event_id):
        return None
    event = WebhookEvent(event_id=event_id, event_type=event_type, payload=raw[:4000])
    db.add(event)
    db.flush()
    return event


def _process_message(db: Session, message: dict, phone_number_id: str | None) -> None:
    event_id = message.get("id")
    event_type = message.get("type", "unknown")
    raw = json.dumps(message)
    event = _claim_event(db, event_id, event_type, raw)
    if event is None:
        return  # duplicate or missing id

    try:
        _handle_message(db, message, phone_number_id)
        event.status = "processed"
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()
        logger.exception("Failed to handle message %s", event_id)
        # Persist a failed marker (the claim was rolled back with the error).
        db.add(
            WebhookEvent(
                event_id=event_id, event_type=event_type, payload=raw[:4000], status="failed"
            )
        )
        try:
            db.commit()
        except Exception:  # noqa: BLE001
            db.rollback()


def _process_status(db: Session, status_update: dict) -> None:
    event_id = status_update.get("id")
    event = _claim_event(db, event_id, "status", json.dumps(status_update))
    if event is None:
        return
    event.status = "processed"
    logger.info(
        "Message status update: id=%s status=%s",
        event_id,
        status_update.get("status"),
    )


def _resolve_shop(db: Session, phone_number_id: str | None) -> Shop | None:
    if not phone_number_id:
        return None
    return db.scalar(
        select(Shop).where(Shop.whatsapp_phone_number_id == phone_number_id)
    )


def _handle_message(db: Session, message: dict, phone_number_id: str | None) -> None:
    msg_type = message.get("type")
    sender = message.get("from")  # verified WhatsApp number
    shop = _resolve_shop(db, phone_number_id)

    if shop is None:
        logger.warning("No shop mapped to phone_number_id=%s", phone_number_id)
        return

    if msg_type == "text":
        body = (message.get("text", {}).get("body") or "").strip().lower()
        if body in WELCOME_TRIGGERS:
            _send_welcome(db, sender, shop)
        return

    if msg_type == "interactive":
        _handle_interactive(db, message, sender, shop)
        return

    if msg_type == "nfm_reply":
        _handle_flow_completion(db, message, sender, shop)
        return

    if msg_type == "document":
        _handle_document_fallback(db, message, sender, shop)
        return

    logger.info("Ignoring unsupported message type: %s", msg_type)


def _send_welcome(db: Session, sender: str, shop: Shop) -> None:
    """Send the welcome message with a button that launches the Flow."""
    import asyncio

    flow_id = get_settings().whatsapp_flow_id

    async def _run() -> None:
        try:
            await whatsapp_service.send_flow(
                to=sender,
                flow_token=f"welcome-{sender}",
                screen=FLOW_START_SCREEN,
                data={},
                flow_id=flow_id,
                cta="START PRINTING ORDER",
            )
        except WhatsAppAPIError:
            logger.exception("Failed to send welcome Flow to %s", sender)

    asyncio.run(_run())


def _handle_interactive(db: Session, message: dict, sender: str, shop: Shop) -> None:
    interactive = message.get("interactive", {})
    reply_id = None
    if interactive.get("type") == "button_reply":
        reply_id = interactive.get("button_reply", {}).get("id")
    elif interactive.get("type") == "list_reply":
        reply_id = interactive.get("list_reply", {}).get("id")

    if reply_id == START_BUTTON_ID:
        _send_welcome(db, sender, shop)


def _handle_flow_completion(db: Session, message: dict, sender: str, shop: Shop) -> None:
    nfm = message.get("nfm_reply", {})
    response_json = nfm.get("response_json", {}) or {}
    flow_id = nfm.get("flow") or get_settings().whatsapp_flow_id

    order = create_order_from_flow(
        db,
        shop_id=shop.id,
        phone=sender,
        message_id=message.get("id"),
        flow_id=flow_id,
        data=response_json,
    )
    _send_order_confirmation(sender, order.order_number)


def _send_order_confirmation(sender: str, order_number: str | None) -> None:
    import asyncio

    text = (
        f"Your order {order_number or ''} has been placed successfully.\n\n"
        "If you haven't attached your PDF yet, please send it here as a document."
    )

    async def _run() -> None:
        try:
            await whatsapp_service.send_text(to=sender, text=text)
        except WhatsAppAPIError:
            logger.exception("Failed to send order confirmation to %s", sender)

    asyncio.run(_run())


def _handle_document_fallback(db: Session, message: dict, sender: str, shop: Shop) -> None:
    """Download, validate, store and attach a WhatsApp document to a pending order."""
    import asyncio

    from app.services.document_service import attach_and_process

    customer = find_or_create_customer(db, shop.id, sender)
    pending = db.scalars(
        select(Order)
        .where(
            Order.customer_id == customer.id,
            Order.document_status == "pending_upload",
        )
        .order_by(Order.id.desc())
    ).all()

    if not pending:
        logger.info("Document received but no pending order for %s", sender)
        return
    if len(pending) > 1:
        logger.warning(
            "Customer %s has %s pending orders; attaching to most recent %s",
            sender,
            len(pending),
            pending[0].order_number,
        )
    order = pending[0]

    # Skip duplicate attachment for an order that already has a stored file.
    if any(f.document_status == "uploaded" for f in order.files):
        logger.info("Order %s already has a document; ignoring duplicate", order.order_number)
        return

    doc = message.get("document", {})
    media_id = doc.get("id")
    if not media_id:
        logger.warning("Document message without media id for %s", sender)
        return

    max_bytes = get_settings().pdf_max_size_mb * 1024 * 1024
    try:
        asyncio.run(
            attach_and_process(
                db,
                order,
                media_id=media_id,
                original_filename=doc.get("filename"),
                declared_mime=doc.get("mime_type"),
                max_bytes=max_bytes,
            )
        )
    except Exception:  # noqa: BLE001
        db.rollback()
        logger.exception("Unexpected error processing document for %s", sender)