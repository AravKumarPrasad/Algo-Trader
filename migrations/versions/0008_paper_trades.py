"""Phase 7: finished paper trades.

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "paper_trades",
        sa.Column("setup_id", sa.String(96), primary_key=True),
        sa.Column("alert_id", sa.String(32)),
        sa.Column("module", sa.String(4), nullable=False),
        sa.Column("setup", sa.String(16), nullable=False),
        sa.Column("direction", sa.String(8), nullable=False),
        sa.Column("instrument_key", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("entry_ts", TS),
        sa.Column("exit_ts", TS),
        sa.Column("entry", sa.Float()),
        sa.Column("exit_price", sa.Float()),
        sa.Column("exit_reason", sa.String(16)),
        sa.Column("qty", sa.Integer()),
        *(
            sa.Column(n, sa.Numeric(14, 2))
            for n in ("risk_amount", "gross_pnl", "costs", "net_pnl")
        ),
        *(sa.Column(n, sa.Float()) for n in ("r_multiple", "mfe_r", "mae_r")),
        sa.Column("exits_json", postgresql.JSONB(), nullable=False),
        sa.Column("closed_at", TS, nullable=False),
    )
    op.create_index("ix_paper_trades_exit_ts", "paper_trades", ["exit_ts"])


def downgrade() -> None:
    op.drop_index("ix_paper_trades_exit_ts", table_name="paper_trades")
    op.drop_table("paper_trades")
