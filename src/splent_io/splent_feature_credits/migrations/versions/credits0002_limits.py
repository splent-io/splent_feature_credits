"""credits: each period has its limits

Revision ID: credits0002
Revises: credits0001
"""

import sqlalchemy as sa
from alembic import op

revision = "credits0002"
down_revision = "credits0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "credit_limit",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("period_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=64), nullable=False),
        sa.Column("amount", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("period_id", "kind"),
    )


def downgrade():
    op.drop_table("credit_limit")
