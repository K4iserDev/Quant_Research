[← Volver al README](../README_es.md) · [Read in English](README.md)

# Mi cartera de robots

*Actualizado el 24-dic-2026.* Cada robot tiene una ficha en la carpeta de su estado. Cuando cambia de estado, su ficha cambia de carpeta y se anota el motivo.

Aquí solo están mis estrategias propias, y todos los resultados son de ellas, no de la cuenta entera.

## FTMO 2-Step 10k Swing (MetaTrader 5)

Challenge desde el 23-nov-2026, con un EA propio (v3.11).

| Robot | Mercado | Estado | Por qué |
|---|---|---|---|
| [Gotobi](activas/gotobi.md) | USDJPY | 🟢 Activo | Supera el control con días al azar y es la más estable |
| [Range Breakout](activas/range_breakout_jpy.md) | USDJPY | 🟢 Activo | Pasa los dos controles |
| [Donchian JPY](activas/donchian_jpy.md) | USDJPY | 🟢 Activo | Pasa los controles, las compras por muy poco |
| [Donchian BTC](activas/donchian_btc.md) | BTCUSD | 🟢 Activo | No llega en el control al azar; está por su baja correlación |
| [Gotobi post-fixing](activas/gotobi_post_fixing.md) | USDJPY | 🟢 Activo | Tiene backtest; sus controles no están publicados |
| [Donchian oro](en_pausa/donchian_oro.md) | XAUUSD | ⏸️ En pausa | Con 10.000 $ y el oro a los precios de 2026, su lote queda por debajo del mínimo de 0,01 y arriesgaba más de lo previsto. Volverá con una cuenta mayor |
| Breakout propio en oro | XAUUSD | En reserva | No se opera |
| [Williams BTC](retiradas/williams_btc.md) | BTCUSD | 🔴 Retirado el 24-dic-2026 | Pasa los controles, pero no mejora la cartera |
| Williams USTEC | USTEC | 🔴 Fuera | No pasa los controles |
| ORB DAX | DE40 | 🔴 Fuera | Motivo no registrado |

## LucidFlex 25K (NinjaTrader 8)

Cuenta de futuros en evaluación. Las reglas exactas no se publican ([resultados y limitaciones](../docs/es/lucidflex.md)).

| Robot | Mercado | Estado | Por qué |
|---|---|---|---|
| [Overnight Bias](activas/lucid_overnight_bias.md) | MNQ | 🟢 Activo | Backtest con PF 1,51 |
| [Gotobi post-fixing](activas/lucid_gotobi_post_fixing.md) | 6J | 🟢 Activo | Backtest con PF 1,60 |
| [Turn of the month](activas/lucid_turn_of_the_month.md) | MES + MYM | 🟢 Activo | Backtest con PF 1,47 y 1,49 |
| Tendencia ER | — | 🔴 Fuera | Bajaba el aprobado simulado del 61 % al 44 % |

<a id="gestion-de-riesgo"></a>

## 🛡️ Gestión de riesgo (cuenta FTMO)

El objetivo es no acercarse a los límites de FTMO (−5 % diario y −10 % total) aunque llegue una mala racha.

| Regla | Valor |
|---|---|
| **Riesgo base** | 0,6 % por operación, ajustado con un peso distinto para cada estrategia |
| **Recorte por pérdidas** | La mitad del riesgo al perder un 2 % y una cuarta parte al perder un 4 %, sobre el balance inicial |
| **Riesgo abierto máximo** | 3,5 % entre las posiciones de las estrategias propias |
| **Corte diario** | −4 %, antes del límite de FTMO |
| **Corte total** | −9 %, antes del límite de FTMO |

*El [Montecarlo](../docs/es/montecarlo.md) aplica estos recortes y cortes a las estrategias propias.*
