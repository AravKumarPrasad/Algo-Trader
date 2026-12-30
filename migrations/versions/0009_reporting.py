"""Dashboards: the ``reporting`` schema (read-only views), the open-positions snapshot and
app settings (D-048).

Every dashboard number comes from these views; ``tests/integration/test_reporting.py`` checks
them against the Phase 8 weekly review so the two can't disagree.

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TS = sa.DateTime(timezone=True)
IST = "AT TIME ZONE 'Asia/Kolkata'"

VIEWS = {
    "settings": """
SELECT key, value FROM public.app_settings
""",
    "trades": f"""
SELECT t.setup_id, t.alert_id, t.module, t.setup, t.direction,
       coalesce(a.symbol, t.instrument_key) AS symbol, t.instrument_key,
       coalesce(a.context_json->>'grade', '?') AS grade, t.status,
       (t.entry_ts {IST}) AS entry_time, (t.exit_ts {IST}) AS exit_time,
       (coalesce(t.exit_ts, t.closed_at) {IST})::date AS day,
       to_char(t.entry_ts {IST}, 'HH24:00') AS entry_hour,
       to_char(t.entry_ts {IST}, 'Dy') AS weekday,
       round((extract(epoch FROM (t.exit_ts - t.entry_ts)) / 60)::numeric, 0) AS hold_minutes,
       t.entry, t.exit_price, t.exit_reason, t.qty, t.risk_amount, t.gross_pnl, t.costs,
       t.net_pnl, t.r_multiple, t.mfe_r, t.mae_r, (t.r_multiple > 0) AS win, t.closed_at
FROM public.paper_trades t LEFT JOIN public.alerts a USING (alert_id)
""",
    "filled": """
SELECT * FROM reporting.trades WHERE status = 'FILLED'
""",
    "daily_pnl": """
SELECT day, module, count(*) AS trades, count(*) FILTER (WHERE win) AS wins,
       sum(net_pnl) AS net_pnl, sum(costs) AS costs, round(avg(r_multiple)::numeric, 3) AS mean_r
FROM reporting.filled GROUP BY day, module
""",
    "equity": """
SELECT exit_time, day, module, setup_id, symbol, net_pnl,
       sum(net_pnl) OVER (PARTITION BY module ORDER BY exit_time, setup_id) AS module_equity,
       sum(net_pnl) OVER (ORDER BY exit_time, setup_id) AS total_equity
FROM reporting.filled
""",
    "alerts": f"""
SELECT a.alert_id, a.module, a.symbol, a.direction, a.expression,
       coalesce(a.context_json->>'grade', '?') AS grade,
       (a.context_json->>'score')::int AS score, (a.ts {IST}) AS alert_time,
       (a.ts {IST})::date AS day, a.entry, a.stop, a.target1, a.qty, a.lots, a.risk_amount,
       m.taken, m.your_entry, m.your_exit, m.qty AS your_qty,
       CASE WHEN m.taken AND m.your_entry IS NOT NULL AND m.your_exit IS NOT NULL
            THEN (m.your_exit - m.your_entry) * coalesce(m.qty, 0)
                 * CASE WHEN a.direction = 'SHORT' THEN -1 ELSE 1 END END AS your_pnl,
       t.net_pnl AS strategy_pnl, t.exit_reason AS strategy_exit
FROM public.alerts a
LEFT JOIN public.manual_trades m USING (alert_id)
LEFT JOIN public.paper_trades t ON t.alert_id = a.alert_id
WHERE a.mode = 'paper'
""",
    "setups": f"""
SELECT setup_id, module, setup, direction, underlying_key, grade, score, max_score,
       coalesce(reject_reason, risk_decision, 'not evaluated') AS decision,
       (ts {IST}) AS setup_time, (ts {IST})::date AS day,
       to_char(ts {IST}, 'HH24:00') AS hour, to_char(ts {IST}, 'Dy') AS weekday,
       facts_json->>'symbol' AS symbol
FROM public.setups WHERE run_id = 'live'
""",
    "open_positions": f"""
SELECT setup_id, alert_id, module, symbol, direction, status, entry, stop, mark,
       remaining, qty, open_pnl, mfe_r, (updated_at {IST}) AS updated_time
FROM public.open_positions
""",
    "risk_state": """
SELECT date, realised_pnl_day, realised_pnl_week, open_pnl, daily_stop_hit, weekly_stop_hit,
       losing_m3_today, killed, alerts_json, updated_at
FROM public.risk_state WHERE run_id = 'live'
""",
    "system_events": f"""
SELECT (ts {IST}) AS event_time, (ts {IST})::date AS day, level, component, message
FROM public.system_events WHERE ts > now() - interval '60 days'
""",
    "chain_coverage": f"""
SELECT (ts {IST})::date AS day, count(DISTINCT (underlying_key, expiry)) AS targets,
       count(*) AS slots,
       round(100.0 * (1 - count(*)::numeric
             / nullif(count(DISTINCT (underlying_key, expiry)) * 76, 0)), 2) AS missing_pct
