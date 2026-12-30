# Progress

Phase reports, newest last. Design decisions are in `docs/decisions.md`.

---

## Phase 0 — Foundation · complete · 2026-10-31

**Plan executed (run-to-gate mode; no approval wait):** scaffold per Blueprint §12, uv project with exact pins, quality tooling, multi-stage Docker image, Compose (`app` + `db`), `core/` (settings, logging, clock, calendar, models/events, bus), Alembic baseline, unit tests.

### Files
- Project: `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore`, `.dockerignore`, `.env.example`, `.pre-commit-config.yaml`
- Container: `Dockerfile`, `docker-compose.yml`, `docker-compose.dev.yml`, `scripts/entrypoint.sh`
- Config/migrations: `config/config.yaml`, `alembic.ini`, `migrations/env.py`, `migrations/script.py.mako`, `migrations/versions/0001_baseline.py`
- Code: `src/algo/core/{clock,calendar,models,events,bus,settings,logging}.py`, `src/algo/storage/db.py`, `src/algo/main.py`; docstring stubs for every other §12 module
- Tests: `tests/unit/test_{settings,clock,bus,calendar,models,logging}.py`, `tests/integration/test_database.py`
- Docs: `docs/decisions.md` (D-001 to D-014), this file. Starter docs moved to the repo root.

### How to run
```
cp .env.example .env            # set POSTGRES_PASSWORD and the matching DATABASE_URL
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run mypy src
uv run pre-commit install
docker compose up -d --build    # app + db; `docker compose ps` shows both healthy
```
DB from the Mac (dev only): `docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d`.

### Acceptance results
| Criterion | Result |
|---|---|
| `docker compose up` healthy on Mac (arm64) | **Pass.** `db` and `app` both `healthy`; app logged `ready` with TimescaleDB 2.31.0 after migration `0001` ran. |
| arm64 DB image confirmed | **Pass.** Manifest lists `linux/arm64`; the container reports `aarch64`, PostgreSQL 17.11. |
| pytest green | **Pass.** 55 unit tests passed; 1 integration test (live TimescaleDB on the Compose network) passed. |
| Missing secret fails startup loudly | **Pass.** With `DATABASE_URL` empty, the app logs `CRITICAL … Missing required secret(s): DATABASE_URL` and exits 2; the full entrypoint (Alembic) also refuses, with exit 1. Compose refuses to start if `POSTGRES_*` are unset. |
| Extra checks | ruff check + format clean; `mypy --strict` clean on all 71 source files; pre-commit hooks pass; SIGTERM gives a graceful shutdown (exit 0); the DB port is unpublished in the base Compose file and on 127.0.0.1 only in the dev override. |

All checks ran inside containers because uv is not installed on the Mac (D-002).

### Deviations from the Blueprint
- Config modes are quoted (`mode: "off"`) because YAML reads bare `off` as `false` (D-006).
- Log context goes through `ctx(module=…)` because `module` is a reserved LogRecord attribute (D-007).
- `.env.example` gains the `POSTGRES_*` variables (D-009). `storage/` package added (D-011). `OrderPlan.direction` added (D-012).

### Open issues
1. **uv is not installed locally** (hard gate 6: system software). Install with `brew install uv` or the official installer, then `uv sync && uv run pre-commit install`.
2. `timescale/timescaledb:latest-pg17` is a moving tag; pin it before the Oracle deploy (D-005).
3. Test-only Docker volumes are left from verification: `algo-p0test_pgdata`, `algo-p0test_applogs`, `algo-uv-cache`, `algo-dev-venv`, `algo-precommit-cache`. They are safe to remove with `docker volume rm …` when you choose.

### Next: Phase 1a, blocked on hard gate 1 (credentials)
Phase 1a starts with the Upstox feed spike, which needs the Analytics Token. Add it to `.env`:
```
UPSTOX_ANALYTICS_TOKEN=<token from the Upstox developer console → Analytics Token>
```
Also confirm `.env` has a real `POSTGRES_PASSWORD` and the matching `DATABASE_URL`. Then resume with: "Read CLAUDE.md, docs/progress.md and docs/decisions.md … .env is filled".

---

## Phase 1a — Data & reference data · step 1 (feed spike) · STOPPED at hard gate 7 · 2026-10-31

**Files:** `scripts/spike_rest.py`, `scripts/spike_feed.py`, `docs/decisions.md` (D-015 to D-021); ruff per-file ignores for the spike scripts.

**How to run:** `uv run python scripts/spike_rest.py`; `uv run python scripts/spike_feed.py --seconds 900` (during market hours).

**Spike answers (Blueprint §4):**
| Q | Answer | Evidence |
|---|---|---|
| 1 `I1` behaviour | **Pending live session.** Feed connects and decodes; snapshot `I1` stamps fall after 15:30, so candles must be clipped to the session. | D-015 |
| 2 Adjusted? | **Yes**, daily and 1-minute are both split/bonus-adjusted. No adjustment code; a weekly drift check re-backfills a symbol after a new corporate action. | D-016 |
| 3 Timestamps | Candle **open** time, IST offset; daily stamped 00:00 IST. | D-017 |
| 4 Limits / chain fields | 50/s, 500/min, 2,000/30 min. The chain has full per-side quotes, OI and greeks, and needs explicit expiry dates. Backfill takes about 3 h, not 30 min. | D-018 |
| 5 Daily = official close? | **Yes** (8 of 8 where close ≠ last). When the same-day candle becomes available is still to be checked on Monday. | D-019 |

**Deviation found (hard gate 7):** Blueprint Phase 1a asks for Nifty-futures 1-minute history from Jan 2022 "continuous by roll". The expired-contract API is Upstox Plus only (confirmed 401 `UDAPI1149`), so free history only starts at the live contracts' listing (~Aug 2026). Only M3 Setup B's futures VWAP backtest is affected.

