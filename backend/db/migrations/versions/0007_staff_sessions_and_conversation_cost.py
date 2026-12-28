"""dashboard: staff sessions, and the conversation each model call was made for

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-28 19:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "staff_sessions",
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("staff_user_id", sa.Uuid(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["staff_user_id"], ["staff_users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("token_hash"),
    )
    op.create_index("ix_staff_sessions_tenant_id", "staff_sessions", ["tenant_id"])
    op.create_index("ix_staff_sessions_staff_user_id", "staff_sessions", ["staff_user_id"])
    op.add_column("llm_calls", sa.Column("conversation_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "llm_calls_conversation_id_fkey",
        "llm_calls",
        "conversations",
        ["conversation_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_llm_calls_conversation_id", "llm_calls", ["conversation_id"])


def downgrade() -> None:
    op.drop_index("ix_llm_calls_conversation_id", table_name="llm_calls")
    op.drop_constraint("llm_calls_conversation_id_fkey", "llm_calls", type_="foreignkey")
    op.drop_column("llm_calls", "conversation_id")
    op.drop_table("staff_sessions")
