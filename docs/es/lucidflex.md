[← Volver al README](../../README_es.md) · [Read in English](../en/lucidflex.md)

# 🏦 Segunda cuenta · LucidFlex 25K (futuros)

Cuenta en evaluación, operada con NinjaTrader 8. Tres estrategias propias, 1 contrato por mercado (24-dic-2026).

| Estrategia | Mercado | Idea |
|---|---|---|
| **Overnight Bias** | MNQ | El punto en el que abre la sesión de Nueva York dentro del rango nocturno marca la dirección del día. Solo entra si el precio lo confirma y hay tendencia |
| **Gotobi post-fixing** | 6J | En los días gotobi, la demanda de dólares de las empresas japonesas se concentra antes del fixing de Tokio. Busca la recuperación del yen justo después |
| **Turn of the month** | MES + MYM | Los índices tienden a subir en los primeros días del mes por la entrada de dinero de fondos y planes de pensiones |

**Riesgo:** 1 contrato por mercado y todas las posiciones se cierran en el día.

**Backtest** (2020 a oct-2026, 1 contrato, con costes, datos CFD):

| | Ops | Total | PF |
|---|---|---|---|
| Overnight Bias (MNQ) | 685 | +25.544 $ | 1,51 |
| Gotobi post-fixing (6J) | 480 | +7.226 $ | 1,60 |
| Turn of the month (MES) | 246 | +7.112 $ | 1,47 |
| Turn of the month (MYM) ³ | 246 | +5.887 $ | 1,49 |

³ Aproximado con datos del S&P 500.

**Montecarlo de la evaluación** (cuenta nueva, las tres estrategias): aprueba el **61 %** de las veces si se conserva el 75 % de la ganancia media del backtest, y el **47 %** si se conserva el 50 %.

*Limitaciones: los backtests usan datos CFD, no de los futuros que se operan. Ni las reglas exactas ni el código de estas tres versiones se publican. En real hay muy pocas operaciones: aún no demuestran nada.*
