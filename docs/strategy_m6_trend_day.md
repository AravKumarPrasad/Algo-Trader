# Module 6 — Trend-day option buying on the indices

Version 1.2.0 · 23 Nov 2026 · status: paper (`modules.M6.mode: "paper"`, owner decision 23 Nov 2026, D-062).

## 1. In one paragraph

Most days an index stays within its usual distance from the open. On the days it closes a 5-minute bar well outside that distance, the move tends to continue until the close. M6 watches Nifty, Sensex, BankNifty and FinNifty for such a break. Each index that breaks gets a small starter position (0.5% of capital at risk) in calls or puts. Once three of the four have broken the same way, the day is confirmed: starters are topped up to the full 2% risk and any further index is entered at 2%. Positions are held until the index closes back through the day's open, the premium falls 35%, or 15:15. Winners are larger than losers; about half the positions win.

## 2. What the backtest says

Jan 2022 – Nov 2026, four indices, all costs and slippage, modelled premiums (§8). Rules were chosen on 2022–2024; 2025–2026 is the check. ₹5,00,000 account.

| | 2022–2024 (rules chosen here) | 2025–2026 (check) |
|---|---|---|
| Net profit | **+₹6.49 lakh** | **+₹3.26 lakh** |
| Positions sized | 593 | 268 |
| Win rate, all positions | 51% | 53% |
| Win rate, confirmed positions (top-up and full) | 56% | 57% |
| Largest drawdown | ₹85,000 | ₹68,000 |
| Worst day | −₹29,500 | −₹21,200 |

- Every year is profitable: 2022 +₹2.38 L, 2023 +₹1.13 L, 2024 +₹2.98 L, 2025 +₹0.65 L, 2026 +₹2.60 L (to 20 Nov). 22 of the 58 months lose money.
- Per position on one lot: +0.23R and +0.15R (profit factor 1.66 in both); better than random direction in both periods.
- By tier (one lot): starters win 49% / 49% (+0.21R / +0.10R); top-ups 55% / 59% (+0.30R / +0.22R); full positions 56% / 53% (+0.20R / +0.28R). Starters on days that are never confirmed lose (−0.02R / −0.10R); they are the price of being in early on the days that are.
- At 1.5% slippage per side instead of 0.5%: +0.17R and +0.09R per position.
- **2026 so far** (to 20 Nov): +₹2.60 lakh on 95 sized positions, 58% wins (69% on confirmed positions), drawdown ₹42,000; three losing months of eleven (April, August, September). November: +₹44,000 on 11 positions, almost all from 19 and 20 Nov.
- **Real prices:** the 16 positions of Oct–Nov 2026 whose contracts are still listed were replayed on real 1-minute premiums: real ₹45,100 against the model's ₹45,045 (`reports/backtest/m6_real_premiums.md` §3).
- Full tables: `reports/backtest/m6_trend_day.md` (`scripts/m6_backtest.py`).

**Against version 1.1** (1% risk, entry only at the confirmation): profit +₹1.84 L / +₹1.22 L → +₹6.49 L / +₹3.26 L; positions 196 / 74 → 593 / 268; drawdown ₹38,000 → ₹85,000. The overall win rate is lower (55% / 62% of sized positions → 51% / 53%) because starters are taken before the day is known to be a trend day.

**The signal is the same as in v1.1.** v1.2 changes how much is risked and when. More profit comes with more drawdown: the drawdown is 17% of the account and the worst day 6%.

**Choices, each one or two config values:**

| Choice | Net ₹ (2022–24 / 2025–26) | Win rate | Largest drawdown |
|---|---|---|---|
| **v1.2 (this spec): starter 0.5%, full 2%** | +6.49 L / +3.26 L | 51% / 53% | ₹85,000 |
| No starter, 2% at the confirmation | +5.30 L / +2.86 L | 56% / 57% | ₹86,000 |
| Starter 0.5%, full 3% | +9.90 L / +5.05 L | 51% / 53% | ₹1,25,000 |
| 25% premium stop | +9.29 L / +5.22 L | 49% / 51% | ₹99,000 |
| Day risk cap 4% instead of 6% | +4.99 L / +2.51 L | 51% / 52% | ₹53,000 |
| v1.1 (1%, no starter) | +1.84 L / +1.22 L | 55% / 62% | ₹38,000 |

