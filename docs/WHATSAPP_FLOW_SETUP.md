# WhatsApp Flow Setup (Phase 2)

The printing order is a WhatsApp Flow with **three screens**. The Flow JSON lives
at `whatsapp/flows/printing_order_flow.json` and targets **Flow JSON version 7.3**
(the current recommended version).

## Flow screens

1. **DOCUMENT_DETAILS** — PDF upload (optional DocumentPicker), number of copies,
   page selection (All / Custom) with a conditional page-range field.
2. **PRINTING_SETTINGS** — colour, sides, paper size, orientation, binding,
   finishing, urgency (all with sensible defaults).
3. **REVIEW_AND_SUBMIT** — shows every selection and a **Submit Order** button
   that fires the `complete` action.

No name / college / roll / phone / pickup / delivery fields are collected.

## 1. Create the Flow (Graph API)

```bash
curl -X POST "https://graph.facebook.com/v21.0/<WABA_ID>/flows" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name":"Printing Order Flow","categories":["OTHER"],"clone_parent_flow_id":"","endpoint_uri":"https://<ngrok-url>/webhook/whatsapp"}'
```

The response contains the new `id` — this is the **Flow ID**.

## 2. Upload the Flow JSON

```bash
curl -X POST "https://graph.facebook.com/v21.0/<FLOW_ID>/assets" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  --data-binary @whatsapp/flows/printing_order_flow.json
```

## 3. Validate the Flow

```bash
curl -X POST "https://graph.facebook.com/v21.0/<FLOW_ID>/validate" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  --data-binary @whatsapp/flows/printing_order_flow.json
```

Fix any reported errors until validation passes.

## 4. Publish the Flow

Creating a Flow does **not** publish it. Publish explicitly:

```bash
curl -X POST "https://graph.facebook.com/v21.0/<FLOW_ID>/publish" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{}'
```

## 5. Retrieve the Flow ID

```bash
curl "https://graph.facebook.com/v21.0/<WABA_ID>/flows?fields=id,name,status" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Set the published id in `.env`:

```
WHATSAPP_FLOW_ID=<FLOW_ID>
```

## 6. Send the Flow to a test recipient

Use the API endpoint (or the welcome message flow automatically):

```bash
curl -X POST "http://127.0.0.1:8000/api/whatsapp/send-flow" \
  -H "Content-Type: application/json" \
  -d '{"to":"<TEST_NUMBER>","flow_token":"test-1","screen":"DOCUMENT_DETAILS","data":{}}'
```

## 7. Document upload & PDF fallback

`DocumentPicker` is supported (Flow JSON v4.0+), but the actual media
download/decryption/validation is **Phase 3**. Therefore in Phase 2:

- The DocumentPicker is **optional** (`min-uploaded-documents: 0`).
- If the student uploads in the Flow, only metadata (file name, mime type,
  media id) is stored and `document_status = attached`.
- If the student skips it, the order is created with
  `document_status = pending_upload`, and the backend asks them to send the PDF
  as a normal WhatsApp document. When that document arrives, it is attached to
  the pending order (`document_status = attached`).

This fallback is covered by `tests/test_whatsapp_webhook.py::test_document_fallback_attaches_to_pending_order`.

## Local validation without Meta

`tests/test_whatsapp_flow.py` validates the JSON structure (3 screens, required
components, routing model, submit payload) offline. This does **not** replace
Meta's `/validate` endpoint — run both.