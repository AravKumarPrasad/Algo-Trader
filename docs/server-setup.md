# Oracle server setup (Phase 1b)

The owner runs everything in this guide. Run the commands in the order shown: blocks marked **Mac** run on your Mac in the repo folder; blocks marked **server** run over SSH. Nothing here prints a secret. Never paste `.env` contents into a chat, a ticket or a log.

What you end up with: Ubuntu 24.04 on an Ampere A1 VM (2 OCPU, 12 GB), with only SSH open. The `app` (chain logger plus scheduler) and `db` (TimescaleDB) run in Docker. You get a Healthchecks.io alert when the logger stops, and a daily `pg_dump` to OCI Object Storage.

---

## 1. Create the VM (OCI console)

1. **Region:** use your home region. Mumbai or Hyderabad is ideal because it's close to NSE and to Upstox.
2. **Create the instance:** Compute → Instances → **Create instance**.
   - Name: `algo-trader`.
   - Image: **Canonical Ubuntu 24.04** (aarch64).
   - Shape: **Ampere → VM.Standard.A1.Flex**, **2 OCPU, 12 GB** memory.
   - Networking: a new VCN with a **public subnet**; *Assign a public IPv4 address* = yes.
   - SSH keys: *Upload public key*. Use your Mac's `~/.ssh/id_ed25519.pub`; if you don't have one, create it with `ssh-keygen -t ed25519`.
   - Boot volume: **150 GB** (the Always Free total is 200 GB).
3. **Security list:** check that the subnet's default security list allows ingress **only on TCP 22**. Delete any other ingress rule. PostgreSQL is never exposed.
4. **Note the IDs:** write down the instance's **public IP** and **OCID** (instance details page).
5. **Idle reclamation (Blueprint §11):** Always Free VMs idle below 20% CPU, network and memory for 7 days can be reclaimed. Converting the account to **Pay As You Go** avoids this, and Always Free resources stay free. Decide this yourself; it's an account action.

## 2. First login and hardening

**Mac:**
```bash
ssh ubuntu@<SERVER_IP>
```

**Server:**
```bash
sudo apt-get update && sudo apt-get -y full-upgrade
sudo apt-get install -y unattended-upgrades fail2ban python3-systemd chrony ufw curl ca-certificates pipx

# security updates install automatically
echo 'unattended-upgrades unattended-upgrades/enable_auto_updates boolean true' | sudo debconf-set-selections
sudo dpkg-reconfigure -f noninteractive unattended-upgrades

# SSH: keys only, no root login (OCI images ship this way; this just verifies it)
sudo sshd -T | grep -E '^(passwordauthentication|permitrootlogin|pubkeyauthentication) '
#   expect: passwordauthentication no / permitrootlogin no (or without-password) / pubkeyauthentication yes

# firewall: SSH only (the OCI security list is the outer firewall)
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw --force enable
sudo ufw status verbose

# fail2ban for sshd, reading the systemd journal
printf '[sshd]\nenabled = true\nbackend = systemd\n' | sudo tee /etc/fail2ban/jail.local >/dev/null
sudo systemctl enable --now fail2ban
sudo fail2ban-client status sshd

# clock: chrony syncs to OCI's time source; the server stays in UTC (the app schedules in IST)
sudo systemctl enable --now chrony
chronyc tracking | grep -E 'Reference|System time'
timedatectl | grep -E 'Time zone|synchronized'

sudo reboot
```

## 3. Docker (official repository)

**Server** (after the reboot, log in again):
```bash
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker ubuntu
exit
```
Log in again so the `docker` group applies, then check:
```bash
docker run --rm hello-world && docker compose version
```

## 4. Object Storage bucket and instance principal (OCI console)

Backups are uploaded with the VM's own identity (**instance principal**), so no API keys are stored on the server.

1. **Create the bucket:** Storage → Buckets → **Create bucket**.
   - Name: `algo-trader-backups`.
   - Default storage tier: Standard.
   - Visibility: private (the default).
2. **Create a dynamic group:** Identity & Security → Domains → *Default* → Dynamic groups → **Create**.
   - Name: `algo-trader-dg`.
   - Rule: `instance.id = '<INSTANCE_OCID>'`
3. **Create a policy:** Identity & Security → Policies → **Create policy** in the compartment that holds the bucket.
   - Name: `algo-trader-backups`.
   - Statements:
     ```
     Allow dynamic-group 'Default'/'algo-trader-dg' to read buckets in compartment <COMPARTMENT_NAME>
     Allow dynamic-group 'Default'/'algo-trader-dg' to manage objects in compartment <COMPARTMENT_NAME> where target.bucket.name = 'algo-trader-backups'
     ```
   - If the compartment is the root (tenancy), write `in tenancy` instead of `in compartment …`.
