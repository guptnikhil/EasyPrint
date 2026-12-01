"""Manual WhatsApp API endpoints for testing and shop-owner actions (Phase 2)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, status

from app.schemas.whatsapp import (
    SendFlowRequest,
    SendMessageRequest,
    WhatsAppAPIResponse,
)
from app.services.whatsapp_service import WhatsAppAPIError, whatsapp_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/whatsapp", tags=["whatsapp"])


@router.post("/send-message", response_model=WhatsAppAPIResponse)
async def send_message(body: SendMessageRequest) -> WhatsAppAPIResponse:
    """Send a plain text WhatsApp message to a recipient."""
    try:
        data = await whatsapp_service.send_text(to=body.to, text=body.message.text)
    except WhatsAppAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=exc.message
        ) from exc
    return WhatsAppAPIResponse(
        success=True, message_id=whatsapp_service._message_id(data), raw=data
    )


@router.post("/send-flow", response_model=WhatsAppAPIResponse)
async def send_flow(body: SendFlowRequest) -> WhatsAppAPIResponse:
    """Send a WhatsApp Flow message that opens the given screen."""
    try:
        data = await whatsapp_service.send_flow(
            to=body.to,
            flow_token=body.flow_token,
            screen=body.screen,
            data=body.data,
            flow_id=body.flow_id,
        )
    except WhatsAppAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=exc.message
        ) from exc
    return WhatsAppAPIResponse(
        success=True, message_id=whatsapp_service._message_id(data), raw=data
    )