"""Tests for document API endpoints + document workflow recovery (Phase 3)."""

from __future__ import annotations

import asyncio

import pymupdf
import pytest

from app.core.config import get_settings
from app.models import Customer, Order, OrderFile, Shop
from app.services import document_service as ds
from app.services.whatsapp_media_service import WhatsAppMediaError

API_KEY = "secret-key"


@pytest.fixture()
def seed(db_session, monkeypatch):
    monkeypatch.setattr(get_settings(), "api_key", API_KEY)
    shop = Shop(name="S", whatsapp_phone_number_id="1")
    customer = Customer(name="C", phone="919", shop=shop)
    db_session.add_all([shop, customer])
    db_session.flush()
    order = Order(
        shop_id=shop.id,
        customer_id=customer.id,
        order_number="ORD-1",
        document_status="uploaded",
    )
    db_session.add(order)
    db_session.flush()
    f = OrderFile(
        order_id=order.id,
        filename="a.pdf",
        original_filename="a.pdf",
        mime_type="application/pdf",
        file_size=100,
        total_pages=2,
        document_status="uploaded",
        storage_path="shops/1/orders/1/x.pdf",
    )
    db_session.add(f)
    db_session.commit()
    return {"shop": shop, "order": order, "file": f}


def test_list_documents(client, seed):
    resp = client.get(
        f"/api/orders/{seed['order'].id}/documents",
        params={"shop_id": seed["shop"].id},
        headers={"X-API-Key": API_KEY},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body[0]["total_pages"] == 2
    assert "storage_path" not in body[0]


def test_document_status(client, seed):
    resp = client.get(
        f"/api/orders/{seed['order'].id}/documents/{seed['file'].id}/status",
        params={"shop_id": seed["shop"].id},
        headers={"X-API-Key": API_KEY},
    )
    assert resp.status_code == 200
    assert resp.json()["document_status"] == "uploaded"


def test_download_url(client, seed, monkeypatch):
    monkeypatch.setattr(
        ds.supabase_storage_service, "create_signed_url", lambda path, expires_in=300: "https://signed/x"
    )
    resp = client.get(
        f"/api/documents/{seed['file'].id}/download-url",
        params={"shop_id": seed["shop"].id},
        headers={"X-API-Key": API_KEY},
    )
    assert resp.status_code == 200
    assert resp.json()["url"].startswith("https://signed")


def test_invalid_api_key(client, seed):
    resp = client.get(
        f"/api/orders/{seed['order'].id}/documents",
        params={"shop_id": seed["shop"].id},
        headers={"X-API-Key": "wrong"},
    )
    assert resp.status_code == 401


def test_shop_mismatch_404(client, seed):
    resp = client.get(
        f"/api/orders/{seed['order'].id}/documents",
        params={"shop_id": seed["shop"].id + 999},
        headers={"X-API-Key": API_KEY},
    )
    assert resp.status_code == 404


def test_failed_upload_recovery(db_session, monkeypatch):
    shop = Shop(name="S2")
    customer = Customer(name="C2", phone="9192", shop=shop)
    db_session.add_all([shop, customer])
    db_session.flush()
    order = Order(
        shop_id=shop.id, customer_id=customer.id,
        order_number="ORD-2", document_status="pending_upload",
    )
    db_session.add(order)
    db_session.flush()

    async def boom(media_id, max_bytes):
        raise WhatsAppMediaError("expired_url", "expired")

    monkeypatch.setattr(ds.whatsapp_media_service, "fetch", boom)
    result = asyncio.run(
        ds.attach_and_process(
            db_session, order, media_id="m", original_filename="x.pdf",
            declared_mime="application/pdf", max_bytes=1000,
        )
    )
    assert result.document_status == "failed"
    assert order.document_status == "failed"