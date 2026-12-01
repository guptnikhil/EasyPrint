"""Pydantic schemas for the WhatsApp Cloud API integration (Phase 2)."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class TextMessage(BaseModel):
    type: Literal["text"] = "text"
    text: str = Field(..., max_length=4096)


class SendMessageRequest(BaseModel):
    to: str = Field(..., description="Recipient WhatsApp number (E.164, digits only).")
    message: TextMessage


class FlowActionData(BaseModel):
    """Arbitrary key/value data passed to a Flow screen."""

    model_config = {"extra": "allow"}


class SendFlowRequest(BaseModel):
    to: str = Field(..., description="Recipient WhatsApp number (E.164, digits only).")
    flow_id: str | None = Field(
        default=None, description="Flow ID; defaults to WHATSAPP_FLOW_ID."
    )
    flow_token: str = Field(..., description="Unique token to correlate the Flow run.")
    screen: str = Field(..., description="Initial screen id to open.")
    data: dict[str, Any] = Field(
        default_factory=dict, description="Initial data for the screen."
    )


class WhatsAppAPIResponse(BaseModel):
    success: bool
    message_id: str | None = None
    raw: dict[str, Any] | None = None