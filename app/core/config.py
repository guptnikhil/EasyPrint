"""Application settings loaded from environment variables / .env file.

Never hardcode secrets here. Provide values through a local ``.env`` file
(see ``.env.example``) or real environment variables.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ``extra="ignore"`` means unknown keys in .env won't crash the app.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Printing Shop Automation"
    environment: str = "development"

    # Default points at a local Postgres; override with your Supabase URL in .env.
    database_url: str = (
        "postgresql+psycopg2://postgres:postgres@localhost:5432/printing_shop"
    )

    # --- WhatsApp Cloud API / Meta ---
    # All credentials are read from the environment; never hardcode them.
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_business_account_id: str = ""
    whatsapp_verify_token: str = ""
    meta_app_secret: str = ""
    meta_graph_api_version: str = "v21.0"
    whatsapp_flow_id: str = ""

    # --- Supabase Storage (Phase 3) ---
    supabase_url: str = ""
    # Service role key (server-side only; never expose to clients).
    supabase_service_role_key: str = ""
    supabase_bucket: str = "printing-documents"

    # --- PDF processing (Phase 3) ---
    # Maximum accepted upload size in megabytes.
    pdf_max_size_mb: int = 25
    # Timeout (seconds) for downloading WhatsApp media.
    whatsapp_media_timeout: float = 30.0

    # --- API auth (Phase 3) ---
    # Simple server-to-server API key for document endpoints.
    api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (read once per process)."""
    return Settings()