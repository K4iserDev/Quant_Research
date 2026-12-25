[← Back to the README](../../README.md) · [Leer en español](../es/resultados.md)

# 📈 Results

## FTMO portfolio curve and metrics

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../cartera_edge_dark.png">
  <img src="../cartera_edge_light.png" alt="FTMO portfolio: cumulative equity and drawdown, MT5 backtest">
</picture>

**Current portfolio:** 5 own strategies · base risk 0.60 % per trade · no compounding · MT5 backtest (1-min OHLC), January 2020 to December 2026. Donchian gold (paused) not included. Results are for the own strategies, not for the whole account.

<img src="../cartera_metricas_dark.png" alt="FTMO portfolio: monthly returns heatmap, yearly totals and metrics per strategy">

## Strategies (development period 2020–2023)

| Strategy                                            | Market | Trades | E[R]   | t    | p random | p MCPT | Verdict                                  |
| --------------------------------------------------- | ------ | ------ | ------ | ---- | -------- | ------ | ---------------------------------------- |
| **Donchian breakout** (long only, ADX filter) | XAUUSD | 310    | +0.166 | 2.19 | 0.43     | 0.01   | ⚠️ Passes MCPT, not the random control |
| **Gotobi** (Tokyo fixing days)                | USDJPY | 280    | +0.066 | 3.74 | 0.003 ¹ | —     | ✅ Strong and stable                     |
| **Range Breakout** (03:00–06:00 range, OCO, shorts at 50 %) | USDJPY | 970    | +0.109 | 2.47 | 0.01     | 0.01   | ✅ Passes both controls                  |
| **Overnight Bias ORB** (old version ²) | USTEC  | 543    | +0.206 | 3.26 | 0.059    | 0.01   | ⚠️ Borderline on random control        |

¹ Gotobi control: the same strategy on the same number of random business days.

² Not the version being traded: it has a different overnight range, entry, stop and exit. The current one is in the [LucidFlex section](lucidflex.md).

## Studied and retired

| Strategy | Market | Trades | E[R] | t | p random | p MCPT | Reason |
|---|---|---|---|---|---|---|---|
| **Williams volatility breakout** | BTCUSD | 725 | +0.068 | 2.07 | 0.024 | 0.038 | Retired on 24 Dec 2026: passes both controls, but does not improve the portfolio's Monte Carlo |
| **Williams volatility breakout** | USTEC | 780 | +0.034 | 1.37 | 0.073 | 0.115 | Not in the portfolio: does not pass the controls |

## Donchian portfolio (gold + JPY + BTC, same risk per strategy)

|                     | Total R         | Max DD (R)     | R/DD           | Annual Sharpe  | Positive months | Positive years | Development R   | Validation R    |
| ------------------- | --------------- | -------------- | -------------- | -------------- | --------------- | -------------- | --------------- | --------------- |
| Donchian gold       | 89.0            | 26.7           | 3.3            | 1.14           | 52 %            | 5/7            | 26.0            | 63.0            |
| Donchian JPY        | 109.5           | 18.9           | 5.8            | 1.05           | 62 %            | 6/7            | 80.3            | 29.2            |
| Donchian BTC        | 58.6            | 30.2           | 1.9            | 0.53           | 57 %            | 6/7            | 50.3            | 8.4             |
| **Portfolio** | **257.2** | **21.3** | **12.1** | **1.44** | **65 %**  | **7/7**  | **156.6** | **100.6** |

Daily correlation between the three components is ≤ 0.07, so the portfolio drawdown (21 R) is lower than that of gold or BTC alone. Gold Donchian is paused on the live account because of the lot minimum, not because of its results.

![Donchian portfolio: equity, drawdown, R per year and daily correlation (grey = validation)](../../2_validacion/figuras/cartera_donchian.png)
