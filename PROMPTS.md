# Claude Code Prompts — Algo Trader

## Run-to-gate mode (default)

CLAUDE.md authorises Claude Code to move through phases on its own and stop only at hard gates. You normally need just two prompts.

**Start (once):**
```
Read CLAUDE.md, PROJECT_BLUEPRINT.md, docs/strategy.md and PROMPTS.md in full. Work in run-to-gate mode as defined in CLAUDE.md, starting with Phase 0. Use each phase's prompt below as its specification. Log every phase report to docs/progress.md. Stop only at the hard gates listed in CLAUDE.md.
```

**Resume (after any gate, break or new session):**
```
Read CLAUDE.md, docs/progress.md and docs/decisions.md. Determine the current phase from them and the git log, then continue in run-to-gate mode. [Add any gate answer here, e.g. ".env is filled" or "backtest reviewed: proceed" or the OWNER? answers.]
```

The per-phase prompts below are the specifications Claude Code follows. You can also paste one manually to run a single phase.

---

## Phase 0 — Foundation

```
Read CLAUDE.md, PROJECT_BLUEPRINT.md and docs/strategy.md in full.

Execute Phase 0 (Blueprint §13) only.

Scope:
- Repo scaffold exactly per Blueprint §12 (src/algo/* packages with empty modules where needed).
- uv project (Python 3.12), pyproject.toml with pinned deps from Blueprint §2; ruff, mypy, pytest, pre-commit configured.
- Dockerfile (multi-stage, arm64-compatible) and docker-compose.yml with services app and db (timescale/timescaledb:latest-pg17), named volume, healthchecks, restart unless-stopped. DB not published to host except via an explicit dev override file.
- core/: settings (pydantic-settings, fails fast on missing secrets), JSON logging, clock (injectable, tz-aware), trading calendar interface, event dataclasses from Blueprint §3.2, async in-process event bus.
- Alembic configured; baseline migration creating the TimescaleDB extension.
- .env.example, .gitignore (must exclude .env), config/config.yaml per Blueprint §12, docs/decisions.md.
- Unit tests for settings validation, clock, event bus.

Process: produce a plan (file list, dependencies with versions, commands) and wait for approval. Then implement.

Done when: Phase 0 acceptance criteria in Blueprint §13 pass, including confirming the db image runs on arm64. Report results and stop. Do not start Phase 1a.
```

---

## Phase 1a — Data and reference data

```
Phase 0 is complete. Execute Phase 1a (Blueprint §13) only.

Order of work:
1. Feed spike: connect to Upstox Market Data Feed V3 with the Analytics Token (full mode) for Nifty 50, Nifty current-month future, India VIX and 3 F&O stocks. Answer the 5 spike questions in Blueprint §4 with evidence; record in docs/decisions.md. Stop and report findings before step 2.
2. data/: MarketDataProvider protocol, UpstoxProvider (historical v3, intraday v3, holidays/timings), shared async token-bucket rate limiter honouring per-second, per-minute and per-30-minute limits, retries with backoff and jitter.
3. reference/: instruments master loader, daily F&O universe snapshot (turnover_20d, atr_pct), ban list, sector map, corporate events — with fallbacks per strategy §11.
4. storage/: SQLAlchemy models + Alembic migrations for instruments, fno_universe_daily, sectors, corporate_events, candles (hypertable, unique key, compression policy), system_events.
5. scripts/backfill.py: resumable, idempotent backfill — daily candles (earliest available) and 1-minute candles from 2022-01-01 for the F&O universe, Nifty 50, Nifty futures (continuous by roll), India VIX and sector indices. Progress tracking and restart from last completed chunk.
6. Corporate-action handling decision based on the spike; implement adjustment if Upstox data is unadjusted.

Constraints: no secrets in code or logs; all timestamps UTC; upserts only.

Done when: Phase 1a acceptance criteria pass. Report row counts per timeframe, missing-data summary, backfill duration, and decisions made. Stop.
```

---

## Phase 1b — Option chain logger (early deploy to Oracle)

```
Execute Phase 1b (Blueprint §13) only.

Scope:
- options/chain_logger.py: every 5 min during session, snapshot Upstox option chain for Nifty current weekly expiry (per strategy rules) and a configurable watchlist of underlyings/expiries. Persist to option_chain_snapshots (hypertable, compression after 7 days).
- options/chain_metrics.py: compute strategy §5 metrics (overall PCR, near-ATM PCR, PCR change vs 09:30, call/put walls with zone merging, OI shift, ATM IV) into chain_metrics.
- scheduler/: APScheduler 3.11 jobs for trading-day detection and the logger window.
- Healthchecks.io ping, daily pg_dump to OCI Object Storage (scripts/backup.sh), restore script.
- Deployment: scripts/deploy.sh and docs/server-setup.md with exact commands for Ubuntu 24.04 on Oracle Ampere A1 (SSH keys only, ufw, fail2ban, unattended-upgrades, chrony, Docker, Postgres memory settings per Blueprint §11). I will run server commands myself.

Tests: metrics computed correctly on fixture chains; logger handles API errors and missed intervals without crashing.

Done when: acceptance criteria pass (5 trading days unattended, <1% missing snapshots). Report and stop.
```

---

## Phase 2 — Indicators and context

```
Execute Phase 2 (Blueprint §13) only.

Implement indicators/ and context/ exactly per strategy §0 and §1: confirmed swings (daily/15m/5m, confirmed at bar i+2), ATR(14) Wilder, NR7, range ratios, RVOL (09:15–09:30 vs 14-session mean), RS percentile across point-in-time universe, 52-week-high ratio, futures-based Nifty VWAP mapped to spot, expected daily move, VIX percentile (252d), daily trend state, 09:45 day bias, 5m/15m aggregation aligned to 09:15.

Write tests first using hand-built fixtures with known answers, including explicit no-lookahead tests (results at time t must not change when future bars are appended). Persist Layer 0 to market_context_daily.

Done when: all tests pass, mypy strict passes for these packages, and a script prints Layer 0 context for the last 20 trading days for review. Report and stop.
```

