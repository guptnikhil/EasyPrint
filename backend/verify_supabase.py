"""
Supabase connection verification script.

Run from backend/:
    .venv/bin/python verify_supabase.py

Tests (in order):
  1. PostgreSQL connection (SELECT 1)
  2. SSL verification
  3. Supabase client initialisation
  4. Bucket existence and privacy check
  5. Upload a 1-KB test PDF to the correct path convention
  6. Generate a signed URL (300 s)
  7. Delete the test file (clean-up)

Credentials are read from .env — never printed.
"""

from __future__ import annotations
import os, sys, io, uuid
from pathlib import Path

# ── Load .env without importing the full app (avoids SQLAlchemy init) ────────
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        os.environ.setdefault(key.strip(), val.strip())

PASS = "✅ PASS"
FAIL = "❌ FAIL"
SKIP = "⚠️  SKIP"

results: dict[str, str] = {}

# ── 1 & 2 — PostgreSQL + SSL ─────────────────────────────────────────────────
db_url = os.environ.get("DATABASE_URL", "")
if "[YOUR-DATABASE-PASSWORD]" in db_url or not db_url.startswith("postgres"):
    print(f"{SKIP} PostgreSQL — DATABASE_URL still contains placeholder or is not Postgres")
    results["postgresql"] = "SKIP"
    results["ssl"] = "SKIP"
else:
    try:
        from sqlalchemy import create_engine, text
        engine = create_engine(db_url, pool_pre_ping=True, future=True,
                               connect_args={"connect_timeout": 10})
        with engine.connect() as conn:
            val = conn.execute(text("SELECT 1")).scalar()
        assert val == 1
        print(f"{PASS} PostgreSQL — SELECT 1 succeeded")
        results["postgresql"] = "PASS"

        ssl_ok = "sslmode=require" in db_url
        print(f"{PASS if ssl_ok else FAIL} SSL — sslmode=require {'present' if ssl_ok else 'MISSING'}")
        results["ssl"] = "PASS" if ssl_ok else "FAIL"

        # List tables (safe read-only)
        from sqlalchemy import inspect as sa_inspect
        tables = sa_inspect(engine).get_table_names()
        print(f"      Tables detected: {tables if tables else '(none — migrations not run)'}")
    except Exception as exc:
        print(f"{FAIL} PostgreSQL — {type(exc).__name__}: {exc}")
        results["postgresql"] = "FAIL"
        results["ssl"] = "SKIP"

# ── 3 — Supabase client init ──────────────────────────────────────────────────
supa_url = os.environ.get("SUPABASE_URL", "")
supa_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")

if not supa_url or not supa_key:
    print(f"{SKIP} Supabase client — SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY empty")
    results["supabase_client"] = "SKIP"
    results["bucket"] = "SKIP"
    results["upload"] = "SKIP"
    results["signed_url"] = "SKIP"