**Owner decision needed: Nifty futures history for M3 Setup B backtests**
- **A. Log forward only (recommended, free).** Backfill the live contracts now (~2 months), store futures 1-minute candles daily from here on, and backtest Setup B only on that window. Setup B's 2022→ backtest is listed as a limitation; Setup A is backtested over the full history.
- **B. A + an ETF proxy for history.** Also backtest Setup B from 2022 using NIFTYBEES (Nifty ETF, has volume and 1-minute history) VWAP mapped to spot, clearly labelled as a proxy, with live still using futures VWAP.
- **C. Buy Upstox Plus.** It unlocks expired futures and options candles (also the existing `OWNER?` item for validating M3 premiums). Paid, and it changes the token/plan setup.

**Also pending (no decision needed):** Q1 and the same-day daily-candle timing need a live session (Mon 2 Nov). I'll run `spike_feed.py` on the next resume during market hours, ideally 09:20–11:00 IST.

**Next once answered:** Phase 1a steps 2–6 (provider + rate limiter, reference data, storage + migrations, resumable backfill, corporate-action drift check). The full 1-minute backfill takes about 3 hours of wall time because of the 30-minute cap.

---

## Phase 1a — Data & reference data · COMPLETE · 2026-10-31

**Files:**
- `src/algo/data/`: `provider.py`, `upstox_provider.py`, `ratelimit.py`, `backfill.py`, `gaps.py`, `corporate_actions.py`, `runtime.py`.
- `src/algo/reference/`: instruments, universe, ban list, sectors, corporate events, `refresh.py`.
- `src/algo/storage/models.py`, `repo.py`; `migrations/versions/0002_data_reference.py`.
- `scripts/`: `backfill.py`, `refresh_reference.py`, `drift_check.py`, `data_report.py`.
- Tests: unit tests for the rate limiter, provider, reference data and backfill; integration tests for storage.
- `config/config.yaml` has a new `data:` section. Also changed: `Dockerfile` (copies `scripts/`), `.gitignore` (D-030).

**How to run:**
- Backfill: `docker compose run --rm app python scripts/backfill.py [--plan | --only KEY… --timeframes 1d --refetch | --compress]`. Safe to interrupt; a re-run is incremental.
- Reference data: `docker compose run --rm app python scripts/refresh_reference.py`
- Coverage report: `docker compose run --rm -v "$PWD/reports:/app/logs/reports" app python scripts/data_report.py --out /app/logs/reports/data_coverage.md`
- Drift check: `docker compose run --rm app python scripts/drift_check.py`

**Results:**
| Timeframe | Rows | Instruments | Range (IST) |
|---|---|---|---|
| 1d | 1,019,563 | 236 (218 F&O stocks, Nifty 50, India VIX, 16 sector indices) | 2000-01-01 → 2026-10-30 |
| 1m | 94,892,957 | 222 (218 F&O stocks, Nifty 50, 3 listed Nifty futures) | 2022-01-03 → 2026-10-30 |

- **Duplicate keys:** 0.
- **Backfill:** 13,357 chunks in 3 h 31 min (12,634 s), 0 failed, kept under the 2,000-per-30-minute cap. The six series with one bad row each were re-fetched and repaired (D-026).
- **Universe snapshot for 2 Nov:** 210 of 218 F&O stocks are eligible. 2 stocks are in the ban list (KAYNES, SAIL).
- **Sectors:** 218 stocks map to 18 sectors. **Events:** 962, mostly quarterly results.
- **Checks:** ruff and mypy are clean; 105 unit tests pass; 5 integration tests pass on a throwaway migrated TimescaleDB.

**Missing-data summary** (full table in `reports/data_coverage.md`, which is not committed):
- **1-minute, since 2022:**
  - Every stock has every session except FORCEMOT, which has a 76-session gap (D-028).
  - Liquid stocks have 6–7 "short" sessions. These are the Muhurat and special sessions and the 330-bar day of 2023-07-20 (D-029).
  - Illiquid names have more short sessions, because Upstox omits minutes with no trades: GVT&D 269, PGEL 92, ANANDRATHI 60, 360ONE 25, INOXWIND 19, GODFRYPHLP 10.
- **Daily, since 2022:** FORCEMOT is the only stock missing sessions.
- **Daily, before 2022:**
  - Stocks with history from 2003 miss about 46 Nifty dates. These are mostly 2004 Saturdays and special sessions where only the index has a bar.
  - Seven stocks have pre-listing junk (D-028).
- **Nifty futures:** only the listed contracts have history, from 26 Aug 2026 (D-021, D-022).

**Decisions:**
- D-022: owner option A.
- D-023: password encoding.
- D-024: sliding-window rate limiter.
- D-025: reference-data sources.
- D-026: repairing defective candles.
- D-027: backfill design.
- D-028: pre-listing junk.
- D-029: bars outside the session.
- D-030: `.gitignore` fix.
- Corporate actions: Upstox data is already adjusted (D-016), so a weekly drift check re-backfills a symbol when its closes drift.

**Deviations from the blueprint:**
1. Nifty futures history is forward-only, not "continuous by roll" from 2022 (D-021, D-022).
2. The rate limiter is a sliding window, not a token bucket (D-024).
3. Daily history goes back to 2000, earlier than the blueprint's 2010.
4. The data package was missing from the Phase 0 commit; it is included in this commit (D-030).

**Open issues:**
1. **Spike Q1 (live `I1` behaviour) and same-day daily-candle timing** need a market-hours session. Planned for Mon 2 Nov, 09:20–11:00 IST, with `scripts/spike_feed.py --seconds 900`.
2. **Phase 2 loaders must apply D-028 and D-029** (continuous segment only; clip to the 09:15–15:29 session) before any backtest.
3. **From earlier phases:**
   - Install uv locally.
   - Pin the DB image before the Oracle deploy.
   - Optionally remove the test volumes (`algo-p0test_*`).

---

## Phase 1b — Option chain logger · CODE COMPLETE · server live 2026-11-01; 5-day acceptance from Mon 2 Nov · 2026-10-31