4. **Install the OCI CLI** (**server**):
   ```bash
   pipx install oci-cli && pipx ensurepath
   exec bash -l
   oci os ns get --auth instance_principal          # prints your namespace: the policy works
   ```
   Policies can take a minute or two to apply. Retry if you get `NotAuthorizedOrNotFound`.

## 5. Healthchecks.io (web)

1. **Create the app check:** sign up at <https://healthchecks.io> (free) and add a check named **algo-trader app**.
   - Period: **5 minutes**. Grace: **10 minutes**.
   - Copy its **ping URL**.
2. **Optional backup check:** add a second check named **algo-trader backup**.
   - Schedule: **Cron** `0 11 * * 1-5`, time zone **UTC**. Grace: **1 hour**.
   - Copy its ping URL.
3. **Alerts:** Integrations → add **Telegram**, or e-mail, so you get the down/up alerts on your phone.

## 6. Deploy the code and `.env`

**Mac** (repo folder). Create the folder and copy `.env` once:
```bash
ssh ubuntu@<SERVER_IP> 'mkdir -p ~/algo-trader'
scp .env ubuntu@<SERVER_IP>:algo-trader/.env
ssh ubuntu@<SERVER_IP> 'chmod 600 ~/algo-trader/.env'
```

**Server:** edit `.env` and set the server-only values:
```bash
nano ~/algo-trader/.env
```
- **`HEALTHCHECKS_PING_URL=`**: the app check's ping URL.
- **`HEALTHCHECKS_BACKUP_PING_URL=`**: the backup check's ping URL (optional).
- **`OCI_BACKUP_BUCKET=algo-trader-backups`**
- **Optional new database password:** you may set a new `POSTGRES_PASSWORD` for the server. If you do, put the same value into `DATABASE_URL`. Special characters are fine (D-023).

**Mac:** deploy. This ships the committed `HEAD` over SSH, then builds and starts the stack:
```bash
scripts/deploy.sh ubuntu@<SERVER_IP>
```
The first build takes a few minutes on the A1. Re-run the same command for every later deploy.

## 7. First data load (server, outside market hours)

Run this **after 15:30 IST or at a weekend**. The live logger makes no API calls then, so this load gets the whole Upstox rate budget. It takes about 10 minutes.
```bash
cd ~/algo-trader
C="docker compose -f docker-compose.yml -f docker-compose.oracle.yml"
$C run --rm app python scripts/backfill.py --timeframes 1d            # daily candles (universe, Nifty, VIX, sectors)
$C run --rm app python scripts/backfill.py --only "NSE_INDEX|Nifty 50" --timeframes 1m
$C run --rm app python scripts/refresh_reference.py                    # instruments, ban list, events, universe
$C run --rm app python scripts/chain_snapshot.py --targets             # expect 2 Nifty expiries + 15 stocks
```
Nifty-futures 1-minute candles are fetched by the 16:05 job every trading day (D-022).

## 8. Backups (server cron)

**Server:**
```bash
cd ~/algo-trader && scripts/backup.sh          # first run by hand: expect "dump: …" and "uploaded: …"
crontab -e
```
Add these lines. Cron runs in UTC; 11:00 UTC is 16:30 IST.
```
PATH=/home/ubuntu/.local/bin:/usr/local/bin:/usr/bin:/bin
0 11 * * 1-5 cd /home/ubuntu/algo-trader && scripts/backup.sh >> /home/ubuntu/backups/backup.log 2>&1
```
To restore, first test it on a copy if you can. It **drops the current database**:
```bash
scripts/restore.sh ~/backups/<file>.dump
# or straight from the bucket:
scripts/restore.sh --from-bucket <object-name>
```

## 9. Checks

**Server:**
```bash
cd ~/algo-trader && C="docker compose -f docker-compose.yml -f docker-compose.oracle.yml"
$C ps                                                  # app and db "healthy"
$C logs app --since 15m | grep -E '"chain (cycle|targets)"|ERROR' | tail -20
$C run --rm app python scripts/chain_report.py --days 7  # Phase 1b acceptance: < 1% missing
free -h && df -h /
```
On a trading day you should see one `chain cycle` log line every 5 minutes from 09:15 to 15:30 IST, with `"failed": 0`, and Healthchecks staying green.

**Telegram: only one bot at a time.** Telegram lets one process poll a bot. As soon as the server app is up, stop the app on the Mac (`docker compose stop app` in the repo folder on the Mac). Otherwise both log `Conflict: terminated by other getUpdates request`, and commands are answered unpredictably. Check from your phone: `/status` should show the server's time and "Healthchecks: on".

**Phase 1b acceptance:** 5 consecutive trading days unattended with **< 1% missing** in `chain_report.py`.

## Rebuild or upgrade notes
- **DB image:** pinned to `timescale/timescaledb:2.31.0-pg17`. A dump only restores into the same TimescaleDB version, so upgrade deliberately and take a fresh backup first.
- **Deploys:** `scripts/deploy.sh` never copies `.env` and never deletes files on the server. Remove obsolete files by hand if a later phase renames something.

