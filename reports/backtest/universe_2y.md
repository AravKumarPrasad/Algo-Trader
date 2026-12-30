# Backtest 2024-11-01 → 2026-10-30: M3 on index options, M1 + M2 on the top 20 Nifty stocks

After all costs and slippage, capital ₹5,00,000, configured risk per alert (M1 A 1% / B 0.5%; M2 and M3 A 0.5% / B 0.25%; M3 paper one-lot minimum).

| Strategy | Instrument | Trades | Win % | Avg R | Net P&L ₹ | Profit factor | Max drawdown ₹ |
|---|---|---|---|---|---|---|---|
| M3 all setups | NIFTY options | 56 | 57% | +0.57 | +₹39,963 | 2.57 | ₹8,981 |
| M3 with risk rules | NIFTY options | 38 | 55% | +0.17 | +₹21,564 | 2.36 | ₹6,717 |
| M3 all setups | BANKNIFTY options | 30 | 40% | -0.28 | −₹10,508 | 0.65 | ₹14,413 |
| M3 with risk rules | BANKNIFTY options | 6 | 33% | -0.18 | −₹4,629 | 0.28 | ₹6,423 |
| M3 all setups | SENSEX options | 28 | 32% | -0.07 | −₹2,539 | 0.87 | ₹6,785 |
| M3 with risk rules | SENSEX options | 24 | 33% | -0.07 | −₹4,394 | 0.75 | ₹9,039 |
| **M1 all setups** | **Top 20 total** | 101 | 30% | -0.40 | −₹130,674 | 0.27 | ₹132,074 |
| **M1 with risk rules** | **Top 20 total** | 59 | 34% | -0.38 | −₹77,304 | 0.34 | ₹84,233 |
| **M2 all setups (long + short)** | **Top 20 total** | 154 | 46% | -0.12 | −₹26,835 | 0.66 | ₹37,172 |
| **M2 all setups (shorts, v1.2)** | **Top 20 total** | 68 | 47% | -0.16 | −₹14,395 | 0.61 | ₹24,882 |
| **M2 with risk rules** | **Top 20 total** | 67 | 46% | -0.17 | −₹15,248 | 0.59 | ₹24,815 |

## Per stock (grade A/B setups, no caps)

| Strategy | Instrument | Trades | Win % | Avg R | Net P&L ₹ | Profit factor | Max drawdown ₹ |
|---|---|---|---|---|---|---|---|
| M1 all setups | AXISBANK | 4 | 25% | -0.52 | −₹5,188 | 0.13 | ₹5,188 |
| M1 all setups | BAJFINANCE | 16 | 31% | -0.27 | −₹13,761 | 0.46 | ₹21,432 |
| M1 all setups | BHARTIARTL | 10 | 20% | -0.67 | −₹24,596 | 0.03 | ₹24,596 |
| M1 all setups | HCLTECH | 8 | 38% | -0.25 | −₹9,916 | 0.24 | ₹13,008 |
| M1 all setups | HDFCBANK | 4 | 50% | -0.32 | −₹3,201 | 0.26 | ₹4,354 |
| M1 all setups | HINDUNILVR | 1 | 0% | -0.80 | −₹1,995 | 0.00 | ₹1,995 |
| M1 all setups | ICICIBANK | 4 | 25% | -0.85 | −₹8,471 | 0.02 | ₹8,649 |
| M1 all setups | INFY | 3 | 33% | -0.42 | −₹3,147 | 0.42 | ₹5,406 |
| M1 all setups | ITC | 0 | - | - | 0 | - | 0 |
| M1 all setups | KOTAKBANK | 4 | 0% | -0.73 | −₹11,187 | 0.00 | ₹11,187 |
| M1 all setups | LT | 3 | 33% | -0.39 | −₹2,921 | 0.45 | ₹2,921 |
| M1 all setups | M&M | 6 | 0% | -0.76 | −₹11,459 | 0.00 | ₹11,459 |
| M1 all setups | MARUTI | 6 | 50% | -0.05 | −₹3,357 | 0.56 | ₹5,066 |
| M1 all setups | NTPC | 4 | 50% | +0.09 | +₹893 | 1.26 | ₹2,774 |
| M1 all setups | RELIANCE | 4 | 25% | -0.37 | −₹3,677 | 0.05 | ₹3,890 |
| M1 all setups | SBIN | 8 | 38% | -0.09 | −₹7,464 | 0.62 | ₹11,007 |
| M1 all setups | SUNPHARMA | 5 | 20% | -0.86 | −₹10,697 | 0.06 | ₹10,697 |
| M1 all setups | TCS | 2 | 0% | -1.16 | −₹5,818 | 0.00 | ₹5,818 |
| M1 all setups | TITAN | 6 | 67% | +0.27 | +₹2,847 | 2.14 | ₹2,402 |
| M1 all setups | ULTRACEMCO | 3 | 0% | -1.01 | −₹7,559 | 0.00 | ₹7,559 |
| M2 all setups | AXISBANK | 11 | 36% | -0.33 | −₹4,107 | 0.38 | ₹5,657 |
| M2 all setups | BAJFINANCE | 9 | 33% | -0.09 | −₹984 | 0.81 | ₹5,127 |
| M2 all setups | BHARTIARTL | 8 | 38% | -0.09 | −₹1,671 | 0.60 | ₹3,484 |
| M2 all setups | HCLTECH | 12 | 58% | -0.06 | −₹734 | 0.87 | ₹3,158 |
| M2 all setups | HDFCBANK | 4 | 25% | -0.40 | −₹2,024 | 0.07 | ₹2,172 |
| M2 all setups | HINDUNILVR | 6 | 17% | -0.51 | −₹3,862 | 0.23 | ₹5,032 |
| M2 all setups | ICICIBANK | 2 | 0% | -0.79 | −₹1,964 | 0.00 | ₹1,964 |
| M2 all setups | INFY | 11 | 64% | +0.05 | +₹717 | 1.22 | ₹2,266 |
| M2 all setups | ITC | 5 | 40% | -0.33 | −₹3,024 | 0.38 | ₹4,070 |
| M2 all setups | KOTAKBANK | 9 | 44% | -0.10 | −₹2,452 | 0.57 | ₹2,657 |
| M2 all setups | LT | 9 | 33% | -0.27 | −₹3,019 | 0.50 | ₹3,019 |
| M2 all setups | M&M | 4 | 50% | -0.15 | −₹746 | 0.57 | ₹1,747 |
| M2 all setups | MARUTI | 7 | 71% | +0.50 | +₹4,400 | 4.31 | ₹985 |
| M2 all setups | NTPC | 8 | 38% | -0.29 | −₹2,896 | 0.38 | ₹4,137 |
| M2 all setups | RELIANCE | 3 | 33% | -0.27 | −₹1,008 | 0.43 | ₹1,775 |
| M2 all setups | SBIN | 7 | 43% | -0.38 | −₹4,020 | 0.12 | ₹4,048 |
| M2 all setups | SUNPHARMA | 8 | 62% | +0.03 | +₹289 | 1.09 | ₹2,162 |
| M2 all setups | TCS | 6 | 67% | +0.24 | +₹1,781 | 2.05 | ₹1,417 |
| M2 all setups | TITAN | 12 | 50% | -0.15 | −₹2,213 | 0.57 | ₹2,673 |
| M2 all setups | ULTRACEMCO | 13 | 54% | +0.06 | +₹703 | 1.17 | ₹3,020 |
