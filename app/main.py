"""FastAPI application entry point.

Run locally with:  uvicorn app.main:app --reload --app-dir backend
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routes import auth, dashboard, documents, whatsapp_api, whatsapp_webhook
from app.schemas.health import HealthResponse, RootResponse

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.3.0",
    description="EasyPrint — Printing Shop SaaS API",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
# Parse comma-separated origins from config; never use wildcard in production.
_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)           # /api/auth/*
app.include_router(dashboard.router)      # /api/dashboard/*  (JWT protected)
app.include_router(documents.router)      # /api/orders/*/documents  (API-key)
app.include_router(whatsapp_webhook.router)   # /webhook/whatsapp
app.include_router(whatsapp_api.router)       # /api/whatsapp/*


@app.get("/", response_model=RootResponse)
def root() -> RootResponse:
    return RootResponse(
        name=settings.app_name,
        environment=settings.environment,
        docs="/docs",
    )


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", environment=settings.environment)
