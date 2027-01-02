"""kitchen stations, and who did each step

Revision ID: 0013
Revises: 0012
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("category", sa.Column("station", sa.String(), server_default="", nullable=False))
    op.add_column(
        "order_item", sa.Column("ready", sa.Boolean(), server_default="false", nullable=False)
    )
    op.add_column(
        "customer_order",
        sa.Column("steps", postgresql.JSONB(), server_default="[]", nullable=False),
    )
    op.add_column("service_request", sa.Column("done_by", sa.String(), nullable=True))
    op.add_column(
        "service_request", sa.Column("done_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("service_request", "done_at")
    op.drop_column("service_request", "done_by")
    op.drop_column("customer_order", "steps")
    op.drop_column("order_item", "ready")
    op.drop_column("category", "station")
