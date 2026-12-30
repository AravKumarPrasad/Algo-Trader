# Algo Trader — Project Blueprint (v2.1, aligned to strategy)

> **Owner:** Arav Kumar · **Version:** 2.1 · **Date:** 31 Oct 2026
> **Audience:** Claude Code (implementation agent) and the owner.
> **Status:** Architecture frozen. Strategy defined in `docs/strategy.md` (3 modules: stock swing, stocks in play, Nifty option buying). Items marked `OWNER?` there need confirmation before Phase 4.

This document is the single source of truth for building the system. Claude Code must read it and `docs/strategy.md` fully before writing code, build strictly phase by phase, and not start a phase until the previous phase's acceptance criteria pass.

---

## 0. Change log

### v2.0 (verification against current docs)

| # | v1 said | v2 decision | Why |
|---|---|---|---|
| 1 | Daily Upstox login | **Upstox Analytics Token** (read-only, 1 year) for all market data | Covers websocket, historical, quotes, option chain, market info, charges; no static IP; cannot trade. |
| 2 | Build candles from ticks | 1-minute `I1` OHLC from the v3 feed (`full` mode); reconcile with Intraday/Historical APIs | Exchange-consistent candles. Verify in Phase 1 spike. |
| 3 | pandas-ta | **TA-Lib 0.8.x** | Original pandas-ta was removed from GitHub; TA-Lib has ARM64 wheels and NumPy 2 support. |
| 4 | APScheduler (unversioned) | **APScheduler 3.11.x** | 4.0 is still alpha. |
| 5 | Hand-kept holiday list | Upstox Market Holidays & Timings API | |
| 6 | Oracle, no caveats | Idle-reclamation guard, off-server backups, external dead-man's switch | |
| 7 | Generic cost % | Real Indian cost model | |
| 8 | — | Data-integrity layer | |
| 9 | — | `strategy_version` + `config_hash` on every record | |
| 10 | — | uv, ruff, mypy, pre-commit | |

### v2.1 (alignment with the owner's strategy)

| # | Gap found | v2.1 decision |
|---|---|---|
| 11 | No option data | **Option chain logger** (5-minute snapshots, Nifty weekly + Module 1 watchlist monthly) moved forward to **Phase 1b** and deployed early so history accumulates. |
| 12 | Options can't be backtested for free | Backtest price rules on the underlying; model option premiums with Black-Scholes; validate real premiums in paper trading. Upstox Plus (paid) is an optional later upgrade for expired-option candles. |
| 13 | Intraday-only paper broker | **Position manager** supporting multi-day swings, partial exits (book half at 2R), trailing stops on confirmed swings, breakeven moves, time stops (sessions or minutes), premium stops, dual stops (premium OR underlying), gap-through-stop fills, MFE/MAE. |
| 14 | Single "signal" model | **Setup → Score → Grade → Alert** pipeline. Every evaluated setup is stored, including grade C. |
| 15 | Global risk limits | **Module-aware risk manager** (per-module risk %, daily caps, daily/weekly loss stops, option premium cap, sector caps, min R:R after costs). |
| 16 | No reference data | Reference-data jobs: F&O universe, ban list, sector map, results calendar, India VIX, sector indices. |
| 17 | Simple daily schedule | Strategy-driven schedule: 09:30 stocks-in-play selection, 09:45 day bias, 5-minute chain snapshots, 15:10/15:15 exits, 16:00 swing scan, next-day trigger watcher. |
| 18 | Index VWAP | Nifty 50 has no volume → **VWAP from Nifty current-month futures**. |
| 19 | Global paper/live mode | **Mode per module** (`off` / `paper` / `live`), since go-live is module by module. |
| 20 | 3–5 symbols | Universe is all NSE F&O stocks (~200) + indices; data volume and rate-limit budget planned (§4, §11). |

---

## 1. Goal and scope

**Goal:** a Python service on an Oracle server that reads live NSE data from Upstox, runs the three strategy modules in `docs/strategy.md`, grades every setup, paper-trades every alert, and sends trade-plan alerts to Telegram. The owner places trades manually.

