"""Download WhatsApp media (documents) via Meta Graph API (Phase 3).

Flow (per Meta docs):
1. GET /{media_id}?fields=url  -> short-lived download URL.
2. GET <url> with Authorization: Bearer <token> -> the raw bytes.

Handles expired URLs, API errors, timeouts and size limits. Tokens are never
logged. Works with both an ordinary WhatsApp document attachment and a Flow
DocumentPicker media id (both expose a media id).
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class WhatsAppMediaError(Exception):
    """Raised when media metadata lookup or download fails."""

    def __init__(self, code: str, message: str, status_code: int = 0) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(f"{code}: {message}")


class WhatsAppMediaService:
    def __init__(self) -> None:
        self._settings = get_settings()

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._settings.whatsapp_access_token}"}

    async def get_media_url(self, media_id: str) -> str:
        """Resolve a media id to its short-lived download URL."""
        version = self._settings.meta_graph_api_version
        url = f"https://graph.facebook.com/{version}/{media_id}"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.get(
                    url, headers=self._headers, params={"fields": "url"}
                )
        except httpx.HTTPError as exc:
            logger.error("Media URL lookup transport error: %s", type(exc).__name__)
            raise WhatsAppMediaError("transport_error", "Network error.") from exc

        data: dict[str, Any] = {}
        try:
            data = resp.json()
        except ValueError:
            data = {}

        if resp.status_code >= 400 or "error" in data:
            err = data.get("error", {})
            logger.error(
                "Media URL lookup failed: status=%s code=%s", resp.status_code, err.get("code")
            )
            raise WhatsAppMediaError(
                "lookup_failed", err.get("message", "lookup failed"), resp.status_code
            )

        download_url = data.get("url")
        if not download_url:
            raise WhatsAppMediaError("no_url", "Media URL missing in response.")
        return download_url

    async def download(self, url: str, max_bytes: int) -> bytes:
        """Download raw bytes with a size cap and timeout."""
        timeout = self._settings.whatsapp_media_timeout
        chunks: list[bytes] = []
        total = 0
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream("GET", url, headers=self._headers) as resp:
                    if resp.status_code in (401, 403, 404, 410):
                        # 410 Gone == expired signed URL.
                        raise WhatsAppMediaError(
                            "expired_url",
                            "The media URL has expired.",
                            resp.status_code,
                        )
                    if resp.status_code >= 400:
                        raise WhatsAppMediaError(
                            "download_failed",
                            "Failed to download media.",
                            resp.status_code,
                        )
                    async for chunk in resp.aiter_bytes():
                        total += len(chunk)
                        if total > max_bytes:
                            raise WhatsAppMediaError(
                                "file_too_large",
                                "Downloaded file exceeds the size limit.",
                            )
                        chunks.append(chunk)
        except httpx.HTTPError as exc:
            logger.error("Media download transport error: %s", type(exc).__name__)
            raise WhatsAppMediaError("transport_error", "Network error.") from exc

        return b"".join(chunks)

    async def fetch(self, media_id: str, max_bytes: int) -> bytes:
        """Resolve + download a media id in one call."""
        url = await self.get_media_url(media_id)
        return await self.download(url, max_bytes)


whatsapp_media_service = WhatsAppMediaService()