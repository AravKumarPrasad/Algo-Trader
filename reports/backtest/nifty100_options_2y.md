# Option buying only, 2024-11-01 → 2026-10-30: indices (M3) and Nifty 100 stocks (M1, M2)

After all costs and slippage; capital ₹5,00,000; configured risk per alert with the paper one-lot minimum (≤ 1% of capital). Premiums are modelled (Black-Scholes): indices with India VIX (BankNifty x 1.2), stocks with 20-day realised vol x 1.2. Stops, targets and trails follow the underlying (strategy §2).

| Strategy | Instrument | Trades | Win % | Avg R | Net P&L ₹ | Profit factor | Max drawdown ₹ |
|---|---|---|---|---|---|---|---|
| M3 all setups | NIFTY options | 56 | 57% | +0.57 | +₹39,963 | 2.57 | ₹8,981 |
| M3 with risk rules | NIFTY options | 38 | 55% | +0.17 | +₹21,564 | 2.36 | ₹6,717 |
| M3 all setups | BANKNIFTY options | 30 | 40% | -0.28 | −₹10,508 | 0.65 | ₹14,413 |
| M3 with risk rules | BANKNIFTY options | 6 | 33% | -0.18 | −₹4,629 | 0.28 | ₹6,423 |
| M3 all setups | SENSEX options | 28 | 32% | -0.07 | −₹2,539 | 0.87 | ₹6,785 |
| M3 with risk rules | SENSEX options | 24 | 33% | -0.07 | −₹4,394 | 0.75 | ₹9,039 |
| **M1 call/put buying, all setups** | **Nifty 100** | 1 | 100% | +5.44 | +₹20,605 | ∞ | ₹0 |
| **M1 call/put buying, with risk rules** | **Nifty 100** | 0 | - | - | 0 | - | 0 |
| M1 call/put buying, 1 lot each (needs > ₹5L capital) | Nifty 100 | 712 | 29% | -0.30 | −₹5,010,089 | 0.48 | ₹5,041,094 |
| M1 call/put buying, 1 lot each, risk-rule setups only | Nifty 100 | 206 | 31% | -0.26 | −₹1,148,515 | 0.57 | ₹1,173,450 |
| M1 stock (for comparison), with risk rules | Nifty 100 | 209 | 36% | -0.18 | −₹127,424 | 0.63 | ₹134,177 |
| **M2 call+put buying, all setups** | **Nifty 100** | 446 | 47% | +0.01 | +₹7,651 | 1.01 | ₹64,686 |
| **M2 put buying (shorts, v1.2)** | **Nifty 100** | 177 | 51% | +0.06 | +₹42,728 | 1.18 | ₹24,729 |
| **M2 put buying, with risk rules** | **Nifty 100** | 170 | 50% | +0.06 | +₹37,856 | 1.16 | ₹29,251 |
| M2 stock (for comparison), with risk rules | Nifty 100 | 243 | 49% | -0.07 | −₹19,438 | 0.84 | ₹27,589 |

## Per stock (option buying, all grade A/B setups, best first)