**In scope now:** equity/index/futures market data, option chain logging and analytics, reference data, context layer, three strategy modules, scoring, risk, position manager (paper), backtester, Telegram, scheduler, deployment, monitoring.

**Out of scope now:** live order placement, ML, web dashboard, multiple servers, any strategy not in `docs/strategy.md`.

**Design principle:** *design for scale, run small.* Modular monolith, one process, internal event bus.

**Build order principle:** shared infrastructure first; then **Module 1 and Module 2** (cash/stock rules, fully backtestable); **Module 3 last** (weakest evidence, depends on accumulated chain history).

---

## 2. Final stack

| Layer | Choice | Notes |
|---|---|---|
| Language | **Python 3.12** | Pin in `.python-version`. |
| Package/env | **uv** | `pyproject.toml` + `uv.lock`. |
| Concurrency | **asyncio** | |
| Market data | **Upstox API v3** via `upstox-python-sdk` | Analytics Token. Behind `MarketDataProvider`. |
| Reference data (NSE files) | `httpx` | Ban list, event calendar, sector constituents; cached, with fallbacks. |
| Data frames | **pandas** (pinned) + **NumPy 2** | |
| Indicators | **TA-Lib 0.8.x** | ATR etc. Custom code for swings, NR7, RVOL, RS, VWAP. |
| Options maths | **SciPy** | Black-Scholes premium/delta model for backtests; percentiles. |
| Database | **PostgreSQL 17 + TimescaleDB** (`timescale/timescaledb:latest-pg17`) | Confirm arm64 in Phase 0; fallback `timescale/timescaledb-ha`. |
| ORM / migrations | **SQLAlchemy 2.x** (async, asyncpg) + **Alembic** | |
| Config | **pydantic-settings** + `config/config.yaml` | |
| Secrets | `.env` (never committed) + `.env.example` | |
| Scheduler | **APScheduler 3.11.x** (`AsyncIOScheduler`, `Asia/Kolkata`) | |
| Alerts + control | **python-telegram-bot** (v21+, async) | |
| Packaging | **Docker + Docker Compose** | arm64 on Mac and Oracle. |
| Server | **Oracle Always Free Ampere A1** (2 OCPU / 12 GB / 200 GB) | Ubuntu 24.04 LTS. |
| Version control | Git + private GitHub | |
| Quality | pytest, ruff, mypy, pre-commit | |
| Logging | `logging`, JSON lines, rotating | |
| External monitoring | Healthchecks.io (free) → Telegram | |
| Backups | `pg_dump` → OCI Object Storage | 30 days. |
| **Later / optional** | Redis, Grafana, live broker adapters, GitHub Actions, **Upstox Plus** (expired option candles) | Only when justified. |

---

## 3. Architecture

```mermaid
flowchart TB
  UP["Upstox API v3<br/>Analytics Token"]
  NSE["NSE files<br/>ban list, events, sectors"]
  subgraph ORACLE["Oracle server · Docker Compose"]
    SCH["Scheduler (IST)"]
    REF["Reference data<br/>universe, ban, sectors, results, expiries"]
    MD["Market data<br/>feed, candles 1m→5m/15m/daily, gaps"]
    OC["Option chain logger<br/>5-min snapshots + analytics"]
    CTX["Context layer (Layer 0)<br/>trend state, day bias, VIX state"]
    M1["Module 1<br/>stock swing scan"]
    M2["Module 2<br/>stocks in play"]
    M3["Module 3<br/>Nifty options"]
    SC["Scoring & grading"]
    RK["Risk manager<br/>module-aware"]
    PM["Position manager<br/>paper fills, partials, trails, MFE/MAE"]
    NT["Notifier — Telegram"]
    DB[("PostgreSQL + TimescaleDB")]
  end
  HC["Healthchecks.io"]
  OS["OCI Object Storage"]
  PH["Owner's Telegram"]

  UP --> MD
  UP --> OC
  UP --> REF
  NSE --> REF
  MD -->|CandleEvent| CTX
  MD -->|CandleEvent| M1
  MD -->|CandleEvent| M2
  MD -->|CandleEvent| M3
  CTX -->|ContextEvent| M1
  CTX --> M2
  CTX --> M3
  OC -->|ChainEvent| SC
  REF --> M1
  REF --> M2
  M1 -->|SetupEvent| SC
  M2 -->|SetupEvent| SC
  M3 -->|SetupEvent| SC
  SC -->|GradedSetupEvent| RK
  RK -->|AlertEvent + OrderPlan| PM
  RK --> NT
  PM -->|Fill / Position / Exit events| NT
  MD --> DB
  OC --> DB
  SC --> DB
  PM --> DB
  SCH -.-> REF
  SCH -.-> MD
  SCH -.-> OC
  SCH -.-> M1
  NT --> PH
  PH -->|commands| NT
  ORACLE -->|ping| HC -->|alert if silent| PH
  DB -->|daily dump| OS
```

