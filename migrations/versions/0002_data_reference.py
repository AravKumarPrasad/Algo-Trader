"""Phase 1a: reference data, candles hypertable, backfill progress, system events.

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-31
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "instruments",
        sa.Column("instrument_key", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(64), nullable=False),
        sa.Column("name", sa.Text()),
        sa.Column("exchange", sa.String(16), nullable=False),
        sa.Column("segment", sa.String(16), nullable=False),
        sa.Column("instrument_type", sa.String(16), nullable=False),
        sa.Column("isin", sa.String(16)),
        sa.Column("underlying_key", sa.String(64)),
        sa.Column("underlying_symbol", sa.String(64)),
        sa.Column("underlying_type", sa.String(16)),
        sa.Column("lot_size", sa.Integer()),
        sa.Column("tick_size", sa.Numeric(12, 4)),
        sa.Column("strike", sa.Numeric(14, 4)),
        sa.Column("option_type", sa.String(2)),
        sa.Column("expiry", TS),
        sa.Column("weekly", sa.Boolean()),
        sa.Column("first_seen", sa.Date(), nullable=False),
        sa.Column("last_seen", sa.Date(), nullable=False),
        sa.Column("updated_at", TS, server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_instruments_underlying", "instruments", ["underlying_key", "instrument_type", "expiry"]
    )
    op.create_index("ix_instruments_segment_type", "instruments", ["segment", "instrument_type"])

    op.create_table(
        "fno_universe_daily",
        sa.Column("date", sa.Date(), primary_key=True),
        sa.Column("instrument_key", sa.String(64), primary_key=True),
        sa.Column("symbol", sa.String(64), nullable=False),
        sa.Column("lot_size", sa.Integer()),
        sa.Column("close", sa.Float()),
        sa.Column("turnover_20d", sa.Numeric(14, 2)),
        sa.Column("atr_pct", sa.Numeric(8, 3)),
        sa.Column("in_ban", sa.Boolean()),
        sa.Column("eligible", sa.Boolean(), nullable=False),
    )

    op.create_table(
        "ban_list_daily",
        sa.Column("date", sa.Date(), primary_key=True),
        sa.Column("symbol", sa.String(64), primary_key=True),
    )

    op.create_table(
        "sectors",
        sa.Column("instrument_key", sa.String(64), primary_key=True),
        sa.Column("valid_from", sa.Date(), primary_key=True),
        sa.Column("symbol", sa.String(64), nullable=False),
        sa.Column("sector", sa.String(64), nullable=False),
        sa.Column("sector_index_key", sa.String(64)),
    )

    op.create_table(
        "corporate_events",
        sa.Column("symbol", sa.String(64), primary_key=True),
        sa.Column("event_date", sa.Date(), primary_key=True),
        sa.Column("event_type", sa.String(32), primary_key=True),
        sa.Column("instrument_key", sa.String(64)),
        sa.Column("purpose", sa.Text()),
        sa.Column("description", sa.Text()),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("fetched_at", TS, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("event_type IN ('results', 'board_meeting')", name="ck_event_type"),
    )
    op.create_index(
        "ix_corporate_events_key_date", "corporate_events", ["instrument_key", "event_date"]
    )

    op.create_table(
        "candles",
        sa.Column("instrument_key", sa.String(64), primary_key=True),
        sa.Column("timeframe", sa.String(4), primary_key=True),
        sa.Column("ts", TS, primary_key=True),
        sa.Column("open", sa.Float(), nullable=False),
        sa.Column("high", sa.Float(), nullable=False),
        sa.Column("low", sa.Float(), nullable=False),
        sa.Column("close", sa.Float(), nullable=False),
        sa.Column("volume", sa.BigInteger(), nullable=False),
        sa.Column("oi", sa.BigInteger()),
        sa.Column("source", sa.String(32), nullable=False),
        sa.CheckConstraint("timeframe IN ('1m', '5m', '15m', '1d')", name="ck_candles_timeframe"),
    )
    # 30-day chunks: ~1.8M 1-minute rows per chunk for ~220 instruments; daily history from
    # 2000 stays at a few hundred small chunks.
    op.execute("SELECT create_hypertable('candles', by_range('ts', INTERVAL '30 days'))")
    op.execute(
        "ALTER TABLE candles SET ("
        "timescaledb.compress, "
        "timescaledb.compress_segmentby = 'instrument_key, timeframe', "
        "timescaledb.compress_orderby = 'ts')"
    )
    op.execute("SELECT add_compression_policy('candles', INTERVAL '30 days')")

    op.create_table(
        "backfill_progress",
        sa.Column("instrument_key", sa.String(64), primary_key=True),
        sa.Column("timeframe", sa.String(4), primary_key=True),
        sa.Column("chunk_start", sa.Date(), primary_key=True),
        sa.Column("chunk_end", sa.Date(), nullable=False),
        sa.Column("rows", sa.Integer(), nullable=False),
        sa.Column("settled", sa.Boolean(), nullable=False),
        sa.Column("completed_at", TS, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "system_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("ts", TS, server_default=sa.func.now(), nullable=False),
        sa.Column("level", sa.String(16), nullable=False),
        sa.Column("component", sa.String(64), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("context_json", postgresql.JSONB()),
    )
    op.create_index("ix_system_events_ts", "system_events", ["ts"])


def downgrade() -> None:
    op.drop_table("system_events")
    op.drop_table("backfill_progress")
    op.execute("SELECT remove_compression_policy('candles', if_exists => true)")
    op.drop_table("candles")
    op.drop_table("corporate_events")
    op.drop_table("sectors")
    op.drop_table("ban_list_daily")
    op.drop_table("fno_universe_daily")
    op.drop_table("instruments")
