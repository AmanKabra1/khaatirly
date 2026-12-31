"""a fixed PIN per table, and giving work to waiters"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("dining_table", sa.Column("pin", sa.String))
    op.execute(
        "UPDATE dining_table SET pin = lpad(((('x' || substr(md5(gen_random_uuid()::text), 1, 7))"
        "::bit(28)::int) % 10000)::text, 4, '0')"
    )
    op.alter_column("dining_table", "pin", nullable=False)
    op.add_column(
        "restaurant",
        sa.Column("self_start", sa.Boolean, nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "restaurant",
        sa.Column("orders_per_waiter", sa.Integer, nullable=False, server_default="3"),
    )
    op.create_check_constraint(
        "orders_per_waiter", "restaurant", "orders_per_waiter BETWEEN 1 AND 20"
    )
    for table in ("customer_order", "service_request"):
        op.add_column(
            table,
            sa.Column("waiter_id", sa.Uuid, sa.ForeignKey("staff.id", ondelete="SET NULL")),
        )
        op.create_index(f"ix_{table}_waiter_id", table, ["waiter_id"])


def downgrade() -> None:
    for table in ("customer_order", "service_request"):
        op.drop_column(table, "waiter_id")
    op.drop_column("restaurant", "orders_per_waiter")
    op.drop_column("restaurant", "self_start")
    op.drop_column("dining_table", "pin")
