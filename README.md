# EasyPrint — Printing Shop SaaS

> **Printing Made Easy.**  
> A full-stack SaaS dashboard for college-area printing shops.  
> Students order via WhatsApp → PDFs land in private storage → shop owner manages everything from the React dashboard.

---

## Architecture

```
WhatsApp (student)
       │  webhook POST /webhook/whatsapp
       ▼
FastAPI backend  ──────────────────────────────────────────────────────────
  │  JWT-protected REST API  /api/dashboard/*                             │
  │  X-API-Key document API  /api/orders/*/documents                      │
  ▼                                                                       │
PostgreSQL / Supabase DB          Supabase Private Storage (PDFs)        │
                                                                          │
React Dashboard  (Vite + React Router)  ◄─────────────────────────────────
  http://localhost:5173
```

---

## Repository Structure

```
EasyPrint/
├── backend/                    FastAPI application
│   ├── app/
│   │   ├── core/
│   │   │   ├── auth.py         get_current_shop JWT dependency
│   │   │   ├── config.py       Pydantic settings (reads .env)
│   │   │   └── database.py     SQLAlchemy engine + session
│   │   ├── models/             SQLAlchemy 2.0 ORM models
│   │   │   ├── shop.py         Shop (+ hashed_password)
│   │   │   ├── customer.py
│   │   │   ├── order.py
│   │   │   ├── order_file.py
│   │   │   ├── order_item.py
│   │   │   ├── payment.py
│   │   │   ├── price_rule.py
│   │   │   ├── print_job.py
│   │   │   ├── printer.py
│   │   │   └── webhook_event.py
│   │   ├── routes/
│   │   │   ├── auth.py         POST /api/auth/login|setup  GET /api/auth/me
│   │   │   ├── dashboard.py    All /api/dashboard/* routes (JWT protected)
│   │   │   ├── documents.py    /api/orders/*/documents (X-API-Key)
│   │   │   ├── whatsapp_webhook.py
│   │   │   └── whatsapp_api.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── dashboard.py    All dashboard request/response schemas
│   │   │   ├── document.py
│   │   │   └── health.py
│   │   ├── services/
│   │   │   ├── auth_service.py      bcrypt + JWT
│   │   │   ├── pricing_service.py   calculate_quote() — backend only
│   │   │   ├── order_service.py     WhatsApp flow → Order creation
│   │   │   ├── document_service.py  PDF download + Supabase upload
│   │   │   ├── storage_service.py   Supabase signed URL generation
│   │   │   └── whatsapp_service.py  Meta Graph API client
│   │   └── main.py             CORS + router registration
│   ├── migrations/             Alembic versions
│   ├── tests/
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── docker-compose.yml
│   └── .env.example
│
├── frontend/                   React + Vite dashboard
│   ├── src/
│   │   ├── api/                Centralized API client + modules
│   │   │   ├── client.js       fetch wrapper, JWT attach, 401 logout
│   │   │   ├── authApi.js
│   │   │   ├── ordersApi.js
│   │   │   ├── customersApi.js
│   │   │   ├── pricingApi.js
│   │   │   ├── printersApi.js
│   │   │   ├── printJobsApi.js
│   │   │   ├── analyticsApi.js
│   │   │   ├── overviewApi.js
│   │   │   └── settingsApi.js
│   │   ├── context/
│   │   │   ├── AppContext.jsx  theme, sidebar, toasts
│   │   │   └── AuthContext.jsx JWT state, login/logout
│   │   ├── components/
│   │   │   ├── layout/         Sidebar, Topbar, DashboardLayout
│   │   │   └── common/         Toast, ProtectedRoute
│   │   ├── pages/
│   │   │   ├── Login.jsx / Setup.jsx
│   │   │   ├── Overview.jsx    KPIs + charts + recent orders
│   │   │   ├── Orders.jsx      Full order management + drawer
│   │   │   ├── Customers.jsx   Customer list + detail drawer
│   │   │   ├── Pricing.jsx     Inline edit rules + calculator
│   │   │   ├── Printers.jsx    Card grid + add/edit/delete
│   │   │   ├── PrintJobs.jsx   Queue management
│   │   │   ├── Analytics.jsx   Charts + KPIs
│   │   │   └── Settings.jsx    Profile + WhatsApp status + notifs
│   │   └── styles/             Design system CSS tokens
│   ├── .env.example
│   └── package.json
│
├── .gitignore
└── README.md
```

---

## Quick Start

### Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.11+ |
| Node.js | 18+ |
| PostgreSQL | 14+ (or Supabase project) |

