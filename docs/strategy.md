# Strategy Specification — Indian Stocks & Option Buying (Alert Mode)

> **Source:** "Indian stocks and option buying strategy: final version (alert mode)", Arav, 31 Oct 2026 (16-page PDF).
> **Purpose:** exact, codeable rules for Claude Code. Where the PDF was ambiguous, a **default** is set and marked `DECISION`. Defaults marked `OWNER?` need Arav's confirmation before Phase 4 (scoring) is finalised.
> **Mode:** alert + paper only. No order placement.
> **v1.1 (2026-10-31, owner review, D-038):** M1 S3 disabled (`m1.s3_enabled: false`); M2 books half at +1R and caps the stop at 0.5 × daily ATR (`m2.target_r`, `m2.target_fraction`, `m2.stop_cap_atr`). The tables below are v1.0; config holds the live values.

---

## 0. Glossary and shared definitions

| Term | Definition (implementation) |
|---|---|
| Trading day / session | NSE cash session 09:15–15:30 IST, from Upstox holiday/timings API. |
| ATR(n) | Wilder ATR on daily candles, n = 14 unless stated. "Daily ATR" = ATR(14) daily as of prior close. |
| Swing high (daily) | Bar *i* whose high is greater than the highs of bars *i−2, i−1, i+1, i+2*. **Confirmed only at the close of bar i+2** (`DECISION`: no lookahead; the swing is unknown before then). Swing low mirrors. |
| Swing high/low (5m, 15m) | Same 2-bars-each-side rule on that timeframe, confirmed at close of bar *i+2*. |
| NR7 | Day whose high−low range is the smallest of the last 7 days (inclusive). |
| RS percentile | For each stock in the F&O universe: `rs = mean(ret_63d, ret_126d)` on daily closes; percentile rank (0–100) across the universe that day. |
| 52-week-high ratio | `close / max(high over last 252 sessions)`. |
| Expected daily move (pts) | `Nifty_prev_close × (IndiaVIX_prev_close / 100) / 16`. (VIX ÷ √252 ≈ VIX ÷ 16.) |
| VIX percentile | Percentile of today's pre-open India VIX (prev close) within the last 252 daily closes. |
| Opening range (OR) | High/low of 09:15–09:30 (three 5-minute candles). |
| RVOL (Module 2) | `volume(09:15–09:30 today) / mean(volume(09:15–09:30) over prior 14 sessions)`. |
| VWAP (Nifty) | `DECISION`: Nifty 50 index has no volume. Use **Nifty current-month futures** session VWAP (from 09:15), mapped onto spot by the futures–spot basis at each bar. |
| R | Initial risk per unit = |entry − initial stop| (in premium for options, in price for stock). |
| Grade | A: score ≥ 7 (full size) · B: 5–6 (half size) · C: < 5 (logged, no alert). |
| Instrument data | Lot size, expiries (holiday-adjusted) and strikes always come from the **Upstox instrument master**, never hard-coded. Reference values as of Oct 2026: Nifty lot 65; Nifty weekly expiry Tuesday; stock and Bank Nifty options monthly (last Tuesday). |

---

## 1. Layer 0 — Market context (computed daily, never blocks alone)

### 1.1 Daily trend state (Nifty daily, computed before 09:15 from data up to prior close)
- **Uptrend:** last two confirmed swing highs rising AND last two confirmed swing lows rising.
- **Downtrend:** last two swing highs falling AND last two swing lows falling.
- **Mixed:** anything else, OR Nifty closed below the latest swing low while in Uptrend (above the latest swing high while in Downtrend). Flip is immediate.
- Effect: longs +1 in Uptrend (shorts need +1 extra → implemented as −1 to shorts); mirror in Downtrend; no adjustment in Mixed.

### 1.2 Intraday day bias (Nifty, fixed at 09:45)
- `move = Nifty_spot(09:45 close of 09:40–09:45 bar) − Nifty_prev_close`.
- `threshold = 0.25 × expected_daily_move`.
- Up if `move > threshold`; Down if `move < −threshold`; else Neutral.
- Neutral → Module 3 alerts only if grade A.

### 1.3 Volatility state (India VIX percentile, 252 days)
| Percentile | State | Effect |
|---|---|---|
| < 30 | Calm | Recorded with 0 points (owner-confirmed, D-039; see §7 note 1) |
| 30–80 | Normal | none |
| > 80 | Stressed | Option alerts −1; prefer stock/ITM; half size |

