"""phase0 base tables: create all Phase 1 core tables

Revision ID: 000000000000
Revises:
Create Date: 2026-12-02

Creates the Phase 1 schema from scratch:
  shops, customers, orders, order_files, order_items,
  payments, price_rules, print_jobs, printers

Safe to run on an empty database. Does NOT touch existing tables
if the database already has them (the migration chain will only
run this if no prior revision exists).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "000000000000"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ── shops ──────────────────────────────────────────────────────────────
    op.create_table(
        "shops",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(32), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("address", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    # ── customers ──────────────────────────────────────────────────────────
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("shop_id", sa.Integer(),
                  sa.ForeignKey("shops.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(32), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_customers_shop_id", "customers", ["shop_id"])

    # ── orders ─────────────────────────────────────────────────────────────
    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("shop_id", sa.Integer(),
                  sa.ForeignKey("shops.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("customer_id", sa.Integer(),
                  sa.ForeignKey("customers.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("total_amount", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_orders_shop_id",     "orders", ["shop_id"])
    op.create_index("ix_orders_customer_id", "orders", ["customer_id"])

    # ── order_files ────────────────────────────────────────────────────────
    op.create_table(
        "order_files",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(),
                  sa.ForeignKey("orders.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("filename",  sa.String(512), nullable=False),
        sa.Column("file_path", sa.String(1024), nullable=True),
        sa.Column("file_type", sa.String(32),   nullable=True),
        sa.Column("file_size", sa.Integer(),     nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_order_files_order_id", "order_files", ["order_id"])

    # ── order_items ────────────────────────────────────────────────────────
    op.create_table(
        "order_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(),
                  sa.ForeignKey("orders.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("name",       sa.String(255), nullable=False),
        sa.Column("quantity",   sa.Integer(),   nullable=False, server_default="1"),
        sa.Column("unit_price", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])

    # ── payments ───────────────────────────────────────────────────────────
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(),
                  sa.ForeignKey("orders.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("method", sa.String(32), nullable=False, server_default="cash"),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_payments_order_id", "payments", ["order_id"])

    # ── price_rules ────────────────────────────────────────────────────────
    op.create_table(
        "price_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("shop_id", sa.Integer(),
                  sa.ForeignKey("shops.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("name",       sa.String(255), nullable=False),
        sa.Column("paper_size", sa.String(32),  nullable=True),
        sa.Column("print_type", sa.String(32),  nullable=True),
        sa.Column("color",      sa.String(32),  nullable=True),
        sa.Column("price",      sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_price_rules_shop_id", "price_rules", ["shop_id"])

    # ── printers ───────────────────────────────────────────────────────────
    op.create_table(
        "printers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("shop_id", sa.Integer(),
                  sa.ForeignKey("shops.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("name",        sa.String(255), nullable=False),
        sa.Column("printer_key", sa.String(255), nullable=True),
        sa.Column("status",      sa.String(32),  nullable=False, server_default="offline"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_printers_shop_id", "printers", ["shop_id"])

    # ── print_jobs ─────────────────────────────────────────────────────────
    op.create_table(
        "print_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(),
                  sa.ForeignKey("orders.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("printer_id", sa.Integer(),
                  sa.ForeignKey("printers.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("status",  sa.String(32), nullable=False, server_default="queued"),
        sa.Column("payload", sa.Text(),     nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_print_jobs_order_id",   "print_jobs", ["order_id"])
    op.create_index("ix_print_jobs_printer_id", "print_jobs", ["printer_id"])


def downgrade() -> None:
    op.drop_table("print_jobs")
    op.drop_table("printers")
    op.drop_table("price_rules")
    op.drop_table("payments")
    op.drop_table("order_items")
    op.drop_table("order_files")
    op.drop_table("orders")
    op.drop_table("customers")
    op.drop_table("shops")
