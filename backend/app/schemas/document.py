"""Pydantic schemas for document endpoints (Phase 3)."""

from datetime import datetime

from pydantic import BaseModel


class DocumentMetadata(BaseModel):
    id: int
    filename: str
    mime_type: str | None = None
    file_size: int | None = None
    total_pages: int | None = None
    document_status: str
    uploaded_at: datetime | None = None


class DocumentStatus(BaseModel):
    id: int
    document_status: str
    total_pages: int | None = None
    file_size: int | None = None
    uploaded_at: datetime | None = None


class SignedUrlResponse(BaseModel):
    url: str
    expires_in: int