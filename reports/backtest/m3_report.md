# Backtest report: M3

- Run `bt-M3-20261031T221142` · 2022-01-01 → 2026-11-01 · config `b39658905fc4bedf` · capital ₹500,000 · strategy 1.0.0
- Setups evaluated (stored in `setups`, grade C included): 893; grades {'B': 131, 'C': 762}
- Entry outcomes: {'FILLED': 834}
- R is **after costs and slippage** (net P&L / planned risk). Headline sample = grades A + B (the ones that would alert). Parameters were not tuned.
- **Every setup is taken** (no daily caps, position limits or duplicate suppression until Phase 4), so many positions overlap: rupee drawdown % and Sharpe overstate the risk of the capped system. Mean R, win rate, PF and drawdown in R are the per-trade measures to read.

## Summary

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| **A + B** | 127 | 48.8 | 0.203 | -0.01 | 1.45 | 17.3 | 4.32 | 0.54 | 32,158 | 0.063 |
| All grades | 834 | 45.3 | -0.013 | -0.15 | 0.98 | 50.2 | 12.54 | -0.09 | -13,281 | 0.064 |
| Grade A | 0 | - | - | - | - | - | - | - | 0 | - |
| Grade B | 127 | 48.8 | 0.203 | -0.01 | 1.45 | 17.3 | 4.32 | 0.54 | 32,158 | 0.063 |
| Grade C | 707 | 44.7 | -0.051 | -0.17 | 0.92 | 47.0 | 11.73 | -0.33 | -45,439 | 0.065 |

## By setup (A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| ORB LONG | 66 | 51.5 | 0.148 | 0.01 | 1.32 | 9.0 | 2.25 | 0.33 | 12,226 | 0.064 |
| ORB SHORT | 50 | 46.0 | 0.221 | -0.01 | 1.53 | 8.9 | 2.23 | 0.41 | 13,819 | 0.062 |
| VWAP_PB LONG | 0 | - | - | - | - | - | - | - | 0 | - |
| VWAP_PB SHORT | 11 | 45.5 | 0.445 | -0.38 | 1.83 | 2.5 | 0.61 | 1.76 | 6,112 | 0.061 |

## Exit reasons (A + B, filled)

| Reason | Trades | Mean R |
|---|---|---|
| time_stop | 80 | -0.071 |
| stop | 24 | -1.471 |
| time_exit | 16 | 2.353 |
| trail | 6 | 5.229 |
| premium_stop | 1 | -2.334 |

## Robustness (A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| First half (by entry) | 63 | 42.9 | -0.176 | -0.03 | 0.63 | 17.3 | 4.32 | -0.76 | -13,855 | 0.061 |
| Second half | 64 | 54.7 | 0.575 | 0.06 | 2.34 | 7.2 | 1.68 | 1.23 | 46,013 | 0.064 |
| In-sample (< 2025-05-20) | 77 | 42.9 | -0.048 | -0.07 | 0.90 | 17.3 | 4.32 | -0.15 | -4,588 | 0.062 |
| Out-of-sample (≥ 2025-05-20) | 50 | 58.0 | 0.588 | 0.10 | 2.57 | 7.2 | 1.71 | 1.45 | 36,745 | 0.063 |

Both halves positive: **no**.

### Walk-forward (calendar years; no parameters are fitted, so each year is out-of-sample for the fixed rules)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| 2022 | 23 | 52.2 | -0.265 | 0.01 | 0.35 | 6.3 | 1.56 | -1.58 | -7,613 | 0.065 |
| 2023 | 36 | 36.1 | -0.166 | -0.09 | 0.67 | 13.7 | 3.40 | -0.82 | -7,470 | 0.058 |
| 2024 | 14 | 50.0 | 0.716 | -0.17 | 2.08 | 3.2 | 0.80 | 1.04 | 12,526 | 0.070 |
| 2025 | 23 | 56.5 | 0.547 | 0.14 | 2.57 | 3.2 | 0.79 | 1.40 | 15,715 | 0.063 |
| 2026 | 31 | 54.8 | 0.490 | 0.02 | 2.23 | 7.2 | 1.77 | 1.17 | 18,999 | 0.063 |

## Random-direction benchmark (A + B, 100 seeded runs)

- Actual mean R: **0.203**
- Benchmark run means: mean -0.115, 95th percentile 0.048, range -0.388 to 0.219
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
| grade_c | 762 |
| size_zero | 99 |
| neutral_bias | 28 |
| no_fill | 4 |

Trades 0 · win 0.0% · mean R 0.000 · PF 0.00 · max DD 0.0% of capital (0.0R) · net ₹0

## Module 3 notes

- Premiums are **modelled** (Black-Scholes, vol = India VIX previous close, no intraday IV changes, no bid-ask spread data; slippage 1 tick + 0.5% per side). Real premium behaviour (IV crush, skew, spreads) is validated only in paper trading.
- Chain-based score items (OI shift, PCR change, IV percentile, walls) are 0: no option-chain history exists yet, so results with and without them are identical.
- Setup B needs futures VWAP, which exists only from late Aug 2026 (D-022).
- Weekly expiry: Thursday until 2025-08-31, Tuesday from 2025-09-01 (D-043); lot size 65 throughout.

### Same rules at capital ₹2,000,000 (one lot fits the risk %)

#### Portfolio pass (risk manager: daily cap 2, grade A only after a loss or on a neutral bias, cost gate, daily loss stop)

| Decision | Setups |
|---|---|
| grade_c | 762 |
| PASS | 91 |
| neutral_bias | 28 |
| no_fill | 4 |
| size_zero | 3 |
| duplicate | 3 |
| m3_after_loss | 2 |

Trades 91 · win 47.3% · mean R 0.026 · PF 1.23 · max DD 1.0% of capital (3.8R) · net ₹11,741


