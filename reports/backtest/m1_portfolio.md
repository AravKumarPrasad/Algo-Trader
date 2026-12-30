# Portfolio backtest (Phase 4): M1

- Run `pf-M1-20261031T194055` · 2010-01-01 → 2026-11-01 · capital ₹500,000 · strategy 1.1.0 · setups through risk manager + paper broker
- Daily cap 5; daily loss stop 2.0%, weekly 4.0% (tagged, still alerted); this module runs as its own account.

## Risk decisions

| Decision | Setups |
|---|---|
| max_swing_positions | 11997 |
| grade_c | 5225 |
| duplicate | 3022 |
| PASS | 2724 |
| sector_cap | 492 |
| daily_loss_stop | 30 |
| daily_cap | 19 |
| min_rr_after_costs | 2 |
| size_zero | 1 |

Daily loss stop hit on 26 sessions; weekly stop active on 15 sessions.

## Results (passed and filled)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| **Portfolio** | 1895 | 40.1 | -0.017 | -0.30 | 1.00 | 147.9 | 102.32 | 0.00 | 14,147 | 0.068 |
| Same setups in Phase 3 | 1895 | 40.1 | -0.016 | -0.30 | 1.01 | 147.1 | 101.60 | 0.01 | 18,695 | 0.067 |
| Phase 3, all A + B | 12943 | 41.6 | -0.040 | -0.20 | 0.93 | 767.1 | 523.10 | -0.56 | -1,421,629 | 0.068 |
| First half | 947 | 37.9 | -0.115 | -0.34 | 0.78 | 140.1 | 88.19 | -0.86 | -357,399 | 0.068 |
| Second half | 948 | 42.2 | 0.082 | -0.27 | 1.23 | 38.6 | 30.84 | 0.65 | 371,545 | 0.069 |
| S1 LONG | 814 | 36.1 | 0.056 | -1.05 | 1.11 | 80.9 | 56.95 | 0.23 | 208,171 | 0.078 |
| S2 LONG | 1081 | 43.0 | -0.072 | -0.13 | 0.86 | 95.9 | 56.86 | -0.43 | -194,024 | 0.060 |

### By year

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| 2010 | 139 | 41.0 | -0.125 | -0.37 | 0.77 | 20.2 | 15.66 | -0.98 | -62,684 | 0.065 |
| 2011 | 95 | 25.3 | -0.494 | -0.91 | 0.24 | 46.9 | 29.90 | -4.56 | -149,515 | 0.072 |
| 2012 | 132 | 40.2 | -0.154 | -0.26 | 0.80 | 29.5 | 15.72 | -0.90 | -41,491 | 0.072 |
| 2013 | 120 | 37.5 | -0.117 | -0.36 | 0.79 | 31.8 | 21.48 | -0.91 | -41,360 | 0.068 |
| 2014 | 102 | 44.1 | 0.169 | -0.08 | 1.60 | 12.0 | 5.42 | 1.27 | 82,892 | 0.061 |
| 2015 | 117 | 25.6 | -0.305 | -0.69 | 0.42 | 37.6 | 28.95 | -3.40 | -136,462 | 0.067 |
| 2016 | 123 | 40.7 | -0.110 | -0.24 | 0.75 | 20.2 | 13.20 | -1.00 | -49,165 | 0.069 |
| 2017 | 118 | 46.6 | 0.183 | -0.15 | 1.20 | 10.7 | 8.60 | 0.64 | 41,739 | 0.068 |
| 2018 | 103 | 33.0 | -0.207 | -0.50 | 0.59 | 23.1 | 16.81 | -1.77 | -79,556 | 0.074 |
| 2019 | 108 | 38.0 | 0.024 | -0.16 | 0.99 | 17.9 | 15.50 | -0.07 | -1,472 | 0.074 |
| 2020 | 98 | 44.9 | 0.194 | -0.16 | 1.30 | 12.6 | 11.07 | 0.72 | 50,106 | 0.059 |
| 2021 | 104 | 47.1 | 0.233 | -0.33 | 1.67 | 15.6 | 10.97 | 1.42 | 128,760 | 0.061 |
| 2022 | 117 | 46.2 | 0.112 | -0.14 | 1.29 | 19.4 | 13.23 | 0.89 | 55,519 | 0.067 |
| 2023 | 119 | 45.4 | 0.235 | -0.20 | 1.62 | 19.4 | 12.76 | 1.55 | 114,105 | 0.070 |
| 2024 | 111 | 47.7 | 0.131 | -0.15 | 1.44 | 9.7 | 7.65 | 1.15 | 78,663 | 0.061 |
| 2025 | 109 | 40.4 | 0.005 | -0.45 | 1.08 | 15.2 | 9.30 | 0.01 | 15,082 | 0.078 |
| 2026 | 80 | 33.8 | -0.044 | -0.47 | 1.07 | 18.7 | 12.11 | 0.42 | 8,987 | 0.073 |

## Reconciliation with Phase 3

- Passed and filled in both: 1895. Identical price outcome (gross R): **1895** (100.0%).
- Differences (Phase 3 exit → portfolio exit): none.
  Phase 3 hands M1 trades a 250-session window; the portfolio has none, so a long trail can end later. Kill/end exits at the data end are the other source.
- R after costs differs by -0.0007 R on average: Phase 4 sizes from the estimated entry (trigger) before the fill, as live does; Phase 3 sized from the actual fill.
- Setups rejected by risk rules are absent from the portfolio by design (table above).

## Strategy §9.5 checks (portfolio)

| Check | Pass |
|---|---|
| mean R > +0.2 after costs | ❌ |
| profit factor > 1.3 | ❌ |
| grade A mean R > grade B mean R | ✅ |
| max drawdown < 8% of capital | ❌ |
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
- **Applied here (Phase 4), per module:** daily caps (M1 5, M2 3), sector and open-position caps,
  minimum reward-to-risk after costs, daily/weekly loss stops, duplicate suppression.
  Every setup here is taken; sizing is by grade (A: A risk; B and C: B risk).
- **Fill model:** next-bar open or stop level, stop assumed first on an ambiguous bar,
  gaps through a stop fill at the open, slippage per side from config.

