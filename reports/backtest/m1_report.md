# Backtest report: M1

- Run `bt-M1-20261031T194055` · 2010-01-01 → 2026-11-01 · config `14141908166156dd` · capital ₹500,000 · strategy 1.1.0
- Setups evaluated (stored in `setups`, grade C included): 23512; grades {'A': 4922, 'B': 13365, 'C': 5225}
- Entry outcomes: {'FILLED': 16601, 'GAP_SKIP': 158, 'NO_FILL': 6716, 'SIZE_ZERO': 37}
- R is **after costs and slippage** (net P&L / planned risk). Headline sample = grades A + B (the ones that would alert). Parameters were not tuned.
- **Every setup is taken** (no daily caps, position limits or duplicate suppression until Phase 4), so many positions overlap: rupee drawdown % and Sharpe overstate the risk of the capped system. Mean R, win rate, PF and drawdown in R are the per-trade measures to read.

## Summary

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| **A + B** | 12943 | 41.6 | -0.040 | -0.20 | 0.93 | 767.1 | 523.10 | -0.56 | -1,421,629 | 0.068 |
| All grades | 16601 | 41.8 | -0.043 | -0.19 | 0.92 | 882.4 | 580.21 | -0.69 | -1,891,355 | 0.069 |
| Grade A | 3489 | 39.9 | -0.013 | -0.25 | 0.97 | 279.1 | 279.06 | -0.14 | -234,753 | 0.054 |
| Grade B | 9454 | 42.2 | -0.050 | -0.18 | 0.89 | 508.3 | 254.14 | -0.76 | -1,186,875 | 0.074 |
| Grade C | 3658 | 42.8 | -0.051 | -0.16 | 0.88 | 193.8 | 96.91 | -0.57 | -469,726 | 0.069 |

## By setup (A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 LONG | 3809 | 35.9 | -0.030 | -1.05 | 0.97 | 290.0 | 215.18 | -0.15 | -231,866 | 0.090 |
| S2 LONG | 9134 | 44.0 | -0.045 | -0.11 | 0.88 | 498.4 | 302.43 | -0.68 | -1,189,763 | 0.059 |

## Exit reasons (A + B, filled)

| Reason | Trades | Mean R |
|---|---|---|
| max_sessions | 6827 | 0.298 |
| stop | 4384 | -1.076 |
| trail | 1033 | 2.171 |
| time_stop | 668 | -0.158 |
| end | 16 | 0.431 |
| trail_close | 15 | 1.100 |

## Robustness (A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| First half (by entry) | 6471 | 39.0 | -0.107 | -0.26 | 0.76 | 767.1 | 523.10 | -1.84 | -2,350,303 | 0.066 |
| Second half | 6472 | 44.1 | 0.026 | -0.14 | 1.10 | 307.5 | 40.68 | 0.69 | 928,674 | 0.071 |
| In-sample (< 2021-10-13) | 7815 | 40.4 | -0.066 | -0.22 | 0.85 | 767.1 | 523.10 | -1.05 | -1,728,402 | 0.069 |
| Out-of-sample (≥ 2021-10-13) | 5128 | 43.4 | -0.000 | -0.16 | 1.04 | 307.5 | 64.27 | 0.27 | 306,773 | 0.067 |

Both halves positive: **no**.

