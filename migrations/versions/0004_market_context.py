"""Phase 2: Layer 0 market context.

Revision ID: 0004
Revises: 0003
Create Date: 2026-10-31
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "market_context_daily",
        sa.Column("date", sa.Date(), primary_key=True),
        sa.Column("data_through", sa.Date()),
        sa.Column("trend_state", sa.String(8), nullable=False),
        sa.Column("last_swing_highs", postgresql.JSONB(), nullable=False),
        sa.Column("last_swing_lows", postgresql.JSONB(), nullable=False),
        *(
            sa.Column(name, sa.Float())
            for name in ("nifty_prev_close", "expected_move", "vix", "vix_pct")
        ),
        sa.Column("vix_state", sa.String(8)),
        sa.Column("day_bias", sa.String(8)),
        sa.Column("move_0945", sa.Float()),
        sa.Column("spot_0945", sa.Float()),
        sa.Column("computed_at", TS, nullable=False),
        sa.Column("bias_at", TS),
        sa.CheckConstraint("trend_state IN ('up', 'down', 'mixed')", name="ck_context_trend"),
        sa.CheckConstraint(
            "day_bias IS NULL OR day_bias IN ('up', 'down', 'neutral')", name="ck_context_bias"
        ),
    )


def downgrade() -> None:
    op.drop_table("market_context_daily")
