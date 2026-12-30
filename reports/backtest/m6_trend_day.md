# Module 6 (trend-day option buying): backtest 2022-02-01 → 2026-11-20

Config `9e224c1dd4c83040`, M6 v1.2.0. Spot 1-minute data replayed through the live module; premiums are modelled (Black-Scholes on India VIX, session clock with 50% of a day's decay inside market hours); all slippage and charges included. R = 35% of the premium paid. Results are per trade on one lot unless the table says rupees. A grade A setup (both filters hold) opens a starter position at 0.5% risk; when 3 indices have fired a grade A setup the same way, starters are topped up and new positions open at 2% risk. Each position is one row. Grade C setups are stored, not traded.

## 1. Result

### The positions

| | In-sample (to Dec 2024): Trades | Win | Mean R | Mean % of premium | PF | t | Out-of-sample (2025-26): Trades | Win | Mean R | Mean % of premium | PF | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **All four indices** | 685 | 52% | +0.226 | +7.9% | 1.66 | +4.8 | 446 | 51% | +0.153 | +5.3% | 1.66 | +3.5 |
| NIFTY | 150 | 56% | +0.354 | +12.3% | 2.08 | +3.2 | 110 | 51% | +0.230 | +8.0% | 1.82 | +2.4 |
| SENSEX | 155 | 51% | +0.226 | +7.9% | 1.66 | +2.3 | 107 | 53% | +0.167 | +5.8% | 1.56 | +1.5 |
| BANKNIFTY | 194 | 50% | +0.188 | +6.6% | 1.55 | +2.1 | 108 | 44% | +0.069 | +2.4% | 1.33 | +0.9 |
| FINNIFTY | 186 | 50% | +0.163 | +5.7% | 1.45 | +1.9 | 121 | 57% | +0.145 | +5.0% | 1.96 | +2.5 |
| Tier: starter | 438 | 49% | +0.208 | +7.2% | 1.58 | +3.4 | 284 | 49% | +0.101 | +3.5% | 1.41 | +1.9 |
| Tier: top_up | 142 | 55% | +0.298 | +10.4% | 1.88 | +2.8 | 94 | 59% | +0.219 | +7.6% | 2.14 | +2.5 |
| Tier: full | 105 | 56% | +0.204 | +7.1% | 1.69 | +2.0 | 68 | 53% | +0.275 | +9.6% | 2.24 | +2.1 |
| Starters on days never confirmed | 296 | 42% | -0.018 | -0.6% | 0.96 | -0.3 | 190 | 38% | -0.099 | -3.5% | 0.69 | -1.7 |
| Calls (break up) | 330 | 54% | +0.262 | +9.1% | 1.76 | +3.6 | 205 | 53% | +0.119 | +4.2% | 1.53 | +2.0 |
| Puts (break down) | 355 | 49% | +0.193 | +6.7% | 1.56 | +3.1 | 241 | 50% | +0.181 | +6.3% | 1.75 | +2.9 |

### Against random direction

Each signal is also traded the opposite way. 200 runs pick the signal or its opposite at random; the strategy should beat the 95th percentile of those runs.

| Period | Strategy mean R | Random mean R | Random 95th percentile | Beats it |
|---|---|---|---|---|
| In-sample | +0.226 | +0.008 | +0.079 | yes |
| Out-of-sample | +0.153 | -0.031 | +0.029 | yes |

### What the filters do (grade C rows are one lot from the own signal, not traded)

| | In-sample (to Dec 2024): Trades | Win | Mean R | Mean % of premium | PF | t | Out-of-sample (2025-26): Trades | Win | Mean R | Mean % of premium | PF | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **The positions (grade A)** | 685 | 52% | +0.226 | +7.9% | 1.66 | +4.8 | 446 | 51% | +0.153 | +5.3% | 1.66 | +3.5 |
| C: first break before 10:05 | 511 | 36% | -0.149 | -5.2% | 0.70 | -3.1 | 401 | 47% | +0.013 | +0.5% | 1.04 | +0.3 |
| C: previous day's range too wide | 128 | 32% | -0.234 | -8.2% | 0.53 | -3.0 | 64 | 41% | -0.114 | -4.0% | 0.69 | -1.2 |
| Every break, no filter | 1324 | 44% | +0.037 | +1.3% | 1.09 | +1.2 | 911 | 49% | +0.073 | +2.5% | 1.26 | +2.5 |

### By year (the positions, all indices)

| | In-sample (to Dec 2024): Trades | Win | Mean R | Mean % of premium | PF | t | Out-of-sample (2025-26): Trades | Win | Mean R | Mean % of premium | PF | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2022 | 200 | 48% | +0.252 | +8.8% | 1.70 | +2.8 | 0 | - | - | - | - | - |
| 2023 | 217 | 46% | +0.126 | +4.4% | 1.35 | +1.7 | 0 | - | - | - | - | - |
| 2024 | 268 | 58% | +0.288 | +10.0% | 1.90 | +3.5 | 0 | - | - | - | - | - |
| 2025 | 0 | - | - | - | - | - | 270 | 49% | +0.043 | +1.5% | 1.18 | +0.9 |
| 2026 | 0 | - | - | - | - | - | 176 | 56% | +0.321 | +11.2% | 2.42 | +3.8 |

### By exit (the positions)

| | In-sample (to Dec 2024): Trades | Win | Mean R | Mean % of premium | PF | t | Out-of-sample (2025-26): Trades | Win | Mean R | Mean % of premium | PF | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| premium_stop | 135 | 0% | -1.045 | -36.4% | 0.00 | -2027.0 | 40 | 0% | -1.044 | -36.4% | 0.00 | -1243.7 |
| stop | 33 | 0% | -0.842 | -29.3% | 0.00 | -44.7 | 15 | 0% | -0.654 | -22.8% | 0.00 | -13.7 |
| time_exit | 517 | 68% | +0.627 | +21.8% | 5.82 | +12.1 | 391 | 59% | +0.306 | +10.7% | 3.29 | +6.9 |

### Account view: ₹500,000, sized by the M6 risk rules

861 of 1131 positions could be sized; the rest were skipped by the one-lot or the daily risk limit. Drawdown and worst day are on daily totals.

| | In-sample: Positions | Win | Net ₹ | Max drawdown ₹ | Worst day ₹ | Out-of-sample: Positions | Win | Net ₹ | Max drawdown ₹ | Worst day ₹ |
|---|---|---|---|---|---|---|---|---|---|---|
| **All** | 593 | 51% | +648,616 | 85,346 | -29,532 | 268 | 53% | +325,806 | 68,260 | -21,182 |
| BANKNIFTY | 151 | 51% | +194,674 | 41,134 | -10,751 | 34 | 47% | +23,706 | 17,704 | -10,280 |
| FINNIFTY | 158 | 48% | +114,455 | 30,541 | -11,295 | 45 | 53% | +41,671 | 27,372 | -8,086 |
| NIFTY | 136 | 56% | +169,981 | 28,790 | -10,292 | 92 | 52% | +101,613 | 37,176 | -9,211 |
| SENSEX | 148 | 51% | +169,506 | 25,706 | -9,691 | 97 | 56% | +158,816 | 21,078 | -10,511 |
| Tier: starter | 358 | 48% | +233,316 | 30,355 | -8,457 | 132 | 48% | +77,259 | 27,764 | -6,920 |
| Tier: top_up | 140 | 56% | +256,255 | 42,955 | -13,970 | 82 | 56% | +91,131 | 36,899 | -12,149 |
| Tier: full | 95 | 57% | +159,044 | 38,889 | -16,785 | 54 | 59% | +157,415 | 61,319 | -18,071 |

| Year | Positions | Win | Net ₹ | Losing months |
|---|---|---|---|---|
| 2022 | 169 | 50% | +237,650 | 3 of 11 |
| 2023 | 211 | 45% | +113,234 | 5 of 12 |
| 2024 | 213 | 58% | +297,732 | 5 of 12 |
| 2025 | 173 | 50% | +65,351 | 6 of 12 |
| 2026 | 95 | 58% | +260,455 | 3 of 11 |

## 2. Sensitivity (the positions, all indices)

### Rules (R is always the variant's own stop distance)

| | In-sample (to Dec 2024): Trades | Win | Mean R | Mean % of premium | PF | t | Out-of-sample (2025-26): Trades | Win | Mean R | Mean % of premium | PF | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Base** | 685 | 52% | +0.226 | +7.9% | 1.66 | +4.8 | 446 | 51% | +0.153 | +5.3% | 1.66 | +3.5 |
| Band 1.0x (first version) | 909 | 43% | +0.124 | +4.3% | 1.34 | +3.1 | 550 | 45% | +0.082 | +2.9% | 1.34 | +2.2 |
| Band 1.25x | 812 | 47% | +0.166 | +5.8% | 1.47 | +3.9 | 539 | 45% | +0.107 | +3.7% | 1.42 | +2.6 |
| Band 1.75x | 569 | 52% | +0.215 | +7.5% | 1.64 | +4.2 | 372 | 50% | +0.141 | +4.9% | 1.61 | +3.1 |
| Band 2.0x | 451 | 53% | +0.205 | +7.2% | 1.62 | +3.7 | 310 | 51% | +0.135 | +4.7% | 1.57 | +2.7 |
| Range filter 1.15 | 592 | 50% | +0.179 | +6.2% | 1.50 | +3.6 | 363 | 51% | +0.146 | +5.1% | 1.60 | +3.0 |
| Range filter 1.5 | 757 | 50% | +0.191 | +6.6% | 1.53 | +4.2 | 481 | 52% | +0.151 | +5.2% | 1.63 | +3.6 |
| Range filter off | 865 | 47% | +0.132 | +4.6% | 1.35 | +3.2 | 534 | 50% | +0.112 | +3.9% | 1.43 | +2.8 |
| Earliest signal 09:45 (off) | 1230 | 46% | +0.084 | +2.9% | 1.21 | +2.5 | 916 | 50% | +0.080 | +2.8% | 1.30 | +2.8 |
| Earliest signal 10:15 | 607 | 52% | +0.213 | +7.4% | 1.62 | +4.5 | 402 | 50% | +0.148 | +5.1% | 1.62 | +3.2 |
| Last signal 13:30 | 572 | 50% | +0.218 | +7.6% | 1.59 | +4.0 | 377 | 51% | +0.132 | +4.6% | 1.55 | +2.9 |
| Delta 0.45 | 685 | 50% | +0.254 | +8.8% | 1.67 | +4.7 | 446 | 51% | +0.175 | +6.1% | 1.66 | +3.4 |
| Delta 0.65 | 685 | 53% | +0.191 | +6.6% | 1.61 | +4.6 | 446 | 51% | +0.137 | +4.8% | 1.67 | +3.6 |
| Expiry day allowed | 685 | 46% | +0.320 | +11.1% | 1.72 | +4.4 | 446 | 48% | +0.283 | +9.8% | 1.90 | +3.4 |
| At least 2 days to expiry | 685 | 52% | +0.167 | +5.8% | 1.56 | +4.5 | 446 | 52% | +0.112 | +3.9% | 1.55 | +3.3 |
| Premium stop 50% | 685 | 53% | +0.150 | +7.5% | 1.59 | +4.4 | 446 | 52% | +0.105 | +5.2% | 1.63 | +3.4 |
| Premium stop 25% | 685 | 49% | +0.308 | +7.7% | 1.69 | +4.9 | 446 | 51% | +0.214 | +5.3% | 1.67 | +3.6 |
| Confirmation by 2 indices | 712 | 51% | +0.219 | +7.6% | 1.63 | +4.7 | 459 | 49% | +0.123 | +4.3% | 1.50 | +2.9 |
| Confirmation by all 4 indices | 645 | 51% | +0.205 | +7.1% | 1.60 | +4.3 | 415 | 49% | +0.146 | +5.1% | 1.62 | +3.2 |

### Sizing choices: account view (₹)

| | In-sample: Positions | Win | Net ₹ | Max drawdown ₹ | Worst day ₹ | Out-of-sample: Positions | Win | Net ₹ | Max drawdown ₹ | Worst day ₹ |
|---|---|---|---|---|---|---|---|---|---|---|
| **Base** | 593 | 51% | +648,616 | 85,346 | -29,532 | 268 | 53% | +325,806 | 68,260 | -21,182 |
| v1.1: 1% risk, no starter | 196 | 55% | +183,907 | 37,652 | -16,805 | 74 | 62% | +121,920 | 26,620 | -9,083 |
| 2% risk, no starter | 240 | 56% | +530,414 | 86,274 | -30,819 | 138 | 57% | +286,460 | 71,136 | -21,182 |
| 3% risk, no starter | 240 | 56% | +843,717 | 146,397 | -45,431 | 158 | 56% | +484,215 | 112,709 | -36,107 |
| Starter 1% (top-up to 2%) | 600 | 51% | +602,087 | 89,272 | -30,914 | 269 | 53% | +332,787 | 68,260 | -21,182 |
| Starter 0.5%, full 3% | 595 | 51% | +990,085 | 125,073 | -45,638 | 289 | 53% | +505,329 | 122,736 | -36,154 |
| Day risk cap 4% | 528 | 51% | +499,143 | 52,700 | -20,445 | 240 | 52% | +250,920 | 45,004 | -17,310 |
| No day risk cap | 603 | 51% | +654,926 | 89,132 | -35,953 | 274 | 53% | +338,694 | 81,820 | -24,399 |
| Premium stop 25% | 658 | 49% | +929,379 | 99,464 | -31,382 | 335 | 51% | +521,642 | 88,151 | -27,645 |
| Premium stop 50% | 431 | 54% | +411,636 | 65,728 | -27,489 | 174 | 53% | +165,758 | 36,090 | -19,368 |

### Profit targets: win rate against expectancy

| | In-sample (to Dec 2024): Trades | Win | Mean R | Mean % of premium | PF | t | Out-of-sample (2025-26): Trades | Win | Mean R | Mean % of premium | PF | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Base: no target** | 685 | 52% | +0.226 | +7.9% | 1.66 | +4.8 | 446 | 51% | +0.153 | +5.3% | 1.66 | +3.5 |
| Book all at +0.5R (+25% premium) | 685 | 66% | +0.034 | +1.2% | 1.14 | +1.5 | 446 | 61% | +0.052 | +1.8% | 1.28 | +2.3 |
| Book all at +1R (+50% premium) | 685 | 58% | +0.151 | +5.2% | 1.50 | +4.9 | 446 | 53% | +0.081 | +2.8% | 1.36 | +2.7 |
| Book half at +1R, hold the rest | 685 | 55% | +0.186 | +6.5% | 1.62 | +5.2 | 446 | 52% | +0.115 | +4.0% | 1.52 | +3.3 |
| Book half at +2R, hold the rest | 685 | 53% | +0.213 | +7.4% | 1.64 | +5.1 | 446 | 52% | +0.133 | +4.6% | 1.57 | +3.4 |

### Premium model and costs

| | In-sample (to Dec 2024): Trades | Win | Mean R | Mean % of premium | PF | t | Out-of-sample (2025-26): Trades | Win | Mean R | Mean % of premium | PF | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Base: session clock 50%, slippage 0.5% + 1 tick** | 685 | 52% | +0.226 | +7.9% | 1.66 | +4.8 | 446 | 51% | +0.153 | +5.3% | 1.66 | +3.5 |
| Session share 60% | 685 | 51% | +0.203 | +7.1% | 1.58 | +4.4 | 446 | 51% | +0.134 | +4.7% | 1.56 | +3.1 |
| Session share 70% | 685 | 51% | +0.177 | +6.1% | 1.50 | +3.9 | 446 | 50% | +0.120 | +4.2% | 1.50 | +2.8 |
| Calendar clock (the M3 report's model) | 685 | 52% | +0.334 | +11.6% | 1.96 | +5.9 | 446 | 54% | +0.205 | +7.1% | 1.93 | +4.4 |
| Slippage 1.0% + 1 tick per side | 685 | 51% | +0.196 | +6.8% | 1.55 | +4.2 | 446 | 49% | +0.123 | +4.3% | 1.50 | +2.8 |
| Slippage 1.5% + 1 tick per side | 685 | 50% | +0.166 | +5.7% | 1.45 | +3.5 | 446 | 47% | +0.093 | +3.2% | 1.36 | +2.2 |

## Limits

- Premiums are modelled, not traded prices: one volatility per day (India VIX previous close), no skew, no intraday change in implied volatility. The session clock is calibrated on real Nifty premiums of Oct-Nov 2026 only (`scripts/m6_real_premiums.py`).
- Lot sizes and strike grids are today's for the whole period; BankNifty and FinNifty have had monthly expiries only since Nov 2024, so their premiums (and one-lot risk) are larger after that.
- The filters, the exit, the band width, the confirmation rule and the stop were chosen after looking at 2022-2024; the 2025-26 columns were visible during the research, so they are a check, not a blind test. Each added rule makes the fit to the past tighter.
- A tighter premium stop earns more rupees only because more lots fit the risk limit; it relies on stops filling near their level.
- Higher risk per position scales profit and drawdown together. The positions of a confirmed day are one bet on several indices; the worst-day column is the honest measure of a bad day.
- One trade per index per day; trades on different indices on the same day are highly correlated, so the t-values overstate the evidence.
