"""Seed the local demo database with a shop, customers, orders and price rules.

Run from backend/:  .venv/bin/python seed_demo.py
Safe to re-run: it only seeds when the database is empty.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.core.database import Base, SessionLocal, engine
from app.models import Customer, Order, OrderFile, PriceRule, Printer, Shop
from app.services.auth_service import hash_password
from app.services.pricing_service import DEFAULTS

def main() -> None:
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        if db.query(Shop).count() > 0:
            print("Database already seeded — skipping.")
            return

        now = datetime.now(UTC)
        shop = Shop(
            name="Campus PrintHub",
            email="owner@easyprint.in",
            phone="+91 98765 43210",
            address="Shop 4, Gate 2, DU North Campus, Delhi",
            hashed_password=hash_password("demo1234"),
            whatsapp_phone_number_id="demo-phone-id",
        )
        db.add(shop)
        db.flush()

        # Price rules
        for name, price in DEFAULTS.items():
            if name == "urgency_rate":
                continue
            parts = name.split("_", 2)
            db.add(PriceRule(
                shop_id=shop.id,
                name=name,
                paper_size=parts[0] if parts[0] in ("A4", "A3", "A5") else None,
                color=parts[1] if parts[1] in ("bw", "color") else None,
                print_type=parts[2] if len(parts) == 3 else None,
                price=price,
            ))

        # Printers
        p1 = Printer(shop_id=shop.id, name="HP LaserJet Pro M404", status="online")
        p2 = Printer(shop_id=shop.id, name="Epson L3250 (Colour)", status="offline")
        db.add_all([p1, p2])
        db.flush()

        # Customers + orders
        phones = ["+919812345621", "+919812345622", "+919812345623", "+919812345624", "+919812345625"]
        docs = ["Assignment.pdf", "Notes_Ch5.pdf", "ResearchPaper.pdf", "Presentation.pdf", "LabReport.pdf"]
        statuses = ["pending", "pending", "confirmed", "printing", "completed", "completed", "rejected", "cancelled"]
        colours = ["bw", "color"]
        amounts = [48, 120, 240, 96, 60, 150, 75, 40]

        for i, phone in enumerate(phones):
            cust = Customer(shop_id=shop.id, name=phone, phone=phone)
            db.add(cust)
            db.flush()
            for j in range(2):  # 2 orders each
                idx = i * 2 + j
                if idx >= len(statuses):
                    break
                order = Order(
                    shop_id=shop.id,
                    customer_id=cust.id,
                    order_number=f"ORD-261201-{idx:04d}",
                    status=statuses[idx],
                    payment_status="paid" if statuses[idx] == "completed" else "unpaid",
                    source="whatsapp",
                    document_status="attached",
                    copies=1 + (idx % 3),
                    page_selection="all",
                    color=colours[idx % 2],
                    sides="single" if idx % 2 else "double",
                    paper_size="A4",
                    orientation="portrait",
                    binding="spiral" if idx % 4 == 0 else "none",
                    finishing="stapling" if idx % 3 == 0 else "none",
                    urgency="urgent" if idx % 5 == 0 else "normal",
                    total_amount=Decimal(str(amounts[idx])),
                    created_at=now - timedelta(days=idx % 7, hours=idx),
                    updated_at=now - timedelta(days=idx % 7),
                )
                db.add(order)
                db.flush()
                db.add(OrderFile(
                    order_id=order.id,
                    filename=docs[idx % len(docs)],
                    file_type="application/pdf",
                    file_size=180_000 + idx * 12_000,
                    total_pages=12 + idx * 3,
                    document_status="attached",
                    uploaded_at=order.created_at,
                ))

        db.commit()
        print("Seeded demo data. Login: owner@easyprint.in / demo1234")
    finally:
        db.close()

if __name__ == "__main__":
    main()