- For the highest win rate, turn the starter off (`starter_risk_pct: 0`): 56–57% wins and about the same drawdown, for less profit in both periods.
- Profit targets raise the win rate and lower the profit (book everything at +0.5R: 66% / 61% wins, profit per position down by two thirds or more). Not used.

## 3. The noise band

For each 5-minute bar of the session:

- `sigma[bar]` = the mean of `|close / session open − 1|` at that bar over the last 14 complete sessions.
- Upper band = `max(today's open, previous close) × (1 + 1.5 × sigma[bar])`.
- Lower band = `min(today's open, previous close) × (1 − 1.5 × sigma[bar])`.

Using the higher (lower) of open and previous close means a gap alone is never a breakout. The band widens through the day, as the usual distance from the open grows. Source: Zarattini, Aziz, Barbon, "Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)", 2024. Code: `indicators/noise_band.py`.

## 4. Signal

- Bars are closed 5-minute spot candles of the index. Only the bar's close counts; a wick through the band is not a signal.
- The bars opening from 09:45 to 14:30 are checked. The **first** close above the upper band is a call setup; the first close below the lower band is a put setup.
- One setup per index per day. After it, the day is finished for that index, whether the setup was traded or not.
- If the 09:15 bar is missing, there is no reference open and no signal that day.

## 5. Filters and grade

Every setup is stored. Two filters decide whether it is traded:

| Filter | Rule | Why |
|---|---|---|
| `signal_time_ok` | The break came on the 10:05 bar or later | A first break in the first 50 minutes is opening noise: −0.15R in 2022–2024, +0.01R after. |
| `prev_range_ok` | Yesterday's high–low range ≤ 1.3 × its 14-session mean | After an unusually wide day, breaks reverse: −0.23R in 2022–2024, −0.15R after. |

Grade A = both hold (score 7). Otherwise grade C: stored, never traded. There is no grade B.

### 5a. Confirmation by the other indices (v1.1)

A grade A setup is traded only when at least 3 of the 4 indices have fired a grade A setup in the same direction that day (`min_confirming_indices`).

- The third signal confirms the day. The two indices that signalled earlier are entered then, late, at the next bar's open; the contract is chosen at that moment.
- A fourth index that signals later is entered at its own signal.
- Grade C setups confirm nothing. Calls and puts are counted separately.
- Why: a break on one index alone is usually a local move. Grade A setups that were never confirmed made −0.02R in 2022–2024 and −0.15R in 2025–2026 (42% and 37% wins).
- Cost: on confirmed days the early indices would have done much better entered at their own signal (+0.48R against +0.26R entered late). The starter (§5b) captures part of that.

### 5b. Starter and top-up (v1.2)

- **Starter:** every grade A setup opens a position at its own signal with `starter_risk_pct` (0.5%) of capital at risk, before anyone knows whether the day will be confirmed.
- **Top-up:** when the third index confirms the day, each index holding a starter gets a second position at `risk_pct − starter_risk_pct` (1.5%), entered on the next bar with its own contract and its own 35% stop.
- **Full:** the confirming index, and any index that signals later that day, opens one position at `risk_pct` (2%).
- If the day is never confirmed, the starters are all that is held. They run on the normal exits.
- Each position is managed on its own: own entry premium, own stop.

## 6. Contract

- Call for a break up, put for a break down.
- Expiry: the nearest one with at least 1 trading day left after today. M6 never trades on the expiry day itself (expiry-day premiums are the least reliable part of the model).
- Strike: the one whose delta is closest to 0.55 (just in the money).
- Lot sizes, expiries and strikes come from the instrument master in live use. The backtest uses the exchange's weekday rules for past expiries and the instrument master's dates for the contracts still listed.

## 7. Entry and exits

