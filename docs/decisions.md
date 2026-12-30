# Decisions

Spike findings and design decisions. Newest last. Each entry: context → decision → consequence.

## Phase 0 — Foundation (2026-10-31)

**D-001 · Repo layout.** The starter files arrived in `algo-trader-starter/`. Moved `CLAUDE.md`, `PROJECT_BLUEPRINT.md`, `PROMPTS.md` and `docs/strategy.md` to the repo root per Blueprint §12; `claude-settings.json` became `.claude/settings.json` (its intended location as a Claude Code project settings file).

**D-002 · Local toolchain not installed.** The Mac has no `uv` and only Python 3.9. Installing system software is a hard gate, so Phase 0 was built and verified entirely in containers (`ghcr.io/astral-sh/uv:0.9.30-python3.12-bookworm-slim` for lint/types/tests; the real Compose stack for acceptance). The owner needs to install uv for the documented `uv run …` commands and pre-commit hooks (see progress.md).

**D-003 · Dependency pins (exact, resolved 2026-10-31).** upstox-python-sdk 2.30.0, httpx 0.28.1, pandas 3.1.0, numpy 2.5.4, TA-Lib 0.8.3, scipy 1.18.1, SQLAlchemy 2.1.6, asyncpg 0.32.0, alembic 1.20.1, pydantic 2.14.2, pydantic-settings 2.16.2, PyYAML 6.0.3, APScheduler 3.11.3, python-telegram-bot 22.8, tzdata 2026.6. Dev: pytest 9.2.0, pytest-asyncio 1.4.1, ruff 0.17.3, mypy 2.4.1, pre-commit 4.7.0.
- TA-Lib 0.8.3 ships cp312 wheels for manylinux aarch64 and macOS arm64 with the C library bundled, so no system TA-Lib build is needed in Docker or on the Mac.
- APScheduler 3.11.3 is the newest 3.x; 4.x remains pre-release.
- pandas is the 3.x line (copy-on-write and the string dtype are defaults). Indicator code from Phase 2 must be written for pandas 3 semantics.

**D-004 · `uuid` PyPI package via upstox-python-sdk.** The SDK depends on the PyPI package `uuid==1.30` (a Python 2-era module). Verified that the standard library `uuid` still wins import resolution (`/usr/local/lib/python3.12/uuid.py`). No action; re-check on SDK upgrades.

**D-005 · Database image on arm64.** `timescale/timescaledb:latest-pg17` lists `linux/arm64` in its manifest; the running container reports `aarch64`, PostgreSQL 17.11, TimescaleDB 2.31.0. No fallback to `timescaledb-ha` needed. `latest-pg17` is a moving tag: pin a digest or version tag before the Oracle deploy (Phase 1b).

**D-006 · YAML `off` is a boolean.** With the unquoted `mode: off` from the Blueprint §12 config shape, YAML 1.1 (PyYAML) reads M3's mode as `false`. Modes are now quoted in `config/config.yaml`, and an unquoted boolean fails validation with an explicit "quote it" message instead of silently mis-parsing.

**D-007 · Log context field `module`.** `module` is a reserved `logging.LogRecord` attribute, so `extra={"module": …}` raises. Context goes through `algo.core.logging.ctx(module=…, setup_id=…, alert_id=…, instrument_key=…)`; the JSON formatter lifts these to top-level keys, so logs still carry `module` as Blueprint §15.8 requires.

**D-008 · Secrets are required per component.** All secrets parse as optional, and an empty string counts as missing. Each component calls `Secrets.require(...)` at startup; a failure lists every missing variable name (never values) and the service exits with code 2. Phase 0 requires only `DATABASE_URL`; later phases add the Upstox token (1a), Healthchecks/OCI (1b) and Telegram (5). Known secret values (≥ 6 chars) are redacted from every log record, including extras and tracebacks.

**D-009 · `.env.example` additions.** Added `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB`, which the db container needs; Compose refuses to start if they are unset. `DATABASE_URL` must use the `postgresql+asyncpg://` driver (validated).

**D-010 · Compose details.** PostgreSQL is reachable only on the internal Compose network; `docker-compose.dev.yml` is the only file that publishes it, on `127.0.0.1:5432`. Compose reads the app env file from `${ENV_FILE:-.env}` so tests can use a throwaway file. Migrations (`alembic upgrade head`) run in the app entrypoint before the service starts (single instance). App health comes from a heartbeat file the service touches every 15 s; the healthcheck fails if it is older than 60 s.

**D-011 · `storage/` package.** Added `src/algo/storage/` (engine, declarative `Base`), which the Phase 1a prompt names but Blueprint §12 does not list. Table models arrive with their phases.

**D-012 · Models vs Blueprint §3.2.** Implemented as frozen dataclasses with validation (aware datetimes normalised to UTC, OHLC consistency, score equals breakdown sum, target fractions ≤ 100%). Deviations: `OrderPlan` gains `direction` (needed for long/short exit semantics); `targets` is a tuple, for immutability; `breakeven_at_r` is a `Decimal`. Rule types (`EntryRule`, `StopRule`, `TargetRule`, `TrailRule`, `TimeStopRule`) have a fixed shape now; their execution semantics come in Phase 4 and may extend them.

**D-013 · Event bus semantics.** FIFO queue with one consumer. Each event goes to its handlers in global subscription order, including base-class subscribers. Events published by a handler queue behind events already waiting. A failing handler is logged and counted and never blocks other handlers. Live code runs `run()`; the backtester will call `drain()`, so both share delivery semantics.

**D-014 · mypy strictness.** `strict = true` for all of `src/algo`, which exceeds the Blueprint §15.3 minimum (core, execution, risk, scoring). Third-party packages without stubs (upstox_client, talib, scipy, apscheduler) use `ignore_missing_imports`.

## Phase 1a — Upstox spike (2026-10-31, Saturday; market closed)

Evidence from `scripts/spike_rest.py` and `scripts/spike_feed.py`, using the Analytics Token. Docs were checked on 2026-10-31.