- Intraday targets larger than `1.2 × expected_daily_move` (in underlying points) are trimmed to that value.

---

## 2. Module 1 — Stock swing (2–15 days)

**Universe:** NSE F&O stocks, excluding stocks in the F&O ban list for the next session.
**Scan time:** `DECISION` **16:00 IST** (not 15:30) using the official daily candle from the Historical/Intraday API, because NSE's official close is computed from the last 30 minutes and differs from the last traded price.
**Output:** alerts for **tomorrow** with trigger price.

### S1 — Breakout from tight base (long)
| Check | Rule |
|---|---|
| Strength | RS percentile ≥ 70 AND 52w-high ratio ≥ 0.90 |
| Tight base | `range(last 10 days) < 0.60 × range(prior 40 days)` OR an NR7 day within the last 3 days. Range = max(high) − min(low) over the window. |
| Base high | max(high) over the last 10 days excluding the trigger day. |
| Trigger (day T) | close > base high AND volume ≥ 1.5 × SMA20(volume) AND close in top third of day's range: `(close − low)/(high − low) ≥ 2/3` |
| Entry (day T+1) | Buy-stop at trigger candle's high. **Skip** if T+1 opens > trigger high + 1 × ATR. If T+1 opens above trigger high but within 1 ATR, entry = open. |
| Stop | trigger candle low; if `entry − low > 1.5 ATR`, stop = entry − 1.5 ATR |
| Exit | Book half at +2R. Trail remainder below each new confirmed higher daily swing low. Time stop: exit all at close of session 7 if price never reached +1R (`DECISION`: PDF says "not at +1R within 7 sessions"; read as MFE) |

### S2 — Pullback to support in a leader (long)
| Check | Rule |
|---|---|
| Strength | RS percentile ≥ 60 AND last two confirmed daily swing highs rising AND last two swing lows rising |
| Pullback | low within 1 ATR of either (a) the last breakout level (most recent S1 base high that was broken) or (b) the last confirmed swing low; AND mean volume of pullback days < mean volume of the prior advance (swing low → swing high leg) |
| Trigger | close > previous day's high, OR (previous day is an inside day AND close > that inside day's high) |
| Entry | `DECISION` (PDF gives no S2 entry): next session buy-stop at trigger day's high, same gap rule as S1 |
| Stop | pullback low − 0.25 ATR |
| Exit | Book half at +2R; remainder exits on a daily close below the most recent confirmed higher low, or at close of session 10 |

### S3 — Breakdown (short, only when Layer 0 trend = Downtrend)
| Check | Rule |
|---|---|
| Strength | RS percentile ≤ 30 |
| Trigger | close < last confirmed swing low AND volume ≥ 1.5 × SMA20(volume) AND close in bottom third of range |
| Expression | **ITM puts only, half size** |
| Entry/Stop/Exit | `DECISION` mirror of S1: entry below trigger low next day; stop above trigger high capped at 1.5 ATR (underlying); book half at 2R; trail above confirmed lower swing highs; 7-session time stop. Owner (D-039): S3 stays **disabled** in v1.1 (D-038); these exits apply only if it is re-enabled. |

### Instrument selector
| Condition | Express through |
|---|---|
| (S1 or S3) AND IV cheap AND no results within holding window (15 sessions) AND option spread < 2% of premium | ITM option, delta 0.60–0.70 |
| S2, OR IV expensive, OR results inside window, OR wide spread | Stock (delivery) — S3 has no stock route: skip if options fail the check |

- **Expiry:** current month if ≥ 15 trading days remain, else next month. Exit any option ≥ 3 sessions before expiry. Never hold through results.
- **IV cheap/expensive:** IV percentile over 60 logged sessions once available; before that, stand-in `ATM_IV / RV20` (RV20 = 20-day realized vol of the stock, annualized): < 1.1 cheap, > 1.4 expensive.
- For option expressions, stops/targets are monitored on the **underlying** levels above; premium values in the alert are estimates at alert time.

---

## 3. Module 2 — Stocks in play (intraday, cash)

**Universe:** F&O stocks with 20-day average turnover ≥ ₹50 crore AND ATR(14)/close ≥ 1.5%.
**Selection at 09:30:**
1. Compute RVOL for each universe stock.
2. Keep RVOL ≥ 2; rank descending; keep top 10.
3. Direction: 09:15–09:30 combined candle green (close > open) → longs only; red → shorts only; doji (close = open) → skip.

