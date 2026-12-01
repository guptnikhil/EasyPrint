"""WhatsApp Cloud API service.

Thin, reusable wrapper over Meta's Graph API ``/messages`` endpoint using HTTPX.
All credentials come from environment settings (see ``app.core.config``).
Tokens are never logged.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class WhatsAppAPIError(Exception):
    """Raised when Meta's Cloud API returns an error response."""

    def __init__(self, status_code: int, code: int | None, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"WhatsApp API error ({status_code}, code={code}): {message}")


class WhatsAppService:
    """Reusable client for sending WhatsApp messages and Flows."""

    def __init__(self) -> None:
        self._settings = get_settings()

    # -- internal helpers ---------------------------------------------------
    @property
    def _base_url(self) -> str:
        v = self._settings.meta_graph_api_version
        pid = self._settings.whatsapp_phone_number_id
        return f"https://graph.facebook.com/{v}/{pid}/messages"

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._settings.whatsapp_access_token}",
            "Content-Type": "application/json",
        }

    async def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        """POST a message payload and return the parsed JSON response.

        Raises :class:`WhatsAppAPIError` on transport or API errors.
        """
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(
                    self._base_url, headers=self._headers, json=payload
                )
        except httpx.HTTPError as exc:  # network / timeout
            logger.error("WhatsApp transport error: %s", type(exc).__name__)
            raise WhatsAppAPIError(0, None, "transport error") from exc

        data: dict[str, Any] = {}
        try:
            data = response.json()
        except ValueError:
            data = {}

        if response.status_code >= 400 or "error" in data:
            err = data.get("error", {})
            # Log only non-sensitive fields; never the token or full payload.
            logger.error(
                "WhatsApp API rejected request: status=%s code=%s message=%s",
                response.status_code,
                err.get("code"),
                err.get("message"),
            )
            raise WhatsAppAPIError(
                response.status_code, err.get("code"), err.get("message", "error")
            )

        return data

    @staticmethod
    def _message_id(data: dict[str, Any]) -> str | None:
        return data.get("messages", [{}])[0].get("id") if data.get("messages") else None

    # -- public API ---------------------------------------------------------
    async def send_text(self, to: str, text: str) -> dict[str, Any]:
        """Send a plain text message."""
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"preview_url": False, "body": text},
        }
        return await self._post(payload)

    async def send_interactive_button(
        self, to: str, body: str, button_title: str, button_id: str
    ) -> dict[str, Any]:
        """Send an interactive reply button (does NOT open a Flow)."""
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": body},
                "action": {
                    "buttons": [
                        {"type": "reply", "reply": {"id": button_id, "title": button_title}}
                    ]
                },
            },
        }
        return await self._post(payload)

    async def send_flow(
        self,
        to: str,
        flow_token: str,
        screen: str,
        data: dict[str, Any] | None = None,
        flow_id: str | None = None,
        cta: str = "START PRINTING ORDER",
    ) -> dict[str, Any]:
        """Send an interactive Flow message that opens the published Flow."""
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "flow",
                "body": {"text": "Tap the button below to place your printing order."},
                "action": {
                    "name": "flow",
                    "parameters": {
                        "flow_message_version": "3",
                        "flow_id": flow_id or self._settings.whatsapp_flow_id,
                        "flow_cta": cta,
                        "flow_action": "navigate",
                        "flow_action_payload": {
                            "screen": screen,
                            "data": data or {},
                        },
                    },
                },
            },
        }
        return await self._post(payload)


# Module-level singleton for convenience.
whatsapp_service = WhatsAppService()