**Files:**
- `src/algo/options/`: `chain.py` (model + Upstox parser), `chain_metrics.py` (§5 metrics), `chain_logger.py` (targets + 5-minute cycle).
- `src/algo/scheduler/`: `jobs.py` (APScheduler 3.11 jobs), `session.py` (trading-day detection), `healthchecks.py`.
- `src/algo/main.py` now runs the scheduler.
- `UpstoxProvider.option_chain`; storage models and repo functions for chains; `migrations/versions/0003_option_chain.py` (`option_chain_snapshots` hypertable, compressed after 7 days; `chain_metrics`).
- `scripts/`: `chain_snapshot.py`, `chain_report.py`, `deploy.sh`, `backup.sh`, `restore.sh`.
- `docker-compose.oracle.yml`; `docker-compose.yml` (pinned DB image, log rotation); `.env.example`; `docs/server-setup.md`.
- Tests: `tests/unit/test_chain_metrics.py`, `tests/unit/test_scheduler.py`, `tests/integration/test_chain_logger.py`, and a real Nifty chain fixture.

**How to run:**
- **Locally:** `docker compose up -d`. The app now logs chains on trading days, so keep the Mac awake 09:15–15:30 IST until the server is live.
- **One snapshot now:** `docker compose run --rm app python scripts/chain_snapshot.py [--targets]`.
- **Coverage report:** `… python scripts/chain_report.py --days 7`.
- **Server:** follow `docs/server-setup.md`.

**Test and acceptance results:**
- **Checks:** ruff, format and mypy strict are clean (80 source files); 135 unit tests and 7 integration tests pass; the pre-commit hooks pass.
- **Unit tests:**
  - Metrics: hand-built fixtures (walls and zone merging, uneven strikes, PCR, ATM IV with `iv=0`, bullish/bearish/none OI shift, PCR change) and the real Nifty chain.
  - Scheduler: slot flooring, the M1 expiry rule including a holiday, holiday filtering, NSE session choice, Muhurat session, caching, fallback when the API is down, health status and pings.
- **Integration test:** 50 rows per slot; a failing target is isolated and recorded; re-running the same slot is idempotent; the PCR-change baseline reloads from the DB; target selection uses the master and the universe.
- **Migration:** 0003 upgrades, downgrades and re-upgrades cleanly.
- **Live smoke test (31 Oct):**
  - All 17 targets snapshotted with real data (2 Nifty expiries + 15 stocks at the 23 Nov expiry, 1,332 rows). The values were sane: walls on round strikes, stock ATM IV 18–30%.
  - The weekend rows were deleted afterwards.
  - The restarted local app found today (Saturday) closed.
- **Backup and restore:** tested end to end (D-033).
- **Acceptance (5 trading days unattended on Oracle, < 1% missing): pending.** It needs the server (hard gate 2).

**Decisions:** D-031 (chain definitions), D-032 (scheduler), D-033 (deployment and backups), D-030 update.

**Deviations:**
1. **Deploy:** `git archive` over SSH instead of `git pull` (no Git remote).
2. **M1 watchlist stand-in:** top-15 turnover stocks until Module 1 exists.
3. **Nifty expiries:** two logged, not one.
4. **Extra files beyond Blueprint §12:** `options/chain.py`, `scheduler/session.py`, `scheduler/healthchecks.py`.

**Open issues:**
1. **Hard gate 1, credentials:** `HEALTHCHECKS_PING_URL` is set locally (31 Oct); the optional `HEALTHCHECKS_BACKUP_PING_URL` and `OCI_BACKUP_BUCKET` are still needed. They go into the server's `.env`; see `docs/server-setup.md` §4–6.
2. **Hard gate 2, server work:** the owner runs `docs/server-setup.md` §1–9, then the 5-trading-day acceptance runs.
3. **Spike Q1 and same-day daily-candle timing:** still due on Mon 2 Nov during market hours.
4. **Upstox token expiry warnings** (Blueprint §4, 30 and 7 days): belong to the pre-flight job (Phase 7) and are not built yet.

---

## Phase 2 — Indicators and context · COMPLETE · 2026-10-31

**Files:**
- `src/algo/indicators/`: `swings.py` (the one confirmed-swing rule), `ranges.py` (NR7, range ratio, close location, inside day, 52w-high ratio, SMA volume, opening range), `rvol.py`, `rs.py`, `vwap.py` (session VWAP, current-month future, mapping to spot). `atr.py` is unchanged and now tested against TA-Lib.
- `src/algo/context/`: `trend_state.py`, `day_bias.py`, `vix_state.py`, `expected_move.py` (incl. the 1.2 × target cap), `layer0.py`, `service.py` (load, compute, store).
- `src/algo/data/candles.py`: session clipping (D-029), the continuous-segment rule (D-028), 5m/15m aggregation aligned to 09:15 with closed-bars-only.
- Config: `indicators:` and `context:` sections. Storage: `market_context_daily` (`migrations/versions/0004_market_context.py`), `repo.upsert_layer0` and `repo.load_market_context`.
- Scheduler: Layer 0 at 08:40 and the day bias at 09:46, each with a startup re-run (D-035).
- `scripts/context_report.py`.
- Tests: `tests/unit/test_indicators.py`, `tests/unit/test_context.py`, `tests/unit/candle_factory.py`, `tests/integration/test_market_context.py`.

**How to run:**
- **Report (prints and stores the last N sessions):** `docker compose exec app python scripts/context_report.py --days 20 [--dry-run] [--out reports/context.md]`.
- **Live:** the app computes Layer 0 at 08:40 and the bias at 09:46 IST on trading days.

