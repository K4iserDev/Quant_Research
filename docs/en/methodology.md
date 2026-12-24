[← Back to the README](../../README.md) · [Leer en español](../es/metodologia.md)

# 🔬 Methodology, data and limitations

## Methodology

1. **Faithful replica** — each strategy is coded in Python following the exact rules of its MT5 EA, in a common trade format shared by all strategies.
2. **Conservative simulation** — if SL and TP are hit in the same candle, the SL counts. Stop orders fill at the worse of the level and the open.
3. **Random controls** — same exits and filters, but random entries or random direction. The strategy has to beat what luck earns, not zero.
4. **Permutation test (MCPT)** — the full strategy is re-run on fake markets built by shuffling candles (by hour of day for intraday strategies), which keeps volatility but destroys any real pattern.
5. **Bootstrap confidence interval** of the expectancy in R.
6. **Test log** — every variant is recorded in [`1_investigacion/registro_pruebas.csv`](../../1_investigacion/registro_pruebas.csv); the required t-statistic grows with the number of tests (Bonferroni).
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

## Data & cost model

|                                    |                                                                                                  |
| ---------------------------------- | ------------------------------------------------------------------------------------------------ |
| **Source**                   | MetaTrader 5 exports (broker server time, NY+7)                                                  |
| **Timeframe**                | M5 candles (M1 for the replicas of the external components)                                                                                       |
| **Markets**                  | XAUUSD, XAGUSD, USDJPY and JPY crosses, EURUSD, GBPUSD, BTCUSD, US500, USTEC, DE40, USOIL                               |
| **Development / Validation** | 2020–2023 / 2024–2026 (validation never used for tuning)                                       |
| **Costs**                    | Spread with a realistic floor (the export underestimates it) + slippage + commission, per symbol |
| **Swaps**                    | Overnight swap per night with the triple-swap day (Wednesday, Friday for crypto)                 |
| **Unit of result**           | **R** (profit ÷ initial stop distance), so markets and years are comparable               |

## Design decisions

- **Results in R, not money.** Volatility changed a lot between 2020 and 2026; R makes markets, years and strategies comparable.
- **Worst case inside the candle.** With M5 bars the order of high and low is unknown, so the simulation always assumes the unfavourable one.
- **One trade format for every strategy.** Metrics, charts, controls and the portfolio work on any strategy without extra code.
- **Hour-preserving permutations for intraday strategies.** A normal shuffle destroys the intraday volatility profile and makes the test too easy to pass.

## Known limitations

- M5 candles, not ticks: intrabar execution is approximated (the MT5 portfolio backtest uses 1-minute OHLC, not real ticks either).
- The MT5 backtest lets the balance grow from $10,000 to about $55,000, so it barely shows the lot-minimum effect that a $10,000 account does have.
- Costs are modelled from one broker's export; other brokers may differ.
- A single data source: an independent holdout (Dukascopy) is still pending.
- The MQL5 Expert Advisors are kept in a private repository.
