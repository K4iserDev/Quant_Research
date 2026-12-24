[← Back to the README](../../README.md) · [Leer en español](../es/componentes_externos.md)

# Reconstructed external components: swing breakout

**These are not own ideas.** The 4 external components of the account are commercial EAs. I reverse-engineered 23 of their strategies in Python, using only the trades of their backtests and the candles, without opening the programs. They are approximations: **the account trades the original components, not these replicas**.

| Market | Code | Strategies | Original entries reproduced |
|---|---|---|---|
| Oil | [`ruptura_giros_petroleo.py`](../../estrategias/ruptura_giros_petroleo.py) | 3 | 248 of 253 (98 %) |
| Gold | [`ruptura_giros_oro.py`](../../estrategias/ruptura_giros_oro.py) | 5 | 1,009 of 1,033 (98 %) |
| Forex | [`ruptura_giros_divisas.py`](../../estrategias/ruptura_giros_divisas.py) | 9 | 1,472 of 1,519 (97 %) |
| Nasdaq | [`ruptura_giros_nasdaq.py`](../../estrategias/ruptura_giros_nasdaq.py) | 6 | 4,707 of 4,733 (99 %) |

All four share the same idea: they mark the last unbroken swing high and low, place stop orders near those levels, exit quickly if the breakout fails and close before major news. That common part is in [`core/giros.py`](../../core/giros.py); each file adds its own way of managing the position.

**The exact parameters are not published**, because they belong to products on sale: the code ships with made-up example values, and the results in these tables do not come from them.

**Why all these figures are doubtful:**
- **Probable overfitting.** The parameters for oil, Nasdaq and some of the forex strategies come already optimized over almost these same years; for gold it is unknown. Also, except for gold, the strategies were picked out of many more. There is no clean validation.
- **Reproducing the backtest does not prove it makes money.** It only shows that the logic is well understood.
- **Missing costs.** None of the replicas includes swap.

In the random tests, exits and costs are the same and only the entries change (200 runs per strategy). Because of the overfitting risk, none of the replicas is used on the account.

## Oil (USOIL, 2021–2026)

| | A | B | C |
|---|---|---|---|
| Original entries reproduced | 111 of 111 | 86 of 90 | 51 of 52 |
| Extra entries | 0 | 23 | 2 |
| Trades (2021–2026) | 116 | 113 | 54 |
| Average per trade | +0.45 % | +0.47 % | +1.31 % |
| PF | 2.60 | 3.17 | 3.05 |
| PF with $0.12 more spread | 2.39 | 1.54 | 2.41 |
| Median PF with random entries and the same exits | 0.95 | 0.88 | 0.87 |

- **There is little data outside the optimization.** Since July 2026, B and C stay at a PF of 1.1, and A only has 8 trades.
- **The Brent test is not convincing.** Strategy A, unchanged, gets a PF of 1.31 on Brent (94 trades, t 1.0), against 2.84 on WTI over the same dates.
- **B is fragile.** With half the minimum entry distance, its PF drops to 1.21.
- **Missing data.** There are no trades between September and mid-December 2023, because candles are missing from the history.
- No random run matched the average of any of the three.

## Gold (XAUUSD, 2020–2026)

| | A | B | C | D | E |
|---|---|---|---|---|---|
| Trades | 198 | 130 | 198 | 386 | 906 |
| Average per trade | +0.21 % | +0.19 % | +0.05 % | +0.12 % | +0.05 % |
| PF | 2.44 | 2.54 | 1.51 | 1.67 | 1.67 |
| PF until 2023 / since 2024 | 1.59 / 4.34 | 1.49 / 5.26 | 1.29 / 2.03 | 1.39 / 2.11 | 1.42 / 2.19 |
| PF with $0.50 more spread | 2.06 | 1.84 | 1.28 | 1.41 | 1.34 |
| PF with $1 more spread | 1.59 | 1.57 | 0.96 | 1.34 | 1.12 |
| Median PF with random entries | 1.18 | 1.06 | 1.04 | 1.12 | 0.87 |

