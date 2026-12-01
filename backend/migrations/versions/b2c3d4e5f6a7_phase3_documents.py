"""phase3 documents: order_files PDF processing fields

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-12-01

Adds only Phase 3 columns to ``order_files``. Existing rows are preserved.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b2c3d4e5f6a7"
down_revision: str | None = "a1b2c3d4e5f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("order_files", sa.Column("original_filename", sa.String(length=512), nullable=True))
    op.add_column("order_files", sa.Column("storage_path", sa.String(length=1024), nullable=True))
    op.add_column("order_files", sa.Column("mime_type", sa.String(length=64), nullable=True))
    op.add_column("order_files", sa.Column("total_pages", sa.Integer(), nullable=True))
    op.add_column(
        "order_files",
        sa.Column("document_status", sa.String(length=32), nullable=False, server_default="pending"),
    )
    op.add_column("order_files", sa.Column("uploaded_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column("order_files", "uploaded_at")
    op.drop_column("order_files", "document_status")
    op.drop_column("order_files", "total_pages")
    op.drop_column("order_files", "mime_type")
    op.drop_column("order_files", "storage_path")
    op.drop_column("order_files", "original_filename")