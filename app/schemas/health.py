"""Pydantic response schemas for the API."""

from pydantic import BaseModel


class RootResponse(BaseModel):
    name: str
    environment: str
    docs: str


class HealthResponse(BaseModel):
    status: str
    environment: str