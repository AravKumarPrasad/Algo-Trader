# Real Nifty option premiums against the M6 premium model: 2026-10-01 → 2026-11-20

Listed expiries used: 2026-11-23, 2026-12-01, 2026-12-08. 145 contracts fetched (331 requests, 0 failed).

## 1. Which clock do real premiums follow?

Mean change in the ATM straddle's implied volatility during the session (09:20 → 15:20) and overnight (15:20 → next 09:20), under each clock. The clock that fits has no saw-tooth (last column near zero). A negative saw-tooth means premiums decay faster during the session than that clock assumes.

| Clock | Days | Session change | Overnight change | Saw-tooth |
|---|---|---|---|---|
| Calendar (24h) | 59 | -1.08% (± 0.63) | +1.03% (± 0.56) | -2.11% |
| Session share 30% | 59 | -0.29% (± 0.59) | +0.95% (± 0.63) | -1.25% |
| Session share 40% | 59 | +0.15% (± 0.59) | +0.49% (± 0.61) | -0.34% |
| Session share 50% | 59 | +0.58% (± 0.60) | +0.04% (± 0.60) | +0.54% |
| Session share 60% | 59 | +1.01% (± 0.62) | -0.40% (± 0.59) | +1.41% |
| Session share 70% | 59 | +1.43% (± 0.63) | -0.83% (± 0.59) | +2.26% |

## 2. Model against real on M6 signals

Each M6 signal in the window (grade C included), priced on each listed expiry with the model's strike. Change = exit premium / entry premium - 1 between the same minutes, before slippage and charges.