| Strategy | Instrument | Trades | Win % | Avg R | Net P&L ₹ | Profit factor | Max drawdown ₹ |
|---|---|---|---|---|---|---|---|
| M1 (1 lot) options | VEDL | 13 | 62% | +1.42 | +₹249,019 | 2.61 | ₹145,273 |
| M1 (1 lot) options | POWERINDIA | 20 | 50% | +0.42 | +₹182,734 | 1.76 | ₹127,684 |
| M1 (1 lot) options | CANBK | 12 | 67% | +0.74 | +₹144,112 | 2.65 | ₹62,257 |
| M1 (1 lot) options | BOSCHLTD | 7 | 71% | +0.71 | +₹100,504 | 3.75 | ₹26,489 |
| M1 (1 lot) options | BSE | 31 | 42% | -0.02 | +₹83,992 | 1.25 | ₹203,379 |
| M1 (1 lot) options | SOLARINDS | 17 | 47% | +0.19 | +₹55,805 | 1.47 | ₹55,857 |
| M1 (1 lot) options | ABB | 3 | 67% | +1.23 | +₹51,192 | 10.81 | ₹5,217 |
| M1 (1 lot) options | ADANIPORTS | 7 | 57% | +0.20 | +₹50,463 | 2.55 | ₹19,009 |
| M1 (1 lot) options | TVSMOTOR | 16 | 38% | -0.09 | +₹38,954 | 1.40 | ₹67,034 |
| M1 (1 lot) options | TITAN | 6 | 67% | +0.31 | +₹38,860 | 3.60 | ₹9,895 |
| M1 (1 lot) options | WIPRO | 8 | 62% | +0.62 | +₹27,593 | 1.45 | ₹61,957 |
| M1 (1 lot) options | SBILIFE | 1 | 100% | +0.11 | +₹2,368 | ∞ | ₹0 |
| M1 (1 lot) options | EICHERMOT | 18 | 39% | +0.21 | +₹1,694 | 1.01 | ₹88,597 |
| M1 (1 lot) options | BAJAJ-AUTO | 5 | 40% | -0.14 | −₹2,445 | 0.93 | ₹19,654 |
| M1 (1 lot) options | HINDALCO | 13 | 38% | -0.07 | −₹3,367 | 0.97 | ₹71,579 |
| M1 (1 lot) options | NTPC | 4 | 50% | -0.00 | −₹6,627 | 0.76 | ₹16,735 |
| M1 (1 lot) options | MARUTI | 6 | 50% | -0.14 | −₹10,721 | 0.69 | ₹19,515 |
| M1 (1 lot) options | GAIL | 1 | 0% | -0.88 | −₹12,646 | 0.00 | ₹12,646 |
| M1 (1 lot) options | GODREJCP | 1 | 0% | -0.37 | −₹12,964 | 0.00 | ₹12,964 |
| M1 (1 lot) options | TATAPOWER | 3 | 33% | -0.28 | −₹13,848 | 0.63 | ₹37,433 |
| M1 (1 lot) options | DIVISLAB | 13 | 31% | +0.06 | −₹16,476 | 0.90 | ₹126,879 |
| M1 (1 lot) options | JIOFIN | 1 | 0% | -1.25 | −₹19,802 | 0.00 | ₹19,802 |
| M1 (1 lot) options | ZYDUSLIFE | 8 | 25% | -0.21 | −₹20,845 | 0.57 | ₹43,948 |
| M1 (1 lot) options | HDFCBANK | 4 | 50% | -0.40 | −₹22,214 | 0.18 | ₹26,934 |
| M1 (1 lot) options | ADANIGREEN | 4 | 25% | -0.13 | −₹23,127 | 0.63 | ₹45,946 |
| M1 (1 lot) options | ADANIENT | 13 | 46% | -0.08 | −₹24,515 | 0.80 | ₹72,761 |
| M1 (1 lot) options | JINDALSTEL | 9 | 44% | -0.19 | −₹24,607 | 0.73 | ₹88,350 |
| M1 (1 lot) options | HINDUNILVR | 1 | 0% | -1.07 | −₹25,060 | 0.00 | ₹25,060 |
| M1 (1 lot) options | RELIANCE | 4 | 0% | -0.56 | −₹29,970 | 0.00 | ₹29,970 |
| M1 (1 lot) options | IOC | 8 | 38% | -0.34 | −₹30,244 | 0.58 | ₹54,904 |
| M1 (1 lot) options | LT | 3 | 33% | -0.38 | −₹30,776 | 0.32 | ₹33,301 |
| M1 (1 lot) options | NESTLEIND | 3 | 0% | -0.66 | −₹32,810 | 0.00 | ₹32,810 |
| M1 (1 lot) options | INDIGO | 5 | 40% | -0.35 | −₹33,087 | 0.43 | ₹57,697 |
| M1 (1 lot) options | TATACONSUM | 2 | 0% | -1.17 | −₹33,890 | 0.00 | ₹33,890 |
| M1 (1 lot) options | INFY | 3 | 33% | -0.59 | −₹36,702 | 0.28 | ₹50,740 |
| M1 (1 lot) options | SBIN | 8 | 38% | -0.04 | −₹37,659 | 0.62 | ₹79,322 |
| M1 (1 lot) options | TCS | 2 | 0% | -1.24 | −₹38,904 | 0.00 | ₹38,904 |
| M1 (1 lot) options | AXISBANK | 4 | 25% | -0.74 | −₹45,905 | 0.01 | ₹45,905 |
| M1 (1 lot) options | ULTRACEMCO | 3 | 0% | -1.12 | −₹46,441 | 0.00 | ₹46,441 |
| M1 (1 lot) options | TATASTEEL | 17 | 47% | -0.26 | −₹46,481 | 0.61 | ₹62,616 |
| M1 (1 lot) options | TRENT | 2 | 0% | -1.13 | −₹49,061 | 0.00 | ₹49,061 |
| M1 (1 lot) options | KOTAKBANK | 3 | 0% | -1.17 | −₹50,001 | 0.00 | ₹50,001 |
| M1 (1 lot) options | ENRIN | 1 | 0% | -1.27 | −₹50,550 | 0.00 | ₹50,550 |
| M1 (1 lot) options | BRITANNIA | 2 | 0% | -1.64 | −₹52,404 | 0.00 | ₹52,404 |
| M1 (1 lot) options | ICICIBANK | 3 | 0% | -1.32 | −₹52,922 | 0.00 | ₹52,922 |
| M1 (1 lot) options | HCLTECH | 8 | 25% | -0.37 | −₹56,834 | 0.23 | ₹74,240 |
| M1 (1 lot) options | SUNPHARMA | 5 | 20% | -1.00 | −₹67,377 | 0.02 | ₹67,377 |
| M1 (1 lot) options | CGPOWER | 7 | 14% | -0.38 | −₹68,278 | 0.20 | ₹68,278 |
| M1 (1 lot) options | ASIANPAINT | 4 | 0% | -1.21 | −₹68,803 | 0.00 | ₹68,803 |
| M1 (1 lot) options | MAZDOCK | 10 | 30% | -0.01 | −₹68,806 | 0.69 | ₹143,337 |
| M1 (1 lot) options | VBL | 6 | 33% | -0.62 | −₹68,844 | 0.08 | ₹74,603 |
| M1 (1 lot) options | MOTHERSON | 13 | 31% | -0.22 | −₹68,996 | 0.62 | ₹140,152 |
| M1 (1 lot) options | HDFCLIFE | 14 | 36% | -0.52 | −₹71,815 | 0.51 | ₹114,244 |
| M1 (1 lot) options | DLF | 3 | 0% | -0.86 | −₹72,297 | 0.00 | ₹72,297 |
| M1 (1 lot) options | GRASIM | 4 | 0% | -1.06 | −₹73,677 | 0.00 | ₹73,677 |
| M1 (1 lot) options | BEL | 17 | 18% | -0.15 | −₹77,024 | 0.57 | ₹144,469 |
| M1 (1 lot) options | HAL | 4 | 0% | -1.04 | −₹77,253 | 0.00 | ₹77,253 |
| M1 (1 lot) options | BAJFINANCE | 16 | 31% | -0.30 | −₹80,384 | 0.59 | ₹132,356 |
| M1 (1 lot) options | CUMMINSIND | 18 | 39% | -0.12 | −₹80,494 | 0.37 | ₹112,795 |
| M1 (1 lot) options | TORNTPHARM | 10 | 10% | -0.72 | −₹84,049 | 0.01 | ₹84,049 |
| M1 (1 lot) options | ONGC | 8 | 12% | -0.52 | −₹84,132 | 0.00 | ₹84,132 |
| M1 (1 lot) options | SHRIRAMFIN | 9 | 22% | -0.31 | −₹94,560 | 0.47 | ₹128,013 |
| M1 (1 lot) options | APOLLOHOSP | 13 | 31% | -0.21 | −₹95,206 | 0.38 | ₹135,185 |
| M1 (1 lot) options | COALINDIA | 5 | 0% | -0.94 | −₹95,438 | 0.00 | ₹95,438 |
| M1 (1 lot) options | PIDILITIND | 5 | 0% | -1.21 | −₹96,346 | 0.00 | ₹96,346 |
| M1 (1 lot) options | BANKBARODA | 8 | 25% | -0.55 | −₹97,065 | 0.15 | ₹97,065 |
| M1 (1 lot) options | BAJAJFINSV | 8 | 12% | -0.89 | −₹100,976 | 0.10 | ₹102,623 |
| M1 (1 lot) options | HINDZINC | 3 | 0% | -1.09 | −₹105,694 | 0.00 | ₹105,694 |
| M1 (1 lot) options | M&M | 6 | 0% | -0.99 | −₹107,083 | 0.00 | ₹107,083 |
| M1 (1 lot) options | SIEMENS | 7 | 14% | -0.78 | −₹107,958 | 0.01 | ₹107,958 |
| M1 (1 lot) options | BPCL | 10 | 10% | -0.66 | −₹113,816 | 0.03 | ₹117,740 |
| M1 (1 lot) options | UNIONBANK | 9 | 22% | -0.38 | −₹118,310 | 0.37 | ₹118,310 |
| M1 (1 lot) options | MAXHEALTH | 8 | 0% | -0.86 | −₹119,286 | 0.00 | ₹119,286 |
| M1 (1 lot) options | HYUNDAI | 6 | 17% | -0.48 | −₹122,133 | 0.16 | ₹133,506 |
| M1 (1 lot) options | ADANIENSOL | 12 | 25% | -0.35 | −₹126,766 | 0.54 | ₹138,212 |
| M1 (1 lot) options | HDFCAMC | 11 | 27% | -0.40 | −₹128,600 | 0.24 | ₹132,996 |
| M1 (1 lot) options | ADANIPOWER | 8 | 12% | -0.48 | −₹136,134 | 0.20 | ₹169,394 |
| M1 (1 lot) options | JSWSTEEL | 12 | 17% | -0.73 | −₹146,051 | 0.12 | ₹159,838 |
| M1 (1 lot) options | CHOLAFIN | 9 | 33% | -0.53 | −₹146,738 | 0.26 | ₹179,539 |
| M1 (1 lot) options | TECHM | 8 | 25% | -0.46 | −₹147,371 | 0.12 | ₹147,371 |
| M1 (1 lot) options | MUTHOOTFIN | 18 | 28% | -0.50 | −₹155,496 | 0.31 | ₹155,496 |
| M1 (1 lot) options | BHARTIARTL | 10 | 10% | -0.88 | −₹157,558 | 0.04 | ₹157,558 |
| M1 (1 lot) options | PNB | 8 | 0% | -1.10 | −₹195,372 | 0.00 | ₹195,372 |
| M1 (1 lot) options | LTM | 12 | 25% | -0.60 | −₹208,041 | 0.13 | ₹208,041 |
| M1 (1 lot) options | ETERNAL | 10 | 0% | -0.73 | −₹208,107 | 0.00 | ₹208,107 |
| M1 (1 lot) options | POLYCAB | 22 | 18% | -0.73 | −₹381,389 | 0.18 | ₹395,015 |
| M1 (1 lot) options | IDEA | 10 | 0% | -0.99 | −₹419,751 | 0.00 | ₹419,751 |
| M2 options | HINDZINC | 9 | 78% | +0.96 | +₹32,619 | 5.88 | ₹5,505 |
| M2 options | ADANIGREEN | 1 | 100% | +5.28 | +₹21,674 | ∞ | ₹0 |
| M2 options | TECHM | 5 | 80% | +1.00 | +₹20,869 | 51.78 | ₹411 |
| M2 options | CUMMINSIND | 8 | 88% | +0.76 | +₹17,443 | 6.30 | ₹3,294 |
| M2 options | GRASIM | 5 | 80% | +0.63 | +₹14,641 | 6.02 | ₹2,919 |
| M2 options | PFC | 4 | 100% | +1.20 | +₹13,289 | ∞ | ₹0 |
| M2 options | INFY | 9 | 78% | +0.40 | +₹12,871 | 5.39 | ₹1,576 |
| M2 options | BAJAJ-AUTO | 7 | 71% | +0.44 | +₹12,164 | 6.66 | ₹2,149 |
| M2 options | CIPLA | 6 | 67% | +0.72 | +₹11,342 | 5.21 | ₹2,453 |
| M2 options | BOSCHLTD | 2 | 50% | +0.98 | +₹9,625 | 15.42 | ₹667 |
| M2 options | MARUTI | 5 | 60% | +0.68 | +₹9,512 | 3.18 | ₹2,641 |
| M2 options | BAJFINANCE | 7 | 43% | +0.35 | +₹9,049 | 2.26 | ₹7,204 |
| M2 options | GAIL | 4 | 75% | +0.67 | +₹8,756 | 5.49 | ₹1,951 |
| M2 options | HCLTECH | 7 | 57% | +0.27 | +₹8,565 | 2.33 | ₹3,350 |
| M2 options | BRITANNIA | 5 | 40% | +0.29 | +₹7,902 | 3.10 | ₹2,904 |
| M2 options | MOTHERSON | 2 | 100% | +0.84 | +₹7,642 | ∞ | ₹0 |
| M2 options | SUNPHARMA | 7 | 71% | +0.28 | +₹7,507 | 2.74 | ₹2,247 |
| M2 options | SOLARINDS | 8 | 75% | +0.46 | +₹7,050 | 3.00 | ₹2,590 |
| M2 options | IOC | 4 | 50% | +0.47 | +₹6,850 | 3.33 | ₹1,650 |
| M2 options | HDFCAMC | 2 | 100% | +0.69 | +₹5,975 | ∞ | ₹0 |
| M2 options | GODREJCP | 6 | 67% | +0.24 | +₹5,821 | 1.93 | ₹4,028 |
| M2 options | TORNTPHARM | 5 | 60% | +0.69 | +₹4,919 | 1.81 | ₹3,142 |
| M2 options | LTM | 2 | 50% | +0.58 | +₹4,741 | 3.38 | ₹1,992 |
| M2 options | TCS | 5 | 60% | +0.23 | +₹4,336 | 1.93 | ₹3,926 |
| M2 options | NESTLEIND | 3 | 67% | +0.32 | +₹4,177 | 2.41 | ₹2,955 |
| M2 options | EICHERMOT | 7 | 43% | +0.05 | +₹3,962 | 1.65 | ₹6,051 |
| M2 options | HYUNDAI | 5 | 60% | +0.28 | +₹3,885 | 1.87 | ₹4,441 |
| M2 options | POWERINDIA | 4 | 50% | +0.29 | +₹3,498 | 1.46 | ₹5,277 |
| M2 options | ADANIPOWER | 5 | 40% | +0.18 | +₹3,391 | 1.32 | ₹7,597 |
| M2 options | ULTRACEMCO | 10 | 40% | +0.07 | +₹3,166 | 1.37 | ₹5,593 |
| M2 options | BEL | 5 | 60% | +0.22 | +₹2,479 | 1.60 | ₹4,120 |
| M2 options | DMART | 10 | 60% | +0.01 | +₹2,049 | 1.19 | ₹4,704 |
| M2 options | COALINDIA | 3 | 67% | +0.24 | +₹1,921 | 1.44 | ₹4,330 |
| M2 options | VBL | 5 | 60% | +0.00 | +₹1,914 | 1.63 | ₹3,034 |
| M2 options | RELIANCE | 2 | 50% | +0.30 | +₹1,749 | 3.40 | ₹730 |
| M2 options | PNB | 1 | 100% | +0.28 | +₹1,211 | ∞ | ₹0 |
| M2 options | POWERGRID | 5 | 40% | +0.12 | +₹1,151 | 1.33 | ₹3,505 |
| M2 options | AMBUJACEM | 6 | 50% | +0.01 | +₹1,086 | 1.14 | ₹5,611 |
| M2 options | BHARTIARTL | 6 | 50% | +0.01 | +₹794 | 1.14 | ₹3,179 |
| M2 options | HDFCLIFE | 9 | 56% | +0.05 | +₹583 | 1.04 | ₹6,224 |
| M2 options | DLF | 3 | 33% | +0.06 | +₹520 | 1.06 | ₹5,335 |
| M2 options | IRFC | 4 | 50% | -0.03 | +₹129 | 1.02 | ₹3,049 |
| M2 options | KOTAKBANK | 7 | 43% | +0.04 | −₹235 | 0.98 | ₹6,020 |
| M2 options | VEDL | 10 | 40% | -0.12 | −₹740 | 0.95 | ₹8,677 |
| M2 options | HINDALCO | 3 | 33% | -0.19 | −₹937 | 0.82 | ₹5,180 |
| M2 options | CANBK | 1 | 0% | -0.27 | −₹1,036 | 0.00 | ₹1,036 |
| M2 options | BAJAJFINSV | 5 | 60% | -0.03 | −₹1,317 | 0.83 | ₹7,919 |
| M2 options | TITAN | 9 | 56% | -0.01 | −₹1,349 | 0.88 | ₹4,654 |
| M2 options | ONGC | 9 | 44% | -0.11 | −₹1,818 | 0.87 | ₹8,682 |
| M2 options | HDFCBANK | 3 | 33% | -0.24 | −₹1,995 | 0.19 | ₹2,455 |
| M2 options | MAZDOCK | 1 | 0% | -0.73 | −₹2,257 | 0.00 | ₹2,257 |
| M2 options | M&M | 2 | 50% | -0.36 | −₹2,467 | 0.41 | ₹4,176 |
| M2 options | SBIN | 1 | 0% | -0.64 | −₹2,633 | 0.00 | ₹2,633 |
| M2 options | DIVISLAB | 5 | 40% | -0.21 | −₹2,653 | 0.71 | ₹9,057 |
| M2 options | SBILIFE | 3 | 33% | -0.38 | −₹2,731 | 0.60 | ₹6,855 |
| M2 options | SIEMENS | 4 | 25% | -0.28 | −₹2,741 | 0.63 | ₹7,390 |
| M2 options | HAL | 4 | 50% | -0.18 | −₹3,089 | 0.64 | ₹4,490 |
| M2 options | MAXHEALTH | 5 | 40% | -0.22 | −₹3,424 | 0.33 | ₹3,424 |
| M2 options | HINDUNILVR | 3 | 33% | -0.37 | −₹3,438 | 0.55 | ₹7,706 |
| M2 options | ZYDUSLIFE | 7 | 43% | -0.15 | −₹3,627 | 0.66 | ₹8,091 |
| M2 options | TRENT | 1 | 0% | -1.07 | −₹3,897 | 0.00 | ₹3,897 |
| M2 options | ITC | 5 | 40% | -0.27 | −₹3,958 | 0.51 | ₹6,311 |
| M2 options | ICICIBANK | 1 | 0% | -1.08 | −₹4,173 | 0.00 | ₹4,173 |
| M2 options | JINDALSTEL | 4 | 50% | -0.23 | −₹4,288 | 0.53 | ₹9,155 |
| M2 options | UNIONBANK | 6 | 50% | -0.17 | −₹4,911 | 0.64 | ₹10,646 |
| M2 options | ETERNAL | 1 | 0% | -1.11 | −₹5,053 | 0.00 | ₹5,053 |
| M2 options | PIDILITIND | 5 | 40% | -0.25 | −₹5,083 | 0.48 | ₹9,423 |
| M2 options | BSE | 1 | 0% | -1.09 | −₹5,372 | 0.00 | ₹5,372 |
| M2 options | SHRIRAMFIN | 6 | 33% | -0.28 | −₹5,678 | 0.52 | ₹8,254 |
| M2 options | JIOFIN | 2 | 0% | -0.82 | −₹5,996 | 0.00 | ₹5,996 |
| M2 options | NTPC | 7 | 29% | -0.26 | −₹6,163 | 0.43 | ₹9,337 |
| M2 options | BANKBARODA | 6 | 50% | -0.19 | −₹6,246 | 0.54 | ₹12,278 |
| M2 options | TATASTEEL | 2 | 0% | -0.87 | −₹6,561 | 0.00 | ₹6,561 |
| M2 options | WIPRO | 6 | 33% | -0.26 | −₹6,633 | 0.34 | ₹8,814 |
| M2 options | ABB | 4 | 25% | -0.50 | −₹7,352 | 0.42 | ₹9,512 |
| M2 options | ENRIN | 5 | 40% | -0.34 | −₹8,358 | 0.27 | ₹8,631 |
| M2 options | INDIGO | 4 | 25% | -0.46 | −₹8,567 | 0.20 | ₹8,567 |
| M2 options | JSWSTEEL | 6 | 17% | -0.41 | −₹8,657 | 0.17 | ₹8,657 |
| M2 options | BPCL | 5 | 20% | -0.53 | −₹8,884 | 0.22 | ₹8,884 |
| M2 options | AXISBANK | 8 | 38% | -0.35 | −₹9,119 | 0.39 | ₹15,046 |
| M2 options | MUTHOOTFIN | 6 | 33% | -0.33 | −₹9,677 | 0.19 | ₹9,679 |
| M2 options | CGPOWER | 2 | 0% | -1.11 | −₹9,772 | 0.00 | ₹9,772 |
| M2 options | TATAPOWER | 7 | 29% | -0.38 | −₹9,869 | 0.37 | ₹13,928 |
| M2 options | TATACONSUM | 5 | 20% | -0.68 | −₹12,116 | 0.11 | ₹13,631 |
| M2 options | ASIANPAINT | 8 | 25% | -0.53 | −₹13,117 | 0.21 | ₹16,198 |
| M2 options | APOLLOHOSP | 3 | 0% | -1.02 | −₹13,149 | 0.00 | ₹13,149 |
| M2 options | ADANIPORTS | 7 | 14% | -0.58 | −₹14,388 | 0.12 | ₹14,610 |
| M2 options | DRREDDY | 7 | 14% | -0.55 | −₹14,765 | 0.15 | ₹14,765 |
| M2 options | LT | 7 | 14% | -0.52 | −₹15,886 | 0.11 | ₹15,886 |
| M2 options | TVSMOTOR | 9 | 33% | -0.55 | −₹18,998 | 0.17 | ₹18,998 |

## Notes

- Nifty 100 symbols found: 100/100; with F&O lot size: 96.
- M1: 1026 A/B setups were skipped: some never triggered; for the rest one lot of the option risked more than 1% of ₹5L (wide swing stop, large stock lots); 1 used the one-lot minimum. The '1 lot each' rows ignore that limit.
- M2: 191 setups had no tradable option; 445 used the one-lot minimum.
- Stock option spreads are wider than the modelled slippage for many Nifty 100 names; real results would be worse for illiquid strikes.
- Lot sizes are today's (instrument master), not historical. The Nifty 100 list is today's, not point-in-time.