| Item | Rule |
|---|---|
| Trigger | A 5-minute candle closing between 09:35 and 11:00 (inclusive of the 10:55–11:00 bar) beyond OR high (long) / OR low (short) |
| Entry | Close of trigger candle (paper fill at next 1-minute open + slippage) |
| Stop | Opposite OR side; if distance > 0.25 × daily ATR, stop = entry ∓ 0.25 × daily ATR |
| Management | At +1R, move stop to breakeven |
| Exit | Trail below each confirmed 15-minute swing low (long) / above swing high (short); otherwise exit at 15:15 |
| Limits | Max 3 Module 2 alerts per day; max 1 per stock |
| Target | None (no fixed target) |

- `DECISION`: Module 2 is **exempt from the minimum reward-to-risk gate** (it has no Target 1). It must still pass the cost check: estimated round-trip costs < 10% of planned risk.
- Expected win rate 25–40%, with a few large winners.

---

## 4. Module 3 — Nifty option buying (selective intraday)

**Direction:** only in the 09:45 day-bias direction. Neutral bias → grade A only.

### Setup A — Opening range breakout (09:45–12:30)
1. OR = Nifty spot high/low of 09:15–09:30.
2. OR width must be 0.2%–0.9% of Nifty prev close; else no Setup A today.
3. Trigger: a 5-minute candle closes beyond OR in the bias direction, with the close between 09:45 and 12:30.
4. If the first such break closed before 09:45: alert only while spot is within 0.3% of the OR edge (checked on each 5-minute close from 09:45).
5. Skip if spot is > 0.85% beyond the OR edge at trigger time.

### Setup B — VWAP pullback (10:15–13:30)
1. OR has already broken in the bias direction.
2. Price pulls back to VWAP (futures-based, §0) or to the broken OR edge — a 5-minute candle low (long) / high (short) touches within 0.05% `DECISION` — with no 5-minute close back through it.
3. Trigger: next 5-minute candle closes back in the bias direction (close > prior candle high for longs, `DECISION`).

### Contract
| Rule | Choice |
|---|---|
| Expiry | Nearest weekly with ≥ 2 trading days left; on Monday and Tuesday use next week's |
| Strike | ATM or 1 strike ITM with delta 0.50–0.65 (choose the strike whose delta is closest to 0.575) |
| Cost gate | bid-ask spread < 1% of premium AND (spread + estimated charges) < 10% of planned risk |

### Exits
- **Stop (first hit):** Nifty 5m close back past the OR midpoint (A) or back through VWAP (B); OR premium falls 30% from entry.
- **Target 1:** +2R on premium → book half; trail remainder behind confirmed 5-minute swing lows (calls) / highs (puts) of Nifty.
- **Time stop:** exit if not at +0.5R within 45 minutes of entry.
- **Hard exit:** 15:10. No overnight index options.
- **Limits:** max 2 Module 3 alerts per day; after one losing Module 3 trade, grade A only for the rest of the day.

---

## 5. Option chain analytics (score adjusters only; never triggers)

**Logger (starts Phase 1b, runs every trading day):** every 5 minutes 09:15–15:30, snapshot the Upstox option chain for (a) Nifty current weekly expiry and (b) the Module 1 watchlist's chosen monthly expiry. Store per strike: CE/PE LTP, bid, ask, OI, volume, IV, delta, gamma, theta, vega, PCR.

| Metric | Formula |
|---|---|
| Overall OI PCR | Σ put OI ÷ Σ call OI, all strikes |
| Near-ATM PCR | same over ATM ± 5 strikes (Nifty: ± 250 points) |
| PCR change | near-ATM PCR now − near-ATM PCR at 09:30 |
| Call wall | strike above spot with max call OI; put wall = strike below spot with max put OI. Merge adjacent strikes within 1 strike step whose OI ≥ 70% of the max into one zone (`DECISION`). |
| OI shift (bullish) | Since 09:30: call OI at nearest resistance strike falling AND put OI at ATM/near-ATM rising (each by ≥ 5%, `DECISION`). Bearish = mirror. |
| Room check | Long entry within 0.3% of call wall (short within 0.3% of put wall) → −1 |
| IV percentile | Module 3: ATM IV percentile over last 20 logged sessions. Module 1: over last 60 logged sessions. Before enough history: stand-in ATM IV ÷ RV20 (< 1.1 cheap, > 1.4 expensive). |