FROM public.chain_metrics GROUP BY 1
""",
    "golive": """
WITH s AS (
    SELECT max(value::numeric) FILTER (WHERE key = 'capital') AS capital,
           max(value::numeric) FILTER (WHERE key = 'golive_min_alerts') AS min_alerts,
           max(value::numeric) FILTER (WHERE key = 'golive_min_mean_r') AS min_r,
           max(value::numeric) FILTER (WHERE key = 'golive_min_pf') AS min_pf,
           max(value::numeric) FILTER (WHERE key = 'golive_max_dd_pct') AS max_dd
    FROM public.app_settings
), m AS (SELECT unnest(ARRAY['M1', 'M2', 'M3']) AS module),
a AS (SELECT module, count(*) AS alerts FROM public.alerts WHERE mode = 'paper' GROUP BY 1),
t AS (
    SELECT f.*, row_number() OVER (PARTITION BY module ORDER BY entry_time, setup_id) AS n,
           count(*) OVER (PARTITION BY module) AS total,
           sum(net_pnl) OVER (PARTITION BY module ORDER BY exit_time, setup_id) AS cum
    FROM reporting.filled f
), dd AS (  -- equity starts at capital; drawdown % of the running peak (as the weekly review)
    SELECT x.module, max((x.peak_cum - x.cum) / (s.capital + x.peak_cum) * 100) AS max_dd_pct
    FROM (
        SELECT module, cum,
               greatest(max(cum) OVER (PARTITION BY module ORDER BY exit_time, setup_id), 0)
                 AS peak_cum
        FROM t
    ) x CROSS JOIN s
    GROUP BY x.module
), agg AS (
    SELECT module, count(*) AS trades, avg(win::int) AS win_rate, avg(r_multiple) AS mean_r,
           sum(net_pnl) FILTER (WHERE net_pnl > 0)
             / nullif(-sum(net_pnl) FILTER (WHERE net_pnl < 0), 0) AS profit_factor,
           avg(r_multiple) FILTER (WHERE grade = 'A') AS grade_a_r,
           avg(r_multiple) FILTER (WHERE grade = 'B') AS grade_b_r,
           avg(r_multiple) FILTER (WHERE n <= total / 2) AS first_half_r,
           avg(r_multiple) FILTER (WHERE n > total / 2) AS second_half_r,
           sum(net_pnl) AS net_pnl
    FROM t GROUP BY module
)
SELECT m.module, coalesce(a.alerts, 0) AS alerts, s.min_alerts::int AS alerts_needed,
       coalesce(agg.trades, 0) AS trades, round(agg.win_rate * 100, 1) AS win_pct,
       round(agg.mean_r::numeric, 3) AS mean_r, round(agg.profit_factor, 2) AS profit_factor,
       round(coalesce(dd.max_dd_pct, 0), 2) AS max_dd_pct, round(agg.grade_a_r::numeric, 3) AS grade_a_r,
       round(agg.grade_b_r::numeric, 3) AS grade_b_r, round(agg.first_half_r::numeric, 3) AS first_half_r,
       round(agg.second_half_r::numeric, 3) AS second_half_r, coalesce(agg.net_pnl, 0) AS net_pnl,
       coalesce(a.alerts, 0) >= s.min_alerts AS ok_alerts,
       coalesce(agg.mean_r > s.min_r, false) AS ok_mean_r,
       coalesce(agg.profit_factor > s.min_pf, false) AS ok_pf,
       coalesce(agg.grade_a_r > agg.grade_b_r, false) AS ok_grade_a_beats_b,
       coalesce(dd.max_dd_pct, 0) < s.max_dd AS ok_drawdown,
       coalesce(agg.first_half_r > 0 AND agg.second_half_r > 0, false) AS ok_both_halves
FROM m CROSS JOIN s LEFT JOIN a USING (module) LEFT JOIN agg USING (module)
LEFT JOIN dd USING (module)
""",
}


def upgrade() -> None:
    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_at", TS, server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "open_positions",
        sa.Column("setup_id", sa.String(96), primary_key=True),
        sa.Column("alert_id", sa.String(32)),
        sa.Column("module", sa.String(4), nullable=False),
        sa.Column("symbol", sa.String(64)),
        sa.Column("direction", sa.String(8), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        *(sa.Column(n, sa.Float()) for n in ("entry", "stop", "mark", "remaining", "mfe_r")),
        sa.Column("qty", sa.Integer()),
        sa.Column("open_pnl", sa.Numeric(14, 2)),
        sa.Column("details", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("updated_at", TS, nullable=False),
    )
    op.execute("CREATE SCHEMA IF NOT EXISTS reporting")
    for name, sql in VIEWS.items():
        op.execute(f"CREATE VIEW reporting.{name} AS {sql}")


def downgrade() -> None:
    op.execute("DROP SCHEMA reporting CASCADE")
    op.drop_table("open_positions")
    op.drop_table("app_settings")
