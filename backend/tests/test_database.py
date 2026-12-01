"""Tests that the SQLAlchemy models persist and relate correctly."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Customer,
    Order,
    OrderFile,
    OrderItem,
    Payment,
    PriceRule,
    PrintJob,
    Printer,
    Shop,
)


def test_create_full_order_graph(db_session: Session) -> None:
    shop = Shop(name="Main Shop", phone="9990001111")
    customer = Customer(name="Asha", phone="9991112222")
    order = Order(status="pending", total_amount=Decimal("0"))
    printer = Printer(name="Office Printer", status="offline")
    price_rule = PriceRule(name="A4 B/W", price=Decimal("1.50"))
    file = OrderFile(filename="doc.pdf", file_type="pdf", file_size=1024)
    item = OrderItem(name="A4 print", quantity=3, unit_price=Decimal("1.50"))
    job = PrintJob(status="queued")
    payment = Payment(amount=Decimal("4.50"), method="cash", status="paid")

    shop.customers.append(customer)
    shop.orders.append(order)
    shop.printers.append(printer)
    shop.price_rules.append(price_rule)
    customer.orders.append(order)
    order.files.append(file)
    order.items.append(item)
    order.print_jobs.append(job)
    printer.print_jobs.append(job)
    order.payments.append(payment)

    db_session.add(shop)
    db_session.commit()

    loaded_shop = db_session.scalar(select(Shop))
    assert loaded_shop is not None
    assert loaded_shop.name == "Main Shop"
    assert len(loaded_shop.customers) == 1
    assert len(loaded_shop.printers) == 1
    assert len(loaded_shop.price_rules) == 1

    loaded_order = db_session.scalar(select(Order))
    assert loaded_order is not None
    assert loaded_order.customer.name == "Asha"
    assert loaded_order.files[0].filename == "doc.pdf"
    assert loaded_order.items[0].quantity == 3
    assert loaded_order.print_jobs[0].status == "queued"
    assert loaded_order.payments[0].amount == Decimal("4.50")


def test_status_defaults(db_session: Session) -> None:
    shop = Shop(name="Defaults Shop")
    customer = Customer(name="Ravi")
    order = Order()
    shop.customers.append(customer)
    customer.orders.append(order)
    shop.orders.append(order)
    db_session.add(shop)
    db_session.commit()

    loaded_order = db_session.scalar(select(Order))
    assert loaded_order is not None
    assert loaded_order.status == "pending"
    assert loaded_order.total_amount == Decimal("0")