# WhatsApp Cloud API Setup (Phase 2)

This guide connects the FastAPI backend to Meta's WhatsApp Cloud API so a
student can place a printing order entirely inside WhatsApp.

> Phase 2 scope: webhook, welcome message, WhatsApp Flow, order creation.
> PDF download/processing, pricing, payments and PrintNode are later phases.

## 1. Prerequisites

- A Meta Developer account: https://developers.facebook.com/
- A Meta App (type **Business**).
- A publicly reachable HTTPS URL for the webhook (use ngrok in dev).

## 2. Create the app and add WhatsApp

1. In the App Dashboard, add the **WhatsApp** product.
2. Open **WhatsApp > API Setup**.
3. Copy the **Test phone number** and its **Phone Number ID**.
4. Copy the temporary **Access token** (for a permanent token, create a System
   User token with `whatsapp_business_messaging` and `whatsapp_business_management`
   permissions).
5. Copy the **WhatsApp Business Account ID (WABA ID)**.

## 3. Configure environment variables

Copy `.env.example` to `.env` and fill in:

```
WHATSAPP_ACCESS_TOKEN=...
WHATSAPP_PHONE_NUMBER_ID=...
WHATSAPP_BUSINESS_ACCOUNT_ID=...
WHATSAPP_VERIFY_TOKEN=<your-own-random-string>
META_APP_SECRET=<App Secret from App > Settings > Basic>
META_GRAPH_API_VERSION=v21.0
WHATSAPP_FLOW_ID=<published flow id, see WHATSAPP_FLOW_SETUP.md>
DATABASE_URL=postgresql+psycopg2://...
```

Never commit `.env` (it is git-ignored).

## 4. Map a shop to the phone number

Each shop is isolated by `shop_id`. The webhook resolves the shop from the
incoming `metadata.phone_number_id`. Set it on your shop row, e.g.:

```sql
UPDATE shops SET whatsapp_phone_number_id = '<PHONE_NUMBER_ID>' WHERE id = 1;
```

## 5. Run the server

```bash
source .venv/bin/activate
uvicorn app.main:app --reload
```

## 6. Expose it with ngrok

```bash
ngrok http 8000
# use the printed https URL, e.g. https://abcd-1234.ngrok.app
```

Webhook URL to register: `https://<ngrok-url>/webhook/whatsapp`

## 7. Subscribe to the webhook

In **WhatsApp > Configuration > Webhook**:

1. Set the callback URL above.
2. Enter the same `WHATSAPP_VERIFY_TOKEN` value.
3. Click **Verify and save** (Meta calls `GET /webhook/whatsapp`).
4. Under **Webhook fields**, subscribe to **messages**.

## 8. Verify the endpoints

- `GET /webhook/whatsapp` → returns `hub.challenge` when the token matches.
- `POST /webhook/whatsapp` → verifies `X-Hub-Signature-256` using
  `META_APP_SECRET`, then processes events in the background and returns 200.
- `POST /api/whatsapp/send-message` → send a text message.
- `POST /api/whatsapp/send-flow` → send the Flow.

## 9. End-to-end smoke test

1. Add your test number as a recipient in API Setup.
2. From that WhatsApp number send **Hi**.
3. The backend replies with the welcome message + **START PRINTING ORDER**.
4. Tap it, complete the 3 screens, submit.
5. The backend creates an order (`status=pending`, `payment_status=unpaid`).

## Security notes

- The webhook rejects requests with an invalid `X-Hub-Signature-256`.
- Sender identity is the verified WhatsApp number (`from`); customer-supplied
  identity fields are never trusted.
- Duplicate event ids are recorded in `webhook_events` and skipped.
- Tokens are read from the environment and never logged.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Verification fails | `WHATSAPP_VERIFY_TOKEN` mismatch between Meta and `.env`. |
| 403 on POST | `META_APP_SECRET` wrong, or body modified in transit. |
| No reply to "Hi" | Shop not mapped to `whatsapp_phone_number_id`, or `WHATSAPP_FLOW_ID` unset. |
| `190` token error | Access token expired; regenerate a System User token. |
| Flow does not open | Flow not published, or `WHATSAPP_FLOW_ID` wrong. |