- **Entry:** next 5-minute bar's open after the signal bar, at the option's price plus slippage.
- **R** = 35% of the entry premium.
- Exits, checked on each bar in this order:
  1. **15:15:** exit at the open of the 15:15 bar.
  2. **Premium stop:** premium at or below 65% of entry (a 35% fall). Filled at the stop, or at the bar's open if it opens below it. When a bar reaches both a stop and a target, the stop is taken.
  3. **Thesis exit:** a 5-minute close back through the day's open (below it for calls, above it for puts). Filled at that bar's close.
- No profit target, no trailing stop, no time stop, no waiting for a pullback (all tested, §10 and the report).

## 8. How the backtest prices options

- Spot 1-minute bars → 5-minute bars → the same module and scoring code as live.
- Premium = Black-Scholes with volatility = India VIX previous close × the index's multiple (Nifty and Sensex 1.0, BankNifty and FinNifty 1.2).
- **Session clock (D-057).** Time decay is not spread over 24 hours. One trading day = 1/252 year; 50% of it passes between 09:15 and 15:30 and 50% overnight. This was measured on real Nifty option prices (1 Oct – 20 Nov 2026): implied volatility has no intraday saw-tooth at a session share of about 45%. The older 24-hour clock gives the session about a quarter of a day's decay and shows M6 at +0.40R instead of +0.26R, so it flatters any intraday option-buying backtest, M3's included.
- Check against real prices: on 52 signal/contract pairs in that window the real premium change was on average 2.3 points of premium better than the model's (`scripts/m6_real_premiums.py`).
- Slippage per side: 1 tick plus 0.5% of premium. Charges: the full option cost model.
- Sizing in the account view (`position_lots`, M6 only; the other modules keep `risk.per_alert_pct`):
  - `lots = floor(capital × tier risk % / (R × lot size))`.
  - If that is 0, one lot is taken when it risks no more than 1% of capital (starter) or 2% (top-up, full); otherwise the position is skipped.
  - All M6 positions opened on one day together may risk at most 6% of capital (`max_day_risk_pct`); a later position is cut down or skipped to fit. They are one bet on several indices.

## 9. Parameters (`m6:` in `config/config.yaml`, defaults in `M6Params`)

| Parameter | Value | Meaning |
|---|---|---|
| `indices` | NIFTY, SENSEX, BANKNIFTY, FINNIFTY | |
| `lookback_sessions` | 14 | Sessions behind the band and the range filter |
| `band_mult` | 1.5 | Band width in multiples of the usual move |
| `scan_from` / `last_signal` | 09:45 / 14:30 | Bar open times checked for a break |
| `earliest_signal` | 10:05 | Earlier first break → grade C |
| `max_prev_range_ratio` | 1.3 | Wider previous day → grade C |
| `min_expiry_trading_days` | 1 | Never the expiry day |
| `delta_target` | 0.55 | |
| `min_confirming_indices` | 3 | Indices that must agree before any entry |
| `premium_stop_pct` | 35 | R = 35% of the premium |
| `target_r` | none | Optional profit target (off) |
| `hard_exit` | 15:15 | |
| `risk_pct` | 2.0 | % of capital at risk on a confirmed position (M6 only) |
| `starter_risk_pct` | 0.5 | % at risk at the own signal; 0 = wait for the confirmation |
| `one_lot_max_risk_pct` / `starter_one_lot_max_risk_pct` | 2.0 / 1.0 | Caps for the one-lot minimum |
| `max_day_risk_pct` | 6.0 | All M6 positions of a day together |
| `session_share` | 0.5 | Backtest premium clock only |

## 10. How the rules were chosen

1. Ideas tested before M6 (all on stored data, costs included; details in D-058):
   - Buying dips in an uptrend on daily bars (RSI-2 below 10 above the 200-day average): the stock wins 65% of the time, but as bought calls the result is about zero and turns negative with a 10% fall in implied volatility or 1.5% slippage.
   - Buying strength after high-volume thrust days; turn-of-month on the indices; late-day momentum: no usable edge.
   - The same trend-day signal on 218 F&O stocks: −1.5% of premium per trade in both periods.
