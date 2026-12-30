"""Phase 4: risk state per run and day.

Revision ID: 0006
Revises: 0005
Create Date: 2026-10-31
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "risk_state",
        sa.Column("run_id", sa.String(64), primary_key=True),
        sa.Column("date", sa.Date(), primary_key=True),
        sa.Column("week", sa.Date(), nullable=False),
        sa.Column("realised_pnl_day", sa.Numeric(16, 2), nullable=False),
        sa.Column("realised_pnl_week", sa.Numeric(16, 2), nullable=False),
        sa.Column("open_pnl", sa.Numeric(16, 2), nullable=False),
        sa.Column("daily_stop_hit", sa.Boolean(), nullable=False),
        sa.Column("weekly_stop_hit", sa.Boolean(), nullable=False),
        sa.Column("losing_m3_today", sa.Boolean(), nullable=False),
        sa.Column("killed", sa.Boolean(), nullable=False),
        sa.Column("alerts_json", postgresql.JSONB(), nullable=False),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )


def downgrade() -> None:
    op.drop_table("risk_state")
