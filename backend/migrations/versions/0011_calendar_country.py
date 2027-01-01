"""which country's festivals the calendar shows"""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "restaurant", sa.Column("country", sa.String(), server_default="india", nullable=False)
    )


def downgrade() -> None:
    op.drop_column("restaurant", "country")