### 3.1 Event flow

```
CandleEvent / ChainEvent / ContextEvent
   → SetupEvent (module, setup, direction, raw facts)
   → GradedSetupEvent (score, breakdown, grade)        ← all stored, incl. grade C
   → RiskDecision (pass/reject + reason, size)
   → AlertEvent (Telegram) + OrderPlan (entry, stops, targets, partials, time stop)
   → FillEvent → PositionEvent → ExitEvent (MFE, MAE, R multiple)
```

- Backtest and live share the same modules, scoring, risk and position manager. Only the event sources differ (`HistoricalReplaySource` vs live feed + chain logger).
- Modules only see **closed** candles and **confirmed** swings (confirmed 2 bars after the swing bar).

### 3.2 Module contracts

```python
@dataclass(frozen=True)
class Candle:
    instrument_key: str; timeframe: str  # "1m","5m","15m","1d"
    ts: datetime                          # candle OPEN time, UTC
    open: float; high: float; low: float; close: float; volume: int; oi: int | None = None

@dataclass(frozen=True)
class Setup:
    setup_id: str; module: Literal["M1","M2","M3"]; setup: str  # "S1","S2","S3","ORB","VWAP_PB"
    direction: Literal["LONG","SHORT"]; underlying_key: str; ts: datetime
    trigger_price: float; facts: dict[str, float | str | bool]   # inputs needed for scoring
    strategy_version: str; config_hash: str

@dataclass(frozen=True)
class GradedSetup:
    setup: Setup; score: int; max_score: int
    breakdown: dict[str, int]; grade: Literal["A","B","B4","C"]

@dataclass(frozen=True)
class OrderPlan:
    alert_id: str; instrument_key: str           # stock, or option contract
    expression: Literal["STOCK","OPTION"]
    entry: EntryRule                              # market-on-close / buy-stop / zone, valid_until
    initial_stop: StopRule                        # price, premium_pct, underlying_close_beyond, or any_of
    targets: list[TargetRule]                     # e.g. 2R book 50%
    trail: TrailRule | None                       # swing timeframe, side
    breakeven_at_r: float | None
    time_stop: TimeStopRule | None                # sessions or minutes + min R
    hard_exit: time | None                        # 15:10, 15:15
    qty: int; lots: int | None; risk_amount: Decimal

class Module(ABC):
    name: str; version: str
    def on_candle(self, c: Candle, ctx: MarketContext) -> list[Setup]: ...
    def on_schedule(self, job: str, ctx: MarketContext) -> list[Setup]: ...   # e.g. "eod_scan", "select_0930"

class Broker(Protocol):        # PaperBroker now
    def submit(self, plan: OrderPlan) -> None: ...
    def on_candle(self, c: Candle) -> list[Fill | Exit]: ...
    def on_chain(self, snap: ChainSnapshot) -> list[Fill | Exit]: ...       # premium marks
```

---

## 4. Upstox integration (verified)

