"""Create or update the Metabase dashboards (D-048). Idempotent: re-run any time.

    docker compose -f docker-compose.yml -f docker-compose.oracle.yml run --rm app \\
        python scripts/metabase_setup.py

Needs ``METABASE_API_KEY`` (created in Metabase after the first login) and
``METABASE_DB_PASSWORD`` (the read-only role) in ``.env``. Connects Metabase to the trading
database as ``metabase_ro`` (reporting views only), then builds the collection, questions and
dashboards. Every number comes from the ``reporting`` views. Prints no secrets.
"""

from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass
from typing import Any

import httpx
from sqlalchemy.engine import make_url

from algo.core.settings import Secrets

MB_URL = os.environ.get("METABASE_URL", "http://metabase:3000")
DB_NAME = "Algo Trader (reporting)"
COLLECTION = "Algo Trader"
LAST_DAY = "(SELECT max(day) FROM reporting.alerts)"  # the latest session with alerts


@dataclass(frozen=True)
class Card:
    name: str
    sql: str
    display: str = "table"
    viz: dict[str, Any] | None = None
    w: int = 12
    h: int = 6


def line(x: str, y: str, series: str | None = None) -> dict[str, Any]:
    dims = [x, series] if series else [x]
    return {"graph.dimensions": dims, "graph.metrics": [y]}


def bar(x: str, y: str, series: str | None = None, stacked: bool = False) -> dict[str, Any]:
    v = line(x, y, series)
    if stacked:
        v["stackable.stack_type"] = "stacked"
    return v


def bars(x: str, *metrics: str) -> dict[str, Any]:
    """Side-by-side bars for several metrics."""
    return {"graph.dimensions": [x], "graph.metrics": list(metrics)}


