"""add user management fields

Revision ID: 0003_user_management_fields
Revises: 0002_refresh_tokens
Create Date: 2026-07-01 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0003_user_management_fields"
down_revision = "0002_refresh_tokens"
branch_labels = None
depends_on = None


account_status = sa.Enum("active", "deactivated", "suspended", "deleted", name="account_status")


def upgrade() -> None:
    bind = op.get_bind()
    account_status.create(bind, checkfirst=True)

    op.add_column("users", sa.Column("preferred_language", sa.String(length=32), nullable=True, server_default=sa.text("'en'")))
    op.add_column(
        "users",
        sa.Column(
            "account_status",
            account_status,
            nullable=False,
            server_default=sa.text("'active'"),
        ),
    )
    op.add_column("users", sa.Column("last_login", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_users_account_status", "users", ["account_status"])
    op.create_index("ix_users_deleted_at", "users", ["deleted_at"])
    op.create_index("ix_users_account_status_role", "users", ["account_status", "role"])


def downgrade() -> None:
    op.drop_index("ix_users_account_status_role", table_name="users")
    op.drop_index("ix_users_deleted_at", table_name="users")
    op.drop_index("ix_users_account_status", table_name="users")
    op.drop_column("users", "deleted_at")
    op.drop_column("users", "last_login")
    op.drop_column("users", "account_status")
    op.drop_column("users", "preferred_language")
    bind = op.get_bind()
    account_status.drop(bind, checkfirst=True)