| Topic | Fact | Design impact |
|---|---|---|
| Auth for data | **Analytics Token**: read-only, **1 year**. Market Quote, Historical, **Option Chain**, Market Information, **Websocket**, Charges. No static IP. Cannot trade. One per account. | `UPSTOX_ANALYTICS_TOKEN`; expiry warnings at 30 and 7 days. |
| Auth for orders (later) | Daily token (~03:30 expiry); Access Token Request API needs owner approval each day. | Phase 9 only. |
| Live feed | Market Data Feed V3, Protobuf; modes `ltpc`, `option_greeks`, `full`, `full_d30` (Plus). `full` carries `marketOHLC` incl. `I1` and 5-level depth. | Subscribe F&O stocks, Nifty, Nifty futures, India VIX, sector indices in `full`; Module 3 candidate option strikes in `full` for spread checks. |
| Feed limits | 2 connections; `full` ≤ 2,000 instruments (1,500 combined across modes). | ~250 instruments expected — well within. |
| Historical candles | v3; minutes from **Jan 2022**, ≤ 1 month per request (1–15 min); days from **Jan 2000**, ≤ 1 decade per request. | Backfill: ~200 stocks × ~58 monthly requests ≈ 11,600 calls → ~25–30 min at 500/min. Resumable. |
| Today's candles | Intraday Candle Data V3. | Warm-up, gap backfill, 16:00 official daily candle. |
| Option chain | REST, per underlying + expiry; same rate limits as other APIs; **no historical chain**. | Logger: Nifty weekly + ≤ 15 M1 watchlist chains every 5 min ≈ 16 calls / 5 min. |
| Expired options | Expired Instruments API (expiries, contracts, candles with OI; 1m–day) is **Upstox Plus only**. | Optional upgrade to validate Module 3 on real premiums. |
| Rate limits | 50/s, 500/min, 2,000/30 min for standard APIs (third-party 2024 source; re-check). | Shared token-bucket limiter. The 30-minute cap matters during backfill. |
| Holidays/timings | Market Holidays & Timings API. | Daily cache. |
| Instrument master | Daily files; lot sizes, expiries, strikes. | 08:30 refresh; snapshot F&O list daily (point-in-time history). |

**Phase 1 spike questions (record answers in `docs/decisions.md`):**
1. `I1` behaviour: one message per closed minute, or intra-minute updates? How to detect close?
2. Are historical candles split/bonus-adjusted? If not, implement adjustment from corporate actions.
3. Candle timestamp convention (open vs close time, timezone).
4. Official rate limits; option chain response fields (IV, Greeks, bid/ask per strike?).
5. Does the 16:00 intraday/daily candle equal NSE's official close?

---

## 5. Data integrity rules

1. `TIMESTAMPTZ` in UTC; IST only for display/scheduling; `chrony` on the server.
2. Gap detection and backfill after reconnects or missing 1-minute candles, before emitting further `CandleEvent`s for that symbol.
3. EOD reconciliation (15:50) of 1-minute candles against the API.
4. Idempotent upserts on `(instrument_key, timeframe, ts)`.
5. 5m/15m candles aggregated from 1m, aligned to 09:15. Daily candles taken from the API (official close), not aggregated.
6. Confirmed-swing rule enforced in one shared function with a no-lookahead unit test.
7. Reference data versioned by date (`fno_universe_daily`, `ban_list_daily`) so backtests can be point-in-time where history exists.

---

## 6. Database schema