**D-015 · Q1 `I1` behaviour: partial, needs a live session.** Auth, `full` mode and protobuf decoding (the SDK's `MarketDataFeedV3_pb2`) work for indices, stocks and the Nifty future. On a closed day the feed sends `market_info` plus one snapshot per instrument. The `I1` entries carry `ts` in epoch ms, and the snapshot stamps fall outside the 09:15–15:30 cash session: equities 15:28 IST (price = official close), indices 15:30, Nifty future 15:39. The timings API gives NFO until 15:40 IST. Consequence: candle building must clip to the cash session, and the meaning of `ts` (forming vs last closed minute) must be measured live. **Open:** run `uv run python scripts/spike_feed.py --seconds 900` on Mon 2 Nov during 09:20–11:00 IST.

**D-016 · Q2 Corporate actions: Upstox data is already adjusted.** RELIANCE's 1:1 bonus (ex-date 28 Oct 2024): the pre-bonus daily and 1-minute prices come back around ₹1,328–1,343, where the unadjusted price was about ₹2,650. 2000-01-03 shows ₹21.8. Daily and 1-minute data are both adjusted, so no adjustment code is needed. **Consequence:** stored history goes stale whenever a new split or bonus happens. Decision: a weekly job re-fetches the last 30 daily candles per symbol, and if the overlap differs by more than 0.5% the symbol's daily and 1-minute history is re-backfilled. Implemented in Phase 1a.

**D-017 · Q3 Timestamps.** Historical and intraday candles are positional `[ts, o, h, l, c, volume, oi]`. `ts` is the candle **open** time, ISO 8601 with `+05:30`; daily candles are stamped `00:00+05:30`. The v3 path is `/v3/historical-candle/{key}/{unit}/{interval}/{to_date}/{from_date}` (to before from). Index candles carry volume 0 (confirms the futures-VWAP decision). Stored as UTC candle-open per Blueprint §3.2.

**D-018 · Q4 Rate limits and option chain.**
- Official limits (rate-limiting page): standard APIs, historical included, allow 50/s, 500/min and 2,000/30 min. No rate-limit headers are returned. The page does not state an option-chain limit, so it is assumed standard.
- **Backfill duration correction:** the 2,000/30-min cap binds, so the ~11,600 one-minute requests take about **3 hours** minimum, not the 25–30 minutes in Blueprint §4.
- Option chain `/v2/option/chain` needs an explicit `expiry_date`: the `current_week` keyword returned 0 rows. Expiries come from `/v2/option/contract`. Per strike there is `pcr`, `underlying_spot_price`, and for both CE and PE: `ltp`, `close_price`, `volume`, `oi`, `prev_oi`, `bid_price/qty`, `ask_price/qty`, `iv`, `delta`, `gamma`, `theta`, `vega`, `pop`. IV is per side (CE 10.04 vs PE 14.01 at ATM); define ATM IV in Phase 1b.
- Nifty weekly expiries on 31 Oct: 2026-11-03, 11-09, 11-17, 11-23, 12-01. Holiday shifts are visible, which confirms the master/contract API as the source.

**D-019 · Q5 Official close: Upstox daily close = NSE official close.** 29 Oct 2026, eight liquid stocks where NSE `ClsPric` ≠ `LastPric`: the Upstox daily close equalled `ClsPric` in 8 out of 8 cases (e.g. ACUTAAS 3976.70 official vs 3940.00 last), while the last 1-minute close equalled `LastPric`. This confirms the 16:00 scan on API daily candles.
**Open:** on Sat 31 Oct the historical endpoint did not yet have Fri 30 Oct (latest was 29 Oct), and the intraday endpoint returned nothing on the weekend. When the day's official daily candle becomes available (intraday endpoint at 16:00?) must be verified on Mon 2 Nov, because the 16:00 M1 scan depends on it.

**D-020 · Reference data facts.** `NSE.json.gz` has 74,511 rows (1.9 MB) and refreshes around 06:00 IST. 218 F&O stock underlyings. The Nifty lot size is 65. `expiry` is epoch ms (23:59:59 IST). Stock futures and options carry `underlying_key` = the NSE_EQ key. Sector indices exist as `NSE_INDEX|…` keys. The holidays API returns the **current year only**; for history, trading days are taken from stored daily candles.

**D-021 · BLOCKER: no free history for expired Nifty futures.** `/v2/expired-instruments/*` returns `401 UDAPI1149 "available exclusively with an Upstox Plus plan"` with the Analytics Token. Expired contracts also drop out of the instrument master. With the free token, Nifty-future 1-minute history is limited to the live contracts: the current month's starts around 26 Aug 2026 (listing date). Phase 1a's "1-minute backfill for Nifty futures (continuous by roll) from Jan 2022" is therefore not possible. The impact is limited to **Module 3 Setup B (futures VWAP) backtests**: M1, M2 and M3 Setup A don't use futures. **Owner decision needed** (options in progress.md).

## Phase 1a — Owner decision and build (2026-10-31)

**D-022 · Owner decision on D-021: option A (log forward + paper).** The owner chose to backtest everything the free data supports and to validate the rest in the real market through paper trading, with no real money at risk. Consequences:
- M1, M2 and M3 Setup A are backtested on the full free history (daily from 2000, 1-minute from Jan 2022).
- Nifty futures 1-minute candles are backfilled for the *currently listed* contracts (from ~100 days before expiry) and logged forward from now on; each new contract adds history. Setup B is backtested only on this growing window, and the Phase 6 report says so.
- Setup B (and M3 option premiums generally) is validated in Phase 8 paper trading. No ETF proxy (option B) and no Upstox Plus (option C) for now; both stay possible later.

**D-023 · DATABASE_URL passwords with reserved characters.** SQLAlchemy splits the URL's user info at the *first* `@`, so a password containing `@` sent the app to a host like `<rest-of-password>@db` (DNS failure on first start). `Secrets` now percent-encodes a raw password containing any of `@ : / ? # [ ]` or a space, splitting at the *last* `@`. Already-encoded or plain passwords are unchanged. The bare password (raw and encoded) is added to log redaction. `POSTGRES_PASSWORD` in `.env` stays raw, so no `.env` change is needed.

**D-024 · Rate limiter: sliding-window log, not a refilling token bucket.** A bucket of capacity N refilled at N/T admits up to 2N requests in its first window of length T, which would breach the 2,000-per-30-minutes cap during a backfill. The limiter admits a request only when every window (1 s, 60 s, 1,800 s) holds fewer than its limit, so no window ever exceeds it (unit-tested, including the 2,000/30 min case). Configured with headroom at 40/s, 450/min and 1,900/30 min (`data.rate_limits`). One limiter per process: the backfill and the Phase 1b chain logger (~16 calls per 5 min) share the account budget, which the headroom covers.

**D-025 · Reference-data sources (verified 2026-10-31).**
- **Ban list:** `nsearchives.nseindia.com/content/fo/fo_secban.csv` holds the *next* trade date ("Securities in Ban For Trade Date 02-NOV-2026", 2 stocks). The dated `fo_secban_DDMMYYYY.csv` names return 404, so history only accumulates in `ban_list_daily` from now on. If the file's trade date isn't the snapshot date, ban status is *unknown* (`in_ban` NULL).
- **Results calendar:** `www.nseindia.com/api/event-calendar?index=equities&from_date&to_date` answers without cookies (951 events, 31 Oct–15 Dec). A purpose or description containing "financial result" makes a `results` event, otherwise `board_meeting`. If it is unavailable, a `system_events` row is written and callers must treat results as inside the window (strategy §11).
- **Sectors:** `ind_niftytotalmarket_list.csv` gives NSE's `Industry` for 750 stocks, which covers all 218 F&O stocks. Nifty Bank constituents become sector `Banks` (index Nifty Bank). Industry→index map (`DECISION`) is in `reference/sectors.py`: e.g. Financial Services→Nifty Fin Service; Capital Goods, Construction, Construction Materials and Telecom→Nifty Infra; Power→Nifty Energy; Consumer Services→Nifty Consumption. A new `sectors` row is written only when a stock's mapping changes (`valid_from`).
- **Universe snapshot:** for session D it uses only daily candles before D. `turnover_20d` = mean(close × volume) over 20 sessions in ₹ crore (`DECISION`: approximates traded value); `atr_pct` = Wilder ATR(14) / close. `eligible` applies `universe.min_turnover_cr_20d`, `min_atr_pct` and the ban. Lot size comes from the nearest future in the master. Point-in-time snapshots exist only from today; backtests recompute the same filter from candles (current-list survivorship stays a stated limitation).

**D-026 · Upstox candle defects are repaired, not dropped.** The full daily backfill found five bad rows. Negative volume (Vodafone Idea, 30 Aug 2024: −81,259,413) is a 32-bit overflow, so 2³² is added (4,213,707,883). Highs and lows that fail to contain the open and close (Nifty Energy and Nifty FMCG on 26 May 2015, ICICI Bank on 29 Nov 2004, India VIX on 22 Aug 2013, Nifty IT) are widened to contain them, and the close is kept as published. Each chunk logs its repaired and rejected counts; only unparseable rows are dropped.

**D-027 · Backfill design.**
- Chunks are aligned to calendar months (1-minute) and decades (daily), keyed in `backfill_progress`.
- Each chunk is fetched, upserted and recorded in one transaction.
- A chunk ending within `settle_days` (7) of today is stored but not settled, so it is fetched again on the next run. This covers the latest session publishing late (D-019) and makes a re-run an incremental update.
- `--refetch` re-downloads settled chunks for chosen keys. `--compress` compresses chunks older than 30 days at the end.
- Hypertable chunks are 30 days long, segmented by (instrument_key, timeframe) and ordered by ts. A compression policy runs after 30 days.
- Targets (strategy §11): daily candles for the F&O stocks, Nifty 50, India VIX and 16 sector indices; 1-minute candles for the F&O stocks, Nifty 50 and the listed Nifty futures. India VIX has no 1-minute target because the strategy only uses its daily close.

**D-019 update.** Fri 30 Oct's daily and 1-minute candles were on the historical endpoint by Sat 31 Oct ~11:20 IST, but had not been at ~09:30 IST. The same-day 16:00 availability check still needs a live session (Mon 2 Nov).

**D-028 · Pre-listing junk in daily history.** Seven F&O stocks have sparse daily bars from before their listing, at unrelated prices (e.g. DELHIVERY ₹5–11 in 2016–22, then ₹536 from its 24 May 2022 listing). In each case the last gap of more than 10 days before the continuous series matches the real listing date: 360ONE 2019-09-19, ANGELONE 2020-10-05, DELHIVERY 2022-05-24, HINDZINC 2006-11-21, KFINTECH 2022-12-29, MAZDOCK 2020-10-12, SBICARD 2020-03-16. The rows are kept as delivered. `DECISION`: the Phase 2 daily-candle loader uses only the continuous segment, starting after the last gap of more than 10 sessions; this must be in place before any backtest (DELHIVERY and KFINTECH listed inside the 2022 backtest window). FORCEMOT has one real 76-session hole (Oct 2023–Feb 2024, both timeframes); its first post-gap bars are not usable as indicator history.

**D-029 · Bars outside the regular session.** The 1-minute data contains Muhurat evening sessions (2022-10-24, 2023-11-12, 2024-11-01, 2025-10-21; 60 bars each), NSE special Saturday sessions (2024-03-02, 2024-05-18; 105 bars), 84 Nifty index pre-open bars at 09:07 IST (Mar–Jul 2022), and Nifty futures bars up to 15:39 IST. `DECISION`: candle loaders clip to 09:15–15:29 IST on normal sessions (extends D-015), and modules skip Muhurat and special sessions; the rows stay stored. 2023-07-20 has 330 bars for all stocks (short session at source).

**D-030 · `.gitignore` runtime rules anchored to the repo root.** `data/` also matched `src/algo/data/`, so the data package (including the Phase 0 `candles.py` and `feed.py`) was never committed. The rules are now `/data/`, `/logs/`, `/reports/`.

## Phase 1b — Option chain logger (2026-10-31)

**D-031 · Chain logger definitions.** These fill the gaps in strategy §5. Each `DECISION` is a configurable default under `chain_logger:` in `config/config.yaml`.
- **Targets.**
  - Nifty: the nearest **2** expiries, so M3's "next week on Mon/Tue" rule has a logged chain.
  - Stocks: until Module 1 exists, the M1 watchlist is stood in by the **top 15 eligible F&O stocks by `turnover_20d`** (newest universe snapshot), plus any `watchlist` symbols.
  - Stock expiry: the M1 rule (strategy §2), i.e. current month if at least 15 trading days in (today, expiry], else next month.
  - Expiries always come from the instrument master.
- **Slots.** Each snapshot is stamped with its 5-minute slot, not the fetch time. A 09:15–15:30 session has 76 slots, so missing slots can be counted. `fetched_at` is stored in `chain_metrics`.
- **Upstox quirks** (seen 31 Oct):
  - An unknown expiry returns success with no rows; it is raised as `EmptyChainError`.
  - Deep-ITM strikes report `iv` 0 with placeholder greeks. They are stored as delivered, and metrics treat `iv <= 0` as missing.
  - Stock strike steps are uneven (1000, 1020, 1040, 1050…). So "ATM ± N strikes" and "adjacent strike" are list neighbours, not fixed point offsets.
- **Metric definitions.**
  - **ATM:** the strike nearest spot, lower on a tie.
  - **ATM IV:** the mean of CE and PE IV at the ATM strike. They differ, e.g. 10.0 vs 14.0 in D-018.
  - **Near-ATM PCR:** ATM ± 5 strikes.
  - **PCR change:** measured against the 09:30 slot of the same day, which is loaded from the DB after a restart.
  - **Walls:** the call wall is the max call-OI strike above spot, the put wall the max put-OI strike below spot. Each zone extends over contiguous neighbours on the same side of spot whose OI is at least 70% of the wall's OI.
  - **OI shift, bullish:** call OI at the current call wall falls by at least 5% AND put OI over ATM ± 1 strike rises by at least 5%, both since 09:30.
  - **OI shift, bearish:** the mirror (put-wall put OI falls, near-ATM call OI rises).
  - **OI shift, both or neither:** `none`. Before 09:30 or with no baseline: NULL.
  - The room check and the crowding note are scoring concerns (Phases 4 and 6), computed from the stored walls and PCR.
- **Failure isolation.** Upstox has no chain history, so a missed slot is lost. A failing target is logged and written to `system_events`; the other targets still run, and the scheduler never stops.

**D-032 · Scheduler and trading-day detection.**
- **Session source:** each day's session is the **NSE (cash)** entry of the Upstox timings API. NFO runs until 15:40 (D-015), but strategy §5 logs 09:15–15:30. No NSE entry means the market is closed.
- **API down:** falls back to weekdays minus the year's trading holidays (holidays API), at 09:15–15:30. The failure is not cached, so the API is retried.
- **Cron:** the chain cron runs **every 5 minutes all day** and is gated by the session, so evening Muhurat and Saturday special sessions are logged without special cases.
- **Jobs:**
  - 08:30: holidays, then reference refresh and targets.
  - Startup: the same preparation, so a restart mid-session resumes at the next slot.
  - Every 5 min: chain.
  - Every 5 min at :30 s: Healthchecks.
  - 16:05: incremental daily candles + Nifty and Nifty-futures 1-minute candles, plus today's futures bars from the intraday endpoint (D-021, D-022).
- **Job defaults:** `coalesce`, `max_instances=1`, 60 s misfire grace (1 h for 16:05).
- **Healthchecks:** pinged every 5 minutes. It pings `/fail` when, inside the session (after its first 10 minutes, until 10 minutes after close), no cycle has succeeded for 10 minutes. The ping URL is never logged.

**D-033 · Deployment and backups.**
- **No Git hosting:** the repo has no remote, so `scripts/deploy.sh user@host` streams `git archive HEAD` over SSH and runs `docker compose … up -d --build` on the server. `.env` is copied once by hand with `scp` and never by the script. This deviates from Blueprint §11's `git pull`.
- **Oracle settings:** `docker-compose.oracle.yml` sets PostgreSQL `shared_buffers=2GB`, `effective_cache_size=6GB` (Blueprint §11), `maintenance_work_mem=512MB`, `work_mem=32MB`, `max_wal_size=2GB` and `shm_size: 1gb`.
- **Log rotation:** both services rotate Docker logs (10 MB × 5).
- **DB image pinned** to `timescale/timescaledb:2.31.0-pg17`, the version already running (arm64 manifest confirmed). This closes the D-005 open issue. A dump restores only into the same TimescaleDB version.
- **Backups:**
  - `scripts/backup.sh` (host cron, 11:00 UTC = 16:30 IST, Mon–Fri) runs `pg_dump -Fc` inside the db container.
  - It uploads with the OCI CLI using the **instance principal**, so no API keys are on the server.
  - It keeps 14 dumps in the bucket and 3 on disk, and pings an optional second Healthchecks check (`HEALTHCHECKS_BACKUP_PING_URL`).
  - `scripts/restore.sh` drops and recreates the DB and wraps `pg_restore` in `timescaledb_pre_restore()` / `timescaledb_post_restore()`.
  - **Tested** on a throwaway Compose project: 84,961 rows in compressed chunks, both compression policies and the Alembic version survived a drop-and-restore. pg_dump's circular-foreign-key warning on Timescale catalog tables is expected and harmless.

**D-030 update.** Ruff honours `.gitignore`, so the ignored `src/algo/data/` package had also never been linted. It is now, and the two resulting findings (en dashes in docstrings) are fixed.

## Phase 2 — Indicators and context (2026-10-31)

**D-034 · Indicator and Layer 0 definitions.** These fill gaps in strategy §0–§1. Every number is configurable under `indicators:` and `context:` in `config/config.yaml`.
- **Swings:** one function (`indicators/swings.py`), strict inequality on both sides, so equal highs or lows make no swing. A swing exists only from the close of bar *i+2* (`confirmed_index`). The same function serves daily, 15m and 5m bars.
- **ATR:** our Wilder ATR equals TA-Lib `ATR` to 1e-12 (tested). It stays pure Python so it works on candle lists without NumPy conversion.
- **NR7:** ties count as narrowest (range ≤ each of the last 7, inclusive). **Inside day:** inclusive (high ≤ prior high and low ≥ prior low).
- **52-week-high ratio and RS:** None without the full window (252 sessions; 127 closes for RS), so recently listed stocks are not ranked until they have the history. **RS percentile:** `100 × (lower + 0.5 × ties) / (n − 1)`, so the lowest is 0 and the highest 100.
- **RVOL:** the opening window is bars opening at or after 09:15 that close by 09:30. The base is the stock's own previous 14 sessions with data; fewer than 14 gives None.
- **VWAP:** typical price (H+L+C)/3, cumulative from 09:15 per session, on the current-month Nifty future. The current month is the contract with the nearest expiry on or after the day (expiry day included). It is mapped onto spot by the basis at each bar (`fut_vwap − (fut_close − spot_close)`); a spot bar without a matching futures bar gets no VWAP.
- **Aggregation:** 5m/15m buckets are anchored at 09:15 IST, so the last 15m bar is 15:15–15:29. With `now`, only closed buckets are returned. A bucket with missing minutes is still built from the bars it has.
- **Session clipping (D-029):** `clip_session` keeps weekday bars opening 09:15–15:29 IST. **Listing gaps (D-028):** `continuous_segment` keeps daily bars after the last gap of more than 10 sessions, counted against stored Nifty sessions.
- **VIX percentile:** the window is the last 252 closes including the previous close, using the mid-rank `100 × (lower + 0.5 × equal) / 252`. Calm below 30, stressed above 80, so exactly 30 or 80 is normal.
- **Day bias:** the spot at 09:45 is the close of the last bar that closes in (09:40, 09:45]: the 09:44 1m bar, or equally the 09:40 5m bar. With no such bar the bias is NULL.
- **Trend state:** "latest swing low/high" means the most recent by swing bar. With fewer than two swing highs or two swing lows the state is mixed.
- **Expected move:** divisor 16, as the spec writes it (√252 ≈ 15.87).

**D-035 · Layer 0 jobs and storage.**
- **08:40 job:** re-fetches the Nifty and India VIX daily candles (2 requests), because the previous session's candle can publish late (D-019). It then computes and stores Layer 0 in `market_context_daily`. If the newest daily candle isn't the previous trading day, it logs an ERROR and writes a `system_events` row (component `layer0`); the row is still stored, with `data_through` showing the gap.
- **09:46 job:** fetches Nifty 1-minute bars from the intraday endpoint and adds the 09:45 bias.
- **Startup:** both jobs re-run after a restart that happens after their time.
- **Recompute keeps the bias:** a recompute without a bias leaves a stored bias in place.
- **Not in the table:** RS, RVOL and VWAP are computed when modules need them (Phase 3) and are not stored. Blueprint §6 lists only Layer 0 for `market_context_daily`.

## Phase 3 — Modules 1 & 2, scoring, costs, backtester (2026-10-31)

**D-036 · Module rule readings.** Each number is configurable under `m1:` and `m2:` in `config/config.yaml`.
- **M1 base:** the 10 sessions *before* the trigger day; the prior range is the 40 before that. NR7 is checked on the last 3 base sessions.
- **M1 volume:** SMA20(volume) is the 20 sessions *before* T, so a trigger doesn't inflate its own average.
- **S2:**
  - The pullback is the bars after the last confirmed swing high, up to T. Its low must be within 1 ATR of the last breakout level or the last confirmed swing low.
  - The last breakout level is the base high of the latest close above a tight base; strength and volume aren't required for it.
  - The prior advance is the leg from the swing low before that swing high.
  - The spec's second trigger ("previous day inside and close above its high") is the same as close > previous high. `prev_inside` is recorded.
  - "Remainder exits on a daily close below the most recent confirmed higher low" applies after the 2R partial (TradePlan `trail_on_close`). Session 10 is an unconditional exit.
- **S1/S3 trail:** applies to the remainder after the target, below (above) each swing confirmed after entry. The 7-session time stop is read as MFE < 1R (strategy DECISION).
- **S3:** requires the Nifty Layer 0 trend for T+1 (closes through T) to be `down`.
- **Sector strength (M1 score):** the sector index's last two confirmed swing highs are rising, OR its 20-day return beats Nifty's. Weak is the mirror: falling swing lows, or a lower return.
- **Instrument selector:**
  - Unknown IV counts as not cheap, and unknown results count as inside the window (§11), so in backtests S1/S2 are stock and S3 has no route.
  - Backtests still simulate S3 on the underlying at delivery costs, reported as a price-rule test only.
- **M2:**
  - **Universe filter:** computed from sessions before the day; the ban is ignored for lack of history.
  - **Selection:** RVOL ties are broken by instrument key.
  - **Trigger window:** by candle close time, 09:35–11:00 inclusive.
  - **Day bias:** counts only for triggers closing at or after 09:45; earlier ones score it as `unknown`, 0 points.
  - **Entry:** at the next 5m bar's open, which is the next 1m open.
  - **Exit time:** "Exit at 15:15" fills at the open of the 15:15 bar.
- **Score maximums:** M1's maximum of 9 is reached by S1/S2. S3 tops out at 8 because the 52-week item is longs only.

**D-037 · Phase 3 backtester.**
- **Pipeline:** setups go through the live `EventBus` with `ModuleStage` and `ScoringStage`. M2 replays 5m `CandleEvent`s in time order across the day's candidates; M1 publishes the 16:00 scan's setups. Every graded setup, grade C included, is stored in `setups` under the run id, and each run in `backtest_runs`.
- **Fill model (`backtest/simulator.py`):**
  - A STOP entry with a 1-session validity skips when the first open gaps beyond the level by more than 1 ATR. It fills at the open when the bar opens through the level, else at the level.
  - The stop cap is measured from the actual fill.
  - Stop-first applies on ambiguous bars and on the entry bar. A gap through the stop fills at the open.
  - Breakeven and trails take effect from the next bar.
  - Shorts run the long logic on negated prices.
- **Sizing and costs:** grade A uses A risk; B and C use B risk. Quantity is floor(risk / R per unit), and a partial is floor(qty × fraction). Each fill gets slippage (`costs.equity_slippage_pct` per side), and every executed order is charged with `execution/costs.py`. R after costs is net P&L / planned risk.
- **Cost rates:** taken from Upstox's charges page on 2026-10-31. Intraday brokerage is min(₹20, 0.1%). STT on options is 0.15% from 2026-04-01, and NSE transaction charges are 0.00307% / 0.03553% from 2026-03-01. A DP charge applies on delivery sells. IPFT is excluded because the source gives conflicting figures. These match strategy §9.6.
- **SQL aggregation:** M2's opening window (OR and volume) is aggregated in SQL; an integration test pins it to `opening_range` / `opening_volumes`. Other 5m/15m bars come from `aggregate()`.
- **Robustness checks:**
  - **IS/OOS:** split at 70% of the date range.
  - **Walk-forward:** calendar-year results. No parameter is fitted, so every year is out-of-sample for the fixed rules.
  - **Sensitivity:** each of three parameters per module at ×0.8 and ×1.2. M1 varies `volume_mult`, `base_max_ratio` and `stop_cap_atr`; M2 varies `min_rvol`, `stop_cap_atr` and `breakeven_r`.
- **Random-direction benchmark (M2):** per filled trade, the opposite-direction twin (same entry bar, risk distance and management) is simulated once. Each of 100 seeded runs picks a direction per trade with p = 0.5.
- **Not applied until Phase 4:** daily caps, position and sector caps, min R:R, loss stops and duplicate suppression. Every setup is taken, so rupee drawdown and Sharpe overstate the capped system's risk. Drawdown in R is reported alongside.
- **Data:** M1 uses the current F&O list (survivorship), with daily history cut to the continuous segment (D-028). Intraday bars are clipped to 09:15–15:29 on weekdays (D-029). Trading days are the stored Nifty sessions.

**D-038 · Strategy v1.1 after the owner's review (2026-10-31).** The owner asked for ways to raise the win rate without stricter filters, then to continue to paper trading.
- **Diagnosis** (A + B trades, a one-off analysis of the trade CSVs joined with `setups.facts_json`):
  - The M1/M2 score factors barely separate winners from losers.
  - M1 S3 is negative in every bucket.
  - M2: 49% of trades reach +1R and 25% reach +2R, but only 23% end positive. The 0.25-ATR stop cap and the absence of a target return most of those moves.
  - 16.5% of M1 stop-outs had first been up +1R.
- **Method:** five structural variants were fixed in advance (`scripts/compare_variants.py`). Each was judged in-sample (M1 2010–2019, M2 2022–2024) and confirmed out-of-sample (M1 2020+, M2 2025+).

| Variant | In-sample: v1.0 → variant | Out-of-sample: v1.0 → variant | Adopted |
|---|---|---|---|
| M1 breakeven at 1R | −0.134 → −0.142 | +0.013 → −0.010 | no |
| M1 S2 half at 1R | −0.134 → −0.137 | +0.013 → +0.002 | no |
| M1 no S3 | −0.134 → −0.116 | +0.013 → +0.026 | **yes** |
| M2 half at 1R | −0.054 → −0.138 | −0.197 → −0.218 | no |
| M2 half at 1R + stop cap 0.5 ATR | −0.054 → −0.038 | −0.197 → −0.114 | **yes** |

- **v1.1 config:**
  - `m1.s3_enabled: false`
  - `m2.target_r: 1.0`, `target_fraction: 0.5`, `stop_cap_atr: 0.5`
  - module versions `1.1.0`
- **The v1.0 behaviour is one config line away:** the switches default to it, and unit tests cover both.
- **Full backtest of v1.1** (A + B, R after costs):
  - **M1:** 12,943 trades, win rate 41.6%, mean R −0.040, PF 0.93.
  - **M2:** 2,477 trades, win rate 46.8%, mean R −0.069, PF 0.86. It beats the random-direction p95 of −0.084.
- **The §9.5 go-live checks still fail.** Per D-022 the modules go to paper trading, where they are judged on ≥ 40 paper alerts each, with no real money at risk.
- **S3 caveat:** S3 was tested on the underlying only. The spec routes it through ITM puts, which track the underlying with delta 0.6–0.7, so the underlying result is taken as representative.

## Phase 4 — Owner answers to the OWNER? items (2026-10-31)

**D-039 · OWNER? items confirmed (hard gate 4).**
1. **Calm VIX (§1.3, §7 note 1):** recorded in `score_breakdown` with **0 points** (`vix_calm_note`), so volatility isn't double-counted.
2. **Score display (§7 note 2):** alerts show `score/max` with the real per-module maximum (M1 9, M2 8, M3 9), not /10.
3. **S3 exits (§2):** **S3 stays off** (`m1.s3_enabled: false`, D-038). The mirror-of-S1 exits stay in code in case it's re-enabled.
4. **Upstox Plus (§10):** **not now.** Module 3 is validated in paper trading, with modelled premiums in backtests (D-022). This can be revisited later.

**D-040 · Phase 4 risk manager, position engine and portfolio backtest.**
- **One engine:**
  - `execution/position_manager.Position` is the bar-by-bar engine for live paper trading and backtests alike. Phase 3's `simulate()` is now a loop over it, and a re-run reproduced all Phase 3 trades byte-for-byte.
  - The caller states `last_of_session`. Trail swings are added no later than the bar that confirms them.
  - New exits: a premium stop for option expressions (dual with the underlying stop) and a forced exit (kill switch, end of data).
- **Rule order** (first failure is recorded in `setups.reject_reason`):
  1. Kill switch.
  2. Grade C.
  3. Daily loss stop: realised + open P&L ≤ −2% of capital.
  4. M3 after a losing M3 trade: grade A only.
  5. Duplicate: same module + underlying + direction, either open or alerted within 7 days (M1), 1 day (M2) or 30 minutes (M3) (`risk.duplicate_window_minutes`).
  6. Daily cap per module, after ranking by score and then a tiebreak (M1: RS percentile; M2: RVOL).
  7. M1: at most 6 open swing positions and 2 per sector.
  8. Size zero.
  9. Open option premium within 10% of capital.
  10. Min R:R at T1 after costs, (target_r·R·qty − costs)/(R·qty + costs): ≥ 2.0 for options, ≥ 1.5 for stocks. M2 is exempt, but round-trip costs must be < 10% of planned risk.
- **Weekly stop:** at −4%, alerts still pass but are tagged `PAPER-ONLY, weekly stop hit` until Monday.
- **Sizing:** from the estimated entry (the trigger) and the capped stop before the fill, as live does. Option size is halved (× 0.5) when the VIX state is stressed.
- **Same-moment setups:** setups that arrive together (the 16:00 scan, or one 5-minute close) are ranked together. Later ones are first-come.
- **Portfolio backtest (`backtest/portfolio.py`):**
  - Order of operations: swings → bars → mark open P&L → new setups.
  - Each module runs as its own ₹5 lakh account. The live service shares one risk state across modules.
  - Setups and decisions are stored under `pf-M?-…` run ids, with daily `risk_state` rows.

**D-041 · Strategy v1.2: second owner-requested review (2026-11-01).**
- **Method:**
  1. Bucket analysis of in-sample trades only (M1 2010–2019, M2 2022–2024). The features were Nifty vs its 50/200-DMA, breadth (% of F&O stocks above their 50-DMA), the stock's own trend, extension from the 20-DMA, Nifty's opening gap and day of week.
  2. One published reference: the Zarattini/Barbon/Aziz 5-minute ORB on US stocks in play.
  3. Five candidates were fixed before any out-of-sample look.
  4. **Adoption rule:** in-sample mean R must improve, and out-of-sample mean R must not deteriorate.
- **Findings:** the market-regime features barely separate outcomes, so they are noise and not used. S2's entry extension from the 20-DMA does separate them (in-sample: within 1 ATR +0.033R, win rate 45.8%; 2–3 ATR −0.169R).
- **Results** (A + B, R after costs; in-sample → out-of-sample):

| Candidate | v1.1 | Candidate | Adopted |
|---|---|---|---|
| M1-d: S2 only if close ≤ SMA20 + 1.5 ATR | −0.116 / +0.026 | −0.097 / +0.042 (drawdown in R 742→334, 307→146) | **no**, reverted (see below) |
| M1-e: breakeven after the 2R partial | −0.116 / +0.026 | −0.116 / +0.022 | no |
| M2-c: shorts only | −0.038 / −0.114, win rate 48.2% / 44.7% | +0.054 / −0.087, win rate 53.2% / 46.9% | **yes** |
| M2-d: paper-style 5-minute ORB (OR 09:15–09:20, top 20, 0.1-ATR stop, hold to 15:15) | −0.038 / −0.114 | −0.262 / −0.439, win rate 15.5% / 15.8% | no |
| M2-e: trail on 5m swings | −0.038 / −0.114 | −0.072 / −0.129 | no |

- **Why M2-d failed:** the 0.1-ATR stop makes Indian costs (~₹20 per order, STT, GST) a large share of R.
- **M2 longs in v1.2:** the risk manager rejects them with `direction_disabled` instead of the module skipping them, so they are still stored as setups and paper trading keeps collecting evidence on them.
- **Bug found and fixed in passing:** the M2 intraday cache was keyed by (day, stock) without the trail timeframe, so a run with a different trail timeframe reused 15m bars. Earlier runs always used 15m and are unaffected.
- **Caution:** this is the second round of selection on the same history, so the out-of-sample periods are no longer fully untouched. M2's out-of-sample period is only about 22 months, and v1.2 M2 is still negative there. Paper trading remains the real test.
- **Portfolio check reverses M1-d.** In the capped portfolio (6 swing positions), fewer S2 trades free slots for other S1 trades. The M1 portfolio mean R went from −0.11 / +0.13 (v1.1, in-sample / out-of-sample) to −0.11 / +0.067 with M1-d, so **M1-d is reverted** (`m1.s2_max_extension_atr: null`, M1 stays at v1.1.0).
- **M2-c holds in the portfolio:** mean R −0.071 → −0.008, win rate 46.9% → 50.5%; the first and second halves improve (−0.035/−0.108 → +0.061/−0.077). **M2 is now v1.2.0.**
- **Rule from now on:** strategy candidates are judged on the capped portfolio backtest (Phase 4 path), not on the uncapped setup list.

## Phase 5 — Telegram (2026-11-01)

**D-042 · Alert formats and delivery.**
- **Formats:** the source PDF's example alerts aren't in the repo. Each layout (`notify/formatters.py`) carries every field of strategy §8's alert log: header (module, setup, direction, symbol), PAPER tag, grade with score/max (D-039), alert id, entry/stop/target, quantity and ₹ risk, the plan's exit rules, context and the score breakdown ("Why"). They are snapshot-tested in `tests/fixtures/telegram/`. If the PDF examples turn up, align them there.
- **HTML:** messages use Telegram HTML; every `<`, `>` and `&` outside `<b>`/`<code>` is escaped, and a test checks this for every message type. Negative amounts show as −₹.
- **Delivery (`Outbox`):**
  - At most 1 message per 1.1 s.
  - `RetryAfter` is honoured; three failed retries give up, with a warning that carries Telegram's reason.
  - Alerts arriving within 2 s are gathered. If more than 3 alerts would go out within 60 s, the pending ones go as one combined message.
  - Messages over 4,096 characters are split on line breaks.
- **Error forwarding:** ERROR logs go to Telegram at most once per distinct message per 10 minutes, with the repeat count. Telegram's own loggers are excluded to avoid loops.
- **Commands:** only `TELEGRAM_CHAT_ID` is answered; other chats are ignored and logged.
  - `/pause` and `/resume` act through the risk manager (`module_paused`).
  - `/resume` without a module also lifts `/kill`.
  - `/kill` closes all paper positions.
  - `/took`, `/skip` and `/exit` upsert `manual_trades` and refuse unknown alert ids.
  - Test alerts (`mode='test'`) never count in reports.
- **Service:** the bot starts with the app when both secrets are set. A failure to start is logged, and the service continues without Telegram.
- **One poller per token:** Telegram allows only one process to poll a bot token, so the Mac app must be stopped once the server runs.

## Phase 6 — Module 3 (2026-11-01)

**D-043 · Module 3 definitions and the premium model.**
- **Readings of strategy §4** (`DECISION`; each number is in `m3:` in config):
  - A neutral bias allows either direction; the risk manager then passes grade A only (`neutral_bias`).
  - Setup A fires on the first bar in 09:45–12:30 (by close time) that closes beyond the OR edge within the distance rule. A bar too far beyond the edge doesn't end the day.
  - If a close beyond the edge happened before 09:45, the trigger must be within 0.3% of the edge.
  - Setup B needs a break first, then a touch within 0.05% of VWAP or the edge without closing through it, then a close past the touch bar's high (low for shorts). Without VWAP data Setup B isn't evaluated. Each setup fires at most once a day.
- **R and exits in premium terms:** R = 30% of the entry premium, which is the premium-stop distance, so Target 1 = entry + 2R = 1.6 × entry.
  - Exit order on each bar:
    1. Hard exit at the open of the 15:10 bar.
    2. Gap through the premium stop.
    3. Intrabar premium stop (stop-first).
    4. Trail touch, on 5m swings confirmed after the target.
    5. Target: half.
    6. Underlying 5m close back past the OR midpoint (A) or through VWAP (B).
    7. 45-minute time stop if MFE < 0.5R.
- **Min R:R conflict (owner to confirm):** strategy §7's option R:R ≥ 2.0 after costs can't pass when T1 is exactly 2R. M3 uses §4's cost gate instead: (spread + charges) < 10% of planned risk.
- **Premium model (backtests only):**
  - Black-Scholes with vol = India VIX previous close / 100 (flat intraday), r 6.5%, q 1.2%, time to 15:30 IST on expiry day.
  - Strikes on a 50-point grid; lot size 65 throughout.
  - Slippage per side: 1 tick plus 0.5% of the premium.
  - Live uses the logged chain (`candidates_from_chain`) and the instrument master.
- **Historical expiries:** weekly on Thursday until 2025-08-31 and Tuesday from 2025-09-01 (NSE change); a holiday moves the expiry to the previous session. The master has no expired contracts (D-021).
- **Contract picker:** validated on the real Nifty chain logged on 31 Oct 2026, where both CE and PE found an ATM/1-ITM strike with delta 0.50–0.65. It is re-validated on the server's logged chains once they exist.

**D-044 · Owner decisions at hard gate 5 (2026-11-01).**
1. **M3 goes to paper:** `modules.M3.mode: paper`. Alerts and paper trades start once Phase 7 wires the live pipeline.
2. **Paper one-lot minimum:** when the configured risk % can't buy one option lot, paper mode sizes 1 lot if that lot risks ≤ `risk.paper_min_one_lot_max_pct` (1.0%) of capital.
   - The alert carries a tag with the real ₹ risk and % of capital.
   - It never applies outside paper mode.
   - Backtests keep the strict rule.
3. **M3 R:R:** confirmed as the cost gate (D-043), not R:R ≥ 2.0.
4. **Next:** proceed to Phase 7.

## Phase 7 — Live pipeline (2026-11-01)

**D-045 · Live data by intraday REST polling, not the WebSocket feed.**
- **Design:** every 5 minutes (at :20 s) the engine pulls the session's 1-minute candles from `/v3/historical-candle/intraday` for the instruments it needs, aggregates **closed** 5-minute bars (`aggregate(now=…)`), and processes every bar it hasn't processed yet.
  - The instruments: M2 candidates and positions, Nifty spot, and the current-month Nifty future (for VWAP).
- **Why this deviates from Blueprint §10's "connect feed at 09:14":**
  1. The modules decide on 5-minute closes, so a few seconds of polling lag is irrelevant.
  2. The feed's `I1` timestamp meaning (D-015, Q1) is still unverified; official exchange 1-minute candles avoid building our own.
  3. Each pull returns the whole session, so an outage or missed tick is recovered by the next successful one with **zero missing bars**. The fault-injection test checks this.
  4. Budget: about 8 requests a minute, plus 218 once at 09:30 and 16:05, against 450/min and 1,900/30 min.
  The WebSocket feed stays available (`data/feed.py`) if latency ever matters.
- **M1:** paper fills are booked at the close with the official daily bar, exactly as backtested. The intraday watcher only sends an informational "Triggered" message when the price crosses the order level.
- **M3 premiums:** marked from the option's LTP each tick, moved by the chosen strike's delta within the bar. The contract comes from the latest logged chain, which must be under 10 minutes old, else `no_contract`.
- **Restart safety:** open paper positions are rebuilt from stored alerts, replaying daily bars for M1. Setups already alerted are never alerted again. Today's and this week's realised P&L come from `paper_trades`.
- **Bar routing:** each trade only takes bars of its own timeframe and none before its trigger.
- **Universe fallback:** if the 08:30 universe snapshot for today is missing, M2 uses the newest one and logs a warning. The real-data dry run found this path dead before the fix.
- **Schedule changes:** the daily report moves to 16:45 so it includes the 16:20 M1 scan. The 16:05 job also stores every F&O stock's 1-minute candles (the RVOL baseline).

**D-046 · Owner-requested 2-year test on other instruments (2026-11-02).**
- **What ran:** M3 on Nifty, BankNifty and Sensex; M1 and M2 on the 20 largest Nifty stocks; Nov 2024 → Oct 2026 (`scripts/universe_backtest.py`, report `reports/backtest/universe_2y.md`).
- **Code changes:**
  - M3 now takes any underlying.
  - `run_m1(scan_keys=…)` scans a subset but still ranks RS across all F&O stocks.
  - `run_m2(universe=…)` restricts selection.
  - Live trading is unchanged: Nifty only, with the full M1/M2 universe.
- **Model assumptions (backtest only):**
  - **Data:** BankNifty and Sensex 1m and Sensex daily were fetched from Upstox.
  - **Expiries:** BankNifty weekly on Wednesday until 13 Nov 2024, then monthly on the last Thursday, and on the last Tuesday from Sep 2025. Sensex weekly on Friday in 2024, Tuesday in Jan–Aug 2025, Thursday from Sep 2025.
  - **Volatility:** India VIX for Nifty and Sensex; VIX × 1.2 for BankNifty, which has no VIX of its own.
  - **Contracts:** strikes every 50 / 100 / 100 points; lots of 65 / 30 / 20.
  - **Setup B** needs futures VWAP, which exists only for Nifty.
- **Top-20 list:** the 20 largest Nifty weights as commonly listed in 2025–26 (HDFCBANK … TITAN). It is not point-in-time.

**D-047 · Owner-requested option-buying test on indices and the Nifty 100 (2026-11-02).**
- **What ran:** option buying only (no option selling), last 2 years. M3 on Nifty, BankNifty and Sensex. M1 and M2 setups on the Nifty 100 expressed as bought calls (longs) and puts (shorts).
- **Model** (`backtest/stock_options.py`, `scripts/nifty100_options_backtest.py`):
  - The underlying trade is simulated unchanged, then each fill is priced with Black-Scholes, vol = RV20 × 1.2.
  - Expiries: monthly. M1 uses its expiry rule and exits 3 sessions before expiry; M2 takes the nearest monthly.
  - Strikes: M1 ITM with |delta| 0.60–0.70; M2 ATM/1 ITM with |delta| 0.50–0.65.
  - Sizing: by option risk at the underlying stop, with the paper one-lot minimum (≤ 1% of capital).
  - Lot sizes and the Nifty 100 list are today's.
- **Findings:**
  - **M1 as options isn't tradable at ₹5 lakh:** one lot almost always risks more than 1% of capital. Ignoring that limit (1 lot each), it loses: 712 trades, win rate 29%, −0.30R.
  - **M2 as put buying (v1.2 shorts) is the only positive stock-option result:** 170 trades with the risk rules, win rate 50%, +0.06R, PF 1.16, +₹37,856. The same setups as stock trades lose (−₹19,438).
  - **M3:** unchanged from D-046.
- **Live is unchanged.** Switching M2 to put buying would be a strategy change that needs the owner and paper evidence; the thin edge (+0.06R) and real stock-option spreads, which are wider than modelled, argue for caution.

## Dashboards (2026-11-02)

**D-048 · Metabase dashboards on the Oracle server (owner-approved plan, `docs/dashboard-plan.md`).**
- **Tool:** Metabase OSS **v0.64.4.5**, pinned. It has arm64 images, and the previous stable line was chosen over the newest 0.65. Power BI has no Mac app; Tableau is paid, or public.
- **Access:**
  - Bound to `127.0.0.1:3000` on the server; the owner opens it through an SSH tunnel. No firewall change; PostgreSQL stays internal.
  - Memory: Java heap capped at 1 GB, container at 2 GB (about 1.3 GB measured).
- **Data access:** read-only role `metabase_ro`, which can use only the `reporting` schema (views) and has a 30-second statement timeout. It is created or updated at every app start by `scripts/db_bootstrap.py`, with its password from `METABASE_DB_PASSWORD`. Tests prove it is denied the trading tables and writes.
- **Report logic in code:** migration 0009 creates the views (trades, filled, daily_pnl, equity, alerts with the owner's trades, setups with risk decisions, open positions, risk state, system events, chain coverage, go-live). `reporting.golive` is tested to equal the Phase 8 weekly review exactly.
- **Supporting changes:**
  - **Open positions:** the live engine writes an `open_positions` snapshot after every tick (it fails safe).
  - **Settings:** `app_settings` holds capital and the go-live thresholds for the views.
  - **Secrets:** the new values are typed as secrets, so they are redacted from logs.
- **Dashboards as code:** `scripts/metabase_setup.py` builds 6 dashboards and 31 questions via the API with an API key. It is idempotent (matching by name, with unique names enforced). Every query was verified on a local Metabase of the same version.
- **Backups:** `backup.sh` also dumps the `metabase` database, with the same upload and retention. Tested locally.
- **Trading untouched:** strategy, risk, Telegram and the schedule are unchanged.

**D-049 · M1 scan: today's daily candle from the intraday endpoint (8 Nov 2026).** Server logs show the 16:20 M1 scan was skipped every trading day (5 Nov, 6 Nov, …): "official daily candle for today not published yet" after all 5 retries. Cause: the historical endpoint only includes a session from the next day (D-019's open question, now answered), and the retries only re-read the database. Fix: before each M1 attempt, `_fill_today_daily` fetches today's `days/1` candle from the intraday endpoint for every daily target (F&O stocks, Nifty, India VIX, sector indices) and stores it with source `upstox_intraday`; the next 16:05 backfill overwrites those rows with the historical candles. **Open:** confirm on the first trading day after deploy that the intraday day candle's close equals NSE's official close (`ClsPric`), as D-019 found for the historical candle. If it doesn't, M1 scans on the last traded price for that day (a small difference) until a better source is chosen.

**D-050 · Live: intraday modules skip special sessions (8 Nov 2026).** Sun 8 Nov (Diwali Laxmi Pujan) had an NSE Muhurat session, 14:20–15:30 per the Upstox timings API, so the scheduler ran a normal day at fixed clock times: the 09:30 M2 selection found nothing, the 09:46 day bias logged "no Nifty bars", and the 16:20 M1 scan ran on the short session's daily bar (KOTAKBANK S2 alert, volume 0.1×). Backtests already skip Muhurat and special sessions for intraday logic (D-029), so live now matches: `Session.regular` (weekday, 09:15–15:30) gates the 09:30 M2 selection, the 09:47 M3 start and the 09:45 bias; the pre-flight message names the special session. M1 is unchanged, as in the backtests, which include these daily bars. Tue 10 Nov (Diwali Balipratipada) is a full holiday and needs nothing.

## Phase 6b — Module 5 liquidity sweep (2026-11-22)

**D-051 · M5 built as a research module; backtest finds no edge (owner gate).**
- **Spec:** `docs/strategy_m5_liquidity_sweep.md` v2.0.0 (owner, 22 Nov), with implementation notes at its end (level activation, same-bar merge, MSS scoring without lookahead, trail on pivots confirmed after entry, contract without M3's delta window).
- **Data:** backfilled 1m spot for BankNifty, FinNifty and Sensex from Oct 2023 and all four indices + India VIX to 20 Nov 2026 (`scripts/backfill.py --extra`; 123 chunks, 0 failed). Premiums are modelled (no Upstox Plus); vol multiples from realised vol vs Nifty: BankNifty and FinNifty 1.2, Sensex 1.0.
- **Result (3 years, research mode, 26,043 trades):** mean −0.16R after costs; every index negative in both periods (Nifty −0.13, BankNifty −0.20, FinNifty −0.20, Sensex −0.12); none beats the random-direction 95th percentile; the breakout-follow twin also loses (−0.15R), so the sweep carries no directional information here. No grade, level, setup or time bucket is positive in both periods.
- **Improvement loop (§11.2):** accepted, in order: trail only (T2 off) and wider stop buffers (0.20 → 0.30 → 0.40 PDR); filters: R ≥ 33.6% of premium, drop mid close-position, drop EQH. Result: −0.02R overall, −0.00R out-of-sample, still below random. Most of the gain is the larger R denominator (similar rupee losses divided by a wider stop), not better trades. The 0.30–0.50 PDR buffers go beyond the spec's ablation list and are labelled as exploration.
- **Not changed:** config keeps the spec defaults (v2.0.0) and `modules.M5.mode: "off"`; the loop's candidate settings are in the report only. Live wiring (alerts, chain logger for the three new indices, BSE instruments, fixture 11) waits for the owner.
- **Report:** `reports/backtest/m5_liquidity_sweep.md` (+ `.csv` of every base trade); rerun with `uv run python scripts/m5_backtest.py`.

**D-052 · M5 loss study and 60% win-rate attempt (owner request, 22 Nov 2026).** `scripts/m5_study.py` → `reports/backtest/m5_study.md`. Research risk raised to 3% (`m5.risk_pct_research`, owner); this scales rupees only.
- **Where it loses (all four indices alike):** stop exits average about −1.45R (a 5m close beyond the stop overshoots planned risk by ~45%), about 1,200 per index; trail exits about −0.4R over 2,100 trades; T2 exits win (+0.7R). 55% of trades reach +0.5R, yet 35–38% of losers were at +0.5R first. Worst buckets: 11:00–15:15 entries (before 11:00 loses about half as much), swing and equal-low levels, and trades in the direction of the daily trend.
- **Win rate:** the exit grid (36 rules, chosen on in-sample only) reaches 64% in-sample / 63% out-of-sample with "book everything at +0.5R, no trail", but mean R stays negative (−0.13 / −0.16) because a stopped trade loses about 3× what a winner makes. With the filter loop: 62% win rate in both periods, mean −0.05 / −0.04R, not above random overall; BankNifty alone ~+0.01R (beats random, but break-even).
- **Account view (₹5L, 3% risk, one trade per index at a time):** spec −₹4.0 crore over 3 years; best variant −₹28 lakh. No configuration is profitable. Config defaults are unchanged apart from the risk; M5 stays off.

**D-053 · M5 improvement round 2 (owner request, 22 Nov 2026).** `scripts/m5_improve.py [--min-win 60|0]` → `reports/backtest/m5_improve_win60.md` / `_win0.md`. Ideas aimed at the D-052 losses, added one at a time (ranked on in-sample gain, out-of-sample must also improve, every index ≥ 1 signal/day). New option `m5.stop_on_touch` (exit at the stop level when a bar trades through it; the spec uses a 5m close), off by default.
- **With the owner's 60% win-rate floor:** kept "R ≥ 15% of premium" and "skip gap setups". 61% win rate, −0.05R; ₹5L account at 3% risk: −₹30.4 lakh over 3 years.
- **Judged on money only:** kept stop buffer 0.40 PDR, stop on touch, R ≥ 15% of premium, signals before 11:00 only, skip trades with the daily trend, stop an index for the day after 1 loss, skip gaps. 54% win rate, −0.02R; −₹10.0 lakh over 3 years (−₹3.8 lakh in the last year). Still no profitable index; BankNifty closest (−₹1.25 lakh).
- **Rejected:** breakeven at +0.25R/+0.35R and a 30% runner (both worse); touch stop alone (wicks that would have recovered now stop out).
- Config unchanged apart from risk 3%; M5 stays off.

**D-054 · M5 round 3 with an untouched hold-out (owner request, 22 Nov 2026).** `scripts/m5_deep.py` → `reports/backtest/m5_deep.md`. 1m spot backfilled from Dec 2021 for all four indices; Jan 2022 – Oct 2023 used only as a final check. New options `m5.t1_pdr` and `m5.max_hold_bars` (off).
- **The signal has no directional edge in the index itself:** the signed index move after spec signals is −0.001 / −0.004 / −0.003 / −0.006 PDR at +15 / +30 / +60 min / 15:15 (26,043 signals, Nov 2023 – Nov 2026), before any option cost. Exits and filters can reshape results but cannot create an edge the entry lacks.
- **Kept this round:** T1 at +0.75R, skip expiry days. Final (all three periods, ₹5L, 3% risk): −₹11.6 lakh over ~5 years; **hold-out −₹8.4 lakh**, every index negative, none beats random. Every previous version also loses on the hold-out (spec −₹2.33 crore; D-053 best −₹10.5 lakh), so the D-052/D-053 gains were partly fitted.
- **Recommendation:** stop tuning M5 on price data; further rounds would only fit noise. Only "room to the next level ≥ 2 stops" looked positive in both periods (+0.06R) but fires ~0.1 times a day per index (fails owner rule 1) and is unproven. M5 stays off.

**D-055 · M5 back to 1% risk; one pre-declared hold-out check (owner request, 22 Nov 2026).** `m5.risk_pct_research: 1.0`. `scripts/m5_final_check.py` → `reports/backtest/m5_final_check.md`, ₹5L account at 1% risk.
- D-054 final version: −₹4.25 lakh over Jan 2022 – Nov 2026 (hold-out −₹3.14 lakh).
- Plus "room to the next level ≥ 2 stops" (declared before running): +₹0.17 lakh over ~5 years on 620 trades (+0.002R), but **−₹0.93 lakh on the hold-out, all four indices negative there**, and no index beats random. It fails the hold-out.
- **Conclusion:** M5 has no edge on price data. Its development stops here unless new data (live option-chain behaviour) is added; every past period has now been used, so further tuning cannot be tested honestly. M5 stays off.

**D-056 · M5 removed from the code (owner, 22 Nov 2026).** After D-051–D-055 showed no edge, the owner asked to remove the M5 strategy and keep everything else as it was. Removed: the spec copy, module, liquidity-level helpers, M5 position/plan classes, sizing helper, score table, settings and config entries, the M5 backtest and study scripts, their tests, and the local M5 reports. Source, config and docs are back to their state before Phase 6b (commit 81ba8bd). Kept: `scripts/backfill.py --extra` (general) and the extra index history in the local database. D-051–D-055 stay above as the record of what was tested.

## Module 6 — trend-day option buying (2026-11-23)

**D-057 · Backtest premiums for intraday option buying use a session clock.**
- **Finding:** real Nifty option prices (1-minute candles of the listed contracts, 1 Oct – 20 Nov 2026, fetched from Upstox) lose about 45% of a trading day's time value between 09:15 and 15:30. The calendar clock in `black_scholes.years_to_expiry` gives the session about 26% of a calendar day's decay, so it under-charges theta while an intraday position is held.
- **Measured how:** implied volatility of the ATM straddle at 09:20 and 15:20, 59 day/expiry pairs. On the calendar clock it falls 1.1% per session and rises 1.0% overnight (a 2.1% saw-tooth); the saw-tooth is −0.3% at a session share of 40% and +0.5% at 50%.
- **Decision:** `options/session_clock.py`: one trading day = 1/252 year, `m6.session_share` (0.5, slightly conservative for a buyer) of it inside the session. M6's backtest uses it; `scripts/m6_real_premiums.py` reruns the measurement.
- **Model against real trades:** 52 M6 signal/contract pairs in the window: real premium change minus model change = +2.3 points of premium (± 1.3), median +0.3. Model entry premiums are about 8% above real ones. The model is not flattering these trades.
- **Consequence for M3 (owner to note):** M3's backtest (D-043) uses the calendar clock. On M6 the calendar clock shows +0.24R where the session clock shows +0.14R, so M3's reported +0.57R is probably too high as well. M3 was not re-run; its paper results are the better guide.

**D-058 · M6 built as a research module; modest positive result (owner gate).**
- **Request (owner, 22 Nov):** one option-buying strategy for indices and stocks, robust, with a higher win rate, backtested on Upstox data and improved on the results; named M6.
- **Ideas tested and rejected** (stored 1m/daily data, 2022 – Nov 2026 unless stated; in-sample to Dec 2024):
  - Daily dip-buying in an uptrend (RSI-2 < 10 above the 200-day average, exit above the 5-day average), 218 F&O stocks from 2015: the stock wins 65% of the time, +0.35% per trade. As bought calls: +0.5% of premium per trade, and −3.5% with a 10% fall in implied volatility or −1.5% with 1.5% slippage. Indices: too few trades and negative in-sample. Short side: no edge.
  - Thrust-day continuation on stocks (gap/volume), turn of month on indices (real before 2018, +0.1% in 2025–26, 12 trades a year), late-day momentum on indices: no usable edge.
  - Noise-band break on 218 F&O stocks with monthly options: −1.5% of premium per trade in both periods (60,900 trades).
- **Chosen:** noise-band (trend-day) momentum on Nifty, Sensex, BankNifty and FinNifty: `docs/strategy_m6_trend_day.md` v1.0.0. Stocks are out of scope because nothing tested pays for stock-option costs.
- **Rules chosen on 2022–2024:** skip a first break before 10:05; skip after a previous day wider than 1.3x its 14-session mean; exit on a 5m close through the day's open; then band width 1.0 → 1.5 (1.5–2.0 similar). Profit targets, a tighter last-signal time and next-week expiries were tested and not adopted.
- **Result (grade A, four indices, session clock, all costs):** in-sample 543 trades, 52% wins, +0.140R, PF 1.55; out-of-sample 350 trades, 50% wins, +0.077R, PF 1.44. Positive in each year 2022–2026; beats the random-direction 95th percentile in both periods (+0.037 and +0.001). BankNifty out-of-sample −0.02R.
- **Win rate:** about 50% is the honest level. Booking everything at +25% of premium gives 60% / 54% wins but +0.04R / +0.03R.
- **Sensitivity:** slippage 1.5% per side: +0.099R / +0.036R. Session share 70%: +0.103R / +0.053R.
- **Account (₹5L, 1% risk, one-lot minimum within 1%):** +₹1.80 lakh in-sample, +₹0.32 lakh out-of-sample, max drawdown ₹36,073; 324 of 893 signals sized (BankNifty and FinNifty monthly lots mostly exceed the 1% cap).
- **Caveats:** 2025–2026 was visible during the research (a check, not a blind test); premiums are modelled; same-day signals across indices are one bet.
- **Config:** `modules.M6.mode: "off"`, parameters under `m6:`. Live wiring is not built; it waits for the owner's decision.
- **Reports:** `reports/backtest/m6_trend_day.md` (+ `.csv`), `reports/backtest/m6_real_premiums.md`.

**D-059 · M6 v1.1: confirmation by three indices and a 35% premium stop (owner request, 23 Nov 2026).** The owner asked to raise the win rate and the profit from the D-058 results. Candidates were ranked on 2022–2024; 2025–2026 had to improve as well.
- **Adopted:**
  - `m6.min_confirming_indices: 3` (`ConfirmationGate`): a grade A setup is entered only once three indices have fired a grade A setup the same way that day; earlier ones enter late at the confirming signal. Unconfirmed grade A setups: −0.02R / −0.15R, 42% / 37% wins.
  - `m6.premium_stop_pct: 35` (was 50). Profit per premium is the same at 25%, 35% and 50% (+9.3% / +9.0% / +8.0% in-sample); the tighter stop lowers the rupees at risk per lot, so more signals fit the 1% limit.
- **Result (v1.1, session clock, all costs):** in-sample 247 trades, 55% wins, +0.258R (+9.0% of premium), PF 1.81; out-of-sample 162 trades, 56% wins, +0.247R (+8.6%), PF 2.21. Every index positive in both periods; each year positive (2023 +0.11R, 2025 +0.06R). Random-direction 95th percentile: +0.170 / +0.104.
- **Account (₹5L, 1% risk):** +₹1.84 lakh in-sample, +₹1.26 lakh out-of-sample, max drawdown ₹37,652; 272 of 409 signals sized. v1.0: +₹1.80 lakh / +₹0.30 lakh.
- **Tested, not adopted:**
  - Time stops (30–180 minutes): win rate falls to 40–50%, no gain.
  - Entry on a pullback to the band, or after 1–3 further bars beyond it: no gain.
  - Filters on daily trend, gap, VIX level and change, time of day, weekday, days to expiry, breakout-bar size, distance beyond the band: none held in both periods.
  - Confirmation by 2 indices (51% / 49% wins) or by all 4 (too few trades; in-sample +0.18R).
  - A "state" form of confirmation (indices currently beyond their band) gave similar per-trade gains but an uneven win rate (57% / 49% at four indices); the signal-count form was kept.
- **Left to the owner (one config value each):**
  - Half off at +1R: 60% / 57% wins, profit per trade −4% / −19%.
  - 25% stop: account +₹3.70 lakh / +₹1.74 lakh, 53% / 55% wins; relies most on stops filling at their level.
  - No confirmation with the 35% stop: account +₹3.18 lakh / +₹1.35 lakh, 51% / 49% wins.
- **Caveat:** how many indices end up signalling on a day is known only at the close, and using it directly would be hindsight (days when all four signal: 67% wins). Only the causal form is used: the count so far, with late entry. v1.1 adds two fitted choices to v1.0, and 2025–2026 was visible throughout.
- Config: `modules.M6.version: "1.1.0"`, still `mode: "off"`.

**D-060 · M6 v1.2: 2% risk, starter and top-up, day risk cap (owner request, 23 Nov 2026).** The owner asked for more profit than v1.1 (+₹1.84 lakh / +₹1.26 lakh), more trades, larger size on the better trades, and allowed risk above 1% for M6 only.
- **Adopted (sizing only; the signal is v1.1's):**
  - `m6.risk_pct: 2.0`, used only by M6. `risk.per_alert_pct` of M1–M3 is unchanged.
  - `m6.starter_risk_pct: 0.5` (`EntryPlanner`): each grade A setup opens a starter at its own signal; on confirmation it is topped up by 1.5% as a second position; the confirming and later indices open at 2%.
  - `m6.max_day_risk_pct: 6.0`: all M6 positions of a day together; one-lot caps 1% (starter) and 2%.
- **Result (₹5L, session clock, all costs):** in-sample +₹6.49 lakh on 593 sized positions, 51% wins, max drawdown ₹85,346, worst day −₹29,532; out-of-sample +₹3.02 lakh on 267, 53% wins, drawdown ₹68,260, worst day −₹21,182. Every year positive (2025: +₹0.65 lakh). Per position on one lot: +0.226R / +0.136R, PF 1.66 / 1.58; random-direction 95th percentile +0.079 / +0.015.
- **By tier (one lot):** starter 49% / 48% wins, +0.208R / +0.071R; top-up 55% / 59%, +0.298R / +0.222R; full 56% / 53%, +0.204R / +0.283R. Starters on days never confirmed: −0.018R / −0.151R.
- **Win rate:** the overall rate is lower than v1.1's (55% / 63% of sized positions) because starters are taken before confirmation. The owner asked for a higher win rate as well; that and more trades pull opposite ways here. With `starter_risk_pct: 0` and 2% risk: 56% / 57% wins, +₹5.30 lakh / +₹2.96 lakh, drawdown ₹86,274.
- **Tested, not adopted:**
  - A new signal after an early break (`scan_from` 10:05), with and without a 1.25 band: about twice the trades at PF 1.2–1.3 and 46–50% wins; less total R than v1.1's signals.
  - A second position after +1R: −0.06R in-sample.
  - Size-up markers (index, direction, time of day, wait before entry, one-lot risk): none held in both periods.
- **Larger options, left to the owner:** starter 0.5% with full 3% (+₹9.90 lakh / +₹4.87 lakh, drawdown ₹1.25 lakh); 25% stop (+₹9.29 lakh / +₹4.94 lakh, 49% / 51% wins, drawdown ₹0.99 lakh).
- **Caveat:** profit and drawdown scale together; the backtest drawdown is 17% of the account at these settings. Nothing in v1.2 makes the signal better than in D-059.
- Config: `modules.M6.version: "1.2.0"`, still `mode: "off"`.

**D-061 · M6: listed expiries from the instrument master; 2026 and November check on real prices (owner request, 23 Nov 2026).**
- **Fault found:** the backtest's weekday rules for expiries shift a holiday expiry to the previous *known* session. At the end of the data that put the 24 Nov 2026 expiry (a holiday) on 20 Nov, the last stored day, so positions of 17–20 Nov were priced on the wrong expiry, and Sensex's 26 Nov expiry on 20 Nov.
- **Fix:** `merge_expiries` in `backtest/m6.py`: rules for the past (with later weekdays assumed open), the instrument master's dates from the first listed contract on (23 Nov for Nifty, BankNifty and FinNifty). Sensex options are not in the stored master, so Sensex keeps the rules. Only the last week of the backtest changes: out-of-sample +₹3.02 lakh → +₹3.26 lakh (20 Nov now trades); in-sample unchanged. D-060's out-of-sample figures are superseded by the report.
- **2026 to 20 Nov (v1.2, ₹5L):** +₹2,60,455 on 95 sized positions; 58% wins (69% on the 48 confirmed positions, 47% on starters); drawdown ₹41,716; worst day −₹20,451, best +₹64,693; 19 of 42 trading days profitable. Losing months: April −₹14,854, August −₹25,284, September −₹10,184.
- **November to the 20th:** +₹44,032 on 11 sized positions over 4 days (17th −₹2,751, 18th −₹5,641, 19th +₹13,800, 20th +₹38,624). Seven other positions could not be sized (BankNifty and FinNifty lots above the starter cap). The month's profit is two days.
- **Real prices:** `scripts/m6_real_premiums.py` §3 replays the window's positions on the real 1-minute premiums of the contracts still listed: 16 positions, mean premium change +28.9% real against +28.2% modelled; sized positions ₹45,100 real against ₹45,045 modelled. No premium stop was hit earlier on real prices than in the model.

**D-062 · M6 goes to paper; live wiring (owner, 23 Nov 2026).** The owner asked to deploy M6 so it takes positions in the market. Order placement stays locked until Phase 9, so this is paper trading: alerts and paper positions at live quotes. `modules.M6.mode: "paper"`, v1.2.0 rules unchanged.
- **Built:** `live/m6_live.py` (`build_m6_contexts`, `M6Live`, `UpstoxContracts`), M6 handling in `live/engine.py` (`start_m6`, `_act_m6`; option positions now carry their module, symbol and underlying), `m6_start` job at 09:05, `trend_day_alert`, `/pause M6`, `UpstoxProvider.option_contracts`.
- **Decisions taken while building:**
  - **History from Upstox, not the database.** The server stores 1-minute index history only for Nifty. Fetching 40 days per index at 09:05 (8 requests) avoids a data load and a new daily job.
  - **Contracts from Upstox's listing and live chain, not the logged chain.** The chain logger covers Nifty only, and the NSE instrument master has no Sensex options. `/v2/option/contract` returns expiries and lot sizes for all four indices (checked live 23 Nov 2026).
  - **Separate risk.** M6 keeps its own sizing and 6% day cap (D-060: higher risk for M6 only). It is outside the shared daily and weekly loss stops in both directions. `/pause M6` and `/kill` still block new M6 positions.
  - **Two live-only guards:** spread above 3% of the mid, and a signal older than 7 minutes (restart replay), both configurable in `m6:`.
  - **Top-ups** are stored as their own setup (`…-TOPUP`), because `paper_trades` and `open_positions` are keyed by setup id.
- **Checked:** 405 unit tests pass, including a full simulated day through the live engine (starter, top-up, full, pause, restart replay). A read-only run against the real API on 23 Nov built all four contexts and picked contracts for all four indices in 20 requests. Integration tests were not run (no test database on the Mac).
- **Not built:** restoring open M6 positions after a mid-session restart; M6 in the weekly review and go-live view; M6's paper P&L in the daily report (alerts are counted; option P&L is missing there for M3 as well); closing M6 options on `/kill`.
- **Live lot sizes differ from the backtest in places** (Upstox lists Sensex contracts with lot 20 for the nearest expiry and 25 for January 2027). Live sizing always uses the listed lot.
- **Server step (owner):** `docs/server-setup.md` §12.
