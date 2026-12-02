"""add shared session access

Revision ID: 8a3cb5dd175b
Revises: 06029434e21e
Create Date: 2026-12-01 22:41:37.633589
"""
from alembic import op
import sqlalchemy as sa


revision = '8a3cb5dd175b'
down_revision = '06029434e21e'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("debug_sessions") as batch_op:
        batch_op.add_column(sa.Column("organization_id", sa.String(length=36), nullable=True))
        batch_op.create_index("ix_debug_sessions_organization_id", ["organization_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_debug_sessions_organization_id_organizations",
            "organizations",
            ["organization_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("debug_sessions") as batch_op:
        batch_op.drop_constraint("fk_debug_sessions_organization_id_organizations", type_="foreignkey")
        batch_op.drop_index("ix_debug_sessions_organization_id")
        batch_op.drop_column("organization_id")