| Table | Key columns | Notes |
|---|---|---|
| `instruments` | `instrument_key` PK, symbol, exchange, segment, instrument_type, underlying_key, lot_size, tick_size, strike, option_type, expiry, updated_at | Daily refresh. |
| `fno_universe_daily` | date, instrument_key, turnover_20d, atr_pct, in_ban | Point-in-time universe. |
| `sectors` | instrument_key, sector, sector_index_key, valid_from | Monthly refresh. |
| `corporate_events` | instrument_key, event_type (results/board meeting), event_date, source | Daily refresh. |
| `candles` | instrument_key, timeframe, ts, OHLCV, oi, source | Hypertable; unique (key, timeframe, ts); compress after 30 days. |
| `option_chain_snapshots` | ts, underlying_key, expiry, strike, option_type, ltp, bid, ask, oi, volume, iv, delta, gamma, theta, vega | Hypertable; compress after 7 days. |
| `chain_metrics` | ts, underlying_key, expiry, spot, pcr_overall, pcr_near_atm, call_wall, put_wall, atm_iv, oi_shift | Derived every 5 min. |
| `market_context_daily` | date, trend_state, last_swing_highs, last_swing_lows, expected_move, vix, vix_pct, day_bias (filled 09:45), move_0945 | Layer 0. |
| `setups` | setup_id, ts, module, setup, direction, underlying_key, trigger_price, facts_json, score, max_score, breakdown_json, grade, risk_decision, reject_reason, strategy_version, config_hash, mode | **Every** evaluated setup, incl. grade C. |
| `alerts` | alert_id, setup_id, ts, instrument_key, expression, expiry, strike, entry_zone, stop, target1, qty, lots, risk_amount, context_json, message_text | Sent alerts. |
| `orders` / `fills` | id, alert_id, mode, side, qty, price, ts, costs_json | Paper now. |
| `positions` | id, alert_id, module, instrument_key, qty_open, avg_price, stop, trail_state_json, opened_at, closed_at, exit_reason, gross_pnl, costs, net_pnl, r_multiple, mfe_r, mae_r | Supports partials. |
| `manual_trades` | alert_id, taken, your_entry, your_exit, qty, notes | Via `/took`, `/skip`. |
| `daily_pnl` | date, module, mode, trades, wins, gross, costs, net, max_dd | |
| `risk_state` | date, week, realised_pnl_day, realised_pnl_week, daily_stop_hit, weekly_stop_hit, losing_m3_today | |
| `system_events` | ts, level, component, message, context_json | |
| `backtest_runs` | run_id, module, config_hash, date_range, metrics_json, created_at | |

---

## 7. Strategy, backtest and validation

The strategy rules, scoring tables, risk limits, alert formats and validation plan are specified in **`docs/strategy.md`**. Engineering requirements on top:

- Event-driven backtester replaying stored candles (and, when available, chain snapshots) through the same modules, scoring, risk and position manager.
- Fills: next bar open + slippage; buy-stop entries fill at max(stop price, open) when the bar trades through; overnight gaps through a stop fill at the open.
- If a bar touches both stop and target, assume stop first.
- Options in backtests: premiums modelled with Black-Scholes (`DECISION` in strategy §10); chain-based score items = 0 unless logged history exists; report results with and without those items.
- **Random-direction benchmark** for Modules 2 and 3 (100 seeded runs).
- In-sample / out-of-sample split; walk-forward; ±20% parameter sensitivity; both-halves check.
- Every backtest report lists the known limitations in strategy §10.

---

## 8. Risk manager

