# Printing Shop Automation — Backend (Phase 1)

A WhatsApp-based printing shop automation system. **Phase 1** delivers the
backend foundation only: FastAPI app, PostgreSQL/Supabase connectivity,
SQLAlchemy 2.0 models, Alembic migrations, and tests.

> Not in this phase: WhatsApp integration, frontend, PDF processing, PrintNode.

## Tech stack

- Python 3.14
- FastAPI + Uvicorn
- PostgreSQL / Supabase
- SQLAlchemy 2.0
- Pydantic v2 + pydantic-settings
- Alembic
- Pytest

## Project structure

```
app/
  main.py            FastAPI app (GET / and GET /health)
  core/
    config.py        Settings loaded from .env
    database.py      Engine, SessionLocal, Base, get_db()
  models/            9 SQLAlchemy models + TimestampMixin
  schemas/           Pydantic response schemas
migrations/          Alembic env + versions
tests/               pytest (SQLite in-memory)
requirements.txt
.env.example
docker-compose.yml   optional local Postgres
```

## Data model

- **Shop** 1—* Customers, Orders, PriceRules, Printers
- **Order** 1—* OrderFiles, OrderItems, PrintJobs, Payments
- **Order** *—1 Customer, *—1 Shop
- **PrintJob** *—1 Printer

All tables use integer PKs and portable column types so the same models run on
Supabase Postgres and SQLite (tests).

## Setup

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# edit .env and set DATABASE_URL (Supabase or local Docker Postgres)
```

## Run the API

```bash
uvicorn app.main:app --reload
# open http://127.0.0.1:8000/docs
```

## Database migrations (Alembic)

```bash
# generate a migration from the models
alembic revision --autogenerate -m "initial schema"

# apply migrations to the database
alembic upgrade head
```

## Tests

```bash
pytest
```

Tests use an in-memory SQLite database, so no external DB is required.

## Optional local Postgres

```bash
docker compose up -d
# DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/printing_shop
```

## Notes

- Secrets live only in `.env` (git-ignored). `.env.example` holds placeholders.

## Phase 2 — WhatsApp Cloud API + ordering flow

Adds the WhatsApp webhook, welcome message, a 3-screen WhatsApp Flow and order
creation. See `docs/WHATSAPP_SETUP.md` and `docs/WHATSAPP_FLOW_SETUP.md`.

New endpoints:

- `GET /webhook/whatsapp` — Meta subscription verification.
- `POST /webhook/whatsapp` — receive messages/statuses (signature-verified,
  idempotent, processed in the background).
- `POST /api/whatsapp/send-message` — send a text message.
- `POST /api/whatsapp/send-flow` — send the printing Flow.

New modules: `app/services/whatsapp_service.py`, `app/services/order_service.py`,
`app/routes/whatsapp_webhook.py`, `app/routes/whatsapp_api.py`,
`app/schemas/whatsapp.py`, `whatsapp/flows/printing_order_flow.json`.

New DB objects (Alembic revision `a1b2c3d4e5f6`): `shops.whatsapp_phone_number_id`,
order print fields, and the `webhook_events` idempotency table.

> PDF download/processing, pricing, payments and PrintNode are out of scope for
> Phase 2.

## Phase 3 — PDF upload, validation & processing

Adds PDF validation + page counting (PyMuPDF), authenticated WhatsApp media
download, and private Supabase Storage (`printing-documents`). See
`docs/PDF_PROCESSING_SETUP.md`.

New modules: `app/services/pdf_service.py`,
`app/services/whatsapp_media_service.py`, `app/services/storage_service.py`,
`app/services/document_service.py`, `app/routes/documents.py`,
`app/schemas/document.py`.

New endpoints (require `X-API-Key` + `shop_id`):
`GET /api/orders/{order_id}/documents`,
`GET /api/orders/{order_id}/documents/{file_id}/status`,
`GET /api/documents/{file_id}/download-url`.

Migration `b2c3d4e5f6a7` adds `order_files` PDF columns.

> Pricing, payments, dashboards and PrintNode remain out of scope.