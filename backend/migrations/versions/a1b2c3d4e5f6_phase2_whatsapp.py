"""phase2 whatsapp: shop phone mapping, order print fields, webhook_events

Revision ID: a1b2c3d4e5f6
Revises:
Create Date: 2026-12-01

Adds only Phase 2 objects. Existing Phase 1 tables are left untouched.
Assumes the Phase 1 tables already exist in the target database.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: str | None = "000000000000"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Shops: map an inbound WhatsApp phone_number_id to a shop.
    op.add_column(
        "shops",
        sa.Column("whatsapp_phone_number_id", sa.String(length=64), nullable=True),
    )
    op.create_index(
        "ix_shops_whatsapp_phone_number_id",
        "shops",
        ["whatsapp_phone_number_id"],
    )

    # Orders: WhatsApp order fields.
    op.add_column("orders", sa.Column("order_number", sa.String(length=32), nullable=True))
    op.create_index("ix_orders_order_number", "orders", ["order_number"])
    op.create_unique_constraint("uq_orders_order_number", "orders", ["order_number"])

    op.add_column(
        "orders", sa.Column("source", sa.String(length=16), nullable=False, server_default="whatsapp")
    )
    op.add_column(
        "orders",
        sa.Column(
            "document_status", sa.String(length=32), nullable=False, server_default="pending_upload"
        ),
    )
    op.add_column(
        "orders", sa.Column("copies", sa.Integer(), nullable=False, server_default="1")
    )
    op.add_column(
        "orders",
        sa.Column("page_selection", sa.String(length=16), nullable=False, server_default="all"),
    )
    op.add_column("orders", sa.Column("page_range", sa.String(length=64), nullable=True))
    op.add_column(
        "orders", sa.Column("color", sa.String(length=16), nullable=False, server_default="bw")
    )
    op.add_column(
        "orders", sa.Column("sides", sa.String(length=16), nullable=False, server_default="single")
    )
    op.add_column(
        "orders", sa.Column("paper_size", sa.String(length=8), nullable=False, server_default="A4")
    )
    op.add_column(
        "orders",
        sa.Column("orientation", sa.String(length=16), nullable=False, server_default="portrait"),
    )
    op.add_column(
        "orders", sa.Column("binding", sa.String(length=16), nullable=False, server_default="none")
    )
    op.add_column(
        "orders", sa.Column("finishing", sa.String(length=16), nullable=False, server_default="none")
    )
    op.add_column(
        "orders", sa.Column("urgency", sa.String(length=16), nullable=False, server_default="normal")
    )
    op.add_column(
        "orders",
        sa.Column("payment_status", sa.String(length=16), nullable=False, server_default="unpaid"),
    )
    op.add_column("orders", sa.Column("whatsapp_message_id", sa.String(length=64), nullable=True))
    op.create_index("ix_orders_whatsapp_message_id", "orders", ["whatsapp_message_id"])
    op.add_column("orders", sa.Column("flow_id", sa.String(length=64), nullable=True))

    # Webhook idempotency table.
    op.create_table(
        "webhook_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.String(length=128), nullable=False),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="received"),
        sa.Column("payload", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_webhook_events_event_id", "webhook_events", ["event_id"])
    op.create_unique_constraint("uq_webhook_events_event_id", "webhook_events", ["event_id"])


def downgrade() -> None:
    op.drop_table("webhook_events")

    op.drop_column("orders", "flow_id")
    op.drop_index("ix_orders_whatsapp_message_id", table_name="orders")
    op.drop_column("orders", "whatsapp_message_id")
    op.drop_column("orders", "payment_status")
    op.drop_column("orders", "urgency")
    op.drop_column("orders", "finishing")
    op.drop_column("orders", "binding")
    op.drop_column("orders", "orientation")
    op.drop_column("orders", "paper_size")
    op.drop_column("orders", "sides")
    op.drop_column("orders", "color")
    op.drop_column("orders", "page_range")
    op.drop_column("orders", "page_selection")
    op.drop_column("orders", "copies")
    op.drop_column("orders", "document_status")
    op.drop_column("orders", "source")
    op.drop_constraint("uq_orders_order_number", "orders", type_="unique")
    op.drop_index("ix_orders_order_number", table_name="orders")
    op.drop_column("orders", "order_number")

    op.drop_index("ix_shops_whatsapp_phone_number_id", table_name="shops")
    op.drop_column("shops", "whatsapp_phone_number_id")