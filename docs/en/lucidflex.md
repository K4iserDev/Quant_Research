[← Back to the README](../../README.md) · [Leer en español](../es/lucidflex.md)

# 🏦 Second account · LucidFlex 25K (futures)

Account under evaluation, traded with NinjaTrader 8. Three own strategies, 1 contract per market (24 Dec 2026).

| Strategy | Market | Idea |
|---|---|---|
| **Overnight Bias** | MNQ | Where the New York session opens within the overnight range sets the direction for the day. It only enters if price confirms it and there is a trend |
| **Gotobi post-fixing** | 6J | On gotobi days, dollar demand from Japanese companies is concentrated before the Tokyo fixing. It looks for the yen to recover right after |
| **Turn of the month** | MES + MYM | Indices tend to rise in the first days of the month as money flows in from funds and pension plans |

**Risk:** 1 contract per market, and every position is closed within the day.

**Backtest** (2020 to Oct 2026, 1 contract, costs included, CFD data):

| | Trades | Total | PF |
|---|---|---|---|
| Overnight Bias (MNQ) | 685 | +$25,544 | 1.51 |
| Gotobi post-fixing (6J) | 480 | +$7,226 | 1.60 |
| Turn of the month (MES) | 246 | +$7,112 | 1.47 |
| Turn of the month (MYM) ³ | 246 | +$5,887 | 1.49 |

³ Approximated with S&P 500 data.

**Evaluation Monte Carlo** (new account, all three strategies): it passes **61 %** of the time if 75 % of the backtest's average profit is kept, and **47 %** if 50 % is kept.

*Caveats: the backtests use CFD data, not the futures actually traded. Neither the exact rules nor the code of these three versions are published. There are very few live trades so far: they do not prove anything yet.*
