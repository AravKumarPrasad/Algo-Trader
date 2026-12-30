"""Phase 5: sent alerts and the owner's manual trades.

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "alerts",
        sa.Column("alert_id", sa.String(32), primary_key=True),
        sa.Column("setup_id", sa.String(96)),
        sa.Column("ts", TS, nullable=False),
        sa.Column("module", sa.String(4), nullable=False),
        sa.Column("instrument_key", sa.String(64)),
        sa.Column("symbol", sa.String(64)),
        sa.Column("direction", sa.String(8)),
        sa.Column("expression", sa.String(8)),
        *(sa.Column(n, sa.Float()) for n in ("entry", "stop", "target1")),
        sa.Column("qty", sa.Integer()),
        sa.Column("lots", sa.Integer()),
        sa.Column("risk_amount", sa.Numeric(14, 2)),
        sa.Column("mode", sa.String(8), nullable=False),
        sa.Column("context_json", postgresql.JSONB(), nullable=False),
        sa.Column("message_text", sa.Text(), nullable=False),
    )
    op.create_index("ix_alerts_ts", "alerts", ["ts"])
    op.create_table(
        "manual_trades",
        sa.Column("alert_id", sa.String(32), primary_key=True),
        sa.Column("taken", sa.Boolean(), nullable=False),
        sa.Column("your_entry", sa.Numeric(14, 4)),
        sa.Column("your_exit", sa.Numeric(14, 4)),
        sa.Column("qty", sa.Integer()),
        sa.Column("notes", sa.Text()),
        sa.Column("updated_at", TS, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("manual_trades")
    op.drop_index("ix_alerts_ts", table_name="alerts")
    op.drop_table("alerts")