| Signal | Grade | Contract | Model entry | Real entry | Model change | Real change |
|---|---|---|---|---|---|---|
| 2026-10-01-M6-TREND_DAY-S-1250-NIFTY | A | 23 Nov 22700 PE | 528.7 | 522.9 | -7.0% | -8.2% |
| 2026-10-07-M6-TREND_DAY-S-0955-NIFTY | C | 23 Nov 22950 PE | 532.4 | 504.1 | -8.4% | -8.0% |
| 2026-10-08-M6-TREND_DAY-S-0950-NIFTY | C | 23 Nov 22800 PE | 532.1 | 510.0 | +28.5% | +29.2% |
| 2026-10-09-M6-TREND_DAY-L-0950-NIFTY | C | 23 Nov 22450 CE | 535.9 | 533.0 | +8.7% | +11.1% |
| 2026-10-12-M6-TREND_DAY-S-1115-NIFTY | A | 23 Nov 22700 PE | 523.9 | 520.3 | +7.8% | +3.8% |
| 2026-10-13-M6-TREND_DAY-L-0950-NIFTY | C | 23 Nov 22550 CE | 524.6 | 515.9 | +14.8% | +20.1% |
| 2026-10-15-M6-TREND_DAY-L-0955-NIFTY | C | 23 Nov 22850 CE | 479.3 | 477.1 | +11.1% | +9.8% |
| 2026-10-19-M6-TREND_DAY-S-1205-NIFTY | A | 23 Nov 23200 PE | 461.5 | 455.2 | +9.5% | +8.0% |
| 2026-10-23-M6-TREND_DAY-S-1005-NIFTY | C | 23 Nov 22800 PE | 477.8 | 463.1 | +4.9% | +6.6% |
| 2026-10-28-M6-TREND_DAY-S-1025-NIFTY | A | 23 Nov 22750 PE | 469.0 | 483.9 | -20.4% | -21.9% |
| 2026-10-28-M6-TREND_DAY-S-1025-NIFTY | A | 01 Dec 22800 PE | 542.1 | 545.1 | -17.6% | -18.4% |
| 2026-11-04-M6-TREND_DAY-L-0950-NIFTY | C | 23 Nov 23900 CE | 382.8 | 339.8 | -4.9% | -4.5% |
| 2026-11-04-M6-TREND_DAY-L-0950-NIFTY | C | 01 Dec 23900 CE | 470.7 | 407.6 | -3.8% | -3.6% |
| 2026-11-06-M6-TREND_DAY-L-0950-NIFTY | C | 23 Nov 24600 CE | 362.9 | 346.1 | +48.9% | +70.2% |
| 2026-11-06-M6-TREND_DAY-L-0950-NIFTY | C | 01 Dec 24600 CE | 458.1 | 409.9 | +38.3% | +59.3% |
| 2026-11-06-M6-TREND_DAY-L-0950-NIFTY | C | 08 Dec 24650 CE | 500.1 | 330.9 | +34.0% | +83.1% |
| 2026-11-09-M6-TREND_DAY-S-0955-NIFTY | C | 23 Nov 25100 PE | 423.7 | 414.4 | -12.0% | -14.3% |
| 2026-11-09-M6-TREND_DAY-S-0955-NIFTY | C | 01 Dec 25150 PE | 531.9 | 496.4 | -9.1% | -2.1% |
| 2026-11-09-M6-TREND_DAY-S-0955-NIFTY | C | 08 Dec 25250 PE | 641.1 | 550.0 | -7.6% | -7.0% |
| 2026-11-16-M6-TREND_DAY-L-0955-NIFTY | C | 23 Nov 25300 CE | 259.5 | 247.9 | -31.2% | -29.0% |
| 2026-11-16-M6-TREND_DAY-L-0955-NIFTY | C | 01 Dec 25300 CE | 379.3 | 341.2 | -21.6% | -19.5% |
| 2026-11-16-M6-TREND_DAY-L-0955-NIFTY | C | 08 Dec 25300 CE | 459.1 | 409.1 | -18.0% | -15.9% |
| 2026-11-17-M6-TREND_DAY-L-1100-NIFTY | A | 23 Nov 25350 CE | 250.8 | 239.8 | -2.1% | -5.8% |
| 2026-11-17-M6-TREND_DAY-L-1100-NIFTY | A | 01 Dec 25350 CE | 380.1 | 350.0 | -0.6% | -2.6% |
| 2026-11-17-M6-TREND_DAY-L-1100-NIFTY | A | 08 Dec 25400 CE | 437.0 | 395.3 | -0.4% | -3.0% |
| 2026-11-18-M6-TREND_DAY-S-1310-NIFTY | A | 23 Nov 25250 PE | 212.4 | 219.1 | -16.3% | -22.6% |
| 2026-11-18-M6-TREND_DAY-S-1310-NIFTY | A | 01 Dec 25300 PE | 343.7 | 320.6 | -9.4% | -14.1% |
| 2026-11-18-M6-TREND_DAY-S-1310-NIFTY | A | 08 Dec 25350 PE | 428.3 | 400.1 | -7.4% | -12.5% |
| 2026-11-19-M6-TREND_DAY-L-1200-NIFTY | A | 23 Nov 25350 CE | 165.6 | 163.9 | +44.0% | +47.4% |
| 2026-11-19-M6-TREND_DAY-L-1200-NIFTY | A | 01 Dec 25350 CE | 317.6 | 289.7 | +22.9% | +26.0% |
| 2026-11-19-M6-TREND_DAY-L-1200-NIFTY | A | 08 Dec 25350 CE | 407.2 | 372.6 | +18.0% | +20.9% |
| 2026-11-20-M6-TREND_DAY-L-1225-NIFTY | C | 23 Nov 25650 CE | 141.7 | 148.7 | +33.9% | +32.0% |
| 2026-11-20-M6-TREND_DAY-L-1225-NIFTY | C | 01 Dec 25650 CE | 321.6 | 294.0 | +15.2% | +18.1% |
| 2026-11-20-M6-TREND_DAY-L-1225-NIFTY | C | 08 Dec 25650 CE | 419.2 | 390.7 | +11.8% | +13.4% |

- Pairs: 34. Real change minus model change: mean +2.68 points of premium % (± 1.73); median +0.53.
- Model entry premium against real: mean +6.8%.
- Mean real change +7.23% against model +4.55%.

## 3. The recent positions on real prices

16 of the 38 positions opened in the window are on contracts still listed. Same entry minute as the backtest; the real premium decides the 35% stop (checked on every 1-minute low); otherwise the exit is the index closing back through the day's open, or 15:15. Rupees use the backtest's lots, slippage and charges; a position with 0 lots was skipped by a risk limit and is shown per lot in % only.

