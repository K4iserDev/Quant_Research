[← Volver al README](../../README_es.md) · [Read in English](../en/results.md)

# 📈 Resultados

## Curva y métricas de la cartera FTMO

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../cartera_edge_dark.png">
  <img src="../cartera_edge_light.png" alt="Cartera FTMO: equity acumulada y drawdown, backtest MT5">
</picture>

**Cartera actual:** 5 estrategias propias · riesgo base 0,60 % por operación · sin interés compuesto · backtest MT5 (OHLC 1 min), de enero de 2020 a diciembre de 2026. Sin Donchian oro (en pausa). Los resultados son de las estrategias propias, no de la cuenta entera.

<img src="../cartera_metricas_dark.png" alt="Cartera FTMO: rentabilidad mensual, total por año y métricas por estrategia">

## Estrategias (periodo de desarrollo 2020–2023)

| Estrategia | Mercado | Ops | E[R] | t | p azar | p MCPT | Veredicto |
|---|---|---|---|---|---|---|---|
| **Ruptura Donchian** (solo compras, filtro ADX) | XAUUSD | 310 | +0,166 | 2,19 | 0,43 | 0,01 | ⚠️ Pasa el MCPT, no el control al azar |
| **Gotobi** (días de fixing de Tokio) | USDJPY | 280 | +0,066 | 3,74 | 0,003 ¹ | — | ✅ Fuerte y estable |
| **Range Breakout** (rango 03:00–06:00, OCO, ventas al 50 %) | USDJPY | 970 | +0,109 | 2,47 | 0,01 | 0,01 | ✅ Pasa los dos controles |
| **Overnight Bias ORB** (versión antigua ²) | USTEC | 543 | +0,206 | 3,26 | 0,059 | 0,01 | ⚠️ En el límite del control al azar |

¹ Control de Gotobi: la misma estrategia en el mismo número de días hábiles al azar.

² No es la versión que se opera: tiene otro rango nocturno, otra entrada, otro stop y otra salida. La actual está en la [sección de LucidFlex](lucidflex.md).

## Estudiadas y retiradas

| Estrategia | Mercado | Ops | E[R] | t | p azar | p MCPT | Motivo |
|---|---|---|---|---|---|---|---|
| **Williams volatility breakout** | BTCUSD | 725 | +0,068 | 2,07 | 0,024 | 0,038 | Retirada el 24-dic-2026: pasa los dos controles, pero no mejora el Montecarlo de la cartera |
| **Williams volatility breakout** | USTEC | 780 | +0,034 | 1,37 | 0,073 | 0,115 | Fuera de la cartera: no pasa los controles |

## Cartera Donchian (oro + JPY + BTC, mismo riesgo por estrategia)

| | R total | DD máx (R) | R/DD | Sharpe anual | Meses positivos | Años positivos | R desarrollo | R validación |
|---|---|---|---|---|---|---|---|---|
| Donchian oro | 89,0 | 26,7 | 3,3 | 1,14 | 52 % | 5/7 | 26,0 | 63,0 |
| Donchian JPY | 109,5 | 18,9 | 5,8 | 1,05 | 62 % | 6/7 | 80,3 | 29,2 |
| Donchian BTC | 58,6 | 30,2 | 1,9 | 0,53 | 57 % | 6/7 | 50,3 | 8,4 |
| **Cartera** | **257,2** | **21,3** | **12,1** | **1,44** | **65 %** | **7/7** | **156,6** | **100,6** |

La correlación diaria entre los tres componentes es ≤ 0,07, por eso el drawdown de la cartera (21 R) es menor que el del oro o el BTC por separado. La Donchian de oro está en pausa en la cuenta real por el lote mínimo, no por sus resultados.

![Cartera Donchian: equity, drawdown, R por año y correlación diaria (gris = validación)](../../2_validacion/figuras/cartera_donchian.png)