PCR is used mainly through its change; overall PCR outside 0.8–1.3 is logged as a crowding note (no score).

---

## 6. Scoring

Base: a valid setup = **+3**. Grade A ≥ 7, B 5–6, C < 5. Every evaluated setup is stored with `score_breakdown` (JSON) whether or not it alerts.

**Module 1 (max 9)**
| Condition | Points |
|---|---|
| S1/S2/S3 triggered (required) | +3 |
| RS percentile ≥ 85 (S3: ≤ 15) | +1 |
| 52w-high ratio ≥ 0.95 (S1, S2) | +1 |
| Trigger volume ≥ 2 × 20-day average | +1 |
| Sector index making higher highs OR beating Nifty over 20 days (S3: opposite) | +1 |
| Direction matches daily trend state | +1 (against: −1) |
| Option expression and IV cheap | +1 (expensive: −1 and switch to stock) |

**Module 2 (max 8)**
| Condition | Points |
|---|---|
| RVOL ≥ 2 and OR break (required) | +3 |
| RVOL ≥ 4 | +1 |
| Opening gap ≥ 0.5% in trade direction | +1 |
| Nifty day bias agrees | +1 (opposes: −1) |
| Stock's own daily swing structure agrees | +1 |
| OR width ≤ 0.5 × daily ATR | +1 |

**Module 3 (max 9)**
| Condition | Points |
|---|---|
| Setup A or B in bias direction (required) | +3 |
| 09:45 move > 0.5 × expected daily move | +1 |
| Direction matches daily trend state | +1 (against: −1) |
| Trigger candle range ≥ 1.2 × mean range of prior 6 five-minute candles | +1 |
| OI shift in trade direction | +1 |
| Near-ATM PCR change ≥ +0.05 (long) / ≤ −0.05 (short) | +1 (opposite: −1) |
| ATM IV percentile < 50 | +1 (> 80: −1) |
| India VIX percentile > 80 | −1 |
| Entry within 0.3% of opposing OI wall | −1 |

**Daily caps:** M1 top 5 (by score, then RS), M2 top 3, M3 top 2 → max 10 alerts/day.
**Tuning rule (paper only):** if fewer than 3 A/B alerts across 5 sessions, lower the B threshold to 4 for paper alerts, tagged `grade=B4`, tracked separately; revert if grade-4 trades lose money over ≥ 30 samples. Threshold is a config value per module.

---

## 7. Risk and sizing

| Limit | Value |
|---|---|
| M1 risk per alert | A 1.0%, B 0.5% of capital |
| M2 risk per alert | A 0.5%, B 0.25% |
| M3 risk per alert | A 0.5%, B 0.25% |
| VIX Stressed (> 80th pct) | option alerts at half size (applied after grade sizing) |
| Daily loss stop | 2% of capital (realised + open paper P&L) → no more alerts that day |
| Weekly loss stop | 4% of capital → all modules paper-only until next Monday (`DECISION`: in alert mode, alerts still sent but tagged `PAPER-ONLY, weekly stop hit`) |
| Open option premium | ≤ 10% of capital at any time |
| Open swing positions | ≤ 6 total, ≤ 2 per sector |
| Min reward-to-risk at T1, after costs | Options ≥ 2.0; stocks ≥ 1.5; Module 2 exempt (§3) |

**Sizing**
- Options: `lots = floor(capital × risk% / ((entry_premium − stop_premium) × lot_size))`. If 0 → skip alert, or for Module 1 fall back to stock expression.
- Stocks: `shares = floor(capital × risk% / |entry − stop|)`.
- Capital is a config value (default ₹5,00,000 per PDF example).

**Notes**
1. **Confirmed (D-039):** Layer 0 gives option alerts +1 when VIX percentile < 30, but the Module 1/3 score tables don't list it, and Module 3 already scores IV percentile. **Recorded in `score_breakdown` with 0 points** (avoids double-counting volatility).
2. **Confirmed (D-039):** Score denominators in the PDF's example alerts show "/10". Real maximums are M1 9, M2 8, M3 9. Alerts show `score/max` per module.

---

## 8. Alerts and logging

