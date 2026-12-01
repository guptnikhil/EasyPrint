"""Import every model so ``Base.metadata`` knows about all tables.

Alembic autogeneration and ``Base.metadata.create_all`` rely on these imports.
"""

from app.models.customer import Customer
from app.models.order import Order
from app.models.order_file import OrderFile
from app.models.order_item import OrderItem
from app.models.payment import Payment
from app.models.price_rule import PriceRule
from app.models.print_job import PrintJob
from app.models.printer import Printer
from app.models.shop import Shop
from app.models.webhook_event import WebhookEvent

__all__ = [
    "Shop",
    "Customer",
    "Order",
    "OrderFile",
    "OrderItem",
    "PriceRule",
    "Printer",
    "PrintJob",
    "Payment",
    "WebhookEvent",
]