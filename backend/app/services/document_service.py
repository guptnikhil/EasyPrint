"""Order document workflow (Phase 3).

Given a pending order and a WhatsApp media id, this:
1. downloads the media,
2. validates the PDF and counts pages,
3. uploads it to private Supabase Storage,
4. persists metadata in ``order_files``,
5. updates the order/file document status.

Designed to be called from the webhook background worker. External calls are
mocked in tests.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Order, OrderFile
from app.services.pdf_service import PDFValidationError, validate_and_count_pages
from app.services.storage_service import StorageError, build_storage_path, supabase_storage_service
from app.services.whatsapp_media_service import WhatsAppMediaError, whatsapp_media_service

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(UTC)


async def attach_and_process(
    db: Session,
    order: Order,
    media_id: str,
    original_filename: str | None,
    declared_mime: str | None,
    max_bytes: int,
) -> OrderFile:
    """Download, validate, store and record a document for ``order``.

    Returns the created/updated :class:`OrderFile`. Never raises for expected
    validation/download/storage failures — it records ``failed`` status instead.
    """
    orderfile = OrderFile(
        order_id=order.id,
        filename=original_filename or "document.pdf",
        original_filename=original_filename,
        file_type=declared_mime,
        mime_type=declared_mime,
        document_status="validating",
    )
    db.add(orderfile)
    order.document_status = "processing"
    db.flush()

    try:
        data = await whatsapp_media_service.fetch(media_id, max_bytes)
        page_count = validate_and_count_pages(data, max_bytes)

        path = build_storage_path(order.shop_id, order.id, original_filename)
        supabase_storage_service.upload(path, data, "application/pdf")

        orderfile.storage_path = path
        orderfile.file_size = len(data)
        orderfile.total_pages = page_count
        orderfile.mime_type = "application/pdf"
        orderfile.document_status = "uploaded"
        orderfile.uploaded_at = _now()
        order.document_status = "uploaded"
        db.commit()
        db.refresh(orderfile)
        logger.info(
            "Stored document for order %s (%s pages)", order.order_number, page_count
        )
        return orderfile

    except (WhatsAppMediaError, PDFValidationError, StorageError) as exc:
        db.rollback()
        logger.warning("Document processing failed for order %s: %s", order.order_number, exc)
        # Re-load and mark failed.
        failed = db.get(OrderFile, orderfile.id)
        if failed is None:
            failed = OrderFile(
                order_id=order.id,
                filename=original_filename or "document.pdf",
                original_filename=original_filename,
                document_status="failed",
            )
            db.add(failed)
        else:
            failed.document_status = "failed"
        order.document_status = "failed"
        db.commit()
        return failed