**Test and acceptance results:**
- **Checks:** ruff, format and mypy strict are clean (82 source files). 168 unit tests and 8 integration tests pass. Migration 0004 upgrades, downgrades and re-upgrades cleanly.
- **Known-answer fixtures:** every indicator and context function has one, e.g. swing indices and confirmation bars, NR7 sequence, range ratio 1.5/21, RS percentiles with ties, VWAP reset per session, basis mapping, expected move 225, VIX mid-rank, up/down/mixed trend including the immediate flip, and day bias up/down/neutral at the threshold.
- **No-lookahead tests:**
  - Swings: on a 120-bar random walk, for every *t*, the prefix result equals the full-series result filtered by confirmation.
  - ATR, session VWAP and 5m aggregation: prefix results equal full results at every *t*.
  - Opening range: unchanged when bars after 09:30 are added.
  - Day bias: unchanged when bars after 09:45 are dropped or rewritten.
  - Layer 0: identical with or without candles from the day and later.
- **Real data (local DB):** Layer 0 for 1–30 Oct 2026 printed and stored (20 rows).
  - Spot checks: expected move 22,620.5 × 13.49/100/16 = 190.7 ✓.
  - Bias: 09:45 spot = the 09:44 1m close (22,961.6 on 30 Oct), with the 09:45 bar excluded ✓.
  - Swings: an independent pandas calculation gives the same last two swing highs and lows ✓.
  - Trend went down → mixed on 16 Oct (close above the latest swing high) → up on 23 Oct.
  - The 20 Oct holiday is absent ✓.

**Decisions:** D-034 (definitions), D-035 (jobs and storage).

**Deviations:**
1. **Extra files beyond Blueprint §12:** `context/layer0.py`, `context/service.py`, `tests/unit/candle_factory.py`.
2. **Extra `market_context_daily` columns:** `data_through`, `nifty_prev_close`, `vix_state`, `spot_0945`, `computed_at` and `bias_at`, so a stale or missing input is visible.
3. **ATR:** stays our own Wilder code, verified equal to TA-Lib, rather than calling TA-Lib directly.

**Open issues:**
1. **09:46 bias job, live check on Mon 2 Nov:** it relies on the intraday endpoint returning the 09:44 bar by 09:46.
2. **08:40 Layer 0, live check on Mon 2 Nov:** it relies on the previous session's daily candle being published by then (D-019). Stale data is flagged.
3. **VWAP has no backtest history:** it can only be computed where Nifty-futures 1m candles exist, i.e. the listed contracts and data logged forward (D-022).

---

## Phase 3 — Modules 1 & 2, scoring, costs, backtester · COMPLETE · waiting at hard gate 3 (owner review) · 2026-10-31

**Files:**
- `src/algo/modules/`: `base.py` (TradePlan, Module, ModuleStage), `m1_swing.py` (S1/S2/S3, instrument selector, plans), `m2_stocks_in_play.py` (09:30 selection, OR trigger, plan, benchmark twin).
- `src/algo/scoring/`: `tables.py` (the §6 tables as data), `scorer.py` (breakdown, grading, ScoringStage).
- `src/algo/execution/costs.py`: the full Indian cost model, with sources and effective dates.
- `src/algo/backtest/`: `data.py` (loaders), `replay.py` (bus pipeline), `simulator.py` (fill model, settle), `runner.py` (M1/M2 runs), `metrics.py`, `random_benchmark.py`, `report.py`.
- Storage: `setups` and `backtest_runs` (`migrations/versions/0005_setups_backtests.py`). Config: `m1:` and `m2:` parameter sections. `Candle` gets `slots`.
- `scripts/backtest.py`.
- Tests:
  - Unit: `test_costs.py`, `test_scoring.py`, `test_simulator.py`, `test_modules.py`, `test_metrics.py`.
  - Integration: `test_backtest_data.py` (SQL opening window = Python functions; setups stored).

**How to run:** `uv run python scripts/backtest.py --module all [--from …] [--to …] [--no-sensitivity] [--out reports/backtest]`. Locally I ran it in the dev container on the compose network; it takes about 3 minutes for everything. The reports go to `reports/backtest/m1_report.md` and `m2_report.md`, with a trades CSV for each.

**Tests and checks:** ruff, format and mypy strict are clean (84 source files). 209 unit tests and 10 integration tests pass, including:
- **Costs:** worked examples for intraday, option and delivery legs.
- **Scoring:** table maximums and penalties.
- **Fill model:** one test per rule (gap skip, fill at the level or the open, stop cap from the fill, stop-first, gap through the stop, partial plus trail, time stop, S2 close exit, max sessions, short mirror, breakeven, 15:15 exit, invalid risk, settlement).
- **Modules:** S1, S3, selector, M2 selection, trigger window, bias timing.
- **Pipeline:** a replay through the bus.

**Hand check:** RVNL S1 on 10 Jan 2024 was re-derived from the raw candles: base high 189, entry at the 200.75 open within 1 ATR, stop capped at 1.5 ATR, 251 shares at ₹2,500 risk, the 2R target hit on 15 Jan.

**Results (grades A + B, R after costs, every setup taken, no Phase 4 caps):**

| Module | Period | Trades | Win % | Mean R | PF | Grade A mean R | Halves | Benchmark |
|---|---|---|---|---|---|---|---|---|
| M1 | 2010 → Oct 2026 | 14,067 | 40.8 | −0.056 | 0.89 | −0.034 (B −0.064) | −0.127 / +0.014 | n/a |
| M1 S1 | | 3,809 | 35.9 | −0.030 | 0.97 | | | |
| M1 S2 | | 9,134 | 44.0 | −0.045 | 0.88 | | | |
| M1 S3 (underlying) | | 1,124 | 32.2 | −0.240 | 0.64 | | | |
| M2 | Jan 2022 → Oct 2026 | 2,477 | 23.1 | −0.112 | 0.85 | +0.170 (n = 131) | −0.045 / −0.180 | beats p95 (−0.130) |
| M2 longs / shorts | | 1,581 / 896 | 20.3 / 27.9 | −0.172 / −0.007 | 0.77 / 1.01 | | | |

- **M1:** profitable in 2014 and 2020–2023 (best 2023 at +0.143), negative in 2024–2026. The ±20% sensitivity moves mean R by at most 0.008, so the result isn't fragile to these parameters, but it is negative.
- **M2:** grade A is the only positive sample (131 trades). Shorts are about break-even and longs lose. It beats the random-direction benchmark, but both are negative after costs.
- **Strategy §9.5 checks:** both modules fail mean R > 0.2, PF > 1.3 and both-halves-positive. Grade A beats grade B in both modules.
- **Drawdown:** the 8% drawdown check isn't meaningful until the Phase 4 caps exist.

