"""Tests for WhatsApp media download (Phase 3). External HTTP is mocked."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from app.services.whatsapp_media_service import WhatsAppMediaError, WhatsAppMediaService


def _patch_client(monkeypatch, handler):
    transport = httpx.MockTransport(handler)
    real_cls = httpx.AsyncClient

    def factory(**kwargs):
        kwargs.pop("transport", None)
        return real_cls(transport=transport, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", factory)


def test_get_media_url(monkeypatch):
    _patch_client(monkeypatch, lambda r: httpx.Response(200, json={"url": "https://cdn/file"}))
    svc = WhatsAppMediaService()
    assert asyncio.run(svc.get_media_url("media1")) == "https://cdn/file"


def test_get_media_url_error(monkeypatch):
    _patch_client(monkeypatch, lambda r: httpx.Response(400, json={"error": {"code": 100, "message": "bad"}}))
    svc = WhatsAppMediaService()
    with pytest.raises(WhatsAppMediaError) as exc:
        asyncio.run(svc.get_media_url("media1"))
    assert exc.value.code == "lookup_failed"


def test_download_success(monkeypatch):
    _patch_client(monkeypatch, lambda r: httpx.Response(200, content=b"PDFDATA"))
    svc = WhatsAppMediaService()
    assert asyncio.run(svc.download("https://cdn/file", max_bytes=1000)) == b"PDFDATA"


def test_download_expired(monkeypatch):
    _patch_client(monkeypatch, lambda r: httpx.Response(410))
    svc = WhatsAppMediaService()
    with pytest.raises(WhatsAppMediaError) as exc:
        asyncio.run(svc.download("https://cdn/file", max_bytes=1000))
    assert exc.value.code == "expired_url"


def test_download_too_large(monkeypatch):
    _patch_client(monkeypatch, lambda r: httpx.Response(200, content=b"x" * 5000))
    svc = WhatsAppMediaService()
    with pytest.raises(WhatsAppMediaError) as exc:
        asyncio.run(svc.download("https://cdn/file", max_bytes=1000))
    assert exc.value.code == "file_too_large"