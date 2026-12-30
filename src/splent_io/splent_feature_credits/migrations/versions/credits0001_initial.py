"""credits: what things are worth and what was given

Revision ID: credits0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "credits0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "credit",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("once", sa.String(length=64), nullable=True),
        sa.Column("period_id", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("target_type", "target_id"),
    )
    op.create_index("ix_credit_target_id", "credit", ["target_id"])
    op.create_index("ix_credit_period_id", "credit", ["period_id"])
    op.create_table(
        "credit_grant",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("amount", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("period_id", sa.Integer(), nullable=True),
        sa.Column("given_by_id", sa.Integer(), nullable=False),
        sa.Column("given_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_credit_grant_period_id", "credit_grant", ["period_id"])
    op.create_index("ix_credit_grant_given_by_id", "credit_grant", ["given_by_id"])
    op.create_table(
        "credit_grant_person",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("grant_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["grant_id"], ["credit_grant.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("grant_id", "user_id"),
    )
    op.create_index(
        "ix_credit_grant_person_user_id", "credit_grant_person", ["user_id"]
    )


def downgrade():
    op.drop_table("credit_grant_person")
    op.drop_table("credit_grant")
    op.drop_table("credit")