Telegram formats follow the PDF examples (index, stock end-of-day, stocks-in-play). Each alert has `alert_id` = `YYYY-MM-DD-<MODULE>-<NN>` (e.g. `2026-11-03-M3-01`).

Additional alert types: **M1 trigger hit** (next-day watcher saw price cross the trigger), **partial booked**, **stop moved**, **exit**, **daily/weekly stop hit**, **daily summary**.

**Log fields (one row per evaluated setup, including grade C):** alert_id, timestamp, module, setup, direction, grade, score, score_breakdown, instrument, expiry, strike, entry_zone, stop, target1, context snapshot (spot, VIX, VIX pct, ATM IV, IVP, near-ATM PCR, call wall, put wall, day bias, trend state), outcome fields (hit_t1, hit_stop, MFE, MAE, exit_price, exit_reason, R_multiple), owner fields (taken_by_you, your_entry, your_exit, notes).

---

## 9. Validation plan (from PDF, made concrete)

1. **Backtest (price rules only):** M1 on daily candles (2010→ if available; minimum 2015→); M2 and M3 on 5-minute candles built from 1-minute data (Jan 2022→). Options P&L in backtests is **modelled** (see §10); equity P&L is real.
2. **Random-direction benchmark:** for M2 and M3, rerun identical entries/exits with a random direction (fixed seed, 100 runs). A rule has an edge only if its after-cost mean R beats the benchmark's 95th percentile.
3. **Chain logger** runs from Phase 1b onward.
4. **Paper alerts** for all modules (target: weeks 3–10 of the strategy timeline, counted from when the live system runs).
5. **Go-live per module** only after ≥ 40 paper alerts in that module and all checks pass: mean R > +0.2 after costs; profit factor > 1.3; grade A mean R > grade B mean R; max drawdown < 8% of capital at planned sizes; both halves of the sample positive. Start live at 25% size for the first month.
6. **Costs in every test:** brokerage, STT (equity intraday 0.025% sell; option sell 0.15% of premium; exercised ITM option 0.15% of intrinsic), exchange transaction charges, SEBI fee, stamp duty (buy side), GST, plus slippage of half the bid-ask spread on entry and exit (backtests without spread data: 0.05% equity, 1 tick + 0.5% of premium options — `DECISION`).

---

## 10. Known limitations (must be stated in every backtest report)

- **No free historical option chain.** Upstox does not provide historical chains; expired-option candles (with OI) require the paid **Upstox Plus** plan. Default: options legs are backtested using the underlying's moves with a Black-Scholes premium model (IV from India VIX for Nifty; RV20 × 1.2 for stocks) — `DECISION`. Real premium behaviour (theta, IV crush, spreads) is validated only in paper trading. Owner (D-039): **not now**; optionally buy Upstox Plus later to validate Module 3 on real expired-option candles.
- **Option-chain scores (OI shift, PCR change, IV percentile, walls) cannot be backtested** until enough snapshots are logged; backtests score them as 0 and report results with and without them.
- **Survivorship bias:** the F&O list changes over time. Default: use the current list for backtests and flag it; start logging a daily F&O list snapshot now for future point-in-time tests.
- **Corporate actions:** daily data must be split/bonus-adjusted for 52-week-high, RS and ATR. Phase 1 must confirm whether Upstox data is adjusted.
- Module 2 evidence comes from US stocks; it is unproven in India.

---

## 11. Data requirements summary

| Data | Source | Frequency |
|---|---|---|
| F&O stock list, lot sizes, expiries, strikes | Upstox instrument master | Daily 08:30 |
| F&O ban list | NSE daily "securities in ban period" file (`DECISION`; fallback: mark `ban_status=unknown` in alert) | Daily 08:30 |
| Results / board-meeting dates | NSE corporate event calendar (`DECISION`; fallback: treat as "results inside window" → stock expression) | Daily 08:30 |
| Sector map + sector indices | NSE sectoral index constituents (CSV, monthly) + index candles from Upstox | Monthly / daily |
| Daily candles: F&O stocks, Nifty, India VIX, sector indices | Upstox historical | Backfill + daily |
| 1-minute candles: F&O stocks, Nifty, Nifty futures | Upstox historical (Jan 2022→) + live feed | Backfill + live |
| Option chain snapshots | Upstox option chain API (Analytics Token) | Every 5 min in session |
| Bid/ask for spread checks | Live feed `full` mode (5-level depth) | Live |