| Day | Index | Tier | Contract | Lots | Model: entry → exit | Model net ₹ | Real: entry → exit | Real exit | Real net ₹ |
|---|---|---|---|---|---|---|---|---|---|
| 29 Oct | BANKNIFTY | starter | 2026-11-23 54500 CE | 0 | 1250.4 → 1398.3 (+12%) | +0 | 1087.5 → 1225.7 (+13%) | 15:15 | +0 |
| 05 Nov | FINNIFTY | starter | 2026-11-23 26400 CE | 0 | 453.2 → 552.7 (+22%) | +0 | 382.8 → 509.2 (+33%) | 15:15 | +0 |
| 05 Nov | BANKNIFTY | starter | 2026-11-23 57600 CE | 0 | 1015.6 → 1035.2 (+2%) | +0 | 813.8 → 862.3 (+6%) | 15:15 | +0 |
| 13 Nov | BANKNIFTY | starter | 2026-11-23 61200 PE | 0 | 899.7 → 801.2 (-11%) | +0 | 904.0 → 754.4 (-17%) | 15:15 | +0 |
| 13 Nov | FINNIFTY | starter | 2026-11-23 27850 PE | 0 | 400.8 → 334.0 (-17%) | +0 | 432.6 → 321.1 (-26%) | 15:15 | +0 |
| 17 Nov | FINNIFTY | starter | 2026-11-23 28150 CE | 0 | 327.2 → 316.1 (-3%) | +0 | 300.0 → 284.9 (-5%) | 15:15 | +0 |
| 17 Nov | FINNIFTY | top_up | 2026-11-23 28200 CE | 1 | 314.7 → 289.3 (-8%) | -1,797 | 281.5 → 262.9 (-7%) | 15:15 | -1,367 |
| 17 Nov | NIFTY | starter | 2026-11-23 25350 CE | 0 | 250.8 → 245.4 (-2%) | +0 | 239.8 → 225.9 (-6%) | 15:15 | +0 |
| 17 Nov | NIFTY | top_up | 2026-11-23 25350 CE | 1 | 250.8 → 245.4 (-2%) | -599 | 239.8 → 225.9 (-6%) | 15:15 | -1,137 |
| 18 Nov | NIFTY | starter | 2026-11-23 25250 PE | 1 | 212.4 → 177.8 (-16%) | -2,457 | 219.1 → 169.6 (-23%) | 15:15 | -3,425 |
| 19 Nov | BANKNIFTY | starter | 2026-11-23 62400 CE | 0 | 515.3 → 820.6 (+59%) | +0 | 446.1 → 775.2 (+74%) | 15:15 | +0 |
| 19 Nov | NIFTY | starter | 2026-11-23 25350 CE | 1 | 165.6 → 238.5 (+44%) | +4,520 | 163.9 → 241.6 (+47%) | 15:15 | +4,827 |
| 19 Nov | BANKNIFTY | top_up | 2026-11-23 62800 CE | 1 | 508.1 → 556.1 (+9%) | +1,190 | 475.1 → 504.6 (+6%) | 15:15 | +655 |
| 19 Nov | NIFTY | top_up | 2026-11-23 25400 CE | 2 | 160.5 → 206.0 (+28%) | +5,564 | 154.1 → 207.0 (+34%) | 15:15 | +6,528 |
| 20 Nov | BANKNIFTY | starter | 2026-11-23 63400 CE | 1 | 409.4 → 1268.6 (+210%) | +25,397 | 398.0 → 1262.8 (+217%) | 15:15 | +25,565 |
| 20 Nov | FINNIFTY | starter | 2026-11-23 28500 CE | 1 | 181.7 → 406.8 (+124%) | +13,227 | 190.9 → 420.0 (+120%) | 15:15 | +13,453 |

- Positions replayed: 16. Mean premium change: real +28.9%, model +28.2%.
- Sized positions, net of slippage and charges: real ₹+45,100, model ₹+45,045.

## Limits

- One instrument (Nifty), one seven-week window, and only contracts still listed: the weekly contracts that expired inside the window cannot be fetched, so most pairs are on contracts with more days to expiry than M6 would trade.
- 1-minute prices are last trades, not bid/ask.
