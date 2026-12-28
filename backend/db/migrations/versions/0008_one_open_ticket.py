"""one open ticket for each conversation, even when two messages arrive at once

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-28 20:30:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Keep the oldest of any doubles already there; nothing is deleted.
    op.execute(
        """
        UPDATE tickets SET status = 'closed' WHERE status = 'open' AND id NOT IN (
            SELECT DISTINCT ON (conversation_id) id FROM tickets
            WHERE status = 'open' ORDER BY conversation_id, created_at, id
        )
        """
    )
    op.create_index(
        "ix_tickets_one_open",
        "tickets",
        ["conversation_id"],
        unique=True,
        postgresql_where=sa.text("status = 'open'"),
    )


def downgrade() -> None:
    op.drop_index("ix_tickets_one_open", table_name="tickets")
