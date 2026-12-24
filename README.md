
# 📊 Quant Research · Building a multi-strategy trading portfolio that survives the tests

*[Leer en español](README_es.md)*

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat&logo=numpy&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-statistics-8CAAE6?style=flat&logo=scipy&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-notebooks-F37626?style=flat&logo=jupyter&logoColor=white)
![MetaTrader 5](https://img.shields.io/badge/MetaTrader_5-data_%26_execution-1E88E5?style=flat)
![Status](https://img.shields.io/badge/status-research-yellow?style=flat)

*A research framework to replicate, stress-test and validate the strategies of a prop-firm (FTMO) portfolio in Python, before they ever touch a live account.*

Each strategy is rebuilt bar by bar from M5 data with **realistic costs and swaps**, then has to beat **random-entry controls** and **permutation tests (MCPT)** on a development period, and hold up on an **untouched validation period**. Every variant tried is logged, so the number of tests is known and the significance threshold is corrected for it.

## 📌 Portfolio status

*Updated on 24 Dec 2026.*

| | FTMO 2-Step 10k Swing (MT5) | LucidFlex 25K (NinjaTrader 8) |
|---|---|---|
| **Stage** | Challenge, since 23 Nov 2026 | Evaluation |
| **Version** | Own EA v3.11 | — |
| **Active** | Donchian JPY and BTC · Range Breakout JPY · Gotobi · Gotobi post-fixing | Overnight Bias · Gotobi post-fixing · Turn of the month |
| **Other** | 4 external components with their own position sizing | — |
| **Paused** | Donchian gold, due to account size (24 Dec 2026) ⁴ | — |
| **In reserve** | Own gold breakout (not traded) | — |
| **Out** | Williams BTC (retired on 21 Dec 2026) · Williams USTEC · ORB DAX | ER trend (it lowered the simulated pass rate from 61 % to 44 %) |

⁴ With $10,000 and gold at 2026 prices, its calculated position size is below the 0.01 lot minimum, so it was risking more than planned. It will return with a larger account; its replica stays in the repository.

There are very few live trades so far: they do not prove anything yet.

## 🛡️ Risk management (FTMO account)

The goal is to stay away from FTMO's limits (−5 % daily and −10 % total) even through a losing streak.

| Rule | Value |
|---|---|
| **Base risk** | 0.6 % per trade, adjusted with a different weight for each strategy |
| **Drawdown cuts** | Half the risk after losing 2 % and a quarter after losing 4 %, measured on the initial balance |
| **Max open risk** | 3.5 % across the positions of the own strategies |
| **Daily stop** | −4 %, before FTMO's limit |
| **Total stop** | −9 %, before FTMO's limit |

**External components:** the account also runs 4 commercial EAs with their own position sizing. They are not own strategies: their results are always shown separately ([full account](#full-account)), and the drawdown cuts do not apply to them.

*The main Monte Carlo applies the drawdown cuts and the own stops, with the own strategies only.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cartera_edge_dark.png">
  <img src="docs/cartera_edge_light.png" alt="FTMO portfolio: cumulative equity and drawdown, MT5 backtest">
</picture>

**Current portfolio:** 5 own strategies · base risk 0.60 % per trade · no compounding · MT5 backtest (1-min OHLC), January 2020 to December 2026. Donchian gold (paused) and external components not included.

<img src="docs/cartera_metricas_dark.png" alt="FTMO portfolio: monthly returns heatmap, yearly totals and metrics per strategy">

---

## 🎲 Monte Carlo · FTMO Challenge

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cartera_montecarlo_dark.png">
  <img src="docs/cartera_montecarlo_light.png" alt="Monte Carlo simulation: one-year fan chart, max drawdown distribution and FTMO pass rate by risk">
</picture>

The daily returns of the 5 own strategies are resampled in 10-day blocks (keeping losing streaks and volatility clusters) to build **10,000 possible paths** from the initial balance, with the risk management described above.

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

### Full account: own strategies and external components

The live account also runs the 4 external components. This table separates both parts, with the same method and from $10,000, but with real lot sizes and only since February 2021, when data for all of them is available. That is why the own-strategies row does not match the table above.

| | Profit kept | Passes both phases | Hits the total stop | Median to pass |
|---|---|---|---|---|
| **5 own strategies only** | 50 % | 92.1 % | 0.8 % | 373 days |
| | 25 % | 59.8 % | 7.2 % | 483 days |
| **Own + 4 external** | 50 % | 99.8 % | 0.2 % | 172 days |
| | 25 % | 90.5 % | 8.3 % | 294 days |

**The improvement depends on the external components having a real edge.** If they made nothing and the own strategies kept 50 %, the account would pass 74.1 % of the time and hit the total stop 24.9 %: worse than with the own strategies alone.

*Caveats: the external components were chosen looking at this same period, two of their four backtests do not use real ticks, and only closed results are counted, without floating losses. The code for this calculation is not published.*

---

## 📊 Data & cost model

|                                    |                                                                                                  |
| ---------------------------------- | ------------------------------------------------------------------------------------------------ |
| **Source**                   | MetaTrader 5 exports (broker server time, NY+7)                                                  |
| **Timeframe**                | M5 candles (M1 for oil)                                                                                       |
| **Markets**                  | XAUUSD, XAGUSD, USDJPY and JPY crosses, BTCUSD, US500, USTEC, DE40, USOIL                               |
| **Development / Validation** | 2020–2023 / 2024–2026 (validation never used for tuning)                                       |
| **Costs**                    | Spread with a realistic floor (the export underestimates it) + slippage + commission, per symbol |
| **Swaps**                    | Overnight swap per night with the triple-swap day (Wednesday, Friday for crypto)                 |
| **Unit of result**           | **R** (profit ÷ initial stop distance), so markets and years are comparable               |

## 🔬 Methodology

1. **Faithful replica** — each strategy is coded in Python following the exact rules of its MT5 EA, in a common trade format shared by all strategies.
2. **Conservative simulation** — if SL and TP are hit in the same candle, the SL counts. Stop orders fill at the worse of the level and the open.
3. **Random controls** — same exits and filters, but random entries or random direction. The strategy has to beat what luck earns, not zero.
4. **Permutation test (MCPT)** — the full strategy is re-run on fake markets built by shuffling candles (by hour of day for intraday strategies), which keeps volatility but destroys any real pattern.
5. **Bootstrap confidence interval** of the expectancy in R.
6. **Test log** — every variant is recorded in `informes/registro_pruebas.csv`; the required t-statistic grows with the number of tests (Bonferroni).
7. **Validation once** — the 2024–2026 period is only used to confirm, never to choose parameters.

```mermaid
flowchart LR
    A[MT5 export<br/>M5 CSV] --> B[core/datos.py<br/>validation + costs]
    B --> C[estrategias/*.py<br/>bar-by-bar replica]
    C --> D{Development 2020–23<br/>beats random control<br/>and MCPT?}
    D -- no --> X[❌ Discarded]
    D -- yes --> E[Validation 2024–26<br/>run once]
    E --> F[MT5 Strategy Tester<br/>1-min OHLC]
    F --> G[Demo account]
```

## 📈 Results

### Strategies (development period 2020–2023)

| Strategy                                            | Market | Trades | E[R]   | t    | p random | p MCPT | Verdict                                  |
| --------------------------------------------------- | ------ | ------ | ------ | ---- | -------- | ------ | ---------------------------------------- |
| **Donchian breakout** (long only, ADX filter) | XAUUSD | 310    | +0.166 | 2.19 | 0.43     | 0.01   | ⚠️ Passes MCPT, not the random control |
| **Gotobi** (Tokyo fixing days)                | USDJPY | 280    | +0.066 | 3.74 | 0.003 ¹ | —     | ✅ Strong and stable                     |
| **Range Breakout** (03:00–06:00 range, OCO, shorts at 50 %) | USDJPY | 970    | +0.109 | 2.47 | 0.01     | 0.01   | ✅ Passes both controls                  |
| **Overnight Bias ORB** (old version ²) | USTEC  | 543    | +0.206 | 3.26 | 0.059    | 0.01   | ⚠️ Borderline on random control        |

¹ Gotobi control: the same strategy on the same number of random business days.

² Not the version being traded: it has a different overnight range, entry, stop and exit. The current one is in the [LucidFlex section](#lucidflex).

### Studied and retired

| Strategy | Market | Trades | E[R] | t | p random | p MCPT | Reason |
|---|---|---|---|---|---|---|---|
| **Williams volatility breakout** | BTCUSD | 725 | +0.068 | 2.07 | 0.024 | 0.038 | Retired on 21 Dec 2026: passes both controls, but does not improve the portfolio's Monte Carlo |
| **Williams volatility breakout** | USTEC | 780 | +0.034 | 1.37 | 0.073 | 0.115 | Not in the portfolio: does not pass the controls |

### Donchian portfolio (gold + JPY + BTC, same risk per strategy)

|                     | Total R         | Max DD (R)     | R/DD           | Annual Sharpe  | Positive months | Positive years | Development R   | Validation R    |
| ------------------- | --------------- | -------------- | -------------- | -------------- | --------------- | -------------- | --------------- | --------------- |
| Donchian gold       | 89.0            | 26.7           | 3.3            | 1.14           | 52 %            | 5/7            | 26.0            | 63.0            |
| Donchian JPY        | 109.5           | 18.9           | 5.8            | 1.05           | 62 %            | 6/7            | 80.3            | 29.2            |
| Donchian BTC        | 58.6            | 30.2           | 1.9            | 0.53           | 57 %            | 6/7            | 50.3            | 8.4             |
| **Portfolio** | **257.2** | **21.3** | **12.1** | **1.44** | **65 %**  | **7/7**  | **156.6** | **100.6** |

Daily correlation between the three components is ≤ 0.07, so the portfolio drawdown (21 R) is lower than that of gold or BTC alone. Gold Donchian is paused on the live account because of the lot minimum, not because of its results.

![Donchian portfolio: equity, drawdown, R per year and daily correlation (grey = validation)](informes/cartera_donchian.png)

### Reconstructed external component: oil swing breakout

**This is not an own idea.** One of the external components of the account is a commercial oil EA. I reverse-engineered three of its strategies in Python, using only the trades of its backtest and the candles, without opening the program. It is an approximation: **the account trades the original component, not this replica**.

The logic is in [`estrategias/ruptura_giros_petroleo.py`](estrategias/ruptura_giros_petroleo.py). **The exact parameters are not published**, because they belong to a product on sale: the code ships with made-up example values, and the results in this table do not come from them.

In short, it marks the last swing high and low on multi-hour candles, places stop orders near those levels and closes before major news and the weekend.

| | A | B | C |
|---|---|---|---|
| Original entries reproduced | 111 of 111 | 86 of 90 | 51 of 52 |
| Extra entries | 0 | 23 | 2 |
| Trades (2021–2026) | 116 | 113 | 54 |
| Average per trade | +0.45 % | +0.47 % | +1.31 % |
| PF | 2.60 | 3.17 | 3.05 |
| PF with $0.12 more spread | 2.39 | 1.54 | 2.41 |
| Median PF with random entries and the same exits | 0.95 | 0.88 | 0.87 |

**Why these figures are doubtful:**
- **Probable overfitting.** The parameters come optimized over almost the whole period, and these 3 strategies were picked out of many more, so there is no clean validation. Since July 2026, already outside the optimization, B and C stay at a PF of 1.1, and A only has 8 trades.
- **The Brent test is not convincing.** Strategy A, unchanged, gets a PF of 1.31 on Brent (94 trades, t 1.0), against 2.84 on WTI over the same dates.
- **B is fragile.** With half the minimum entry distance, its PF drops to 1.21.
- **Missing costs and data.** It does not include swap, nor trades between September and mid-December 2023, because candles are missing from the history.

The entries do add value: none of 200 random runs matched the average of any of the three. Even so, because of the overfitting risk, the replica is not used on the account.

<a id="lucidflex"></a>

## 🏦 Second account · LucidFlex 25K (futures)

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

## 🧠 Conclusions

1. **Diversification does the heavy lifting.** None of the three Donchian strategies is exceptional on its own; together they reach R/DD 12 with every year positive.
2. **Optimisation rarely survives validation.** Dozens of variants per strategy (TP, break-even, trailing, time windows, trend and volatility filters) were tested; almost none improved the original rules out of sample.
3. **Controls change conclusions.** Donchian gold, Williams on USTEC and Overnight Bias look good on the equity curve, but do not clearly beat their random controls.
4. **Costs decide small edges.** Williams on BTC loses about two thirds of its edge if the spread doubles.

## 🚀 Quick start

```bash
git clone https://github.com/K4iserDev/Quant_Research.git
cd Quant_Research

python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate         # macOS / Linux

pip install -r requirements.txt
```

Market data is not included (see [`data/README.md`](data/README.md)). Export M5 candles from MetaTrader 5 into `data/raw/`, then:

```bash
python -m core.datos                  # validates the CSVs, applies costs and writes data/*.parquet
python -m estrategias.donchian_oro    # runs a strategy and prints its summary
```

Reports and research are in `notebooks/`.

## 🗂️ Project structure

```
Quant_Research/
├── core/
│   ├── datos.py          # MT5 CSV loader, data quality checks, cost model per symbol
│   ├── motor.py          # common trade format, ADX, swaps, summary metrics
│   ├── stats.py          # random-entry control, candle permutation, MCPT, bootstrap CI
│   ├── lab.py            # test log and Bonferroni threshold
│   └── graficos.py       # standard report charts
├── estrategias/          # one file per strategy (bar-by-bar simulation)
├── herramientas/         # Dukascopy → MT5 converter and README charts (equity, metrics, Monte Carlo)
│                         # and live vs backtest review
├── notebooks/
│   ├── investigacion_*.ipynb   # research: variants and controls
│   └── informe_*.ipynb         # final report of each strategy
├── informes/             # figures and test log
├── data/                 # market data (git-ignored, except the news calendar; see data/README.md)
├── revision/             # review template; live trades are git-ignored
└── requirements.txt
```

## 🧠 Design decisions

- **Results in R, not money.** Volatility changed a lot between 2020 and 2026; R makes markets, years and strategies comparable.
- **Worst case inside the candle.** With M5 bars the order of high and low is unknown, so the simulation always assumes the unfavourable one.
- **One trade format for every strategy.** Metrics, charts, controls and the portfolio work on any strategy without extra code.
- **Hour-preserving permutations for intraday strategies.** A normal shuffle destroys the intraday volatility profile and makes the test too easy to pass.

## ⚠️ Known limitations

- M5 candles, not ticks: intrabar execution is approximated (the MT5 portfolio backtest uses 1-minute OHLC, not real ticks either).
- The MT5 backtest lets the balance grow from $10,000 to about $55,000, so it barely shows the lot-minimum effect that a $10,000 account does have.
- Costs are modelled from one broker's export; other brokers may differ.
- A single data source: an independent holdout (Dukascopy) is still pending.
- The MQL5 Expert Advisors are kept in a private repository.

## 🔍 Live vs backtest review

`herramientas/revision_backtest.py` matches live trades (MT5 and NinjaTrader 8) with the backtest of each strategy and flags the ones that deviate:

- **Performance:** compares live E[R], PF, win rate and DD with 5,000 backtest samples of the same number of trades, to tell normal bad luck from a problem.
- **Frequency:** flags missing or extra trades, usually an execution failure.
- **Same period:** if the backtest covers the live dates, it compares trades and R over that stretch.

Each strategy is marked OK, VIGILAR (watch), DESVÍO (deviation) or POCAS OPS (fewer than 10 live trades).

```bash
# On the machine with MT5 open (pip install MetaTrader5)
python herramientas/exportar_mt5_real.py revision/datos/mt5_real.csv 2026-01-01
# Copy revision/config_ejemplo.json to revision/config_revision.json and fill it in
python herramientas/revision_backtest.py revision/config_revision.json
```

## 🛣️ Roadmap

- [ ] Independent holdout on Dukascopy data
- [ ] Same output format and controls for every strategy
- [ ] MT5 real-tick comparison for every strategy
- [ ] Rebuild the FTMO portfolio in Python with the same controls, except Gotobi post-fixing, whose rules are not published

---

**Author:** Asier Martin · [GitHub](https://github.com/K4iserDev) · [LinkedIn](https://www.linkedin.com/in/asier-martin01)
