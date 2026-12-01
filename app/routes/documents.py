"""Document endpoints (Phase 3): status, metadata and short-lived download URLs.

Auth: ``X-API-Key`` header must match ``API_KEY`` (server-to-server).
Authorization: every resource is scoped to ``shop_id`` and the caller must own it.
Raw storage paths and unrestricted URLs are never returned.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Order, OrderFile
from app.schemas.document import DocumentMetadata, DocumentStatus, SignedUrlResponse
from app.services.storage_service import StorageError, supabase_storage_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["documents"])


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Dependency: validate the server-to-server API key."""
    settings = get_settings()
    if not settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API key not configured.",
        )
    if not x_api_key or x_api_key != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key.")


def _load_order(db: Session, order_id: int, shop_id: int) -> Order:
    order = db.get(Order, order_id)
    if order is None or order.shop_id != shop_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    return order


@router.get("/orders/{order_id}/documents", response_model=list[DocumentMetadata])
def list_documents(
    order_id: int,
    shop_id: int = Query(...),
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> list[DocumentMetadata]:
    """List document metadata for an order (no storage paths exposed)."""
    _load_order(db, order_id, shop_id)
    files = db.scalars(
        select(OrderFile).where(OrderFile.order_id == order_id).order_by(OrderFile.id)
    ).all()
    return [
        DocumentMetadata(
            id=f.id,
            filename=f.original_filename or f.filename,
            mime_type=f.mime_type or f.file_type,
            file_size=f.file_size,
            total_pages=f.total_pages,
            document_status=f.document_status,
            uploaded_at=f.uploaded_at,
        )
        for f in files
    ]


@router.get(
    "/orders/{order_id}/documents/{file_id}/status", response_model=DocumentStatus
)
def document_status(
    order_id: int,
    file_id: int,
    shop_id: int = Query(...),
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> DocumentStatus:
    """Return validation/processing status for a specific document."""
    _load_order(db, order_id, shop_id)
    file = db.get(OrderFile, file_id)
    if file is None or file.order_id != order_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return DocumentStatus(
        id=file.id,
        document_status=file.document_status,
        total_pages=file.total_pages,
        file_size=file.file_size,
        uploaded_at=file.uploaded_at,
    )


@router.get("/documents/{file_id}/download-url", response_model=SignedUrlResponse)
def download_url(
    file_id: int,
    shop_id: int = Query(...),
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> SignedUrlResponse:
    """Create a short-lived signed URL for a stored document."""
    file = db.get(OrderFile, file_id)
    if file is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    order = db.get(Order, file.order_id)
    if order is None or order.shop_id != shop_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if file.document_status != "uploaded" or not file.storage_path:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Document is not ready for download."
        )
    try:
        url = supabase_storage_service.create_signed_url(file.storage_path, expires_in=300)
    except StorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=exc.message
        ) from exc
    return SignedUrlResponse(url=url, expires_in=300)