**Decisions:** D-036 (rule readings), D-037 (backtester).

**Deviations:**
1. **Pipeline shape:** M1 publishes its 16:00 scan's setups to the bus rather than one `CandleEvent` per stock per day. M2 replays 5m candle events.
2. **S3:** has no expression in backtests (unknown IV), so it is tested on the underlying only.
3. **Benchmark:** for M2 only; M3 comes in Phase 6.
4. **Extra files:** `backtest/simulator.py` and `backtest/data.py` are beyond Blueprint §12.

**Open issues, for the owner's review (hard gate 3):**
1. **No module shows an edge after costs.** No parameters were tuned, as the prompt requires. The owner decides how to proceed, e.g.:
   - review the rule readings in D-036, especially how often S2 triggers (about 2.4 a day, re-triggering within one pullback);
   - see whether Phase 4's caps, duplicate suppression and minimum R:R change the picture;
   - restrict to grade A;
   - drop S3 or M2 longs;
   - paper-trade as planned (D-022).
2. **Cost drag:** about 0.07R per trade for M1 and 0.09R for M2.
3. **Phase 4 next:** hard gate 4 (the `OWNER?` items) follows the review.

**Owner review outcome (2026-10-31):** the owner asked to raise the win rate without stricter filters and to continue to paper trading.
- **Adopted v1.1 (D-038):** M1 without S3; M2 books half at +1R, with the stop capped at 0.5 ATR. Both improved the in-sample and out-of-sample periods.
- **Full v1.1 results (A + B):**
  - **M1:** win rate 41.6% (v1.0: 40.8%), mean R −0.040 (−0.056).
  - **M2:** win rate 46.8% (23.1%), mean R −0.069 (−0.112), max drawdown in R 182 (299).
- **Still short of the §9.5 thresholds.** Paper trading, Phase 8, is the validation.
- **Next:** Phase 4, which starts at hard gate 4 (the `OWNER?` items).

---

## Phase 4 — Risk and position manager · COMPLETE · 2026-10-31

**Owner gate:** the `OWNER?` items were answered and recorded (D-039): calm VIX scores 0, alerts show score/max, S3 stays off, no Upstox Plus for now.

**Files:**
- `src/algo/execution/`: `position_manager.py` (incremental `Position` engine) and `paper_broker.py`. `backtest/simulator.py` now runs on the engine.
- `src/algo/risk/`: `sizing.py` and `risk_manager.py`.
- `src/algo/backtest/portfolio.py`, plus `write_portfolio_report` in `report.py`.
- Storage: `risk_state` (`migrations/versions/0006_risk_state.py`), `repo.record_risk_decisions` and `repo.upsert_risk_state`.
- Config: `risk.vix_stressed_option_mult` and `risk.duplicate_window_minutes`.
- Tests: `test_risk.py` (18, one per rule plus sizing), `test_position_manager.py` (6), and an integration test for decisions and risk state.

**How to run:** `scripts/backtest.py` now also writes `reports/backtest/m1_portfolio.md` and `m2_portfolio.md`.

**Tests:** ruff, format and mypy strict are clean. 233 unit tests and 11 integration tests pass.

**Reconciliation with Phase 3:**
- The engine refactor reproduced every Phase 3 trade byte-for-byte.
- In the portfolio run, 1,895/1,895 M1 and 2,166/2,166 M2 trades have the same price outcome as Phase 3. R after costs differs by −0.0007R (M1) and 0.0000R (M2), only because sizing uses the estimated entry.

**Portfolio results (strategy v1.1, each module its own ₹5 lakh account):**

| Module | Trades | Win % | Mean R | PF | Main rejections |
|---|---|---|---|---|---|
| M1 | 1,895 | 40.1 | −0.017 | 1.00 | 6-position cap 11,997, duplicate 3,022, sector 492 |
| M1 S1 only | 814 | 36.1 | **+0.056** | 1.11 | |
| M2 | 2,166 | 46.9 | −0.071 | 0.85 | daily cap 292 |

- **M1 by year:** positive in 2014, 2017 and 2019–2025, with 2020–2024 at +0.11 to +0.24R. 2010–2018 was mostly negative, with 2011 and 2015 the worst.
- **M2:** the cap of 3 a day barely changes it. Shorts are at break-even (−0.014R); longs lose (−0.104R).
- **§9.5 checks:** still not met. The drawdown in % of capital is large because a near-zero-edge system has long losing stretches (M1 −148R over 2010–2019).

**Deviations:**
1. **Separate accounts in the backtest:** modules run as separate accounts (D-040); live shares one risk state.
2. **Ranking:** M2/M3 rank only the setups that arrive on the same bar; later setups are first-come.

**Open issues:**
1. **The modules' edge is unproven.** Paper trading (Phase 8, owner option 4) is the validation.
2. **Possible future step for M1:** M1's edge sits in S1 and in recent years; restricting to S1 is a strategy change that needs the owner.
3. **Phase 5 (Telegram) needs credentials (hard gate 1):** `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env`.

**Strategy review round 2 (2026-11-01, owner request; D-041):**
- **Tested:** five candidates fixed in advance, plus in-sample bucket analysis of market-regime features (no usable signal).
- **Adopted — M2 v1.2:** shorts only. Longs are logged but rejected with `direction_disabled`.
  - Capped portfolio: win rate 46.9% → **50.5%**, mean R −0.071 → **−0.008** (≈ break-even).
  - By year: 2022 +0.046, 2023 −0.013, 2024 +0.141, 2025 −0.090, 2026 −0.096.
- **Rejected:**
  - S2 near the 20-DMA: better uncapped, worse in the capped portfolio.
  - Breakeven after target.
  - 5-minute trail.
  - The published US 5-minute ORB, which failed in India (win rate 15.5%, −0.26R / −0.44R) because a 0.1-ATR stop is swamped by costs.
