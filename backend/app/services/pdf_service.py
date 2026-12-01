"""PDF validation and processing using PyMuPDF (Phase 3).

We never trust the filename or the declared MIME type: the file is validated by
its actual bytes (signature + parse). All validation errors raise
:class:`PDFValidationError` with a stable ``code`` and a safe message.
"""

from __future__ import annotations

import logging

import pymupdf

logger = logging.getLogger(__name__)

# A minimal valid PDF starts with "%PDF-" within the first 1 KB.
_PDF_HEADER = b"%PDF-"
MAX_HEADER_SCAN = 1024


class PDFValidationError(Exception):
    """Raised when a PDF fails validation. ``code`` is a stable identifier."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


def _validate_size(data: bytes, max_size_bytes: int) -> None:
    if not data:
        raise PDFValidationError("empty_file", "The uploaded file is empty.")
    if len(data) > max_size_bytes:
        raise PDFValidationError(
            "file_too_large",
            f"File exceeds the maximum allowed size of {max_size_bytes} bytes.",
        )


def _validate_signature(data: bytes) -> None:
    head = data[:MAX_HEADER_SCAN]
    if _PDF_HEADER not in head:
        raise PDFValidationError(
            "invalid_signature",
            "The file is not a PDF (missing %PDF header).",
        )


def validate_and_count_pages(data: bytes, max_size_bytes: int) -> int:
    """Validate PDF bytes and return the page count.

    Raises :class:`PDFValidationError` for empty, oversized, non-PDF, encrypted,
    corrupted or empty (0-page) documents.
    """
    _validate_size(data, max_size_bytes)
    _validate_signature(data)

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:  # noqa: BLE001 - pymupdf raises various errors
        logger.warning("PDF failed to open: %s", type(exc).__name__)
        raise PDFValidationError("corrupted_pdf", "The PDF is corrupted or unreadable.") from exc

    try:
        if doc.needs_pass:
            raise PDFValidationError(
                "encrypted_pdf", "Password-protected PDFs are not supported."
            )
        page_count = doc.page_count
    finally:
        doc.close()

    if page_count <= 0:
        raise PDFValidationError("empty_pdf", "The PDF has no pages.")

    return page_count


def is_valid_pdf(data: bytes, max_size_bytes: int) -> bool:
    """Convenience boolean check (never raises)."""
    try:
        validate_and_count_pages(data, max_size_bytes)
        return True
    except PDFValidationError:
        return False