- **It depends heavily on the gold rally since 2024.** Until 2023 the PF is much lower, and in 2021 the five together lose money (PF 0.79).
- **C is the weakest:** with $1 more spread it stops making money.
- **D and E have less support.** The original backtest did not trade them until October 2023; anything earlier comes only from the replica.
- No random run matched the average of any of the five. Commission is not included.
- **B, C and D are somewhat optimistic.** In 34 trades, the same minute that triggers the entry also touches the stop, and the replica does not count it. In the worst case, their PFs drop to 2.26, 1.42 and 1.54.

## Forex (USDJPY, EURUSD and GBPUSD, 2020–2026)

With commission, 0.2 pips of slippage per stop order and, after entry, the worst order of prices within each minute.

| | Market | Trades | Average per trade | PF | PF with higher costs ⁵ | Median random PF | Random runs that match it |
|---|---|---|---|---|---|---|---|
| A | USDJPY | 672 | +0.053 % | 1.37 | 1.27 | 1.05 | 0.5 % |
| B | USDJPY | 88 | +0.121 % | 1.94 | 1.74 | 1.13 | 0 % |
| C | USDJPY | 94 | +0.115 % | 1.78 | 1.78 | 1.22 | **12.5 %** |
| D | USDJPY | 164 | +0.035 % | 1.19 | 1.12 | 1.04 | **24 %** |
| E | EURUSD | 86 | +0.149 % | 2.29 | 2.07 | 0.85 | 0.5 % |
| F | EURUSD | 103 | +0.098 % | 1.81 | 1.55 | 0.85 | 0 % |
| G | EURUSD | 135 | +0.057 % | 1.41 | 1.23 | 0.86 | 0 % |
| H | GBPUSD | 108 | +0.123 % | 1.71 | 1.65 | 1.08 | 1 % |
| I | GBPUSD | 57 | +0.132 % | 2.11 | 1.92 | 1.00 | 0 % |

⁵ 0.5 pips of slippage and 0.5 pips more spread.

- **C and D cannot be told apart from chance.** Most of their trades are USDJPY longs, in years when the yen fell a lot.
- **They are the top earners of their component**, picked looking at this same period: their figures are optimistic.
- **A is somewhat optimistic.** In 10 trades, the entry minute also touches the stop and the replica does not count it. In the worst case, its PF drops to 1.28.
- **Missing data.** Between January and September 2021 the history has a fake spread, so that stretch does not count.

## Nasdaq (USTEC, October 2021 to 2026)

"With costs" assumes a spread of at least 1.5 points and 1 point of slippage on entry and exit, except at the take profit.

| | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| Trades, with costs | 855 | 848 | 509 | 1,308 | 793 | 502 |
| Average per trade, with costs | +0.020 % | +0.036 % | +0.070 % | +0.014 % | +0.022 % | +0.041 % |
| PF without extra costs | 1.60 | 1.38 | 1.49 | 1.45 | 1.29 | 1.64 |
| PF with costs | 1.29 | 1.26 | 1.39 | 1.19 | 1.17 | 1.45 |
| PF with costs until 2023 / since 2024 | 1.38 / 1.22 | 1.29 / 1.23 | 1.68 / 1.16 | 1.24 / 1.14 | 1.29 / 1.06 | 1.91 / 1.13 |
| PF with costs and the worst order of prices on entry | 0.89 | 1.24 | 1.39 | 1.15 | 1.13 | 1.40 |
| Median PF with random entries | 0.69 | 0.89 | 0.92 | 0.71 | 0.77 | 0.79 |

- **The edge is shrinking.** The six together, with costs, go from a PF of 1.41 in 2023 to 1.11 in 2024, 1.19 in 2025 and 1.17 in 2026.
- **The profit per trade is very small**, so it depends on real costs not exceeding the assumed ones.
- **A is not reliable with this data.** Its result depends on the order of prices within the minute, which M1 candles do not show: in the worst case it loses money.
- No random run matched the average of any of the six.
