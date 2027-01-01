"""whose order it is, and a minimum order for gifts"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

CURRENT = "NULLIF(current_setting('app.restaurant_id', true), '')::uuid"


def upgrade() -> None:
    op.add_column(
        "customer_order",
        sa.Column("visitor_id", sa.Uuid, sa.ForeignKey("visitor.id", ondelete="SET NULL")),
    )
    op.create_index("ix_customer_order_visitor_id", "customer_order", ["visitor_id"])
    op.add_column(
        "offer", sa.Column("min_order_paise", sa.Integer, nullable=False, server_default="0")
    )
    # Keep earlier visits: where only one phone visited a sitting, its orders were that phone's.
    op.execute(
        "UPDATE customer_order o SET visitor_id = v.visitor_id FROM visit v "
        "WHERE v.session_id = o.session_id AND NOT EXISTS (SELECT 1 FROM visit x "
        "WHERE x.session_id = v.session_id AND x.visitor_id <> v.visitor_id)"
    )
    op.drop_table("visit")


def downgrade() -> None:
    op.create_table(
        "visit",
        sa.Column("id", sa.Uuid, primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "restaurant_id", sa.Uuid, sa.ForeignKey("restaurant.id"), nullable=False, index=True
        ),
        sa.Column(
            "visitor_id",
            sa.Uuid,
            sa.ForeignKey("visitor.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "session_id", sa.Uuid, sa.ForeignKey("table_session.id"), nullable=False, index=True
        ),
        sa.UniqueConstraint("visitor_id", "session_id", name="uq_visit_visitor_id"),
    )
    op.execute("ALTER TABLE visit ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON visit "
        f"USING (restaurant_id = {CURRENT}) WITH CHECK (restaurant_id = {CURRENT})"
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON visit TO khaatirly_app")
    op.drop_column("offer", "min_order_paise")
    op.drop_column("customer_order", "visitor_id")
