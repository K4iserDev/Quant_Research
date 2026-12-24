[← Back to the README](../../README.md) · [Leer en español](../es/montecarlo.md)

# 🎲 Monte Carlo · FTMO Challenge

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../cartera_montecarlo_dark.png">
  <img src="../cartera_montecarlo_light.png" alt="Monte Carlo simulation: one-year fan chart, max drawdown distribution and FTMO pass rate by risk">
</picture>

The daily returns of the 5 own strategies are resampled in 10-day blocks (keeping losing streaks and volatility clusters) to build **10,000 possible paths** from the initial balance, with the [risk management of the portfolio](../../3_cartera/README.md#risk-management).

A backtest is always optimistic, so the simulation is repeated keeping only part of its average profit. **The base case is 50 %**, the one shown in the charts.

| Backtest profit kept | Passes both phases | Hits the total stop | Median time to pass | Passes within a year |
|---|---|---|---|---|
| 100 % | > 99.9 % | < 0.1 % | 182 days | 75 % |
| 75 % | 99.8 % | < 0.1 % | 241 days | 53 % |
| **50 % (base)** | **94.7 %** | **0.1 %** | **346 days** | **30 %** |
| 25 % | 63.4 % | 2.3 % | 466 days | 14 % |

Trading days. Each phase (+10 % and +5 %) has a maximum of 1,000 days: FTMO sets no limit, but a path that does not finish in that time counts as not passed.

In the base case, the median one-year return is **+9.5 %**, with **83 %** positive years and a median max drawdown of **−5.1 %** (−8.8 % in the worst 5 %). Raising the risk to 1.20 % per trade cuts the median to 193 days, but multiplies how often the total stop is hit (from 0.1 % to 5.6 %).

*Caveats: the simulation can only be as good as the backtest it resamples. It uses daily closes, so intraday drops that recover before the close are not seen: the real chance of hitting a stop is somewhat higher. It also ignores the 0.01 lot minimum: on a $10,000 account, when risk has been cut, some trades (mostly BTC) risk more than planned. Repeating the calculation with real lot sizes, the base case drops by less than one point and total stop hits rise from 0.1 % to 0.4 %.*

<a id="full-account"></a>

## Full account: own strategies and external components

The live account also runs the 4 external components. This table separates both parts, with the same method and from $10,000, but with real lot sizes and only since February 2021, when data for all of them is available. That is why the own-strategies row does not match the table above.

| | Profit kept | Passes both phases | Hits the total stop | Median to pass |
|---|---|---|---|---|
| **5 own strategies only** | 50 % | 92.1 % | 0.8 % | 373 days |
| | 25 % | 59.8 % | 7.2 % | 483 days |
| **Own + 4 external** | 50 % | 99.8 % | 0.2 % | 172 days |
| | 25 % | 90.5 % | 8.3 % | 294 days |

**The improvement depends on the external components having a real edge.** If they made nothing and the own strategies kept 50 %, the account would pass 74.1 % of the time and hit the total stop 24.9 %: worse than with the own strategies alone.

*Caveats: the external components were chosen looking at this same period, two of their four backtests do not use real ticks, and only closed results are counted, without floating losses. The code for this calculation is not published.*
