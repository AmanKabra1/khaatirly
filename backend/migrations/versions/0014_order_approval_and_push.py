"""owner approval of orders, and phone notifications

Revision ID: 0014
Revises: 0013
"""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

CURRENT = "NULLIF(current_setting('app.restaurant_id', true), '')::uuid"


STATUSES = "'placed','accepted','cooking','ready','served','cancelled'"


def _allow_statuses(values: str) -> None:
    op.drop_constraint("ck_customer_order_status", "customer_order")
    op.create_check_constraint(
        op.f("ck_customer_order_status"), "customer_order", f"status IN ({values})"
    )


def upgrade() -> None:
    _allow_statuses(f"'pending',{STATUSES}")
    op.add_column(
        "restaurant",
        sa.Column("approve_orders", sa.Boolean(), server_default="true", nullable=False),
    )
    op.create_table(
        "push_subscription",
        sa.Column("id", sa.Uuid, primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "restaurant_id", sa.Uuid, sa.ForeignKey("restaurant.id"), nullable=False, index=True
        ),
        sa.Column(
            "staff_id",
            sa.Uuid,
            sa.ForeignKey("staff.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("endpoint", sa.String(), nullable=False),
        sa.Column("p256dh", sa.String(), nullable=False),
        sa.Column("auth", sa.String(), nullable=False),
        sa.UniqueConstraint("restaurant_id", "endpoint", name="uq_push_subscription_restaurant_id"),
    )
    op.execute("ALTER TABLE push_subscription ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON push_subscription "
        f"USING (restaurant_id = {CURRENT}) WITH CHECK (restaurant_id = {CURRENT})"
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON push_subscription TO khaatirly_app")


def downgrade() -> None:
    # The old rule has no "waiting for approval", so those orders go to the kitchen.
    op.execute("UPDATE customer_order SET status = 'placed' WHERE status = 'pending'")
    _allow_statuses(STATUSES)
    op.drop_table("push_subscription")
    op.drop_column("restaurant", "approve_orders")
