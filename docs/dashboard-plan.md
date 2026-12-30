# Dashboard plan: Metabase on the Oracle server

Status: **live on the Oracle server (D-048)**. Built and tested 2 Nov 2026; the owner completed steps 1–5 the same day.

**Owner decisions (2 Nov):**
- **Server capacity:** checked — 9.8 GB of memory available, 134 GB of disk free.
- **Access:** **localhost through an SSH tunnel** from the Mac (nothing to install).
- **Phone access (Tailscale):** can be added later.

## Goal

Daily and weekly visual reports of everything the system does (alerts, paper trades, P&L, the owner's own trades, go-live progress, strategy insights), always current, without exporting files.

## Design principles

The trading system comes first. The dashboard must never be able to affect it.

| Rule | How |
|---|---|
| Can't change trading data | Metabase uses a **read-only** database user that sees only reporting views |
| Can't slow trading down | Separate container with a memory cap (2 GB cap; about 1.3 GB measured); queries hit small views; the app keeps priority |
| No new internet exposure | Metabase listens on the server's localhost only. No firewall change; access through the existing SSH connection |
| PostgreSQL stays private | Metabase reaches it over the internal Docker network, as the app does |
| Report logic lives in code | Every number comes from SQL views in a versioned migration, covered by tests. Dashboards only display those views |
| Reproducible | A script recreates every dashboard via Metabase's API, so nothing is lost if Metabase is rebuilt |
| Backed up | Metabase's own settings database joins the daily `pg_dump` to OCI |

## Components affected

| Component | Change |
|---|---|
| Database | Migration `0009`: reporting views, plus an `open_positions` snapshot table and a read-only role |
| Live engine | Writes a snapshot of open paper positions after every 5-minute tick (today they exist only in memory) |
| Docker Compose | New `metabase` service: pinned version, arm64, localhost-only port, memory cap, healthcheck |
| PostgreSQL | A second database `metabase` for Metabase's own settings, in the same server, separate from trading data |
| Backups | `backup.sh` and `restore.sh` cover both databases |
| Scripts | `metabase_setup.py` creates the connection, collections, questions and dashboards (idempotent) |
| Docs | `server-setup.md` §11 gains steps for the owner; `decisions.md` gets D-048 |
| Not touched | Strategy, modules, risk, Telegram, scheduler timings |

## Dashboards

1. **Daily:**
   - today's alerts by module and grade;
   - open paper positions (entry, stop, open P&L);
   - closed trades with exit reasons;
   - realised P&L by module;
   - risk state (daily and weekly stops, kill switch).
2. **Weekly:**
   - equity curve;
   - P&L by module and by day;
   - win rate, mean R and profit factor by module;
   - grade A vs grade B;
   - best and worst trades.
3. **Go-live tracker:** every strategy §9.5 check per module, with progress toward 40 alerts and the trend over time.
4. **Strategy insights:** results by setup, direction, time of day, weekday, stock and exit reason; why setups were rejected (risk-decision mix).
5. **Your trades:** taken vs skipped; your P&L against the strategy's on the same alerts.
6. **System health:** errors and warnings by component, chain-logger coverage, daily pre-flight status.
7. **Backtest vs paper (optional, later):** backtest summaries imported from the Mac (they live only in the Mac's database), shown next to live paper results.

## Build steps (Claude, on the Mac; no server changes until the owner deploys)

1. **Views and tables:** migration 0009 (views, `open_positions`, read-only role). Integration tests on seeded data check every view's numbers against the Phase 8 weekly-review code, so the two can't disagree.
2. **Live engine snapshot:** write open positions after each tick, with unit tests. Live behaviour is otherwise unchanged.
3. **Compose service:** confirm the Metabase arm64 image and pin its version, then add the service and the `metabase` database bootstrap.
4. **Provisioning script:** build the dashboards via the API.
5. **Local preview:** run Metabase on the Mac against the local database, with a replayed paper day (30 Oct) as sample data. Check every chart, then share screenshots with the owner.
   - **Bootstrap:** the app's start-up step creates the `metabase` settings database and the read-only `metabase_ro` role (password from `METABASE_DB_PASSWORD`). Reporting views live in their own `reporting` schema, which is all the role can read.
6. **Backups:** update and test backup and restore for both databases.
7. **Docs, decisions and commit.** All tests must pass, as for every phase.

## Owner steps (exact commands)

Run everything **outside market hours** (before 09:15 or after 15:30 IST). Replace `<SERVER_IP>` with your server's IP (`137.23.40.185`). Lines marked **Mac** run in the Mac terminal, in the repo folder; lines marked **Server** run after `ssh ubuntu@<SERVER_IP>`.

### Step 1: add two secrets on the server (once)

These are random values that the commands generate themselves. Don't paste them anywhere else.

**Server:**
```bash
cd ~/algo-trader
echo "METABASE_DB_PASSWORD=$(openssl rand -hex 24)" >> .env
echo "MB_ENCRYPTION_SECRET_KEY=$(openssl rand -hex 32)" >> .env
grep -c '^METABASE_DB_PASSWORD=\|^MB_ENCRYPTION_SECRET_KEY=' .env    # expect 2
```

### Step 2: deploy (once)

**Mac:**
```bash
cd ~/algo-trader
scripts/deploy.sh ubuntu@<SERVER_IP>
```
This updates the app and starts the new `metabase` container. The first start of Metabase takes about 2 minutes.

**Server:** check that all three containers are healthy:
```bash
cd ~/algo-trader && C="docker compose -f docker-compose.yml -f docker-compose.oracle.yml"
$C ps          # app, db and metabase: "healthy" (re-run after a minute if "starting")
```

### Step 3: open the dashboard on the Mac and create your login (once)

**Mac.** Open the tunnel; it stays open while the window is open:
```bash
ssh -N -L 3000:127.0.0.1:3000 ubuntu@<SERVER_IP>
```
Then, in your browser, open **http://localhost:3000**.
1. Metabase shows its welcome screen. Create your admin account: name, email and a strong password (keep it in your password manager).
2. When it asks to "Add your data", choose **"I'll add my data later"**. The setup script connects the database in step 5.

### Step 4: create an API key for the setup script (once)

In Metabase:
1. Click the gear (top right) → **Admin settings** → **Settings** → **Authentication** → **API keys** → **Create API key**.
2. Key name: `setup`. Group: **Administrators**. Click **Create**, then copy the key.

**Server.** Add the key to `.env` without showing it anywhere:
```bash
cd ~/algo-trader && nano .env
# add a new line:  METABASE_API_KEY=<paste the key>
# save: Ctrl+O, Enter, then exit: Ctrl+X
```

### Step 5: build the dashboards (once; re-run any time to restore them)

**Server:**
```bash
cd ~/algo-trader && C="docker compose -f docker-compose.yml -f docker-compose.oracle.yml"
$C up -d app        # reload .env
$C run --rm app python scripts/metabase_setup.py
```
Expect "dashboards ready" and the list of dashboards. Refresh http://localhost:3000; the dashboards are under **Our analytics → Algo Trader**.

### Daily use

**Mac:** run `ssh -N -L 3000:127.0.0.1:3000 ubuntu@<SERVER_IP>`, open **http://localhost:3000**, and press Ctrl+C in the terminal when done.

### If something goes wrong

Paste the output of these to Claude:
```bash
$C ps
$C logs metabase --since 10m | tail -30
```
Metabase is separate from trading; stopping it (`$C stop metabase`) never affects alerts or paper trades.

## Risks and how they're handled

| Risk | Handling |
|---|---|
| Metabase uses too much memory | Capped Java heap and container memory; verified on the server before the dashboards are switched on |
| A dashboard query slows the database | Views are aggregated and indexed; the read-only role has a statement timeout |
| Numbers differ between dashboard, Telegram and weekly review | All three come from the same views and code, checked by tests |
| Metabase rebuilt or lost | Its settings are in the backed-up `metabase` database, and the provisioning script recreates the dashboards |
| Upgrades | The version is pinned; upgrades are deliberate, with a backup first |
