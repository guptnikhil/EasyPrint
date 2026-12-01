"""Tests for the WhatsApp webhook (verification, signature, messages, orders).

External Meta API calls are mocked; no real network or credentials are used.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import Order, Shop, WebhookEvent
from app.routes import whatsapp_webhook
from app.services.whatsapp_service import WhatsAppAPIError

SECRET = "test-app-secret"
VERIFY_TOKEN = "test-verify-token"
PHONE_NUMBER_ID = "123456789"
FLOW_ID = "flow-abc"


def _sign(body: bytes) -> str:
    digest = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _post(client: TestClient, payload: dict, signature: str | None = None) -> bytes:
    body = json.dumps(payload).encode()
    headers = {"X-Hub-Signature-256": signature if signature is not None else _sign(body)}
    return client.post("/webhook/whatsapp", content=body, headers=headers).content


def _message(msg: dict) -> dict:
    return {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "metadata": {"phone_number_id": PHONE_NUMBER_ID},
                            "messages": [msg],
                        }
                    }
                ]
            }
        ]
    }


@pytest.fixture()
def wa(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    # Route the app + background worker to the test DB.
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(whatsapp_webhook, "SessionLocal", TestingSessionLocal)

    # Configure settings without touching real env.
    settings = get_settings()
    monkeypatch.setattr(settings, "meta_app_secret", SECRET)
    monkeypatch.setattr(settings, "whatsapp_verify_token", VERIFY_TOKEN)
    monkeypatch.setattr(settings, "whatsapp_flow_id", FLOW_ID)
    monkeypatch.setattr(settings, "whatsapp_phone_number_id", PHONE_NUMBER_ID)

    # Seed a shop mapped to the phone number id.
    seed = TestingSessionLocal()
    seed.add(Shop(name="Test Shop", whatsapp_phone_number_id=PHONE_NUMBER_ID))
    seed.commit()
    seed.close()

    sent: list[dict] = []

    async def fake_send_flow(**kwargs):
        sent.append({"kind": "flow", **kwargs})
        return {"messages": [{"id": "m1"}]}

    async def fake_send_text(**kwargs):
        sent.append({"kind": "text", **kwargs})
        return {"messages": [{"id": "m2"}]}

    monkeypatch.setattr(whatsapp_service := whatsapp_webhook.whatsapp_service, "send_flow", fake_send_flow)
    monkeypatch.setattr(whatsapp_service, "send_text", fake_send_text)

    with TestClient(app) as client:
        yield SimpleNamespace(
            client=client, session=TestingSessionLocal, sent=sent, settings=settings
        )

    app.dependency_overrides.clear()
    engine.dispose()


def test_verify_get_success(wa):
    resp = wa.client.get(
        "/webhook/whatsapp",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": VERIFY_TOKEN,
            "hub.challenge": "42",
        },
    )
    assert resp.status_code == 200
    assert resp.text == "42"


def test_verify_get_bad_token(wa):
    resp = wa.client.get(
        "/webhook/whatsapp",
        params={"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "42"},
    )
    assert resp.status_code == 403


def test_invalid_signature_rejected(wa):
    body = json.dumps(_message({"id": "x", "from": "1", "type": "text", "text": {"body": "hi"}})).encode()
    resp = wa.client.post("/webhook/whatsapp", content=body, headers={"X-Hub-Signature-256": "sha256=bad"})
    assert resp.status_code == 403


def test_text_hi_sends_welcome_flow(wa):
    msg = {"id": "wamid.1", "from": "919999900001", "type": "text", "text": {"body": "hi"}}
    resp = wa.client.post("/webhook/whatsapp", content=json.dumps(_message(msg)).encode(), headers={"X-Hub-Signature-256": _sign(json.dumps(_message(msg)).encode())})
    assert resp.status_code == 200
    assert any(s["kind"] == "flow" and s["screen"] == "DOCUMENT_DETAILS" for s in wa.sent)


def test_interactive_button_opens_flow(wa):
    msg = {
        "id": "wamid.2",
        "from": "919999900001",
        "type": "interactive",
        "interactive": {"type": "button_reply", "button_reply": {"id": "START_PRINTING_ORDER"}},
    }
    body = json.dumps(_message(msg)).encode()
    wa.client.post("/webhook/whatsapp", content=body, headers={"X-Hub-Signature-256": _sign(body)})
    assert any(s["kind"] == "flow" for s in wa.sent)


def test_flow_completion_creates_order(wa):
    response_json = {
        "copies": "2",
        "page_selection": "all",
        "page_range": "",
        "color": "bw",
        "sides": "double",
        "paper_size": "A4",
        "orientation": "portrait",
        "binding": "none",
        "finishing": "none",
        "urgency": "normal",
    }
    msg = {
        "id": "wamid.flow1",
        "from": "919999900001",
        "type": "nfm_reply",
        "nfm_reply": {"flow": FLOW_ID, "response_json": response_json},
    }
    body = json.dumps(_message(msg)).encode()
    wa.client.post("/webhook/whatsapp", content=body, headers={"X-Hub-Signature-256": _sign(body)})

    db = wa.session()
    order = db.scalar(select(Order))
    assert order is not None
    assert order.copies == 2
    assert order.sides == "double"
    assert order.status == "pending"
    assert order.payment_status == "unpaid"
    assert order.document_status == "pending_upload"
    assert order.order_number is not None
    assert order.customer.phone == "919999900001"
    db.close()


def test_duplicate_event_no_duplicate_order(wa):
    response_json = {"copies": "1", "page_selection": "all", "color": "bw"}
    msg = {
        "id": "wamid.dup",
        "from": "919999900001",
        "type": "nfm_reply",
        "nfm_reply": {"flow": FLOW_ID, "response_json": response_json},
    }
    body = json.dumps(_message(msg)).encode()
    headers = {"X-Hub-Signature-256": _sign(body)}
    wa.client.post("/webhook/whatsapp", content=body, headers=headers)
    wa.client.post("/webhook/whatsapp", content=body, headers=headers)

    db = wa.session()
    orders = db.scalars(select(Order)).all()
    assert len(orders) == 1
    db.close()


def test_invalid_flow_submission_no_order(wa):
    msg = {
        "id": "wamid.bad",
        "from": "919999900001",
        "type": "nfm_reply",
        "nfm_reply": {"flow": FLOW_ID, "response_json": {"copies": "1", "page_selection": "custom"}},
    }
    body = json.dumps(_message(msg)).encode()
    wa.client.post("/webhook/whatsapp", content=body, headers={"X-Hub-Signature-256": _sign(body)})

    db = wa.session()
    assert db.scalar(select(Order)) is None
    event = db.scalar(select(WebhookEvent).where(WebhookEvent.event_id == "wamid.bad"))
    assert event is not None and event.status == "failed"
    db.close()


def test_document_fallback_attaches_to_pending_order(wa, monkeypatch):
    import pymupdf

    from app.services import document_service as ds

    # Build a tiny valid 2-page PDF.
    doc = pymupdf.open()
    doc.new_page()
    doc.new_page()
    pdf_bytes = doc.tobytes()
    doc.close()

    async def fake_fetch(media_id, max_bytes):
        return pdf_bytes

    monkeypatch.setattr(ds.whatsapp_media_service, "fetch", fake_fetch)
    monkeypatch.setattr(ds.supabase_storage_service, "upload", lambda path, data, ct="application/pdf": path)

    # First create a pending order via flow completion (no document).
    flow_msg = {
        "id": "wamid.f2",
        "from": "919999900001",
        "type": "nfm_reply",
        "nfm_reply": {"flow": FLOW_ID, "response_json": {"copies": "1", "page_selection": "all", "color": "bw"}},
    }
    body = json.dumps(_message(flow_msg)).encode()
    wa.client.post("/webhook/whatsapp", content=body, headers={"X-Hub-Signature-256": _sign(body)})

    doc_msg = {
        "id": "wamid.doc1",
        "from": "919999900001",
        "type": "document",
        "document": {"id": "media1", "filename": "notes.pdf", "mime_type": "application/pdf"},
    }
    body = json.dumps(_message(doc_msg)).encode()
    wa.client.post("/webhook/whatsapp", content=body, headers={"X-Hub-Signature-256": _sign(body)})

    db = wa.session()
    order = db.scalar(select(Order))
    assert order.document_status == "uploaded"
    assert len(order.files) == 1
    assert order.files[0].original_filename == "notes.pdf"
    assert order.files[0].total_pages == 2
    assert order.files[0].storage_path is not None
    db.close()


def test_meta_api_failure_does_not_crash(wa, monkeypatch):
    async def boom(**kwargs):
        raise WhatsAppAPIError(400, 190, "expired token")

    monkeypatch.setattr(whatsapp_webhook.whatsapp_service, "send_flow", boom)
    msg = {"id": "wamid.err", "from": "919999900001", "type": "text", "text": {"body": "hello"}}
    body = json.dumps(_message(msg)).encode()
    resp = wa.client.post("/webhook/whatsapp", content=body, headers={"X-Hub-Signature-256": _sign(body)})
    assert resp.status_code == 200