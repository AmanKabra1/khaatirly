"""guests can call for service; restaurants can share their Wi-Fi"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

CURRENT = "NULLIF(current_setting('app.restaurant_id', true), '')::uuid"


def upgrade() -> None:
    op.add_column("restaurant", sa.Column("wifi_name", sa.String))
    op.add_column("restaurant", sa.Column("wifi_password", sa.String))
    op.create_table(
        "service_request",
        sa.Column("id", sa.Uuid, primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "restaurant_id",
            sa.Uuid,
            sa.ForeignKey("restaurant.id"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "session_id",
            sa.Uuid,
            sa.ForeignKey("table_session.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("status", sa.String, nullable=False, server_default="open"),
        sa.CheckConstraint(
            "kind IN ('waiter','water','bill','cutlery','clean','help')", name="kind"
        ),
        sa.CheckConstraint("status IN ('open','done')", name="status"),
    )
    # Tapping twice must not ring twice.
    op.create_index(
        "uq_service_request_one_open",
        "service_request",
        ["session_id", "kind"],
        unique=True,
        postgresql_where=sa.text("status = 'open'"),
    )
    op.execute("ALTER TABLE service_request ENABLE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY tenant_isolation ON service_request "
        f"USING (restaurant_id = {CURRENT}) WITH CHECK (restaurant_id = {CURRENT})"
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON service_request TO khaatirly_app")


def downgrade() -> None:
    op.drop_table("service_request")
    op.drop_column("restaurant", "wifi_password")
    op.drop_column("restaurant", "wifi_name")
