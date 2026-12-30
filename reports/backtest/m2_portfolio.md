# Portfolio backtest (Phase 4): M2

- Run `pf-M2-20261031T193815` · 2022-01-01 → 2026-11-01 · capital ₹500,000 · strategy 1.2.0 · setups through risk manager + paper broker
- Daily cap 3; daily loss stop 2.0%, weekly 4.0% (tagged, still alerted); this module runs as its own account.

## Risk decisions

| Decision | Setups |
|---|---|
| grade_c | 3221 |
| direction_disabled | 1581 |
| PASS | 845 |
| daily_cap | 46 |
| duplicate | 4 |
| costs_too_high | 1 |

Daily loss stop hit on 0 sessions; weekly stop active on 0 sessions.

## Results (passed and filled)

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| **Portfolio** | 845 | 50.5 | -0.008 | 0.01 | 0.99 | 42.3 | 9.85 | -0.03 | -2,449 | 0.069 |
| Same setups in Phase 3 | 845 | 50.5 | -0.008 | 0.01 | 0.99 | 42.3 | 9.83 | -0.03 | -2,765 | 0.069 |
| Phase 3, all A + B | 2477 | 46.8 | -0.069 | -0.13 | 0.86 | 182.0 | 42.37 | -1.30 | -200,745 | 0.070 |
| First half | 422 | 52.8 | 0.061 | 0.12 | 1.20 | 18.7 | 4.41 | 0.75 | 37,589 | 0.069 |
| Second half | 423 | 48.2 | -0.077 | -0.06 | 0.83 | 42.3 | 10.58 | -1.11 | -40,039 | 0.069 |
| ORB SHORT | 845 | 50.5 | -0.008 | 0.01 | 0.99 | 42.3 | 9.85 | -0.03 | -2,449 | 0.069 |

### By year

| Sample | Trades | Win % | Mean R | Median R | PF | Max DD R | Max DD % | Sharpe | Net ₹ | Cost R |
|---|---|---|---|---|---|---|---|---|---|---|
| 2022 | 160 | 52.5 | 0.046 | 0.11 | 1.09 | 8.6 | 2.40 | 0.49 | 6,886 | 0.066 |
| 2023 | 145 | 51.0 | -0.013 | 0.10 | 1.04 | 17.7 | 4.21 | 0.12 | 2,728 | 0.073 |
| 2024 | 163 | 57.1 | 0.141 | 0.20 | 1.49 | 4.6 | 1.07 | 1.95 | 31,159 | 0.070 |
| 2025 | 179 | 47.5 | -0.090 | -0.06 | 0.76 | 19.9 | 4.94 | -1.43 | -22,682 | 0.070 |
| 2026 | 198 | 46.0 | -0.096 | -0.22 | 0.82 | 25.5 | 6.00 | -1.25 | -20,540 | 0.069 |

## Reconciliation with Phase 3

- Passed and filled in both: 845. Identical price outcome (gross R): **845** (100.0%).
- Differences (Phase 3 exit → portfolio exit): none.
  Phase 3 hands M1 trades a 250-session window; the portfolio has none, so a long trail can end later. Kill/end exits at the data end are the other source.
- R after costs differs by +0.0004 R on average: Phase 4 sizes from the estimated entry (trigger) before the fill, as live does; Phase 3 sized from the actual fill.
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

