# Backtest report: M3

- Run `bt-M3-20261031T221048` · 2026-06-01 → 2026-11-01 · config `b39658905fc4bedf` · capital ₹500,000 · strategy 1.0.0
- Setups evaluated (stored in `setups`, grade C included): 104; grades {'B': 29, 'C': 75}
- Entry outcomes: {'FILLED': 96}
- R is **after costs and slippage** (net P&L / planned risk). Headline sample = grades A + B (the ones that would alert). Parameters were not tuned.
- **Every setup is taken** (no daily caps, position limits or duplicate suppression until Phase 4), so many positions overlap: rupee drawdown % and Sharpe overstate the risk of the capped system. Mean R, win rate, PF and drawdown in R are the per-trade measures to read.

## Summary

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| **A + B** | 28 | 57.1 | 0.540 | 0.04 | 2.25 | 7.2 | 1.77 | 1.85 | 18,911 | 0.063 |
| All grades | 96 | 42.7 | 0.098 | -0.16 | 1.20 | 15.9 | 3.94 | 0.75 | 11,714 | 0.062 |
| Grade A | 0 | - | - | - | - | - | - | - | 0 | - |
| Grade B | 28 | 57.1 | 0.540 | 0.04 | 2.25 | 7.2 | 1.77 | 1.85 | 18,911 | 0.063 |
| Grade C | 68 | 36.8 | -0.085 | -0.18 | 0.83 | 16.9 | 4.20 | -0.70 | -7,197 | 0.061 |

## By setup (A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| ORB LONG | 7 | 57.1 | 0.480 | 0.02 | 2.19 | 2.5 | 0.61 | 1.71 | 4,203 | 0.066 |
| ORB SHORT | 10 | 70.0 | 0.688 | 0.18 | 3.02 | 2.9 | 0.72 | 1.94 | 8,596 | 0.063 |
| VWAP_PB LONG | 0 | - | - | - | - | - | - | - | 0 | - |
| VWAP_PB SHORT | 11 | 45.5 | 0.445 | -0.38 | 1.83 | 2.5 | 0.61 | 1.76 | 6,112 | 0.061 |

## Exit reasons (A + B, filled)

| Reason | Trades | Mean R |
|---|---|---|
| time_stop | 15 | 0.005 |
| stop | 8 | -1.161 |
| trail | 4 | 4.976 |
| time_exit | 1 | 4.441 |

## Robustness (A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| First half (by entry) | 14 | 42.9 | -0.022 | -0.26 | 0.96 | 5.5 | 1.36 | -0.10 | -385 | 0.062 |
| Second half | 14 | 71.4 | 1.103 | 0.21 | 4.02 | 2.0 | 0.47 | 3.76 | 19,296 | 0.064 |
| In-sample (< 2026-09-16) | 15 | 40.0 | -0.132 | -0.31 | 0.77 | 7.2 | 1.77 | -0.61 | -2,469 | 0.061 |
| Out-of-sample (≥ 2026-09-16) | 13 | 76.9 | 1.316 | 0.23 | 5.98 | 2.0 | 0.47 | 5.65 | 21,380 | 0.065 |

Both halves positive: **no**.

### Walk-forward (calendar years; no parameters are fitted, so each year is out-of-sample for the fixed rules)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026 | 28 | 57.1 | 0.540 | 0.04 | 2.25 | 7.2 | 1.77 | 1.85 | 18,911 | 0.063 |

## Random-direction benchmark (A + B, 100 seeded runs)

- Actual mean R: **0.540**
- Benchmark run means: mean -0.037, 95th percentile 0.415, range -0.723 to 0.610
- Edge over random direction (actual > p95): **yes**

## Strategy §9.5 checks on the backtest (A + B)

| Check | Pass |
|---|---|
| mean R > +0.2 after costs | ✅ |
| profit factor > 1.3 | ✅ |
| grade A mean R > grade B mean R | ❌ |
| max drawdown < 8% of capital (uncapped: see note) | ✅ |
| both halves positive | ❌ |
| beats random-direction p95 | ✅ |

## Known limitations

- **No free historical option chain** (strategy §10). Option-chain score items (IV
  percentile, OI shift, PCR change, walls) score 0 in every backtest, so results "with"
  and "without" them are identical here. M1's IV state is unknown, so the instrument
  selector never picks options: S1 and S2 are tested as stock (delivery), and **S3 has no
  stock route**. S3 is reported on the underlying's price moves at delivery costs, as a
  price-rule test only.
- **Survivorship bias:** today's F&O list is used for the whole history; stocks that left
  the list are missing and the RS ranking covers today's names only.
- **F&O ban list:** no history exists (D-025); bans are ignored.
- **Corporate actions:** Upstox history is split/bonus adjusted (D-016); pre-listing junk is
  cut by the continuous-segment rule (D-028).
- **Results calendar:** no history; the "results inside window" check cannot be tested.
- **Module 2 evidence** comes from US stocks; it is unproven in India.
- **Not yet applied (Phase 4):** daily caps (M1 5, M2 3), sector and open-position caps,
  minimum reward-to-risk after costs, daily/weekly loss stops, duplicate suppression.
  Every setup here is taken; sizing is by grade (A: A risk; B and C: B risk).
- **Fill model:** next-bar open or stop level, stop assumed first on an ambiguous bar,
  gaps through a stop fill at the open, slippage per side from config.


## Portfolio pass (risk manager: daily cap 2, grade A only after a loss or on a neutral bias, cost gate, daily loss stop)

| Decision | Setups |
|---|---|
| grade_c | 75 |
| size_zero | 24 |
| neutral_bias | 4 |
| no_fill | 1 |

Trades 0 · win 0.0% · mean R 0.000 · PF 0.00 · max DD 0.0% of capital (0.0R) · net ₹0

## Module 3 notes

- Premiums are **modelled** (Black-Scholes, vol = India VIX previous close, no intraday IV changes, no bid-ask spread data; slippage 1 tick + 0.5% per side). Real premium behaviour (IV crush, skew, spreads) is validated only in paper trading.
- Chain-based score items (OI shift, PCR change, IV percentile, walls) are 0: no option-chain history exists yet, so results with and without them are identical.
- Setup B needs futures VWAP, which exists only from late Aug 2026 (D-022).
- Weekly expiry: Thursday until 2025-08-31, Tuesday from 2025-09-01 (D-043); lot size 65 throughout.