else:
    try:
        from supabase import create_client
        client = create_client(supa_url, supa_key)
        print(f"{PASS} Supabase client — initialised")
        results["supabase_client"] = "PASS"
    except Exception as exc:
        print(f"{FAIL} Supabase client — {type(exc).__name__}: {exc}")
        results["supabase_client"] = "FAIL"
        client = None

    # ── 4 — Bucket existence + privacy ───────────────────────────────────────
    bucket_name = os.environ.get("SUPABASE_BUCKET", "printing-documents")
    if client:
        try:
            buckets = client.storage.list_buckets()
            names = {b.name: b for b in buckets}
            if bucket_name in names:
                b = names[bucket_name]
                is_private = not getattr(b, "public", True)
                privacy = "PRIVATE ✅" if is_private else "PUBLIC ⚠️  (should be private)"
                print(f"{PASS} Bucket '{bucket_name}' — EXISTS, {privacy}")
                results["bucket"] = "PASS" if is_private else "WARN-PUBLIC"
            else:
                print(f"{FAIL} Bucket '{bucket_name}' — NOT FOUND")
                print("      To create it:")
                print("      1. Supabase dashboard → Storage → New bucket")
                print(f"      2. Name: {bucket_name}")
                print("      3. Leave 'Public bucket' UNCHECKED")
                print("      4. Click Create bucket")
                results["bucket"] = "MISSING"
        except Exception as exc:
            print(f"{FAIL} Bucket check — {type(exc).__name__}: {exc}")
            results["bucket"] = "FAIL"

    # ── 5 & 6 & 7 — Upload / signed URL / clean-up ───────────────────────────
    if client and results.get("bucket") in ("PASS", "WARN-PUBLIC"):
        # Minimal valid single-page PDF (< 1 KB)
        MINIMAL_PDF = (
            b"%PDF-1.4\n"
            b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/MediaBox[0 0 3 3]>>endobj\n"
            b"xref\n0 4\n0000000000 65535 f\n"
            b"0000000009 00000 n\n"
            b"0000000058 00000 n\n"
            b"0000000115 00000 n\n"
            b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n190\n%%EOF"
        )

        # Use path convention: shops/{shop_id}/orders/{order_id}/{uuid}.pdf
        # shop_id=0, order_id=0 flags this as a test file
        test_path = f"shops/0/orders/0/verify-{uuid.uuid4().hex}.pdf"

        try:
            client.storage.from_(bucket_name).upload(
                test_path,
                MINIMAL_PDF,
                {"content-type": "application/pdf", "upsert": "false"},
            )
            print(f"{PASS} Upload — test PDF uploaded to '{test_path}'")
            results["upload"] = "PASS"
        except Exception as exc:
            print(f"{FAIL} Upload — {type(exc).__name__}: {exc}")
            results["upload"] = "FAIL"
            test_path = None

        if test_path and results["upload"] == "PASS":
            try:
                resp = client.storage.from_(bucket_name).create_signed_url(test_path, 300)
                signed = resp.get("signedURL") or resp.get("signedUrl") or ""
                if signed:
                    # Print only the host part — no credentials in URL
                    host_part = signed.split("?")[0].split("/storage/")[0]
                    print(f"{PASS} Signed URL — generated (host: {host_part})")
                    results["signed_url"] = "PASS"
                else:
                    print(f"{FAIL} Signed URL — empty response: {resp}")
                    results["signed_url"] = "FAIL"
            except Exception as exc:
                print(f"{FAIL} Signed URL — {type(exc).__name__}: {exc}")
                results["signed_url"] = "FAIL"

            # Clean up test file
            try:
                client.storage.from_(bucket_name).remove([test_path])
                print(f"      Test file deleted (clean-up complete)")
            except Exception as exc:
                print(f"      ⚠️  Clean-up failed — delete manually: {test_path} ({exc})")

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n" + "═" * 50)
print("  SUPABASE VERIFICATION SUMMARY")
print("═" * 50)
labels = {
    "postgresql":     "PostgreSQL connection",
    "ssl":            "SSL (sslmode=require)",
    "supabase_client":"Supabase client init",
    "bucket":         "printing-documents bucket",
    "upload":         "PDF upload test",
    "signed_url":     "Signed URL generation",
}
icons = {"PASS": "✅", "FAIL": "❌", "SKIP": "⚠️ ", "MISSING": "❌", "WARN-PUBLIC": "⚠️ "}
for key, label in labels.items():
    r = results.get(key, "SKIP")
    print(f"  {icons.get(r,'?')} {label:<32} {r}")
print("═" * 50)

missing = []
if results.get("postgresql") != "PASS":
    missing.append("DATABASE_URL password (backend/.env)")
if results.get("supabase_client") != "PASS":
    missing.append("SUPABASE_SERVICE_ROLE_KEY (backend/.env)")
if results.get("bucket") == "MISSING":
    missing.append(f"Create bucket '{bucket_name}' in Supabase dashboard (private)")
if missing:
    print("\n  Missing configuration:")
    for m in missing:
        print(f"    • {m}")
