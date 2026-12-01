"""FastAPI application entry point.

Run locally with:  uvicorn app.main:app --reload
"""

from fastapi import FastAPI

from app.core.config import get_settings
from app.routes import documents, whatsapp_api, whatsapp_webhook
from app.schemas.health import HealthResponse, RootResponse

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
)

# Phase 2 routers: WhatsApp webhook + manual API endpoints.
app.include_router(whatsapp_webhook.router)
app.include_router(whatsapp_api.router)

# Phase 3 routers: document status/metadata/download.
app.include_router(documents.router)


@app.get("/", response_model=RootResponse)
def root() -> RootResponse:
    """Root endpoint: basic service metadata."""
    return RootResponse(
        name=settings.app_name,
        environment=settings.environment,
        docs="/docs",
    )


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Health check endpoint used by load balancers / uptime monitors."""
    return HealthResponse(status="ok", environment=settings.environment)