- **M1 stays at v1.1:** capped portfolio −0.017R; positive in 2019–2025 (+0.13R in 2020–2026).
- **Side fix:** the M2 intraday cache key now includes the trail timeframe.
- **Tests:** 235 unit tests pass.

---

## Phase 5 — Telegram · COMPLETE · 2026-11-01

**Files:**
- `src/algo/notify/`: `formatters.py` (every alert and event format), `commands.py` (owner-only router), `control.py` (live command actions), `telegram_bot.py` (Outbox, ErrorForwarder, TelegramService) and `report.py` (daily report data).
- `main.py` starts the bot. ServiceJobs holds the live RiskManager and PaperBroker and runs the 16:15 daily report.
- Risk manager: `/pause` and `/resume`.
- Storage: `alerts` and `manual_trades` (`migrations/versions/0007_alerts_manual_trades.py`).
- `scripts/telegram_test.py`.
- Tests: `test_telegram.py` (56: snapshots of 13 formats, HTML validity, commands, outbox batching, rate limit and retry, error forwarding), `tests/fixtures/telegram/`, `tests/integration/test_telegram_control.py`.

**How to run:**
- The bot runs inside the app whenever `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are set.
- Sample messages: `PYTHONPATH=. uv run python scripts/telegram_test.py`.

**Tests:** ruff and mypy strict are clean. 292 unit tests and 12 integration tests pass.

**Acceptance (live bot @AravkumarrBot, 31 Oct–1 Nov):**
- All 14 sample messages were delivered in Telegram HTML mode.
- From the owner's phone, `/status` answered with the live state. `/pause`, `/kill` and `/resume` were recorded in `system_events`. `/took 2026-11-01-M1-99 199.35 500`, `/exit … 219` and `/skip …` were recorded in `manual_trades`.
- First-run issue: "Chat not found" until the owner opened the bot and pressed Start (a Telegram requirement).

**Decisions:** D-042.

**Deviations:**
1. **Formats:** designed from the strategy §8 field list, because the PDF examples aren't in the repo.
2. **Extra files beyond Blueprint §12:** `notify/control.py` and `notify/report.py`.

**Open issues:**
1. **Wiring:** alerts and position events are sent once Phase 7 connects modules → risk → broker → Telegram. Today the bot answers commands, forwards errors and sends the 16:15 daily report.
2. **Token expiry warnings:** the format exists; the trigger is part of Phase 7's 08:45 pre-flight.

**Oracle (owner, 1 Nov):** the server setup per `docs/server-setup.md` is complete and the app is healthy. The Mac app is stopped and the server runs the bot and chain logger. Phase 1b acceptance (5 trading days, < 1% missing) starts Monday 2 Nov.

---

## Phase 6 — Module 3 · COMPLETE · owner approved M3 for paper (D-044) · 2026-11-01

**Files:**
- `options/black_scholes.py`, `options/iv.py`, `options/contract_picker.py`.
- `modules/m3_nifty_options.py` (Setups A/B, `option_plan`, `chain_facts`).
- `OptionPlan` and `OptionPosition` in `execution/position_manager.py`.
- Risk rules: `neutral_bias` and the M3 cost gate.
- `backtest/m3.py` and `scripts/m3_backtest.py`.
- Tests: `test_black_scholes.py` (Hull values, parity, delta, IV), `test_contract_picker.py` (rules plus the real chain), `test_option_position.py` (one test per exit), `test_m3.py` (trigger rules), `test_m3_backtest.py` (expiries, slippage, settlement), plus 2 new risk tests.

**How to run:** `uv run python scripts/m3_backtest.py [--from 2022-01-01] [--alt-capital 2000000]` writes `reports/backtest/m3_report.md` and the trades CSV.

**Tests:** ruff and mypy strict are clean. All unit and integration tests pass.

**Results (Jan 2022 → 30 Oct 2026; modelled premiums; grades A + B after costs):**
- **All setups:** 127 trades, win rate 48.8%, **mean R +0.203**, PF 1.45. The random-direction 95th percentile is 0.048, so there is an edge over random.
- **By year:** 2022 −0.27, 2023 −0.17, 2024 +0.72, 2025 +0.55, 2026 +0.49. The halves are −0.18 / +0.58, so the both-halves check fails.
- **Setup B:** 11 trades from Aug 2026 only, +0.45R; far too few to judge.
- **Grade A:** none. The best score without chain data is 6/9, so every M3 alert is grade B until chain history accumulates.
- **Portfolio at ₹5 lakh:** **0 trades.** Every A/B setup failed `size_zero`: one Nifty lot risks about ₹3,900 (30% of a ~₹200 premium × 65), above the 0.25% grade-B risk of ₹1,250.
- **Portfolio at ₹20 lakh:** 91 trades, win rate 47.3%, mean R +0.026 against the planned ₹5,000 risk (the actual risk per lot is lower), PF 1.23, max drawdown 1.0%.

**Decisions:** D-043.

**Owner decisions needed (hard gate 5):**
1. **M3 to paper?** The backtest shows an edge over random direction and strong 2024–26 results, but weak 2022–23, and the premiums are modelled.
2. **Sizing at ₹5 lakh:** M3 can't place one lot at the configured risk % (B 0.25%, A 0.5%). Options:
   - (a) raise M3's risk % to about 0.8% (one lot);
   - (b) paper-trade with "minimum 1 lot" and accept a larger risk per alert;
   - (c) raise paper capital in config;
   - (d) keep it off.
3. **Confirm the R:R exemption for M3 (D-043):** the cost gate instead of R:R ≥ 2.0, which can never pass with T1 at 2R.
4. **Grade A needs chain data:** expect grade B only for the first weeks of logging. Neutral-bias days produce no M3 alerts until then.

---

## Phase 7 — Full live pipeline · CODE COMPLETE · waiting for the owner's redeploy, then 5 trading days on Oracle · 2026-11-01

**Files:**
- `src/algo/live/`: `engine.py` (LiveEngine), `service.py` (DbStore, M2/M3 builders, M1 end of day, restore), `preflight.py`.
- `execution/option_fills.py`.
- `UpstoxProvider.ltp` and `server_time`.
- `paper_trades` table (`migrations/versions/0008_paper_trades.py`).
- Scheduler jobs: pre-flight, m2_select, m3_start, live_tick, reconcile, m1_eod.
- Broker routing by timeframe and trigger time.
- Tests: `test_live_engine.py` (M2 day, forming bar, **fault injection**, M3 option trade), `test_preflight.py`, an LTP provider test, `tests/integration/test_live_store.py`.

**How to run:** redeploy (`docs/server-setup.md` §10). The jobs run on trading days.

**Tests:** ruff, format and mypy strict are clean. 336 unit tests and 13 integration tests pass.
- **Fault injection:** a 40-minute API outage mid-session produced exactly the same processed bars, alerts and trade P&L as a clean run.

**Real-data dry run (30 Oct 2026, stored candles standing in for the intraday endpoint):**
- **M2:** 218 inputs, 210 eligible, 20 with RVOL ≥ 2, 10 picks. 2 paper alerts (both shorts), both closed by the trail (−₹565, −₹154).
- **Bars:** 75/75 processed for all 11 instruments.
- **M3:** setup graded C, rejected `no_contract` (no logged chains yet).
- **M1:** 5 setups, 4 alerts.
- **Pre-flight against the real API:** Ready. Token valid 363 days; clock drift 0.0 s.
- **Bug fixed:** the dry run caught the dead universe-fallback path.

**Deviations:**
1. **Polling instead of the WebSocket feed** (D-045).
2. **Daily report at 16:45** instead of 16:15.

**Open issues:**
1. **Acceptance:** 5 consecutive trading days on Oracle with no unhandled errors (after the owner redeploys and runs the one-time 1m load).
2. **Monday 2 Nov live checks:** whether intraday-endpoint candles are timely, and whether the official daily candle is published by 16:20 (D-019).
3. **M3 contracts need logged chains:** they exist from Monday on the server.

---

## Phase 8 — Weekly forward-test review · TOOL READY · runs weekly from the first paper week · 2026-11-01

**Owner (1 Nov):** redeployed Phase 7 to Oracle; the server now runs the live paper pipeline.

**Files:** `src/algo/review/weekly.py`, `scripts/weekly_review.py`, a Saturday 10:00 IST job (Telegram summary), `tests/integration/test_weekly_review.py`.

**What the review covers (PROMPTS.md Phase 8):** per module:
- alerts by grade and setups by risk decision;
- the week's and cumulative paper results after costs (mean R, PF, drawdown);
- grade A vs grade B;
- the owner's taken and skipped trades, with their P&L against the strategy's on the same alerts;
- system errors and warnings;
- chain-logger coverage;
- each §9.5 go-live check, including ≥ 40 alerts.

It never changes parameters; a separate "Proposed changes" section stays empty until there is evidence.

**How to run:** `docker compose -f docker-compose.yml -f docker-compose.oracle.yml run --rm app python scripts/weekly_review.py [--end YYYY-MM-DD]` on the server. Every Saturday the summary arrives on Telegram.

**Tests:** all pass (336 unit, 14 integration). The script ran on the real (empty) database.

**Next:** the Saturday summary job needs one redeploy (`scripts/deploy.sh`, outside market hours). Phase 9 (live orders) stays locked until the go-live checks pass and the owner explicitly approves.

---

## Dashboards (Metabase) · LIVE on Oracle · 2026-11-02

**Owner:** completed `docs/dashboard-plan.md` steps 1–5 on the server: secrets added, deployed, admin login and API key created, dashboards provisioned.

**What's there:** 6 dashboards (Daily, Weekly, Go-live tracker, Strategy insights, Your trades, System health) with 31 charts, reading only the `reporting` views as the read-only `metabase_ro` role. They fill in as paper trading produces alerts and trades.

**Daily use:** on the Mac, `ssh -N -L 3000:127.0.0.1:3000 ubuntu@<SERVER_IP>`, then open http://localhost:3000.

**Next:** Phase 7 acceptance (5 trading days on Oracle) and weekly Phase 8 reviews continue. Phase 9 stays locked.

---

## Phase 6b — Module 5 liquidity sweep · REPORT READY · waiting for owner review · 2026-11-22

**Files:**
- `docs/strategy_m5_liquidity_sweep.md` (owner spec + implementation notes).
- `src/algo/indicators/liquidity_levels.py`, `src/algo/modules/m5_liquidity_sweep.py`.
- `M5OptionPlan` / `M5OptionPosition` in `execution/position_manager.py`; `m5_lots` in `risk/sizing.py`; M5 score table; `M5Params` in settings and config (`mode: "off"`).
- `src/algo/backtest/m5.py`, `scripts/m5_backtest.py`; `scripts/backfill.py --extra`.
- `tests/unit/test_m5.py`: spec fixtures 1–10 and 12, plus the exit rules.

**How to run:** `uv run python scripts/m5_backtest.py` → `reports/backtest/m5_liquidity_sweep.md`.

**Tests:** 357 unit and 16 integration pass; ruff and mypy clean.

**Result:** no edge. 3 years, four indices, 26,043 research-mode trades: −0.16R per trade after costs; each index negative in-sample and out-of-sample; no better than random direction; trading the breakout instead also loses. After the improvement loop: −0.02R (out-of-sample −0.00R), still not above random. Details in D-051.

**Deviations:** live wiring not built (fixture 11, chain logger for BankNifty/FinNifty/Sensex, Sensex BSE instruments), because the report gate decides whether M5 goes further. Parameters under `m5:` instead of `modules.M5.params`.

**Owner decision needed:** stop M5; keep it as a silent logger (signals stored, no alerts) to test the option-chain items the backtest couldn't; or buy Upstox Plus for a real-premium rerun.

**Phase 6b follow-up (22 Nov, owner request):** loss study and win-rate experiment at 3% risk (D-052). A 62% win rate is reachable (book all at +0.5R), but every variant still loses money; no change adopted. Waiting for the owner.

**Phase 6b closed (22 Nov):** M5 removed at the owner's request after it showed no edge (D-056). Live modules unchanged: M1, M2, M3 in paper. 341 unit and 16 integration tests pass.

---

## Module 6 — trend-day option buying on the indices · REPORT READY · waiting for owner review · 2026-11-23

**Files:**
- `docs/strategy_m6_trend_day.md` (spec, results, limits).
- `src/algo/indicators/noise_band.py`, `src/algo/modules/m6_trend_day.py`, `src/algo/options/session_clock.py`.
- `M6Params` in settings, `m6:` and `modules.M6` (`mode: "off"`) in config, M6 score table, `M6` / `TREND_DAY` in the core types.
- `src/algo/backtest/m6.py`, `scripts/m6_backtest.py`, `scripts/m6_real_premiums.py`.
- `tests/unit/test_m6.py` (39 tests: band, signal rules, no lookahead, exits, costs, premium clock, contract, sizing, config).

**How to run** (inside the Docker network, as the other backtests):
- `uv run python scripts/m6_backtest.py` → `reports/backtest/m6_trend_day.md` (about 12 minutes; `--quick` skips the sensitivity runs, 30 seconds).
- `uv run python scripts/m6_real_premiums.py` → `reports/backtest/m6_real_premiums.md` (about 500 Upstox requests).

**Tests:** 380 unit tests pass; ruff and mypy clean. Integration tests were not run in this session (no test database configured on the Mac).

**Result:** a modest positive edge on the indices: 52% wins and +0.14R per trade on 2022–2024, 50% and +0.08R on 2025–2026, after all costs, on a premium model checked against real Nifty prices. No tested idea works on stock options. Details in D-057 and D-058.

**Deviations:** live wiring not built (the report gate decides). M6 is on indices only, although the request named stocks as well.

**Owner decisions needed:**
1. Does M6 go to paper? If yes, the next step is the live wiring for four indices (bars, chain logging, contract selection, alerts).
2. Which indices: all four, or Nifty and Sensex only (the two that are affordable at ₹5L and positive in both periods).
3. D-057 suggests M3's backtest is too optimistic. Re-run M3 on the session clock?

**M6 v1.1 (23 Nov, owner request: higher win rate and profit; D-059):**
- Added: confirmation by three indices before any entry (`ConfirmationGate`), premium stop 35% instead of 50%.
- Result: 55% wins and +0.26R per trade on 2022–2024; 56% and +0.25R on 2025–2026. ₹5L account: +₹1.84 lakh and +₹1.26 lakh (v1.0: +₹1.80 lakh and +₹0.30 lakh).
- Tests: 383 unit tests pass (42 for M6); ruff and mypy clean. Integration tests not run (no test database on the Mac).
- Still `mode: "off"`. The three owner decisions above stand; D-059 lists three further switches (half off at +1R, 25% stop, no confirmation).

**M6 v1.2 (23 Nov, owner request: more trades and profit, risk above 1% for M6 only; D-060):**
- Added: 2% risk on confirmed positions, a 0.5% starter at each index's own signal topped up on confirmation (`EntryPlanner`), a 6% cap on one day's total M6 risk (`position_lots`). M1–M3 sizing is unchanged.
- Result on ₹5L: +₹6.49 lakh (2022–2024) and +₹3.02 lakh (2025–2026); drawdown ₹85,000; 51% / 53% wins overall, 56% / 57% on confirmed positions.
- Tests: 393 unit tests pass (52 for M6, including a synthetic day through the backtest engine); ruff and mypy clean. Integration tests not run (no test database on the Mac).
- Still `mode: "off"`. Owner decisions: paper or not; which indices; starter on (more profit) or off (higher win rate); re-run M3 on the session clock.

**M6 2026 check (23 Nov, owner request; D-061):**
- Fixed the expiry dates of the last week of the backtest (listed expiries now come from the instrument master).
- 2026 to 20 Nov on ₹5L: +₹2.60 lakh, 58% wins, drawdown ₹42,000; November +₹44,000 on 11 positions, from two days.
- The listed contracts of Oct–Nov replayed on real premiums: ₹45,100 real against ₹45,045 modelled (`scripts/m6_real_premiums.py` §3).
- Tests: 394 unit tests pass; ruff and mypy clean.

---

## Module 6 live (paper) wiring · READY TO DEPLOY · owner runs the deploy · 2026-11-23

**Files:** `src/algo/live/m6_live.py` (new), `src/algo/live/engine.py`, `src/algo/scheduler/jobs.py`, `src/algo/notify/formatters.py`, `src/algo/notify/commands.py`, `src/algo/data/upstox_provider.py`, `src/algo/core/settings.py`, `config/config.yaml` (`modules.M6.mode: "paper"`), `tests/unit/test_m6_live.py` (new), `docs/server-setup.md` §12.

**How to run:** `scripts/deploy.sh ubuntu@<SERVER_IP>` from the Mac, outside market hours (server-setup §12). No migration, secrets or data load.

**Tests:** 405 unit tests pass; ruff and mypy clean. A read-only run against the real Upstox API built the four day contexts and picked contracts for all four indices. Integration tests not run (no test database on the Mac).

**Deviations:** M6 is outside the shared daily/weekly loss stops (own 6% day cap, D-062). Open M6 positions are not restored after a mid-session restart. The weekly review and go-live dashboard do not list M6 yet, and the daily report shows its alerts but not its P&L.

**Open issues:**
1. First live days: check that `m6 started` lists four indices, that quotes pass the 3% spread guard, and how paper fills compare with the alert's premium range.
2. BankNifty and FinNifty monthly lots risk about 2.5–3.5% of ₹5L, above the 2% one-lot cap, so their positions will mostly be stored as `size_zero`.
