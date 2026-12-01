"""Dashboard auth: add hashed_password to shops table.

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2024-01-01 00:00:00.000000

This migration adds:
  - shops.hashed_password  (nullable VARCHAR 255)
    Stores bcrypt-hashed passwords for dashboard login.
    Nullable so existing shop rows remain valid until a password is set
    via /api/auth/setup or a manual admin script.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "c3d4e5f6a7b8"
down_revision = "b2c3d4e5f6a7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "shops",
        sa.Column("hashed_password", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("shops", "hashed_password")