DASHBOARDS: dict[str, tuple[str, list[Card]]] = {
    "1 · Daily": (
        "The latest trading session with alerts: P&L, alerts, open positions, closed trades.",
        [
            Card(
                "Realised P&L (latest session)",
                "SELECT coalesce(sum(net_pnl), 0) AS net_pnl FROM reporting.filled "
                f"WHERE day = {LAST_DAY}",
                "scalar",
                None,
                6,
                3,
            ),
            Card(
                "Alerts count (latest session)",
                f"SELECT count(*) AS alerts FROM reporting.alerts WHERE day = {LAST_DAY}",
                "scalar",
                None,
                6,
                3,
            ),
            Card(
                "Closed trades count (latest session)",
                f"SELECT count(*) AS trades FROM reporting.filled WHERE day = {LAST_DAY}",
                "scalar",
                None,
                6,
                3,
            ),
            Card(
                "Open paper positions (count)",
                "SELECT count(*) AS open FROM reporting.open_positions",
                "scalar",
                None,
                6,
                3,
            ),
            Card(
                "P&L by module (latest session)",
                f"SELECT module, sum(net_pnl) AS net_pnl FROM reporting.filled "
                f"WHERE day = {LAST_DAY} GROUP BY module ORDER BY module",
                "bar",
                bar("module", "net_pnl"),
                8,
                6,
            ),
            Card(
                "Alerts (latest session)",
                "SELECT alert_time, alert_id, module, symbol, direction, grade, score, entry, "
                "stop, target1, qty, risk_amount, taken FROM reporting.alerts "
                f"WHERE day = {LAST_DAY} ORDER BY alert_time",
                "table",
                None,
                16,
                6,
            ),
            Card(
                "Open paper positions",
                "SELECT module, symbol, direction, status, entry, stop, mark, remaining, qty, "
                "open_pnl, mfe_r, updated_time, alert_id FROM reporting.open_positions "
                "ORDER BY module, symbol",
                "table",
                None,
                24,
                6,
            ),
            Card(
                "Closed trades (latest session)",
                "SELECT exit_time, module, symbol, direction, grade, exit_reason, net_pnl, "
                "r_multiple, mfe_r, mae_r, hold_minutes, alert_id FROM reporting.filled "
                f"WHERE day = {LAST_DAY} ORDER BY exit_time",
                "table",
                None,
                24,
                6,
            ),
            Card(
                "Risk state (latest)",
                "SELECT date, realised_pnl_day, realised_pnl_week, open_pnl, daily_stop_hit, "
                "weekly_stop_hit, losing_m3_today, killed FROM reporting.risk_state "
                "ORDER BY date DESC LIMIT 5",
                "table",
                None,
                24,
                4,
            ),
        ],
    ),
    "2 · Weekly": (
        "Equity curves, P&L by day, results by module, grade A vs B, best and worst trades.",
        [
            Card(
                "Equity curve (all modules, ₹)",
                "SELECT exit_time, total_equity FROM reporting.equity ORDER BY exit_time",
                "line",
                line("exit_time", "total_equity"),
                12,
                7,
            ),
            Card(
                "Equity by module (₹)",
                "SELECT exit_time, module, module_equity FROM reporting.equity ORDER BY exit_time",
                "line",
                line("exit_time", "module_equity", "module"),
                12,
                7,
            ),
            Card(
                "P&L by day and module (last 30 days)",
                "SELECT day, module, net_pnl FROM reporting.daily_pnl "
                "WHERE day > current_date - 30 ORDER BY day",
                "bar",
                bar("day", "net_pnl", "module", stacked=True),
                24,
                7,
            ),
            Card(
                "Results by module (since start)",
                "SELECT module, trades, win_pct, mean_r, profit_factor, max_dd_pct, net_pnl "
                "FROM reporting.golive ORDER BY module",
                "table",
                None,
                12,
                5,
            ),
            Card(
                "Grade A vs grade B",
                "SELECT module, grade, count(*) AS trades, round(100.0 * avg(win::int), 1) AS "
                "win_pct, round(avg(r_multiple)::numeric, 3) AS mean_r, sum(net_pnl) AS net_pnl "
                "FROM reporting.filled GROUP BY module, grade ORDER BY module, grade",
                "table",
                None,
                12,
                5,
            ),
            Card(
                "Best 10 trades",
                "SELECT exit_time, module, symbol, direction, grade, exit_reason, net_pnl, "
                "r_multiple FROM reporting.filled ORDER BY net_pnl DESC LIMIT 10",
                "table",
                None,
                12,
                6,
            ),
            Card(
                "Worst 10 trades",
                "SELECT exit_time, module, symbol, direction, grade, exit_reason, net_pnl, "
                "r_multiple FROM reporting.filled ORDER BY net_pnl ASC LIMIT 10",
                "table",
                None,
                12,
                6,
            ),
        ],
    ),
    "3 · Go-live tracker": (
        "Strategy §9.5 checks per module. A module may go live only when every check passes.",
        [
            Card(
                "Go-live checks",
                "SELECT module, alerts, alerts_needed, ok_alerts, trades, mean_r, ok_mean_r, "
                "profit_factor, ok_pf, grade_a_r, grade_b_r, ok_grade_a_beats_b, max_dd_pct, "
                "ok_drawdown, first_half_r, second_half_r, ok_both_halves "
                "FROM reporting.golive ORDER BY module",
                "table",
                None,
                24,
                5,
            ),
            Card(
                "Paper alerts collected vs needed",
                "SELECT module, alerts, alerts_needed FROM reporting.golive ORDER BY module",
                "bar",
                bars("module", "alerts", "alerts_needed"),
                12,
                6,
            ),
            Card(
                "Mean R after costs by module (target > 0.2)",
                "SELECT module, mean_r FROM reporting.golive ORDER BY module",
                "bar",
                bar("module", "mean_r"),
                12,
                6,
            ),
        ],
    ),
    "4 · Strategy insights": (
        "Where results come from: setup, time of day, weekday, exit reason, stock; why setups "
        "were rejected.",
        [
            Card(
                "Mean R by setup and direction",
                "SELECT module || ' ' || setup || ' ' || direction AS setup, count(*) AS trades, "
                "round(avg(r_multiple)::numeric, 3) AS mean_r, sum(net_pnl) AS net_pnl "
                "FROM reporting.filled GROUP BY 1 ORDER BY 1",
                "table",
                None,
                12,
                6,
            ),
            Card(
                "Mean R by entry hour",
                "SELECT entry_hour, module, round(avg(r_multiple)::numeric, 3) AS mean_r "
                "FROM reporting.filled GROUP BY 1, 2 ORDER BY 1",
                "bar",
                bar("entry_hour", "mean_r", "module"),
                12,
                6,
            ),
            Card(
                "Mean R by weekday",
                "SELECT weekday, module, round(avg(r_multiple)::numeric, 3) AS mean_r "
                "FROM reporting.filled GROUP BY 1, 2 ORDER BY 1",
                "bar",
                bar("weekday", "mean_r", "module"),
                12,
                6,
            ),
            Card(
                "Exit reasons",
                "SELECT module, exit_reason, count(*) AS trades, "
                "round(avg(r_multiple)::numeric, 3) AS mean_r FROM reporting.filled "
                "GROUP BY 1, 2 ORDER BY 1, 3 DESC",
                "table",
                None,
                12,
                6,
            ),
            Card(
                "Results by stock",
                "SELECT symbol, module, count(*) AS trades, round(100.0 * avg(win::int), 1) "
                "AS win_pct, round(avg(r_multiple)::numeric, 3) AS mean_r, sum(net_pnl) AS "
                "net_pnl FROM reporting.filled GROUP BY 1, 2 ORDER BY net_pnl DESC",
                "table",
                None,
                12,
                8,
            ),
            Card(
                "Why setups were not alerted (risk decisions)",
                "SELECT module, decision, count(*) AS setups FROM reporting.setups "
                "GROUP BY 1, 2 ORDER BY 1, 3 DESC",
                "table",
                None,
                12,
                8,
            ),
        ],
    ),
    "5 · Your trades": (
        "Your own trades from /took, /skip and /exit, against the strategy on the same alerts.",
        [
            Card(
                "Taken vs skipped",
                "SELECT module, count(*) FILTER (WHERE taken) AS taken, count(*) FILTER (WHERE "
                "NOT taken) AS skipped, count(*) FILTER (WHERE taken IS NULL) AS not_logged "
                "FROM reporting.alerts GROUP BY module ORDER BY module",
                "table",
                None,
                12,
                5,
            ),
            Card(
                "Your P&L vs strategy P&L (taken trades)",
                "SELECT module, sum(your_pnl) AS your_pnl, sum(strategy_pnl) AS strategy_pnl "
                "FROM reporting.alerts WHERE taken GROUP BY module ORDER BY module",
                "bar",
                bars("module", "your_pnl", "strategy_pnl"),
                12,
                5,
            ),
            Card(
                "Your trades",
                "SELECT alert_time, alert_id, module, symbol, direction, taken, your_entry, "
                "your_exit, your_qty, your_pnl, strategy_pnl, strategy_exit FROM reporting.alerts "
                "WHERE taken IS NOT NULL ORDER BY alert_time DESC",
                "table",
                None,
                24,
                8,
            ),
        ],
    ),
    "6 · System health": (
        "Errors and warnings, and option-chain logging coverage (target < 1% missing).",
        [
            Card(
                "Errors and warnings by day",
                "SELECT day, level, count(*) AS events FROM reporting.system_events "
                "WHERE level IN ('ERROR', 'WARNING') GROUP BY 1, 2 ORDER BY 1",
                "bar",
                bar("day", "events", "level", stacked=True),
                12,
                6,
            ),
            Card(
                "Chain logging coverage (% missing)",
                "SELECT day, targets, slots, missing_pct FROM reporting.chain_coverage "
                "ORDER BY day DESC LIMIT 30",
                "table",
                None,
                12,
                6,
            ),
            Card(
                "Latest errors and warnings",
                "SELECT event_time, level, component, message FROM reporting.system_events "
                "WHERE level IN ('ERROR', 'WARNING') ORDER BY event_time DESC LIMIT 50",
                "table",
                None,
                24,
                8,
            ),
        ],
    ),
}