### Walk-forward (calendar years; no parameters are fitted, so each year is out-of-sample for the fixed rules)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| 2010 | 661 | 40.2 | -0.107 | -0.25 | 0.78 | 91.9 | 61.80 | -1.90 | -227,961 | 0.065 |
| 2011 | 267 | 21.0 | -0.540 | -0.89 | 0.16 | 144.1 | 94.71 | -6.45 | -473,540 | 0.070 |
| 2012 | 569 | 43.2 | -0.106 | -0.20 | 0.81 | 113.7 | 53.97 | -1.30 | -149,757 | 0.068 |
| 2013 | 521 | 39.5 | -0.049 | -0.19 | 0.89 | 65.9 | 48.59 | -0.74 | -76,040 | 0.066 |
| 2014 | 763 | 44.8 | 0.069 | -0.12 | 1.16 | 34.2 | 19.65 | 1.00 | 152,678 | 0.059 |
| 2015 | 594 | 34.3 | -0.260 | -0.48 | 0.51 | 157.9 | 106.20 | -5.45 | -518,535 | 0.065 |
| 2016 | 611 | 43.7 | -0.042 | -0.18 | 0.93 | 57.9 | 31.04 | -0.44 | -62,857 | 0.068 |
| 2017 | 888 | 41.9 | -0.025 | -0.21 | 0.86 | 69.4 | 66.76 | -1.15 | -189,743 | 0.068 |
| 2018 | 583 | 32.9 | -0.242 | -0.35 | 0.52 | 142.6 | 97.38 | -4.18 | -482,403 | 0.071 |
| 2019 | 603 | 34.0 | -0.183 | -0.36 | 0.64 | 150.4 | 98.32 | -2.60 | -355,074 | 0.070 |
| 2020 | 830 | 45.1 | 0.018 | -0.11 | 1.04 | 65.5 | 46.46 | 0.18 | 49,341 | 0.100 |
| 2021 | 1049 | 44.6 | 0.127 | -0.14 | 1.35 | 33.0 | 21.20 | 2.34 | 522,209 | 0.060 |
| 2022 | 1026 | 45.6 | 0.056 | -0.11 | 1.19 | 75.4 | 47.62 | 1.21 | 268,171 | 0.064 |
| 2023 | 1236 | 48.7 | 0.178 | -0.03 | 1.49 | 65.3 | 38.86 | 3.10 | 780,293 | 0.069 |
| 2024 | 1208 | 43.0 | -0.020 | -0.18 | 0.93 | 71.9 | 40.14 | -0.60 | -118,242 | 0.062 |
| 2025 | 841 | 40.5 | -0.129 | -0.23 | 0.78 | 138.0 | 75.69 | -1.87 | -276,556 | 0.074 |
| 2026 | 693 | 36.4 | -0.162 | -0.36 | 0.75 | 130.3 | 77.40 | -1.75 | -263,612 | 0.070 |

## Parameter sensitivity (±20%, A + B)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| base | 12943 | 41.6 | -0.040 | -0.20 | 0.93 | 767.1 | 523.10 | -0.56 | -1,421,629 | 0.068 |
| volume_mult x 0.8 | 14082 | 41.0 | -0.043 | -0.23 | 0.92 | 833.5 | 578.63 | -0.61 | -1,704,758 | 0.071 |
| volume_mult x 1.2 | 12070 | 41.9 | -0.039 | -0.18 | 0.93 | 700.6 | 481.97 | -0.54 | -1,274,946 | 0.067 |
| base_max_ratio x 0.8 | 12340 | 42.0 | -0.042 | -0.19 | 0.92 | 687.4 | 468.31 | -0.62 | -1,474,376 | 0.068 |
| base_max_ratio x 1.2 | 13417 | 41.4 | -0.040 | -0.21 | 0.93 | 820.9 | 552.76 | -0.53 | -1,389,880 | 0.069 |
| stop_cap_atr x 0.8 | 12943 | 41.0 | -0.049 | -0.23 | 0.90 | 806.8 | 549.46 | -0.71 | -1,893,371 | 0.071 |
| stop_cap_atr x 1.2 | 12943 | 42.0 | -0.034 | -0.18 | 0.94 | 737.0 | 499.72 | -0.44 | -1,099,092 | 0.067 |

## Strategy §9.5 checks on the backtest (A + B)

| Check | Pass |
|---|---|
| mean R > +0.2 after costs | ❌ |
| profit factor > 1.3 | ❌ |
| grade A mean R > grade B mean R | ✅ |
| max drawdown < 8% of capital (uncapped: see note) | ❌ |
| both halves positive | ❌ |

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

