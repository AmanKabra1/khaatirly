"""one waiter per sitting, bills and payment, and the guess-the-dish game"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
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


def _session_column() -> sa.Column:
    return sa.Column(
        "session_id", sa.Uuid, sa.ForeignKey("table_session.id"), nullable=False, index=True
    )


def upgrade() -> None:
    op.add_column(
        "table_session",
        sa.Column("waiter_id", sa.Uuid, sa.ForeignKey("staff.id", ondelete="SET NULL")),
    )
    op.create_index("ix_table_session_waiter_id", "table_session", ["waiter_id"])
    for name, kind, default in (
        ("gst_rate", sa.Integer, "5"),
        ("discount_percent", sa.Integer, "0"),
        ("discount_min_paise", sa.Integer, "0"),
        ("games_on", sa.Boolean, "true"),
    ):
        op.add_column(
            "restaurant", sa.Column(name, kind, nullable=False, server_default=sa.text(default))
        )
    op.create_check_constraint("gst_rate", "restaurant", "gst_rate IN (5, 18)")
    op.create_check_constraint(
        "discount_percent", "restaurant", "discount_percent BETWEEN 0 AND 100"
    )

    _tenant_table(
        "bill",
        _session_column(),
        sa.Column("financial_year", sa.String, nullable=False),
        sa.Column("number", sa.Integer, nullable=False),
        sa.Column("status", sa.String, nullable=False, server_default="unpaid"),
        sa.Column("method", sa.String),
        sa.Column("details", sa.dialects.postgresql.JSONB, nullable=False),
        sa.Column("total_paise", sa.Integer, nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('unpaid','paid','void')", name="status"),
        sa.CheckConstraint("method IN ('upi','cash','card')", name="method"),
        sa.UniqueConstraint("restaurant_id", "financial_year", "number"),
    )
    op.create_index(
        "uq_bill_one_live",
        "bill",
        ["session_id"],
        unique=True,
        postgresql_where=sa.text("status <> 'void'"),
    )
    _tenant_table(
        "game_player",
        _session_column(),
        sa.Column("nickname", sa.String, nullable=False),
        sa.UniqueConstraint("session_id"),
    )
    _tenant_table(
        "game_round",
        sa.Column("item_id", sa.Uuid, sa.ForeignKey("menu_item.id"), nullable=False),
    )
    _tenant_table(
        "game_guess",
        _session_column(),
        sa.Column("round_id", sa.Uuid, sa.ForeignKey("game_round.id"), nullable=False, index=True),
        sa.Column("points", sa.Integer, nullable=False),
        sa.UniqueConstraint("round_id", "session_id"),
    )


def downgrade() -> None:
    for table in ("game_guess", "game_round", "game_player", "bill"):
        op.drop_table(table)
    for column in ("games_on", "discount_min_paise", "discount_percent", "gst_rate"):
        op.drop_column("restaurant", column)
    op.drop_column("table_session", "waiter_id")
