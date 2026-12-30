# CLAUDE.md — Algo Trader

Read `PROJECT_BLUEPRINT.md` and `docs/strategy.md` in full before doing anything. They are the source of truth.

## How to work in this repo
- Build **one phase at a time** (Blueprint §13), in order. Finish, run the acceptance checks, then continue per the Autonomy section below.
- Phase order matters: the option chain logger (Phase 1b) is deployed to Oracle early so chain history accumulates while the rest is built.
- Build Modules 1 and 2 before Module 3.
- Items marked `OWNER?` in `docs/strategy.md` must be confirmed with the owner before Phase 4. Items marked `DECISION` are defaults; implement them, keep them configurable.
- If official docs (Upstox, Oracle, libraries) contradict the blueprint or strategy, stop and ask. Record the outcome in `docs/decisions.md`.
- At the end of each phase, report: files changed, how to run it, test/acceptance results, deviations from the blueprint, and open issues. Keep it concise.

## Autonomy (run-to-gate mode)
The owner has authorised you to work autonomously inside this repository. Do not wait for approval between routine steps or between phases. When a phase passes its acceptance criteria: commit (`git add -A && git commit -m "Phase X complete: <summary>"`), write the phase report to `docs/progress.md`, then continue to the next phase using its prompt in `PROMPTS.md`.

Stop and wait for the owner **only** at these hard gates:
1. **Credentials needed** — Upstox Analytics Token, Telegram bot token/chat ID, Healthchecks URL, OCI details. Say exactly what to put in `.env`; never ask for secrets in chat.
2. **Server work** — anything run on the Oracle server (Phases 1b, 7). Provide exact commands in `docs/server-setup.md`; the owner runs them.
3. **After Phase 3 backtest reports** — owner reviews results before Phase 4.
4. **Start of Phase 4** — owner answers the `OWNER?` items.
5. **After Phase 6 (M3 report) and the M6 report** (`docs/strategy_m6_trend_day.md`) — owner decides whether the module goes to paper.
6. **Anything outside this repo** — installing system software, changing macOS settings, touching other folders, paid services, accounts.
7. **Blocked** — a spike finding contradicts the blueprint, or the same failure persists after 3 fix attempts.

Autonomy never extends to: placing orders, broker account actions, `git push --force`, deleting data outside the repo, or disabling tests to make them pass.

## Commands
- Install: `uv sync`
- Tests: `uv run pytest`
- Lint/format: `uv run ruff check . && uv run ruff format .`
- Types: `uv run mypy src`
- Run locally: `docker compose up -d --build`
- Backfill: `uv run python scripts/backfill.py --from 2022-01-01`

## Hard rules
- Never commit `.env` or any token. Never print tokens in logs.
- Never expose PostgreSQL outside the Docker network.
- No live order placement code until Phase 9 is explicitly approved. Any module with `mode: live` must raise an error before then.
- Do not use the original `pandas-ta`. Use TA-Lib plus our own indicator code.
- APScheduler 3.11.x, not 4.x.
- All datetimes timezone-aware; store UTC, schedule in `Asia/Kolkata`.
- Modules see closed candles only. Swings are confirmed only 2 bars after the swing bar. Fills at next bar open + slippage; stop assumed first when a bar hits both stop and target; overnight gaps through a stop fill at the open.
- Nifty VWAP comes from Nifty current-month futures, never the index.
- Lot sizes, expiries and strikes come from the Upstox instrument master, never hard-coded.
- Every evaluated setup is stored, including grade C.
- Money and rule logic (costs, sizing, P&L, exits, risk, scoring) needs unit tests before use.
- Backtest and live run the same module, scoring, risk and position-manager code.
- Strategy numbers live in config or `scoring/tables.py`, not scattered in code.
