"""tables can be in a floor or area; the owner can add taxes and charges"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("dining_table", sa.Column("area", sa.String(), server_default="", nullable=False))
    op.add_column(
        "restaurant",
        sa.Column("extra_taxes", postgresql.JSONB(), server_default="[]", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("restaurant", "extra_taxes")
    op.drop_column("dining_table", "area")