Implements strategy §7 exactly, plus:
- Daily caps per module (M1 5, M2 3, M3 2) applied after ranking by score.
- One-alert-per-stock rule (M2), M3 "after one loss → grade A only".
- Duplicate suppression (same underlying + direction within the module's window).
- **Kill switch** `/kill` → close all paper positions, halt alerts until `/resume`.
- Every decision (pass/reject + reason) written to `setups.risk_decision`.

---

## 9. Telegram

**Alerts:** formats in strategy §8 (index option, stock EOD, stocks-in-play), plus trigger hit, partial booked, stop moved, exit, daily/weekly stop hit, daily summary, token expiry, errors.
**Commands:** `/status`, `/positions`, `/pnl [today|week]`, `/pause [module]`, `/resume [module]`, `/kill`, `/took <alert_id> <price> [qty]`, `/skip <alert_id>`, `/exit <alert_id> <price>`.
**Rules:** owner chat ID only; queue with rate limiting; if more than 3 alerts fire in one minute, send one combined message.

---

## 10. Daily schedule (IST, trading days only)

| Time | Job |
|---|---|
| 08:30 | Refresh instruments, F&O universe snapshot, ban list, results calendar, holidays. Holiday → sleep. |
| 08:40 | Layer 0: daily trend state, expected move, VIX percentile → `market_context_daily`. |
| 08:45 | Pre-flight (DB, token + days to expiry, disk, clock, rate-limit budget). Telegram "ready"/"blocked". Load M1 watchlist (yesterday's alerts + open swing positions). |
| 09:00 | Warm-up candles. |
| 09:14 | Connect feed; subscribe universe + Nifty, Nifty futures, India VIX, sector indices. |
| 09:15 → 15:30, every 5 min | Option chain snapshots (Nifty weekly + M1 watchlist monthly) → `chain_metrics`. |
| 09:15 → | **M1 next-day trigger watcher**: entries, gap-skip rule, stops, partials, trails for open swing positions. |
| 09:30 | **M2 selection** (RVOL top 10, direction from first 15 minutes). OR levels fixed for M2 and M3. |
| 09:35–11:00 | M2 triggers on 5-minute closes. |
| 09:45 | **Day bias** fixed. |
| 09:45–12:30 | M3 Setup A. |
| 10:15–13:30 | M3 Setup B. |
| Every 5 min | Healthchecks.io ping. |
| 15:00 | Exit any option on its expiry day (strategy rule). |
| 15:10 | M3 hard exit. |
| 15:15 | M2 square-off. |
| 15:31 | Disconnect feed. |
| 15:50 | EOD candle reconciliation. |
| 16:00 | Fetch official daily candles → **M1 scan** (S1/S2/S3, scoring, instrument selector) → tomorrow's alerts. |
| 16:15 | Daily report (alerts by grade, paper P&L by module, your trades vs strategy, errors). Update `risk_state`. |
| 16:30 | `pg_dump` → Object Storage. |

---

## 11. Capacity and infrastructure

**Data volume (estimates):** 1-minute candles for ~200 stocks + indices since Jan 2022 ≈ 90–100M rows; with TimescaleDB compression roughly 5–15 GB. Chain snapshots ≈ 20–40k rows/day. Fits comfortably in 200 GB. Store 1m, 5m, 15m and daily; no raw ticks.

**Memory:** set PostgreSQL `shared_buffers` ≈ 2 GB and `effective_cache_size` ≈ 6 GB; app ≈ 1–2 GB. This also keeps memory use above Oracle's 20% idle threshold.

**Oracle server:** Ampere A1 2 OCPU / 12 GB, Ubuntu 24.04, home region ideally Mumbai/Hyderabad. Idle reclamation applies if CPU (p95), network and memory are all < 20% for 7 days: run 24/7 and monitor. Pay-As-You-Go conversion is commonly used to avoid reclamation (confirm with Oracle).

**Security:** SSH keys only; `ufw` + OCI security list allow only port 22; PostgreSQL never exposed; `unattended-upgrades`; `fail2ban`.

**Deploy:** `scripts/deploy.sh` (`git pull && docker compose up -d --build`). Compose services `app`, `db`; restart `unless-stopped`; health checks.

**Monitoring:** Healthchecks.io (10-minute grace in session) → Telegram; rotating logs (14 days); errors to `system_events` and Telegram.

---

## 12. Repository layout

```
algo-trader/
├── CLAUDE.md
├── PROJECT_BLUEPRINT.md
├── docs/
│   ├── strategy.md              # the owner's strategy, codeable form
│   └── decisions.md             # spike findings and design decisions
├── pyproject.toml / uv.lock / .python-version
├── .env.example  .gitignore  .pre-commit-config.yaml
├── Dockerfile  docker-compose.yml
├── config/config.yaml
├── migrations/
├── scripts/                     # backfill.py, deploy.sh, backup.sh
├── src/algo/
│   ├── core/        events.py, bus.py, settings.py, logging.py, clock.py, calendar.py, models.py
│   ├── data/        provider.py, upstox_provider.py, feed.py, candles.py, gaps.py, ratelimit.py
│   ├── reference/   instruments.py, universe.py, ban_list.py, sectors.py, corporate_events.py
│   ├── options/     chain_logger.py, chain_metrics.py, iv.py, black_scholes.py, contract_picker.py
│   ├── indicators/  swings.py, atr.py, ranges.py, rvol.py, rs.py, vwap.py
│   ├── context/     trend_state.py, day_bias.py, vix_state.py, expected_move.py
│   ├── modules/     base.py, m1_swing.py, m2_stocks_in_play.py, m3_nifty_options.py
│   ├── scoring/     scorer.py, tables.py
│   ├── risk/        risk_manager.py, sizing.py
│   ├── execution/   broker.py, paper_broker.py, position_manager.py, costs.py
│   ├── notify/      telegram_bot.py, formatters.py, commands.py
│   ├── scheduler/   jobs.py
│   ├── backtest/    replay.py, runner.py, random_benchmark.py, metrics.py, report.py
│   └── main.py
└── tests/           unit/, integration/, fixtures/
```

### `config/config.yaml` (shape)

```yaml
timezone: Asia/Kolkata
capital: 500000
modules:
  M1: {mode: paper, version: "1.0.0", grade_a: 7, grade_b: 5, daily_cap: 5}
  M2: {mode: paper, version: "1.0.0", grade_a: 7, grade_b: 5, daily_cap: 3}
  M3: {mode: off,   version: "1.0.0", grade_a: 7, grade_b: 5, daily_cap: 2}   # enabled in Phase 6
risk:
  per_alert_pct: {M1: {A: 1.0, B: 0.5}, M2: {A: 0.5, B: 0.25}, M3: {A: 0.5, B: 0.25}}
  daily_loss_pct: 2.0
  weekly_loss_pct: 4.0
  max_open_option_premium_pct: 10.0
  max_open_swing_positions: 6
  max_swing_per_sector: 2
  min_rr_after_costs: {option: 2.0, stock: 1.5}
universe:
  min_turnover_cr_20d: 50
  min_atr_pct: 1.5
chain_logger:
  interval_minutes: 5
  nifty_near_atm_strikes: 5
costs:
  equity_slippage_pct: 0.05
  option_slippage: {ticks: 1, pct_of_premium: 0.5}
  # statutory rates live in costs.py with source + effective-date comments
```

### `.env.example`

```
UPSTOX_ANALYTICS_TOKEN=
UPSTOX_API_KEY=
UPSTOX_API_SECRET=
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
DATABASE_URL=postgresql+asyncpg://algo:change_me@db:5432/trading
HEALTHCHECKS_PING_URL=
OCI_BACKUP_BUCKET=
```

---

## 13. Build phases and acceptance criteria

| Phase | Deliverable | Acceptance criteria |
|---|---|---|
| **0 · Foundation** | Repo, uv, ruff/mypy/pre-commit, Docker Compose (app + TimescaleDB), settings, logging, event bus, clock, trading calendar, Alembic baseline | `docker compose up` healthy on Mac (arm64); arm64 DB image confirmed; pytest green; missing secret fails startup loudly. |
| **1a · Data & reference** | Upstox provider, rate limiter, instruments, F&O universe, ban list, sectors, results calendar, India VIX; daily backfill (2010→ or earliest), 1-minute backfill (Jan 2022→) for universe + Nifty + Nifty futures; feed spike | Data for all universe symbols stored, no duplicates, resumable backfill; spike answers in `docs/decisions.md`; corporate-action handling decided. |
| **1b · Chain logger (early deploy)** | Option chain logger + `chain_metrics`, minimal Compose on Oracle with Healthchecks and backups | Runs unattended on Oracle for 5 trading days; snapshots every 5 min with < 1% missing. History now accumulates while the rest is built. |
| **2 · Indicators & context** | Swings (confirmed), ATR, NR7, ranges, RVOL, RS percentile, 52w ratio, VWAP (futures), expected move, VIX percentile, trend state, day bias | Unit tests on hand-built fixtures for each; explicit no-lookahead tests for swings and day bias. |
| **3 · Modules + backtest (M1, M2)** | M1 S1/S2/S3 + instrument selector, M2; scoring; replay backtester; costs; random benchmark (M2); reports | Reports per setup with all §7 checks; known limitations listed; owner reviews results before Phase 4. |
| **4 · Risk + position manager** | Module-aware risk, sizing, paper broker with partials/trails/time stops/gap fills, MFE/MAE, `risk_state` | Unit tests for every risk rule and exit type; backtests rerun through it with identical results to Phase 3 where rules overlap. `OWNER?` items resolved. |
| **5 · Telegram** | Alert formats, commands, batching, daily report | All commands work from phone; formats match strategy §8. |
| **6 · Module 3** | M3 Setups A/B, contract picker, chain-based scoring, Black-Scholes model, M3 backtest + random benchmark | M3 backtest report with and without chain scores; contract picker unit-tested against logged chains. |
| **7 · Full live on Oracle** | Live feed through all modules, trigger watcher, scheduler, reconciliation | 5 consecutive trading days with no unhandled errors; simulated disconnect recovers with no missing candles. |
| **8 · Paper alerts / forward test** | All modules paper; owner logs taken/skipped | Per-module go-live checks from strategy §9 (≥ 40 alerts/module). |
| **9 · Live execution (future)** | Live broker adapter, per module | Only after go-live checks pass and SEBI order-side requirements are met (static IP, daily 2FA, < 10 orders/sec, algo ID via broker, kill switches). Start at 25% size. |

---

## 14. Regulatory notes (India)

- SEBI retail algo framework (circular 4 Feb 2025) fully in force from **1 April 2026**.
- API **order placement** requires: registered app on a whitelisted **static IP**, daily 2FA login, order rate ≤ 10/sec without extra registration, algo ID tagging via the broker.
- This project currently **places no API orders** (data + alerts + manual trades), so these apply from Phase 9. Re-verify with the broker first.
- Not financial advice. The owner is responsible for compliance and trading decisions.

---

## 15. Engineering standards for Claude Code

1. One phase at a time; stop and report when acceptance criteria pass.
2. Never commit secrets.
3. Type hints everywhere; `mypy --strict` on `core`, `execution`, `risk`, `scoring`.
4. Tests first for money and rule logic (costs, sizing, P&L, exits, risk, scoring tables, swings). Money in `Decimal` or explicit paise rounding.
5. Timezone-aware datetimes only, via `core/clock.py` (injectable for replay).
6. Modules communicate via events and interfaces only.
7. External calls: timeouts, retries with backoff + jitter, shared rate limiter.
8. Structured logs with `module`, `setup_id`, `alert_id`, `instrument_key`.
9. Decisions recorded in `docs/decisions.md`.
10. Strategy numbers live in config or `scoring/tables.py`, never scattered in code.
11. When docs, this blueprint and `docs/strategy.md` disagree, stop and ask the owner.

---

## 16. Sources

- Upstox Analytics Token — https://upstox.com/developer/api-documentation/analytics-token/
- Upstox Access Token Request API — https://upstox.com/developer/api-documentation/access-token-request/
- Upstox Market Data Feed V3 — https://upstox.com/developer/api-documentation/v3/get-market-data-feed/
- Upstox Historical Candle Data V3 — https://upstox.com/developer/api-documentation/v3/get-historical-candle-data
- Upstox Intraday Candle Data V3 — https://upstox.com/developer/api-documentation/v3/get-intra-day-candle-data
- Upstox Expired Instruments API — https://upstox.com/developer/api-documentation/announcements/expired-instruments-api
- Upstox Expired Historical Candle Data — https://upstox.com/developer/api-documentation/get-expired-historical-candle-data
- Upstox option chain rate limit (community) — https://community.upstox.com/t/option-chain-rate-limit/12564
- Upstox Python SDK — https://github.com/upstox/upstox-python
- Upstox Market Holidays & Timings (SDK) — https://upstox.github.io/upstox-python/docs/MarketHolidaysAndTimingsApi.html
- Upstox API rate limits (Chittorgarh) — https://www.chittorgarh.com/broker/upstox/api-for-algo-trading-review/33/
- Oracle Always Free resources — https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm
- TimescaleDB Docker image — https://hub.docker.com/r/timescale/timescaledb
- TA-Lib on PyPI — https://pypi.org/project/TA-Lib/
- APScheduler releases — https://releasealert.dev/pypi/APScheduler
- SEBI retail algo framework (Fyers) — https://support.fyers.in/portal/en/kb/articles/what-are-the-new-sebi-rules-for-retail-algo-trading-from-april-01-2026
- SEBI retail algo framework (Angel One) — https://www.angelone.in/news/sebi-new-rules-for-retail-algo-trading-key-changes-retail-traders-can-expect
- Healthchecks.io — https://healthchecks.io/about