class Metabase:
    def __init__(self, url: str, api_key: str) -> None:
        self.c = httpx.Client(base_url=url, headers={"x-api-key": api_key}, timeout=120)

    def call(self, method: str, path: str, **kw: Any) -> Any:
        r = self.c.request(method, path, **kw)
        if r.status_code >= 400:
            raise RuntimeError(f"{method} {path} → {r.status_code}: {r.text[:300]}")
        return r.json() if r.content else None

    def items(self, collection_id: int, model: str) -> dict[str, int]:
        data = self.call("GET", f"/api/collection/{collection_id}/items", params={"models": model})
        rows = data["data"] if isinstance(data, dict) else data
        return {i["name"]: i["id"] for i in rows}


def database_id(mb: Metabase, secrets: Secrets) -> int:
    if secrets.database_url is None or secrets.metabase_db_password is None:
        raise SystemExit("DATABASE_URL and METABASE_DB_PASSWORD are required in .env")
    url = make_url(secrets.database_url.get_secret_value())
    details = {
        "host": url.host or "db",
        "port": url.port or 5432,
        "dbname": url.database,
        "user": "metabase_ro",
        "password": secrets.metabase_db_password.get_secret_value(),
        "ssl": False,
        "schema-filters-type": "inclusion",
        "schema-filters-patterns": "reporting",
    }
    found = mb.call("GET", "/api/database")
    dbs = found["data"] if isinstance(found, dict) else found
    existing = next((d["id"] for d in dbs if d["name"] == DB_NAME), None)
    body = {"engine": "postgres", "name": DB_NAME, "details": details}
    if existing is None:
        db_id = int(mb.call("POST", "/api/database", json=body)["id"])
    else:
        db_id = int(existing)
        mb.call("PUT", f"/api/database/{db_id}", json=body)
    mb.call("POST", f"/api/database/{db_id}/sync_schema")
    return db_id


