"""Supabase Storage integration (Phase 3).

Uses a PRIVATE bucket (``printing-documents`` by default). Files are stored under
shop/order-scoped paths with unique names. Original filenames are never trusted.
Signed URLs are short-lived and generated only on demand.
"""

from __future__ import annotations

import logging
import uuid

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class StorageError(Exception):
    """Raised when a Supabase Storage operation fails."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


def build_storage_path(shop_id: int, order_id: int, original_name: str | None) -> str:
    """Build a unique, shop/order-scoped storage path (never the raw filename)."""
    ext = ".pdf"
    if original_name and "." in original_name:
        ext = "." + original_name.rsplit(".", 1)[-1].lower()
        if len(ext) > 10 or "/" in ext:
            ext = ".pdf"
    unique = uuid.uuid4().hex
    return f"shops/{shop_id}/orders/{order_id}/{unique}{ext}"


class SupabaseStorageService:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from supabase import create_client

                self._client = create_client(
                    self._settings.supabase_url,
                    self._settings.supabase_service_role_key,
                )
            except Exception as exc:  # noqa: BLE001
                logger.error("Failed to init Supabase client: %s", type(exc).__name__)
                raise StorageError("Supabase client initialization failed.") from exc
        return self._client

    def upload(self, path: str, data: bytes, content_type: str = "application/pdf") -> str:
        """Upload bytes to the private bucket at ``path``. Returns the path."""
        client = self._get_client()
        try:
            client.storage.from_(self._settings.supabase_bucket).upload(
                path, data, {"content-type": content_type, "upsert": "false"}
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Supabase upload failed: %s", type(exc).__name__)
            raise StorageError("Upload to storage failed.") from exc
        return path

    def create_signed_url(self, path: str, expires_in: int = 300) -> str:
        """Create a short-lived signed URL for a stored object."""
        client = self._get_client()
        try:
            resp = client.storage.from_(self._settings.supabase_bucket).create_signed_url(
                path, expires_in
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Supabase signed-url failed: %s", type(exc).__name__)
            raise StorageError("Could not create signed URL.") from exc
        if isinstance(resp, dict):
            return resp.get("signedURL") or resp.get("signedUrl") or ""
        return str(resp)


supabase_storage_service = SupabaseStorageService()