---

### 1 — Clone

```bash
git clone https://github.com/guptnikhil/EasyPrint.git EasyPrint
cd EasyPrint
```

---

### 2 — Backend setup

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — set DATABASE_URL and JWT_SECRET_KEY at minimum

# Run database migrations
alembic upgrade head

# Create your first shop account (one-time setup)
# Start the server first, then POST to /api/auth/setup
uvicorn app.main:app --reload

# In another terminal:
curl -X POST http://localhost:8000/api/auth/setup \
  -H "Content-Type: application/json" \
  -d '{"shop_name":"My Print Shop","email":"owner@shop.com","password":"changeme","phone":"+91 98765 43210"}'
```

**Backend runs at:** `http://localhost:8000`  
**API docs:** `http://localhost:8000/docs`

---

### 3 — Frontend setup

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env
# VITE_API_URL=http://localhost:8000 (default — no change needed for local dev)

# Start development server
npm run dev
```

**Frontend runs at:** `http://localhost:5173`

---

### 4 — Login

Navigate to `http://localhost:5173/login` and sign in with the credentials you set during `/api/auth/setup`.

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | ✅ | PostgreSQL connection string |
| `JWT_SECRET_KEY` | ✅ | Random 64-char hex string — keep secret |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | — | Default: 1440 (24 h) |
| `CORS_ORIGINS` | — | Comma-separated frontend origins |
| `WHATSAPP_ACCESS_TOKEN` | WhatsApp | Meta Graph API token |
| `WHATSAPP_PHONE_NUMBER_ID` | WhatsApp | Phone number ID from Meta |
| `WHATSAPP_VERIFY_TOKEN` | WhatsApp | Your chosen webhook verify token |
| `META_APP_SECRET` | WhatsApp | Used to verify HMAC signatures |
| `WHATSAPP_FLOW_ID` | WhatsApp | Published Flow ID |
| `SUPABASE_URL` | Storage | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Storage | Server-side only — never expose |
| `SUPABASE_BUCKET` | Storage | Default: `printing-documents` |
| `API_KEY` | Documents | Server-to-server key for document endpoints |

### Frontend (`frontend/.env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `VITE_API_URL` | — | Backend base URL. Default: `http://localhost:8000` |

---

## Database Migrations (Alembic)

```bash
cd backend

# Apply all pending migrations
alembic upgrade head

# Check current revision
alembic current

# Create a new migration after model changes
alembic revision --autogenerate -m "describe your change"

# Roll back one step (non-destructive test only)
alembic downgrade -1
```

### Migration history

| Revision | Description |
|----------|-------------|
| `a1b2c3d4e5f6` | Phase 2: WhatsApp order fields on orders table |
| `b2c3d4e5f6a7` | Phase 3: PDF/document fields on order_files table |
| `c3d4e5f6a7b8` | Dashboard auth: `shops.hashed_password` column |

---

## API Reference

### Auth

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/auth/setup` | — | First-time shop creation (fails if shop exists) |
| `POST` | `/api/auth/login` | — | Email + password → JWT |
| `GET`  | `/api/auth/me`    | JWT | Current shop profile |

### Dashboard (all require `Authorization: Bearer <token>`)

| Method | Path | Description |
|--------|------|-------------|
| `GET`   | `/api/dashboard/overview` | KPI stats |
| `GET`   | `/api/dashboard/overview/weekly` | Daily breakdown (`?days=7`) |
| `GET`   | `/api/dashboard/orders` | List orders (filterable + paginated) |
| `GET`   | `/api/dashboard/orders/{id}` | Order detail |
| `PATCH` | `/api/dashboard/orders/{id}/status` | Update order status |
| `PATCH` | `/api/dashboard/orders/{id}/amount` | Update order amount |
| `GET`   | `/api/dashboard/customers` | List customers |
| `GET`   | `/api/dashboard/customers/{id}` | Customer detail + order history |
| `GET`   | `/api/dashboard/pricing` | List price rules (seeds defaults if empty) |
| `POST`  | `/api/dashboard/pricing` | Create price rule |
| `PATCH` | `/api/dashboard/pricing/{id}` | Update price rule |
| `DELETE`| `/api/dashboard/pricing/{id}` | Delete price rule |
| `POST`  | `/api/dashboard/pricing/quote` | Calculate quotation |
| `GET`   | `/api/dashboard/printers` | List printers |
| `POST`  | `/api/dashboard/printers` | Register printer |
| `PATCH` | `/api/dashboard/printers/{id}` | Update printer |
| `DELETE`| `/api/dashboard/printers/{id}` | Remove printer |
| `GET`   | `/api/dashboard/print-jobs` | List print jobs |
| `PATCH` | `/api/dashboard/print-jobs/{id}/status` | Update job status |
| `GET`   | `/api/dashboard/analytics` | Analytics (`?days=30`) |
| `GET`   | `/api/dashboard/settings` | Shop profile |
| `PATCH` | `/api/dashboard/settings` | Update shop profile |

### Documents (require `X-API-Key` header)

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/orders/{id}/documents` | List document metadata |
| `GET` | `/api/orders/{id}/documents/{file_id}/status` | Document processing status |
| `GET` | `/api/documents/{file_id}/download-url` | Short-lived signed download URL |