2. Trend-day momentum on the indices was the only idea positive in both periods under realistic premium decay.
3. On 2022–2024 only: the two filters (§5), the exit on the day's open, and then the band width (1.0 → 1.5; 1.5 to 2.0 are similar, so it is not a single lucky value).
4. Version 1.1 (D-059), again ranked on 2022–2024 with 2025–2026 as the check:
   - Adopted: confirmation by 3 indices; premium stop 50% → 35%.
   - Tested and not adopted: time stops (they cut the win rate); entering on a pullback to the band; waiting 1–3 more bars beyond the band; filters on trend, gap, VIX, time of day, day of week, days to expiry and the size of the breakout bar (none held in both periods).
   - A tighter stop does not improve the trade (profit per premium is the same at 25%, 35% and 50%). It reduces the rupees at risk per lot, so more signals fit the 1% limit.
5. Version 1.2 (D-060), the owner's request for more trades and more profit:
   - Adopted: 2% risk for M6, starter and top-up, 6% day risk cap.
   - Tested and not adopted: looking for a new break after an early one, to get more signals (twice the trades, profit factor 1.2–1.3, win rate 48–50%); a narrower band with that; adding a second position after +1R (loses in 2022–2024).
   - Looked for a mark of the better trades to size up on (index, direction, time, wait before entry, premium size): none held in both periods. The only reliable mark is the confirmation itself, which is what the top-up uses. A fourth index that signals late is weaker (+0.11R / +0.05R) but still positive; it is kept.
6. 2025–2026 was visible while this was done, so it is a check, not a blind test. Each added rule fits the past more tightly. The real test is paper trading.

## 11. Limits

- Premiums are modelled. The model was checked against seven weeks of real Nifty prices only; Sensex, BankNifty and FinNifty premiums are unverified.
- Slippage decides the outcome (§2). The backtest cannot know real fills.
- 861 of the 1,131 positions could be sized on ₹5,00,000; the rest were skipped by the one-lot caps or the day cap, mostly BankNifty and FinNifty in 2025–2026 (monthly options, large lots).
- At 2% a confirmed day can have 6% of the account at risk. The backtest's worst day was −5.9% and its drawdown 17%; live trading can be worse than both.
- The premium stop is assumed to fill at its level unless the bar opens beyond it. A stop on a fast move can fill worse, and the 35% stop makes positions larger than the 50% stop did.
- Confirmation means the positions of a day are the same bet on three or four indices. Size the day, not the trade.
- About 180 sized positions a year. 2025 made ₹65,000 on 173 positions; a year like it is close to flat.

## 12. Live (paper) operation

M6 runs in the live pipeline in paper mode (D-062). It never places orders.

- **09:05:** each index's noise profile and previous close are built from the last 40 days of 1-minute candles fetched from Upstox. An index without 14 complete sessions is left out for the day, with a Telegram warning. The live tick retries this up to three times.
- **Every 5 minutes:** the closed 5-minute bars of the four indices go through the same module, score table and entry planner as the backtest.
- **Contract:** expiries and lot sizes from Upstox's option-contracts listing (this covers Sensex, which the stored NSE instrument master does not); the strike with delta closest to 0.55 from the live option chain.
- **Entry:** a paper position at the quote's mid when the alert is sent, filled on the next 5-minute bar. Marks follow the option's last traded price, refreshed every tick.
- **Skipped, and stored with the reason:** no contract or quote (`no_contract`); bid–ask spread above 3% of the mid (`wide_spread`); the lot is too big for the tier or the day's 6% is used up (`size_zero`); the signal bar closed more than 7 minutes ago, which happens when the service restarts mid-session (`stale_signal`); `/pause M6` or `/kill`.
- **Risk:** M6 uses its own sizing and its own 6% day cap. Its results do not count towards the 2% daily and 4% weekly loss stops of M1–M3, and those stops do not block M6.
- **A top-up** is stored as its own setup and paper trade, with `-TOPUP` added to the setup id.

Not built:
- Open M6 positions are not restored after a restart during the session (the same limit as M3). Deploy outside market hours.
- The weekly review and the go-live dashboard do not list M6 yet. The daily report counts M6's alerts but not its paper profit or loss (the same gap as M3's option trades). Its alerts and paper trades are in the same tables as the other modules.
- `/kill` blocks new M6 positions but does not close open ones; they run to their exits.
- Stocks are out of scope: the signal does not pay for stock-option costs (§10).
