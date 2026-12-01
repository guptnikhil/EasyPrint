# PDF Processing Setup (Phase 3)

Phase 3 adds PDF upload, validation, page counting and private Supabase Storage.
PDF download/processing libraries: **PyMuPDF** (`import pymupdf`) and the
**Supabase** client.

> Out of scope: pricing, payments, PrintNode, AI analysis, dashboards.

## 1. Supabase project + private bucket

1. Create a Supabase project.
2. In **Storage**, create a bucket named `printing-documents`.
3. Keep it **private** (no public access). Files are only reachable via
   short-lived signed URLs.
4. From **Project Settings > API**, copy the project URL and the **service_role**
   key (server-side only — never expose it to clients).

## 2. Environment variables

```env
SUPABASE_URL=https://<project>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<service_role_key>
SUPABASE_BUCKET=printing-documents
PDF_MAX_SIZE_MB=25
WHATSAPP_MEDIA_TIMEOUT=30
API_KEY=<random-server-key>
```

`API_KEY` protects the document endpoints (`X-API-Key` header).

## 3. Workflow

1. Student submits the Flow (order created, `document_status=pending_upload`).
2. Student sends the PDF as a normal WhatsApp document (fallback), or attaches
   it via the Flow DocumentPicker.
3. The webhook downloads the media through Meta Graph API
   (`whatsapp_media_service`), validates it (`pdf_service`), counts pages, and
   uploads it to the private bucket (`storage_service`).
4. Metadata is stored in `order_files` and `document_status` becomes
   `uploaded` (or `failed`).

Storage paths are shop/order scoped and use random names:
`shops/{shop_id}/orders/{order_id}/{uuid}.pdf`. Original filenames are never
trusted or used as paths.

## 4. Validation rules (`pdf_service`)

- Empty file → `empty_file`
- Larger than `PDF_MAX_SIZE_MB` → `file_too_large`
- Missing `%PDF-` header → `invalid_signature`
- Unparseable → `corrupted_pdf`
- Password-protected → `encrypted_pdf`
- 0 pages → `empty_pdf`

Validation is content-based (bytes), not filename/MIME based.

## 5. WhatsApp media download (`whatsapp_media_service`)

- `GET /{media_id}?fields=url` → short-lived URL.
- `GET <url>` with `Authorization: Bearer <token>` → bytes.
- Handles expired URLs (410 → `expired_url`), API errors, timeouts and size caps.
- Tokens are never logged.

## 6. API endpoints (auth + shop scoping)

All require `X-API-Key: <API_KEY>` and a `shop_id` that owns the resource.

- `GET /api/orders/{order_id}/documents?shop_id=` — metadata (no storage paths).
- `GET /api/orders/{order_id}/documents/{file_id}/status?shop_id=` — status.
- `GET /api/documents/{file_id}/download-url?shop_id=` — short-lived signed URL.

## 7. Migrations

```bash
alembic upgrade head   # applies b2c3d4e5f6a7 (order_files Phase 3 columns)
```

## 8. Tests

```bash
pytest tests/test_pdf_service.py tests/test_whatsapp_media_service.py \
       tests/test_storage_service.py tests/test_documents_api.py
```

External HTTP and storage are mocked; temporary PDFs are generated with PyMuPDF.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `StorageError` on upload | Bucket name/keys wrong, or bucket not private. |
| `expired_url` | Media URL older than ~5 min; re-fetch by media id. |
| `encrypted_pdf` | Ask customer for an unlocked PDF. |
| `file_too_large` | Increase `PDF_MAX_SIZE_MB` or compress the PDF. |
| 401 on document endpoints | `X-API-Key` missing/wrong. |
| 409 on download-url | Document not `uploaded` yet. |