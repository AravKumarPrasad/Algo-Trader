"""Phase 3: setups (every evaluated setup) and backtest runs.

Revision ID: 0005
Revises: 0004
Create Date: 2026-10-31
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "setups",
        sa.Column("setup_id", sa.String(96), primary_key=True),
        sa.Column("run_id", sa.String(64), primary_key=True),
        sa.Column("ts", TS, nullable=False),
        sa.Column("module", sa.String(4), nullable=False),
        sa.Column("setup", sa.String(16), nullable=False),
        sa.Column("direction", sa.String(8), nullable=False),
        sa.Column("underlying_key", sa.String(64), nullable=False),
        sa.Column("trigger_price", sa.Float(), nullable=False),
        sa.Column("facts_json", postgresql.JSONB(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("max_score", sa.Integer(), nullable=False),
        sa.Column("breakdown_json", postgresql.JSONB(), nullable=False),
        sa.Column("grade", sa.String(4), nullable=False),
        sa.Column("risk_decision", sa.String(8)),
        sa.Column("reject_reason", sa.Text()),
        sa.Column("strategy_version", sa.String(32), nullable=False),
        sa.Column("config_hash", sa.String(32), nullable=False),
        sa.Column("mode", sa.String(16), nullable=False),
    )
    op.create_index("ix_setups_ts", "setups", ["ts"])
    op.create_index("ix_setups_module_grade", "setups", ["module", "grade"])
    op.create_table(
        "backtest_runs",
        sa.Column("run_id", sa.String(64), primary_key=True),
        sa.Column("module", sa.String(4), nullable=False),
        sa.Column("config_hash", sa.String(32), nullable=False),
        sa.Column("date_from", sa.Date(), nullable=False),
        sa.Column("date_to", sa.Date(), nullable=False),
        sa.Column("params_json", postgresql.JSONB(), nullable=False),
        sa.Column("metrics_json", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("backtest_runs")
    op.drop_index("ix_setups_module_grade", table_name="setups")
    op.drop_index("ix_setups_ts", table_name="setups")
    op.drop_table("setups")
