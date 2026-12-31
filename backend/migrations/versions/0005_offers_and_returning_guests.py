"""owner's offers and gifts, and remembering returning guests"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

CURRENT = "NULLIF(current_setting('app.restaurant_id', true), '')::uuid"


def _common():
    return [
        sa.Column("id", sa.Uuid, primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "restaurant_id", sa.Uuid, sa.ForeignKey("restaurant.id"), nullable=False, index=True
        ),
    ]


def _link(name: str, target: str, cascade: bool = True):
    return sa.Column(
        name,
        sa.Uuid,
        sa.ForeignKey(f"{target}.id", ondelete="CASCADE" if cascade else None),
        nullable=False,
        index=True,
    )


def upgrade() -> None:
    op.create_table(
        "offer",
        *_common(),
        sa.Column("title", sa.String, nullable=False),
        sa.Column("details", sa.String, nullable=False, server_default=""),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("from_visit", sa.Integer, nullable=False, server_default="1"),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.CheckConstraint("kind IN ('offer','gift')", name="kind"),
        sa.CheckConstraint("from_visit BETWEEN 1 AND 100", name="from_visit"),
    )
    # A phone, not a person: only a hash of a random key the phone made up.
    op.create_table(
        "visitor",
        *_common(),
        sa.Column("digest", sa.String, nullable=False),
        sa.UniqueConstraint("digest", name="uq_visitor_digest"),
    )
    op.create_table(
        "visit",
        *_common(),
        _link("visitor_id", "visitor"),
        _link("session_id", "table_session", cascade=False),
        sa.UniqueConstraint("visitor_id", "session_id", name="uq_visit_visitor_id"),
    )
    op.create_table(
        "gift_claim",
        *_common(),
        _link("offer_id", "offer"),
        _link("visitor_id", "visitor"),
        _link("session_id", "table_session", cascade=False),
        sa.Column("given", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("offer_id", "visitor_id", name="uq_gift_claim_offer_id"),
    )
    for table in ("offer", "visitor", "visit", "gift_claim"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {table} "
            f"USING (restaurant_id = {CURRENT}) WITH CHECK (restaurant_id = {CURRENT})"
        )
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO khaatirly_app")


def downgrade() -> None:
    for table in ("gift_claim", "visit", "visitor", "offer"):
        op.drop_table(table)
