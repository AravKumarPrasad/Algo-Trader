# Backtest report: M2

- Run `bt-M2-20261031T193815` · 2022-01-01 → 2026-11-01 · config `4fe477b2490c0801` · capital ₹500,000 · strategy 1.2.0
- Setups evaluated (stored in `setups`, grade C included): 5698; grades {'A': 131, 'B': 2346, 'C': 3221}
- Entry outcomes: {'FILLED': 5698}
- R is **after costs and slippage** (net P&L / planned risk). Headline sample = grades A + B (the ones that would alert). Parameters were not tuned.
- **Every setup is taken** (no daily caps, position limits or duplicate suppression until Phase 4), so many positions overlap: rupee drawdown % and Sharpe overstate the risk of the capped system. Mean R, win rate, PF and drawdown in R are the per-trade measures to read.

## Summary

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| **A + B** | 2477 | 46.8 | -0.069 | -0.13 | 0.86 | 182.0 | 42.37 | -1.30 | -200,745 | 0.070 |
| All grades | 5698 | 46.0 | -0.076 | -0.16 | 0.83 | 439.5 | 106.46 | -2.49 | -527,091 | 0.071 |
| Grade A | 131 | 51.1 | 0.086 | 0.01 | 1.23 | 6.9 | 3.42 | 0.45 | 28,207 | 0.050 |
| Grade B | 2346 | 46.5 | -0.078 | -0.13 | 0.82 | 191.8 | 47.18 | -1.71 | -228,952 | 0.072 |
| Grade C | 3221 | 45.4 | -0.081 | -0.18 | 0.81 | 264.2 | 65.94 | -2.22 | -326,346 | 0.071 |

## By setup (A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| ORB LONG | 1581 | 44.8 | -0.103 | -0.23 | 0.79 | 169.3 | 40.89 | -1.58 | -197,201 | 0.071 |
| ORB SHORT | 896 | 50.3 | -0.010 | 0.01 | 0.99 | 42.6 | 9.85 | -0.04 | -3,544 | 0.069 |

## Exit reasons (A + B, filled)

| Reason | Trades | Mean R |
|---|---|---|
| trail | 972 | -0.079 |
| stop | 850 | -0.740 |
| time_exit | 655 | 0.816 |

## Robustness (A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| First half (by entry) | 1238 | 48.1 | -0.035 | -0.08 | 0.94 | 71.3 | 16.77 | -0.50 | -42,129 | 0.071 |
| Second half | 1239 | 45.4 | -0.103 | -0.19 | 0.78 | 136.3 | 33.88 | -2.30 | -158,616 | 0.070 |
| In-sample (< 2025-05-20) | 1671 | 47.6 | -0.047 | -0.09 | 0.90 | 89.3 | 20.38 | -0.84 | -91,063 | 0.070 |
| Out-of-sample (≥ 2025-05-20) | 806 | 45.0 | -0.115 | -0.22 | 0.77 | 97.5 | 23.93 | -2.39 | -109,682 | 0.071 |

Both halves positive: **no**.

### Walk-forward (calendar years; no parameters are fitted, so each year is out-of-sample for the fixed rules)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| 2022 | 430 | 45.6 | -0.082 | -0.13 | 0.81 | 46.8 | 12.36 | -1.83 | -47,256 | 0.067 |
| 2023 | 494 | 49.0 | -0.015 | -0.11 | 1.00 | 44.3 | 10.54 | -0.02 | -752 | 0.075 |
| 2024 | 538 | 49.6 | -0.024 | -0.03 | 0.96 | 27.4 | 6.72 | -0.33 | -9,827 | 0.070 |
| 2025 | 539 | 43.2 | -0.136 | -0.27 | 0.70 | 82.5 | 20.77 | -2.90 | -96,463 | 0.070 |
| 2026 | 476 | 46.4 | -0.089 | -0.18 | 0.83 | 52.9 | 12.16 | -1.95 | -46,447 | 0.070 |

## Parameter sensitivity (±20%, A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| base | 2477 | 46.8 | -0.069 | -0.13 | 0.86 | 182.0 | 42.37 | -1.30 | -200,745 | 0.070 |
| min_rvol x 0.8 | 2521 | 46.7 | -0.071 | -0.13 | 0.85 | 190.8 | 44.72 | -1.37 | -212,045 | 0.070 |
| min_rvol x 1.2 | 2364 | 47.0 | -0.066 | -0.12 | 0.87 | 165.4 | 37.93 | -1.17 | -177,942 | 0.070 |
| stop_cap_atr x 0.8 | 2477 | 47.6 | -0.105 | -0.17 | 0.80 | 272.6 | 66.34 | -1.88 | -321,598 | 0.077 |
| stop_cap_atr x 1.2 | 2477 | 45.2 | -0.066 | -0.14 | 0.85 | 170.4 | 39.74 | -1.34 | -191,088 | 0.066 |
| breakeven_r x 0.8 | 2477 | 43.7 | -0.077 | -0.14 | 0.83 | 201.2 | 47.55 | -1.51 | -226,218 | 0.070 |
| breakeven_r x 1.2 | 2477 | 45.7 | -0.071 | -0.15 | 0.85 | 185.8 | 43.26 | -1.33 | -206,177 | 0.070 |

## Random-direction benchmark (A + B, 100 seeded runs)

- Actual mean R: **-0.069**
- Benchmark run means: mean -0.109, 95th percentile -0.084, range -0.147 to -0.065
- Edge over random direction (actual > p95): **yes**

## Strategy §9.5 checks on the backtest (A + B)

| Check | Pass |
|---|---|
| mean R > +0.2 after costs | ❌ |
| profit factor > 1.3 | ❌ |
| grade A mean R > grade B mean R | ✅ |
| max drawdown < 8% of capital (uncapped: see note) | ❌ |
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

