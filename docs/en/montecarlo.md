[← Back to the README](../../README.md) · [Leer en español](../es/montecarlo.md)

# 🎲 Monte Carlo · FTMO Challenge

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../cartera_montecarlo_dark.png">
  <img src="../cartera_montecarlo_light.png" alt="Monte Carlo simulation: one-year fan chart, max drawdown distribution and FTMO pass rate by risk">
</picture>

The daily returns of the 5 own strategies are resampled in 10-day blocks (keeping losing streaks and volatility clusters) to build **10,000 possible paths** from the initial balance, with the [risk management of the portfolio](../../3_cartera/README.md#risk-management).

A backtest is always optimistic, so the simulation is repeated keeping only part of its average profit. **The base case is 50 %**, the one shown in the charts. All figures are for the own strategies, not for the whole account.

| Backtest profit kept | Passes both phases | Hits the total stop | Median time to pass | Passes within a year |
|---|---|---|---|---|
| 100 % | > 99.9 % | < 0.1 % | 182 days | 75 % |
| 75 % | 99.8 % | < 0.1 % | 241 days | 53 % |
| **50 % (base)** | **94.7 %** | **0.1 %** | **346 days** | **30 %** |
| 25 % | 63.4 % | 2.3 % | 466 days | 14 % |

Trading days. Each phase (+10 % and +5 %) has a maximum of 1,000 days: FTMO sets no limit, but a path that does not finish in that time counts as not passed.

In the base case, the median one-year return is **+9.5 %**, with **83 %** positive years and a median max drawdown of **−5.1 %** (−8.8 % in the worst 5 %). Raising the risk to 1.20 % per trade cuts the median to 193 days, but multiplies how often the total stop is hit (from 0.1 % to 5.6 %).

*Caveats: the simulation can only be as good as the backtest it resamples. It uses daily closes, so intraday drops that recover before the close are not seen: the real chance of hitting a stop is somewhat higher. It also ignores the 0.01 lot minimum: on a $10,000 account, when risk has been cut, some trades (mostly BTC) risk more than planned. Repeating the calculation with real lot sizes, the base case drops by less than one point and total stop hits rise from 0.1 % to 0.4 %.*
