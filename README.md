# 📊 Trading Bots Portfolio · From idea to portfolio

*[Leer en español](README_es.md)*

[![tests](https://github.com/asier-martin/trading-bots-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/asier-martin/trading-bots-portfolio/actions/workflows/tests.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-green?style=flat)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat&logo=numpy&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-statistics-8CAAE6?style=flat&logo=scipy&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-notebooks-F37626?style=flat&logo=jupyter&logoColor=white)
![MetaTrader 5](https://img.shields.io/badge/MetaTrader_5-data_%26_execution-1E88E5?style=flat)
![Status](https://img.shields.io/badge/status-research-yellow?style=flat)

**What it is:** the project where I research trading bots, stress-test them in Python and decide which ones join my personal portfolio.

1. **[Research](#research).** I start from an idea or a bot, code its rules in Python and try variants. All of them are logged, including the ones that fail.
2. **[Validation](#validation).** I compare each strategy with random entries and with shuffled markets, with realistic costs, and check it on years that were not used to design it.
3. **[Portfolio](#portfolio).** I decide what is traded, with how much risk and what is retired, based on what it adds to the whole.
4. **[Monitoring](#monitoring).** I compare what the live account does with what the backtest said.

**Where it stands today:** 5 own strategies active in a $10,000 FTMO challenge and 3 in a futures account under evaluation. In the base case, which keeps only half of the backtest's profit, the simulation of the 5 FTMO strategies passes the challenge **94.7 %** of the time, with a median of 346 trading days.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cartera_edge_dark.png">
  <img src="docs/cartera_edge_light.png" alt="FTMO portfolio: cumulative equity and drawdown, MT5 backtest">
</picture>

*Backtest of the 5 own strategies active on FTMO, January 2020 to December 2026, with a base risk of 0.60 % per trade. [More charts and metrics](docs/en/results.md).*

```mermaid
flowchart LR
    A[1 · Research<br/>rules and variants] --> B[2 · Validation<br/>random, MCPT and unused years]
    B --> C[3 · Portfolio<br/>does it improve the whole?]
    C --> D[4 · Monitoring<br/>live vs backtest]
    B -- not convincing --> X[Discarded]
    C -- adds nothing --> Y[Retired or paused]
    D -- deviates --> C
```



<a id="research"></a>

## 1 · Research

The notebooks in [`1_investigacion/`](1_investigacion) (in Spanish) hold the variants tried for each idea: stops, targets, time windows and filters. The [test log](1_investigacion/registro_pruebas.csv) keeps count of them, because the more you try, the easier it is for one to look good by luck.

| Idea | Markets | Notebook |
|---|---|---|
| **Donchian:** follow the breakout of the last day's high or low | Gold, silver, BTC, S&P 500 and yen | [Gold](1_investigacion/investigacion_donchian_oro.ipynb) · [Other markets](1_investigacion/investigacion_mercados.ipynb) |
| **Gotobi:** on Japanese payment days, demand for dollars rises before the Tokyo fixing | USDJPY | [Gotobi](1_investigacion/investigacion_gotobi.ipynb) |
| **Range Breakout:** breakout of the early-morning range | USDJPY | [Range Breakout](1_investigacion/investigacion_range_breakout.ipynb) |
| **Overnight Bias:** where New York opens within the overnight range sets the direction | Nasdaq | [Overnight Bias](1_investigacion/investigacion_overnight_bias.ipynb) |
| **Williams:** breakout of a fraction of the previous day's range | BTC and Nasdaq | [Williams](1_investigacion/investigacion_williams.ipynb) |

<a id="validation"></a>

## 2 · Validation

Each strategy has to earn more than the same strategy with random entries or direction, and more than on fake markets built by shuffling candles (MCPT). A low p-value means the result is hard to get by luck; the reference is 0.05. The 2020–2023 period is used for design and 2024–2026 only to confirm.

| Strategy | Market | p random | p MCPT | Verdict | In the portfolio? |
|---|---|---|---|---|---|
| **Gotobi** | USDJPY | 0.003 | — | ✅ Strong and stable | Active |
| **Range Breakout** | USDJPY | 0.01 | 0.01 | ✅ Passes both controls | Active |
| **Donchian JPY** | USDJPY | 0.05 / 0.02 ¹ | 0.01 | ⚠️ Passes them, longs only just | Active |
| **Donchian BTC** | BTCUSD | 0.069 | 0.02 | ⚠️ Falls short on the random control | Active |
| **Donchian gold** | XAUUSD | 0.43 | 0.01 | ⚠️ Does not pass the random control | Paused |
| **Williams** | BTCUSD | 0.024 | 0.038 | ✅ Passes both, but does not improve the portfolio | Retired |
| **Williams** | USTEC | 0.073 | 0.115 | ❌ Passes neither | No |
| **Overnight Bias** (old version) | USTEC | 0.059 | 0.01 | ⚠️ Borderline on the random control | No, another version is traded |

¹ Longs / shorts.

### What if it is luck?

Try 200 ideas and some will look good by pure luck, just as someone who keeps tossing a coin ends up seeing a run of heads. The p-values in the table do not correct for that: they look at each test on its own.

The [test log](1_investigacion/registro_pruebas.csv) holds 202 variants. To make up for all of them at once (Bonferroni correction), a strategy would need a t-statistic of **3.66** instead of the usual 1.96. The t-statistic measures how far the result is from zero compared with its noise.

| Strategy | t in 2020–2023 | Reaches 3.66? |
|---|---|---|
| **Gotobi** | 3.74 | ✅ Yes, only just |
| **Overnight Bias** (old version) | 3.26 | ❌ No |
| **Range Breakout** | 2.47 | ❌ No |
| **Donchian gold** | 2.19 | ❌ No |
| **Williams** BTC / USTEC | 2.07 / 1.37 | ❌ No |

This is a very hard bar: it treats the 202 variants as separate ideas, when many are nearly the same. Missing it does not prove that a strategy does not work, only that this data is not enough to rule out luck. That is why the others are in the portfolio as reasonable bets, not proven edges, and why their live results matter.

Gotobi post-fixing and the three futures strategies have a backtest, but their controls and exact rules are not published here.

**More detail:** [report of each strategy](2_validacion) (in Spanish) · [full tables](docs/en/results.md) · [methodology, costs and limitations](docs/en/methodology.md)

<a id="portfolio"></a>

## 3 · Portfolio

[`3_cartera/`](3_cartera/README.md) is my personal bot portfolio. Each bot has its own card (in Spanish), with its idea, its result and the reason why it is active, paused or retired.

*Updated on 24 Dec 2026.*

| | FTMO 2-Step 10k Swing (MT5) | LucidFlex 25K (NinjaTrader 8) |
|---|---|---|
| **Stage** | Challenge, since 23 Nov 2026 | Evaluation |
| **Active** | Donchian JPY and BTC · Range Breakout JPY · Gotobi · Gotobi post-fixing | Overnight Bias · Gotobi post-fixing · Turn of the month |
| **Paused** | Donchian gold, due to account size | — |
| **Retired or discarded** | Williams BTC · Williams USTEC · ORB DAX | ER trend |

**Passing the controls is not enough, and failing one does not always rule a strategy out.** Williams BTC passes them and is out because it does not improve the whole. Donchian gold and BTC do not pass the random control: I keep them because the daily correlation between the three Donchian strategies is 0.07 at most, and together they fall less than gold or BTC alone. That is a portfolio decision, not proof that they work on their own.

**Risk on FTMO:** 0.6 % base per trade, half after losing 2 % and a quarter after losing 4 %, with own stops before FTMO's limits ([all the rules](3_cartera/README.md#risk-management)).

| Simulation from $10,000 | Profit kept | Passes both phases | Hits the total stop | Median |
|---|---|---|---|---|
| **5 own strategies only** | 50 % (base) | 94.7 % | 0.1 % | 346 days |
| | 25 % | 63.4 % | 2.3 % | 466 days |

A backtest is always optimistic, so it is repeated keeping only part of its profit: [full Monte Carlo](docs/en/montecarlo.md) · [futures account](docs/en/lucidflex.md).

<a id="monitoring"></a>

## 4 · Monitoring

The question still open is whether the live account behaves like the backtest. Account data is collected automatically, and every week it goes into a report, prepared with the help of AI, that warns if something deviates.

### Live results of the first month

*Trades closed from 23 Nov to 24 Dec 2026, from my own strategies only. This is not the result of the whole account. It will be updated every month.*

| Strategy | Trades | Result, % of the account | Live R / backtest ¹ | Percentile ² | Reading |
|---|---|---|---|---|---|
| **Range Breakout** | 26 | +1.24 % | +4.83 / +5.11 | 61 | Normal |
| **Donchian BTC** | 12 | +0.54 % | +1.44 / +1.19 | 41 | Normal |
| **Gotobi** | 6 | −0.15 % | −0.21 / +0.28 | 20 | Few trades. One entered almost 7 hours late and explains the gap |
| **Donchian JPY** | 24 | −0.94 % | −4.64 / −4.18 | 7 | Bad run, and the backtest loses too |
| **Gotobi post-fixing** | 0 | — | — | — | Has not traded: the backtest made 6 trades |
| **Donchian gold** (paused) | 8 | −2.38 % | −3.48 / −3.46 | 2 | Very bad run, with more risk than planned because of the minimum lot |
| **Williams BTC** (retired) | 16 | +0.80 % | — | — | Retired: it does not improve the portfolio |
| Others already retired ³ | 27 | −1.24 % | — | — | Out of the portfolio |
| **Total** | **119** | **−2.13 %** | | | |

¹ Sum of R over the trades found in both. 1 R is the amount risked on each trade.<br>
² Where the live month ranks among all periods of the same length in its backtest: 50 is typical and below 5 is very rare.<br>
³ Williams USTEC, ORB DAX and other tests of my own.

**What this shows:** execution is very close to the backtest, because the same trades give almost the same result. **What it does not show:** whether the strategies make money. One month is far too short to tell.

**To read it properly:**

- Until 14 Dec the strategies used other lot sizes. That changes the percentage of the account, but not the R.
- R and percentile leave out the positions that were all closed at once on 27 Nov and 24 Dec, because that exit does not belong to the strategy.
- 7 live trades are not in the backtest, and 2 backtest trades are missing live, besides the 6 of Gotobi post-fixing.

### How it is reviewed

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

## 🧠 Conclusions

1. **Diversification does the heavy lifting.** None of the three Donchian strategies is exceptional on its own; together they reach R/DD 12 with every year positive.
2. **Optimisation rarely survives validation.** Dozens of variants per strategy (TP, break-even, trailing, time windows, trend and volatility filters) were tested; almost none improved the original rules out of sample.
3. **Controls change conclusions.** Donchian gold, Williams on USTEC and Overnight Bias look good on the equity curve, but do not clearly beat their random controls.
4. **Costs decide small edges.** Williams on BTC loses about two thirds of its edge if the spread doubles.

## 🚀 Quick start

```bash
git clone https://github.com/asier-martin/trading-bots-portfolio.git
cd trading-bots-portfolio

python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate         # macOS / Linux

pip install -r requirements.txt
```

**Try it without market data:**

```bash
python demo.py
```

In under a minute it runs a bot on two years of **made-up** candles, compares it with chance and saves a chart to `demo.png`. The result says nothing about the bot: the demo market moves at random, so there is no edge to find.

**With real data.** It is not included (see [`data/README.md`](data/README.md)). Export M5 candles from MetaTrader 5 into `data/raw/`, then:

```bash
python -m core.datos                  # validates the CSVs, applies costs and writes data/*.parquet
python -m estrategias.donchian_oro    # runs a strategy and prints its summary
```

The notebooks are in `1_investigacion/` and `2_validacion/`.

**Tests.** They check stops, costs, swaps, the worst case within a candle, metrics and the Monte Carlo against cases worked out by hand. GitHub runs them on every change:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## 🗂️ Project structure

```
trading-bots-portfolio/
├── 1_investigacion/      # research: notebooks with the variants tried and registro_pruebas.csv
├── 2_validacion/         # validation: final report of each strategy and its figures
├── 3_cartera/            # my bot portfolio, one card per bot
│   ├── activas/          # active: the ones being traded
│   ├── en_pausa/         # paused
│   └── retiradas/        # retired
├── estrategias/          # the code: one file per strategy (bar-by-bar simulation)
├── core/
│   ├── datos.py          # MT5 CSV loader, data quality checks, cost model per symbol
│   ├── motor.py          # common trade format, ADX, swaps, summary metrics
│   ├── montecarlo.py     # FTMO challenge simulation
│   ├── stats.py          # random-entry control, candle permutation, MCPT, bootstrap CI
│   ├── lab.py            # test log and Bonferroni threshold
│   └── graficos.py       # standard report charts
├── herramientas/         # Dukascopy → MT5 converter, README charts and live vs backtest review
├── tests/                # cases with a known answer, run automatically on GitHub
├── revision/             # review template; live trades are git-ignored
├── data/                 # market data (git-ignored; see data/README.md)
├── docs/                 # details in Spanish (es/) and English (en/) and README charts
├── demo.py               # a bot on made-up candles, no market data needed
├── requirements.txt      # plus requirements-dev.txt for the tests
└── LICENSE
```

## 🛣️ Roadmap

- [ ] Independent holdout on Dukascopy data
- [ ] Same output format and controls for every strategy
- [ ] MT5 real-tick comparison for every strategy
- [ ] Rebuild the FTMO portfolio in Python with the same controls, except Gotobi post-fixing, whose rules are not published

## 📄 License

[MIT](LICENSE): you may use, change and share the code as long as you keep the copyright notice. It comes with no warranty, and nothing here is investment advice.

Market data is not included and belongs to its owners.

---

**Author:** Asier Martin · [GitHub](https://github.com/asier-martin) · [LinkedIn](https://www.linkedin.com/in/asier-martin01)
