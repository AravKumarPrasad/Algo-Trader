"""Phase 1b: option chain snapshots (hypertable) and chain metrics.

Revision ID: 0003
Revises: 0002
Create Date: 2026-10-31
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "option_chain_snapshots",
        sa.Column("underlying_key", sa.String(64), primary_key=True),
        sa.Column("expiry", sa.Date(), primary_key=True),
        sa.Column("strike", sa.Numeric(14, 4), primary_key=True),
        sa.Column("option_type", sa.String(2), primary_key=True),
        sa.Column("ts", TS, primary_key=True),
        sa.Column("instrument_key", sa.String(64)),
        sa.Column("spot", sa.Float(), nullable=False),
        *(
            sa.Column(name, sa.Float())
            for name in ("ltp", "bid", "ask", "oi", "prev_oi", "close_price")
        ),
        *(sa.Column(name, sa.BigInteger()) for name in ("bid_qty", "ask_qty", "volume")),
        *(sa.Column(name, sa.Float()) for name in ("iv", "delta", "gamma", "theta", "vega", "pop")),
        sa.CheckConstraint("option_type IN ('CE', 'PE')", name="ck_chain_option_type"),
    )
    # ~120k rows per trading day (2 Nifty expiries + ~15 stock chains, 76 slots): 7-day chunks.
    op.execute(
        "SELECT create_hypertable('option_chain_snapshots', by_range('ts', INTERVAL '7 days'))"
    )
    op.execute(
        "ALTER TABLE option_chain_snapshots SET ("
        "timescaledb.compress, "
        "timescaledb.compress_segmentby = 'underlying_key, expiry', "
        "timescaledb.compress_orderby = 'ts, strike, option_type')"
    )
    op.execute("SELECT add_compression_policy('option_chain_snapshots', INTERVAL '7 days')")

    op.create_table(
        "chain_metrics",
        sa.Column("underlying_key", sa.String(64), primary_key=True),
        sa.Column("expiry", sa.Date(), primary_key=True),
        sa.Column("ts", TS, primary_key=True),
        sa.Column("spot", sa.Float(), nullable=False),
        sa.Column("strikes", sa.Integer(), nullable=False),
        sa.Column("atm_strike", sa.Float(), nullable=False),
        *(
            sa.Column(name, sa.Float())
            for name in (
                "pcr_overall",
                "pcr_near_atm",
                "pcr_change",
                "call_wall",
                "call_wall_low",
                "call_wall_high",
                "put_wall",
                "put_wall_low",
                "put_wall_high",
                "atm_iv",
            )
        ),
        sa.Column("oi_shift", sa.String(8)),
        sa.Column("fetched_at", TS, nullable=False),
    )
    op.create_index("ix_chain_metrics_ts", "chain_metrics", ["ts"])


def downgrade() -> None:
    op.drop_table("chain_metrics")
    op.execute("SELECT remove_compression_policy('option_chain_snapshots', if_exists => true)")
    op.drop_table("option_chain_snapshots")