def collection_id(mb: Metabase) -> int:
    for c in mb.call("GET", "/api/collection"):
        if c.get("name") == COLLECTION and not c.get("archived"):
            return int(c["id"])
    return int(
        mb.call("POST", "/api/collection", json={"name": COLLECTION, "color": "#509EE3"})["id"]
    )


def upsert_card(mb: Metabase, coll: int, db_id: int, card: Card, existing: dict[str, int],
                prefix: str) -> int:  # fmt: skip
    name = f"{prefix} · {card.name}"
    body = {
        "name": name,
        "collection_id": coll,
        "display": card.display,
        "visualization_settings": card.viz or {},
        "dataset_query": {"database": db_id, "type": "native", "native": {"query": card.sql}},
    }
    if name in existing:
        mb.call("PUT", f"/api/card/{existing[name]}", json=body)
        return existing[name]
    return int(mb.call("POST", "/api/card", json=body)["id"])


def layout(cards: list[tuple[int, Card]]) -> list[dict[str, Any]]:
    """Pack cards left to right on Metabase's 24-column grid."""
    out, row, col, row_h = [], 0, 0, 0
    for n, (card_id, c) in enumerate(cards):
        if col + c.w > 24:
            row, col, row_h = row + row_h, 0, 0
        out.append({"id": -(n + 1), "card_id": card_id, "row": row, "col": col,
                    "size_x": c.w, "size_y": c.h})  # fmt: skip
        col += c.w
        row_h = max(row_h, c.h)
    return out


def check_unique() -> None:
    """Cards are matched by name on re-runs, so names must be unique within a dashboard."""
    for title, (_, specs) in DASHBOARDS.items():
        names = [c.name for c in specs]
        dupes = {n for n in names if names.count(n) > 1}
        if dupes:
            raise SystemExit(f"duplicate card names in {title}: {sorted(dupes)}")


def main() -> int:
    check_unique()
    secrets = Secrets()
    if secrets.metabase_api_key is None:
        print("METABASE_API_KEY is missing in .env (docs/dashboard-plan.md, step 4)")
        return 2
    mb = Metabase(MB_URL, secrets.metabase_api_key.get_secret_value())
    db_id = database_id(mb, secrets)
    time.sleep(5)  # let the schema sync see the reporting views
    coll = collection_id(mb)
    cards = mb.items(coll, "card")
    dashboards = mb.items(coll, "dashboard")
    for title, (description, specs) in DASHBOARDS.items():
        prefix = title.split(" · ")[0]
        ids = [(upsert_card(mb, coll, db_id, c, cards, prefix), c) for c in specs]
        if title in dashboards:
            dash = dashboards[title]
            mb.call("PUT", f"/api/dashboard/{dash}", json={"description": description})
        else:
            dash = int(mb.call("POST", "/api/dashboard", json={
                "name": title, "collection_id": coll, "description": description,
            })["id"])  # fmt: skip
        mb.call("PUT", f"/api/dashboard/{dash}", json={"dashcards": layout(ids)})
        print(f"  {title}: {len(ids)} charts")
    print(f"dashboards ready in collection '{COLLECTION}' (Metabase → Our analytics)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
