"""Tests for Supabase storage service (Phase 3). Storage client is mocked."""

from __future__ import annotations

import pytest

from app.services import storage_service as ss


class _FakeBucket:
    def __init__(self, store, fail_upload=False):
        self.store = store
        self.fail_upload = fail_upload

    def upload(self, path, data, file_options=None):
        if self.fail_upload:
            raise RuntimeError("boom")
        self.store[path] = data
        return {"path": path}

    def create_signed_url(self, path, expires_in):
        return {"signedURL": f"https://signed/{path}?e={expires_in}"}


class _FakeStorage:
    def __init__(self, store, fail_upload=False):
        self.store = store
        self.fail_upload = fail_upload

    def from_(self, bucket):
        return _FakeBucket(self.store, self.fail_upload)


class _FakeClient:
    def __init__(self, store, fail_upload=False):
        self.storage = _FakeStorage(store, fail_upload)


def test_build_storage_path_unique_and_scoped():
    p1 = ss.build_storage_path(1, 2, "evil/../../name.pdf")
    p2 = ss.build_storage_path(1, 2, "name.pdf")
    assert p1.startswith("shops/1/orders/2/")
    assert p1 != p2
    assert ".." not in p1


def test_upload_success(monkeypatch):
    store: dict = {}
    svc = ss.SupabaseStorageService()
    monkeypatch.setattr(svc, "_get_client", lambda: _FakeClient(store))
    path = svc.upload("shops/1/orders/2/x.pdf", b"data")
    assert store[path] == b"data"


def test_upload_failure(monkeypatch):
    svc = ss.SupabaseStorageService()
    monkeypatch.setattr(svc, "_get_client", lambda: _FakeClient({}, fail_upload=True))
    with pytest.raises(ss.StorageError):
        svc.upload("p", b"data")


def test_create_signed_url(monkeypatch):
    svc = ss.SupabaseStorageService()
    monkeypatch.setattr(svc, "_get_client", lambda: _FakeClient({}))
    url = svc.create_signed_url("shops/1/orders/2/x.pdf", expires_in=120)
    assert "signed" in url and "120" in url