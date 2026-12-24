[← Back to the README](../README.md) · [Leer en español](README_es.md)

# My bot portfolio

*Updated on 24 Dec 2026.* Each bot has a card (in Spanish) in the folder of its status. When its status changes, the card moves to another folder and the reason is written down.

## FTMO 2-Step 10k Swing (MetaTrader 5)

Challenge since 23 Nov 2026, with an own EA (v3.11).

| Bot | Market | Status | Why |
|---|---|---|---|
| [Gotobi](activas/gotobi.md) | USDJPY | 🟢 Active | Beats the random-days control and is the most stable |
| [Range Breakout](activas/range_breakout_jpy.md) | USDJPY | 🟢 Active | Passes both controls |
| [Donchian JPY](activas/donchian_jpy.md) | USDJPY | 🟢 Active | Passes the controls, longs only just |
| [Donchian BTC](activas/donchian_btc.md) | BTCUSD | 🟢 Active | Falls short on the random control; it is here for its low correlation |
| [Gotobi post-fixing](activas/gotobi_post_fixing.md) | USDJPY | 🟢 Active | It has a backtest; its controls are not published |
| [Donchian gold](en_pausa/donchian_oro.md) | XAUUSD | ⏸️ Paused | With $10,000 and gold at 2026 prices, its position size is below the 0.01 lot minimum, so it was risking more than planned. It will return with a larger account |
| Own gold breakout | XAUUSD | In reserve | Not traded |
| [Williams BTC](retiradas/williams_btc.md) | BTCUSD | 🔴 Retired on 24 Dec 2026 | Passes the controls, but does not improve the portfolio |
| Williams USTEC | USTEC | 🔴 Out | Does not pass the controls |
| ORB DAX | DE40 | 🔴 Out | Reason not recorded |

## LucidFlex 25K (NinjaTrader 8)

Futures account under evaluation. The exact rules are not published ([results and limitations](../docs/en/lucidflex.md)).

| Bot | Market | Status | Why |
|---|---|---|---|
| [Overnight Bias](activas/lucid_overnight_bias.md) | MNQ | 🟢 Active | Backtest with PF 1.51 |
| [Gotobi post-fixing](activas/lucid_gotobi_post_fixing.md) | 6J | 🟢 Active | Backtest with PF 1.60 |
| [Turn of the month](activas/lucid_turn_of_the_month.md) | MES + MYM | 🟢 Active | Backtest with PF 1.47 and 1.49 |
| ER trend | — | 🔴 Out | It lowered the simulated pass rate from 61 % to 44 % |

## External components

The FTMO account also runs 4 commercial EAs, for oil, gold, forex and Nasdaq. They are not own ideas and did not go through these controls: they were chosen looking at their backtests. The [Python replicas](../docs/en/external_components.md) help to understand them, but **the account trades the originals**.

<a id="risk-management"></a>

## 🛡️ Risk management (FTMO account)

The goal is to stay away from FTMO's limits (−5 % daily and −10 % total) even through a losing streak.

| Rule | Value |
|---|---|
| **Base risk** | 0.6 % per trade, adjusted with a different weight for each strategy |
| **Drawdown cuts** | Half the risk after losing 2 % and a quarter after losing 4 %, measured on the initial balance |
| **Max open risk** | 3.5 % across the positions of the own strategies |
| **Daily stop** | −4 %, before FTMO's limit |
| **Total stop** | −9 %, before FTMO's limit |

**External components:** the account also runs 4 commercial EAs with their own position sizing. They are not own strategies: their results are always shown separately ([full account](../docs/en/montecarlo.md#full-account)), and the drawdown cuts do not apply to them.

*The main Monte Carlo applies the drawdown cuts and the own stops, with the own strategies only.*
