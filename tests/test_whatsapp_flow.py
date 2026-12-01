"""Tests for the Flow JSON definition and the manual WhatsApp API endpoints."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.services import whatsapp_service as ws_module

FLOW_PATH = Path(__file__).resolve().parent.parent / "whatsapp" / "flows" / "printing_order_flow.json"


@pytest.fixture(scope="module")
def flow() -> dict:
    with FLOW_PATH.open() as fh:
        return json.load(fh)


def _children(screen: dict) -> list[dict]:
    return screen["layout"]["children"]


def test_flow_version_and_screens(flow):
    assert flow["version"] == "7.3"
    ids = [s["id"] for s in flow["screens"]]
    assert ids == ["DOCUMENT_DETAILS", "PRINTING_SETTINGS", "REVIEW_AND_SUBMIT"]
    assert set(flow["routing_model"].keys()) == set(ids)


def test_screen1_document_details(flow):
    screen = next(s for s in flow["screens"] if s["id"] == "DOCUMENT_DETAILS")
    comps = {c["type"]: c for c in _children(screen) if "type" in c}
    assert "DocumentPicker" in comps
    assert comps["DocumentPicker"]["allowed-mime-types"] == ["application/pdf"]
    assert comps["DocumentPicker"]["min-uploaded-documents"] == 0  # optional -> fallback

    copies = next(c for c in _children(screen) if c.get("name") == "copies")
    assert copies["type"] == "TextInput" and copies["required"] is True

    page_sel = next(c for c in _children(screen) if c.get("name") == "page_selection")
    assert page_sel["type"] == "RadioButtonsGroup"

    page_range = next(c for c in _children(screen) if c.get("name") == "page_range")
    assert "custom" in page_range["visible"]  # conditional field


def test_screen2_printing_settings(flow):
    screen = next(s for s in flow["screens"] if s["id"] == "PRINTING_SETTINGS")
    names = {c.get("name") for c in _children(screen)}
    for required in ["color", "sides", "paper_size", "orientation", "binding", "finishing", "urgency"]:
        assert required in names


def test_screen3_review_and_submit(flow):
    screen = next(s for s in flow["screens"] if s["id"] == "REVIEW_AND_SUBMIT")
    footer = next(c for c in _children(screen) if c["type"] == "Footer")
    assert footer["on-click-action"]["name"] == "complete"
    payload = footer["on-click-action"]["payload"]
    for field in ["copies", "color", "sides", "paper_size", "orientation", "binding", "finishing", "urgency"]:
        assert field in payload


def test_send_message_endpoint(client, monkeypatch):
    async def fake_post(payload):
        return {"messages": [{"id": "mid-123"}]}

    monkeypatch.setattr(ws_module.whatsapp_service, "_post", fake_post)
    resp = client.post(
        "/api/whatsapp/send-message",
        json={"to": "919999900001", "message": {"text": "hello"}},
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is True
    assert resp.json()["message_id"] == "mid-123"


def test_send_flow_endpoint(client, monkeypatch):
    async def fake_post(payload):
        return {"messages": [{"id": "mid-456"}]}

    monkeypatch.setattr(ws_module.whatsapp_service, "_post", fake_post)
    resp = client.post(
        "/api/whatsapp/send-flow",
        json={
            "to": "919999900001",
            "flow_token": "tok",
            "screen": "DOCUMENT_DETAILS",
            "data": {},
        },
    )
    assert resp.status_code == 200
    assert resp.json()["message_id"] == "mid-456"


def test_send_message_api_error(client, monkeypatch):
    from app.services.whatsapp_service import WhatsAppAPIError

    async def boom(payload):
        raise WhatsAppAPIError(400, 190, "bad token")

    monkeypatch.setattr(ws_module.whatsapp_service, "_post", boom)
    resp = client.post(
        "/api/whatsapp/send-message",
        json={"to": "919999900001", "message": {"text": "hello"}},
    )
    assert resp.status_code == 502