### WhatsApp

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/webhook/whatsapp` | Meta webhook verification |
| `POST` | `/webhook/whatsapp` | Receive WhatsApp events |

---

## Authentication Flow

```
1. First run:  POST /api/auth/setup  →  creates shop + returns JWT
2. Login:      POST /api/auth/login  →  returns JWT
3. Frontend stores JWT in localStorage (key: ep_access_token)
4. All dashboard API calls include:  Authorization: Bearer <token>
5. Backend decodes JWT → extracts shop_id → scopes ALL queries to that shop
6. shop_id from token ONLY — never trusted from request body/params
7. 401 response → frontend clears token + redirects to /login
8. Token expires after 24 hours (configurable via JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
```

---

## WhatsApp Order Workflow

```
Student sends "hi" to WhatsApp number
        ↓
Backend sends WhatsApp Flow (DOCUMENT_DETAILS screen)
        ↓
Student fills form: copies, colour, paper size, binding, urgency…
        ↓
Student attaches PDF as WhatsApp document
        ↓
Backend webhook receives message:
  - Verifies HMAC-SHA256 signature (X-Hub-Signature-256)
  - Deduplicates via webhook_events table
  - find_or_create_customer(shop_id, verified_phone)
  - Creates Order record (status=pending)
  - Downloads PDF → validates → uploads to private Supabase Storage
  - Saves OrderFile metadata (page count, size, storage_path)
        ↓
Order appears in React dashboard (status: pending)
        ↓
Shop owner reviews → Approve / Reject / Quote
        ↓
Approved → Printing → Completed
```

---

## Security Notes

- **shop_id always from JWT token** — never from request body or query params
- **Passwords** stored as bcrypt hashes (`passlib[bcrypt]`), never in plaintext
- **PDFs** stored in private Supabase bucket — access only via short-lived signed URLs (300 s)
- **CORS** restricted to explicit origins — no wildcard in production
- **WhatsApp HMAC** verified on every incoming webhook
- **Duplicate webhook events** rejected via idempotency table
- **JWT secret** must be a random 64-char hex string in production

---

## Pricing Calculator

Calculations run on the **backend only** (`app/services/pricing_service.py`).

Formula:
```
physical_sheets = ceil(pages / 2)   # if double-sided, else pages
printing_charge = sheets × copies × per_sheet_rate
binding_charge  = flat rate per job
finishing_charge= flat rate per job
urgency_charge  = printing_charge × 0.50   (if urgent)
total           = sum of all charges
```

Shop owners set rates via the Pricing page → stored in `price_rules` table → used by `calculate_quote()`.

---

## Running Tests

```bash
cd backend
pytest -v
```

---

## Production Deployment

### Backend (e.g. Railway / Render / EC2)

```bash
# Set all environment variables from .env.example
# Run migrations before starting
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Frontend (e.g. Vercel / Netlify)

```bash
cd frontend
npm run build           # outputs to dist/
# Set VITE_API_URL=https://your-backend-domain.com in build env vars
```

### Supabase Storage — bucket policy

Create a **private** bucket named `printing-documents`.  
No public access. Files are accessed exclusively via server-generated signed URLs.

---

## Git Branch

Integration work is on branch: **`feature/dashboard-integration`**

```bash
git checkout feature/dashboard-integration
git log --oneline -5
```

---

## Known Limitations

| Area | Limitation |
|------|-----------|
| Password change | No UI — requires direct DB update (see Settings page for SQL) |
| Print jobs | Status transitions are simulated — no PrintNode connected |
| WhatsApp | Requires real Meta credentials + public webhook URL (use ngrok for local dev) |
| Supabase | PDF storage requires a real Supabase project + service-role key |
| Multi-shop | Architecture supports it but no shop-switching UI yet |
| Email notifications | Not implemented — notification toggles are localStorage only |
