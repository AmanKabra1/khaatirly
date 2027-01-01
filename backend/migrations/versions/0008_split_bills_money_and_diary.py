"""who paid, expenses and the events calendar"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

CURRENT = "NULLIF(current_setting('app.restaurant_id', true), '')::uuid"


def _tenant_table(name: str, *columns: sa.Column) -> None:
    op.create_table(
        name,
        sa.Column("id", sa.Uuid, primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "restaurant_id", sa.Uuid, sa.ForeignKey("restaurant.id"), nullable=False, index=True
        ),
        *columns,
    )
    op.execute(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON {name} "
        f"USING (restaurant_id = {CURRENT}) WITH CHECK (restaurant_id = {CURRENT})"
    )
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {name} TO khaatirly_app")


def upgrade() -> None:
    op.add_column("customer_order", sa.Column("bill_id", sa.Uuid, sa.ForeignKey("bill.id")))
    op.create_index("ix_customer_order_bill_id", "customer_order", ["bill_id"])
    op.add_column(
        "bill", sa.Column("started_by", sa.String, nullable=False, server_default="Guest")
    )
    op.add_column("bill", sa.Column("received_by", sa.String))
    # Bills issued before this change covered every order of their sitting.
    op.execute(
        "UPDATE customer_order o SET bill_id = b.id FROM bill b "
        "WHERE b.session_id = o.session_id AND b.status <> 'void' AND o.status <> 'cancelled'"
    )
    op.drop_index("uq_bill_one_live", "bill")
    op.create_index(
        "uq_bill_one_unpaid",
        "bill",
        ["session_id"],
        unique=True,
        postgresql_where=sa.text("status = 'unpaid'"),
    )
    _tenant_table(
        "expense",
        sa.Column("day", sa.Date, nullable=False),
        sa.Column("title", sa.String, nullable=False),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("amount_paise", sa.Integer, nullable=False),
        sa.CheckConstraint("amount_paise > 0", name="amount"),
    )
    op.create_index("ix_expense_day", "expense", ["restaurant_id", "day"])
    _tenant_table(
        "diary_event",
        sa.Column("day", sa.Date, nullable=False),
        sa.Column("title", sa.String, nullable=False),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("full_day", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("guests", sa.Integer),
        sa.Column("staff_note", sa.String, nullable=False, server_default=""),
        sa.Column("food_note", sa.String, nullable=False, server_default=""),
    )
    op.create_index("ix_diary_event_day", "diary_event", ["restaurant_id", "day"])


def downgrade() -> None:
    op.drop_table("diary_event")
    op.drop_table("expense")
    op.drop_index("uq_bill_one_unpaid", "bill")
    op.create_index(
        "uq_bill_one_live",
        "bill",
        ["session_id"],
        unique=True,
        postgresql_where=sa.text("status <> 'void'"),
    )
    for column in ("received_by", "started_by"):
        op.drop_column("bill", column)
    op.drop_column("customer_order", "bill_id")