---

## Phase 3 — Modules 1 & 2, scoring, backtester

```
Execute Phase 3 (Blueprint §13) only.

Scope:
- modules/m1_swing.py: S1, S2, S3 and the instrument selector exactly per strategy §2 (16:00 scan on official daily candles; next-day entry rules; gap-skip).
- modules/m2_stocks_in_play.py per strategy §3.
- scoring/: tables.py (all score tables as data), scorer.py producing GradedSetup with breakdown; every evaluated setup stored in setups, including grade C.
- execution/costs.py: full Indian cost model (brokerage, STT, exchange charges, SEBI fee, stamp duty, GST) with rates, source and effective date in comments; unit tests with worked examples.
- backtest/: replay through the same event bus and modules; simple fill model (next bar open + slippage; stop-first on ambiguous bars; gap-through-stop at open); in-sample/out-of-sample split; walk-forward; ±20% parameter sensitivity; random-direction benchmark for M2 (100 seeded runs).
- Report generator (markdown + CSV) per module and setup: trades, win rate, mean R after costs, profit factor, max drawdown, Sharpe, by-grade breakdown, both-halves check, benchmark comparison, and the limitations from strategy §10.

Done when: reports generated for M1 and M2 over the full available history. Do not tune parameters. Report results and stop for my review.
```

---

## Phase 4 — Risk and position manager

```
Execute Phase 4 (Blueprint §13) only.

First, list every OWNER? item in docs/strategy.md and wait for my answers. Record them in docs/decisions.md and update docs/strategy.md.

Then implement:
- risk/: module-aware risk manager and sizing per strategy §7 and Blueprint §8 (per-grade risk, VIX half-size, daily/weekly loss stops, option premium cap, swing position and sector caps, min R:R after costs with M2 exemption, daily caps after ranking, M3 loss rule, duplicate suppression, kill switch). Persist decisions to setups.risk_decision and state to risk_state.
- execution/position_manager.py + paper_broker.py: OrderPlan execution supporting buy-stop entries with validity, partial exits, breakeven moves, trailing on confirmed swings, time stops (sessions and minutes), premium stops, dual stops (premium OR underlying close), hard exits, gap fills, MFE/MAE and R multiple.
- Re-run Phase 3 backtests through the full risk + position manager path.

Tests: one test per risk rule and per exit type, including edge cases.

Done when: tests pass and re-run backtests reconcile with Phase 3 where rules overlap (explain any differences). Report and stop.
```

---

## Phase 5 — Telegram

```
Execute Phase 5 (Blueprint §13) only.

Implement notify/ with python-telegram-bot v21+ (async): alert formats exactly matching strategy §8 (index option, stock EOD, stocks-in-play) plus trigger hit, partial booked, stop moved, exit, daily/weekly stop, daily report, token-expiry and error alerts. Commands per Blueprint §9, restricted to TELEGRAM_CHAT_ID. Outbound queue with rate limiting and batching (>3 alerts/minute → one message). /took, /skip and /exit write to manual_trades.

Tests: formatter snapshot tests for every alert type; command handlers with mocked bot; non-owner messages ignored.

Done when: acceptance criteria pass with a live test bot. Report and stop.
```

---

## Phase 6 — Module 3

```
Execute Phase 6 (Blueprint §13) only.

Implement modules/m3_nifty_options.py (Setups A and B, direction rules, limits) per strategy §4; options/contract_picker.py (expiry and delta-based strike selection from logged chains, cost gate); options/black_scholes.py for backtest premium modelling per strategy §10; chain-based scoring items from chain_metrics.

Backtest M3 on 5-minute data with modelled premiums, with and without chain-based score items (where logged history exists), plus the random-direction benchmark. Set M3 mode to paper only after the report is reviewed.

Done when: tests pass, contract picker validated against logged chains, and the M3 report is produced. Report and stop.
```

---

## Phase 7 — Full live pipeline on Oracle

```
Execute Phase 7 (Blueprint §13) only.

Wire the full live pipeline: feed → candles → context → M1 trigger watcher, M2, M3 → scoring → risk → paper position manager → Telegram, with the complete schedule in Blueprint §10, gap detection/backfill, EOD reconciliation, daily report and backups. Add a fault-injection test that drops the feed mid-session and verifies recovery with zero missing candles. Update docs/server-setup.md and deploy.

Done when: 5 consecutive trading days on Oracle with no unhandled errors, verified via system_events and Healthchecks. Report and stop.
```

---

## Phase 8 — Weekly forward-test review (repeat weekly)

```
Generate the weekly forward-test review for Phase 8: per module, alerts by grade, paper results (mean R after costs, profit factor, drawdown), grade A vs B, my taken/skipped trades vs strategy outcomes, data/system issues, and progress against the go-live checks in strategy §9. Do not change strategy parameters; list any proposed changes separately with evidence.
```

---

## Utility prompts

**Fix an error**
```
Error below. Identify the root cause, fix it, add a regression test, and confirm the full test suite passes.
[paste error]
```

**Verify a phase**
```
Audit the current code against Blueprint Phase [X] acceptance criteria and docs/strategy.md. List gaps, deviations and untested logic. Fix nothing yet.
```

**Resume after a break**
```
Read CLAUDE.md, PROJECT_BLUEPRINT.md, docs/strategy.md and docs/decisions.md. Summarise the current phase status from the code and git log, then continue the current phase.
```
