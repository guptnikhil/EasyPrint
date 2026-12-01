"""Tests for the PDF processing service (Phase 3)."""

from __future__ import annotations

import pymupdf
import pytest

from app.services.pdf_service import (
    PDFValidationError,
    is_valid_pdf,
    validate_and_count_pages,
)

MAX = 25 * 1024 * 1024


def _make_pdf(pages: int) -> bytes:
    doc = pymupdf.open()
    for _ in range(pages):
        doc.new_page()
    data = doc.tobytes()
    doc.close()
    return data


def test_valid_pdf_page_count():
    assert validate_and_count_pages(_make_pdf(3), MAX) == 3
    assert is_valid_pdf(_make_pdf(1), MAX) is True


def test_invalid_signature():
    with pytest.raises(PDFValidationError) as exc:
        validate_and_count_pages(b"not a pdf at all", MAX)
    assert exc.value.code == "invalid_signature"


def test_empty_file():
    with pytest.raises(PDFValidationError) as exc:
        validate_and_count_pages(b"", MAX)
    assert exc.value.code == "empty_file"


def test_file_too_large():
    data = b"%PDF-" + b"0" * (MAX + 10)
    with pytest.raises(PDFValidationError) as exc:
        validate_and_count_pages(data, MAX)
    assert exc.value.code == "file_too_large"


def test_corrupted_pdf():
    data = b"%PDF-1.4\nthis is broken"
    with pytest.raises(PDFValidationError) as exc:
        validate_and_count_pages(data, MAX)
    assert exc.value.code == "corrupted_pdf"


def test_encrypted_pdf():
    doc = pymupdf.open()
    doc.new_page()
    data = doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="secret", user_pw="secret"
    )
    doc.close()
    with pytest.raises(PDFValidationError) as exc:
        validate_and_count_pages(data, MAX)
    assert exc.value.code == "encrypted_pdf"