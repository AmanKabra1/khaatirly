"""restaurant, staff and dining table, isolated per restaurant"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# NULL when no restaurant is selected, so no rows match.
CURRENT = "NULLIF(current_setting('app.restaurant_id', true), '')::uuid"


def _identity() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Uuid, primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    ]


def _restaurant_fk() -> sa.Column:
    return sa.Column(
        "restaurant_id", sa.Uuid, sa.ForeignKey("restaurant.id"), nullable=False, index=True
    )


def upgrade() -> None:
    op.create_table(
        "restaurant",
        *_identity(),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("slug", sa.String, nullable=False, unique=True),
        sa.Column("gst_type", sa.String, nullable=False, server_default="unregistered"),
        sa.Column("gstin", sa.String),
        sa.Column("upi_id", sa.String),
        sa.Column("status", sa.String, nullable=False, server_default="active"),
        sa.CheckConstraint("gst_type IN ('regular','composition','unregistered')", name="gst_type"),
    )
    op.create_table(
        "staff",
        *_identity(),
        _restaurant_fk(),
        sa.Column("role", sa.String, nullable=False),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("login", sa.String, nullable=False),
        sa.Column("secret_hash", sa.String, nullable=False),
        sa.Column("availability", sa.String, nullable=False, server_default="off"),
        sa.UniqueConstraint("restaurant_id", "login"),
        sa.CheckConstraint("role IN ('owner','waiter','kitchen')", name="role"),
        sa.CheckConstraint("availability IN ('free','busy','off')", name="availability"),
    )
    op.create_table(
        "dining_table",
        *_identity(),
        _restaurant_fk(),
        sa.Column("label", sa.String, nullable=False),
        sa.Column("qr_token", sa.String, nullable=False, unique=True),
        sa.UniqueConstraint("restaurant_id", "label"),
    )

    # Local password. A deployed database gets its own role and secret.
    op.execute(
        """
        DO $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'khaatirly_app') THEN
            CREATE ROLE khaatirly_app LOGIN PASSWORD 'local_app_pw';
          END IF;
        END $$
        """
    )
    op.execute("GRANT USAGE ON SCHEMA public TO khaatirly_app")
    for table, column in (
        ("restaurant", "id"),
        ("staff", "restaurant_id"),
        ("dining_table", "restaurant_id"),
    ):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {table} "
            f"USING ({column} = {CURRENT}) WITH CHECK ({column} = {CURRENT})"
        )
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO khaatirly_app")


def downgrade() -> None:
    op.drop_table("dining_table")
    op.drop_table("staff")
    op.drop_table("restaurant")