## 10. Phase 7: live paper pipeline (redeploy)

Run this outside market hours (before 08:30 or after 16:00 IST, or at a weekend).

**Mac** (repo folder):
```bash
scripts/deploy.sh ubuntu@<SERVER_IP>
```

**Server.** One-time load of the last weeks of **stock** 1-minute candles. M2's RVOL compares today's 09:15–09:30 volume with the previous 14 sessions; from then on the 16:05 job keeps it current. It takes about 2 minutes:
```bash
cd ~/algo-trader && C="docker compose -f docker-compose.yml -f docker-compose.oracle.yml"
$C run --rm app python scripts/backfill.py --timeframes 1m --from 2026-09-15
$C ps        # app and db healthy
$C logs app --since 5m | grep -E '"ready"|telegram bot started|ERROR' | tail -5
```

**What you'll get on Telegram, each trading day:**
| IST | Message |
|---|---|
| 08:45 | ✅ Ready / ⛔ Blocked (pre-flight) |
| 09:30 | 🔎 M2 picks |
| from 09:35 | M2 and M3 paper alerts (📝 PAPER), then Triggered / Partial booked / Stop moved / Exit |
| 16:20–18:00 | 🌙 M1 scan with tomorrow's swing alerts (retried if NSE's official daily candle is late) |
| 16:45 | 📊 Daily report |

Errors are forwarded automatically. `/status` shows the live state at any time.

**Phase 7 acceptance:** 5 consecutive trading days with no unhandled errors. Check with:
```bash
$C run --rm app python -c "import asyncio,os;from sqlalchemy import text;from algo.storage.db import make_engine
async def m():
    e=make_engine(os.environ['DATABASE_URL'])
    async with e.connect() as c:
        for r in await c.execute(text(\"select (ts at time zone 'Asia/Kolkata')::date d, level, component, count(*) from system_events where ts > now()-interval '7 days' group by 1,2,3 order by 1\")): print(*r)
    await e.dispose()
asyncio.run(m())"
```
plus Healthchecks staying green.

## 11. Dashboards (Metabase)

Follow **`docs/dashboard-plan.md` → "Owner steps"**. It has exact commands for:
1. adding the two secrets;
2. deploying;
3. creating your login;
4. creating the API key;
5. building the dashboards.

Open the dashboards from the Mac with:
```bash
ssh -N -L 3000:127.0.0.1:3000 ubuntu@<SERVER_IP>     # then open http://localhost:3000
```

**Backups:** `scripts/backup.sh` now also dumps the `metabase` database (your login and dashboards) as `metabase-<timestamp>.dump`, with the same upload and retention.

**Restoring Metabase only:**
```bash
$C stop metabase
$C exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d metabase --clean --if-exists --no-owner' < ~/backups/metabase-<timestamp>.dump
$C start metabase
```
If the Metabase settings are ever lost, `scripts/metabase_setup.py` rebuilds every dashboard. You only need to create the login and API key again.

## 12. Module 6 in paper (redeploy)

M6 needs no new secrets, no database migration and no data load: it reads its history, contracts and quotes from Upstox. It sends paper alerts only; it places no orders.

Run this outside market hours (before 08:30 or after 16:00 IST), from the **Mac** (repo folder):
```bash
scripts/deploy.sh ubuntu@<SERVER_IP>
```

Deploying during market hours also works, but that day is lost for M6: after a restart it stores the morning's signals as `stale_signal` and opens nothing older than 7 minutes.

**Server**, to check it came up:
```bash
cd ~/algo-trader && C="docker compose -f docker-compose.yml -f docker-compose.oracle.yml"
$C ps        # app and db healthy
$C logs app --since 10m | grep -E '"ready"|telegram bot started|m6 started|ERROR' | tail -8
```
On a trading day after 09:05 the log has one `m6 started` line listing the indices. `/status` on Telegram shows `M6 paper v1.2.0`.

**What you'll get on Telegram** on a day M6 trades:
| When | Message |
|---|---|
| A 5-minute bar after an index breaks its band (10:05–14:30) | 📝 PAPER `M6 TREND_DAY`: starter position, with the contract, the premium range, the stop premium and the lots |
| When the third index confirms | Top-up alerts for the indices holding a starter, and a full position for the confirming index |
| Next 5-minute bar | Triggered (the paper entry price) |
| At the exit | Exit with the result (premium stop, index back through the day's open, or 15:15) |

Most days there is nothing: M6 opens positions on roughly one day in five.

**Controls:** `/pause M6` stops new M6 positions (open ones run to their exits); `/resume M6` restarts it; `/kill` stops every module.

**To switch M6 off again:** set `modules.M6.mode: "off"` in `config/config.yaml`, commit, and run the deploy script.
