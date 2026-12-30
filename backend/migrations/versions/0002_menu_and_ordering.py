"""menu, table sessions, orders and sign-in"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

CURRENT = "NULLIF(current_setting('app.restaurant_id', true), '')::uuid"
TABLES = ("category", "menu_item", "table_session", "customer_order", "order_item", "refresh_token")


def _identity() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Uuid, primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    ]


def _ref(name: str, target: str, index: bool = True, ondelete: str | None = None) -> sa.Column:
    return sa.Column(
        name,
        sa.Uuid,
        sa.ForeignKey(f"{target}.id", ondelete=ondelete),
        nullable=False,
        index=index,
    )


def _text(name: str, default: str | None = None, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.String, nullable=nullable, server_default=default)


def _number(name: str, default: str | None = None) -> sa.Column:
    return sa.Column(name, sa.Integer, nullable=False, server_default=default)


def upgrade() -> None:
    op.create_table(
        "category",
        *_identity(),
        _ref("restaurant_id", "restaurant"),
        _text("name"),
        _number("position", "0"),
    )
    op.create_table(
        "menu_item",
        *_identity(),
        _ref("restaurant_id", "restaurant"),
        _ref("category_id", "category"),
        _text("name"),
        _text("description", ""),
        _number("price_paise"),
        _text("diet", "veg"),
        sa.Column("allergens", postgresql.ARRAY(sa.String), nullable=False, server_default="{}"),
        sa.Column("options", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("sold_out", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("archived", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.CheckConstraint("price_paise >= 0", name="price"),
        sa.CheckConstraint("diet IN ('veg','nonveg','egg','jain')", name="diet"),
    )
    op.create_table(
        "table_session",
        *_identity(),
        _ref("restaurant_id", "restaurant"),
        _ref("table_id", "dining_table"),
        _text("pin"),
        _number("failed_pins", "0"),
        _text("status", "open"),
        sa.CheckConstraint("status IN ('open','billed','closed')", name="status"),
    )
    op.create_index(
        "uq_table_session_one_open",
        "table_session",
        ["table_id"],
        unique=True,
        postgresql_where=sa.text("status <> 'closed'"),
    )
    op.create_table(
        "customer_order",
        *_identity(),
        _ref("restaurant_id", "restaurant"),
        _ref("session_id", "table_session"),
        _text("status", "placed"),
        _text("idempotency_key"),
        _text("cancel_reason", nullable=True),
        sa.UniqueConstraint("session_id", "idempotency_key"),
        sa.CheckConstraint(
            "status IN ('placed','accepted','cooking','ready','served','cancelled')", name="status"
        ),
    )
    op.create_table(
        "order_item",
        *_identity(),
        _ref("restaurant_id", "restaurant"),
        _ref("order_id", "customer_order"),
        _ref("menu_item_id", "menu_item", index=False),
        _number("position"),
        _text("name_snapshot"),
        _number("price_snapshot"),
        sa.Column("options_snapshot", postgresql.JSONB, nullable=False, server_default="[]"),
        _number("qty"),
        _text("note", ""),
        sa.CheckConstraint("qty > 0", name="qty"),
    )
    op.create_table(
        "refresh_token",
        *_identity(),
        _ref("restaurant_id", "restaurant"),
        _ref("staff_id", "staff", ondelete="CASCADE"),
        sa.Column("digest", sa.String, nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "uq_staff_owner_login",
        "staff",
        ["login"],
        unique=True,
        postgresql_where=sa.text("role = 'owner'"),
    )

    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {table} "
            f"USING (restaurant_id = {CURRENT}) WITH CHECK (restaurant_id = {CURRENT})"
        )
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO khaatirly_app")

    # Before a restaurant is selected, these answer only "which restaurant is this?".
    for name, query in (
        ("restaurant_for_slug", "SELECT id FROM restaurant WHERE slug = $1 AND status = 'active'"),
        (
            "restaurant_for_owner",
            "SELECT restaurant_id FROM staff WHERE login = $1 AND role = 'owner'",
        ),
        ("restaurant_for_qr", "SELECT restaurant_id FROM dining_table WHERE qr_token = $1"),
    ):
        op.execute(
            f"CREATE FUNCTION {name}(text) RETURNS uuid LANGUAGE sql STABLE SECURITY DEFINER "
            f"SET search_path = public, pg_temp AS $f$ {query} $f$"
        )
        op.execute(f"REVOKE ALL ON FUNCTION {name}(text) FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {name}(text) TO khaatirly_app")


def downgrade() -> None:
    for name in ("restaurant_for_slug", "restaurant_for_owner", "restaurant_for_qr"):
        op.execute(f"DROP FUNCTION {name}(text)")
    op.drop_index("uq_staff_owner_login", table_name="staff")
    for table in reversed(TABLES):
        op.drop_table(table)
