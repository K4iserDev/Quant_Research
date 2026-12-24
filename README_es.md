# 📊 Quant Research · Construyendo una cartera de trading multiestrategia que sobreviva a los tests

*[Read in English](README.md)*

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat&logo=numpy&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-estadística-8CAAE6?style=flat&logo=scipy&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-notebooks-F37626?style=flat&logo=jupyter&logoColor=white)
![MetaTrader 5](https://img.shields.io/badge/MetaTrader_5-datos_y_ejecución-1E88E5?style=flat)
![Status](https://img.shields.io/badge/estado-investigación-yellow?style=flat)

*Un entorno de investigación para replicar, poner a prueba y validar en Python las estrategias de una cartera para prop firm (FTMO) antes de que lleguen a una cuenta real.*

Cada estrategia se reconstruye vela a vela con datos M5, **costes y swaps realistas**, y tiene que superar **controles de entrada al azar** y **tests de permutación (MCPT)** en el periodo de desarrollo, y aguantar en un **periodo de validación que no se toca**. Cada variante probada queda registrada, así que se sabe cuántos tests se han hecho y el umbral de significación se corrige en consecuencia.

## 📌 Estado de la cartera

*Actualizado el 24-dic-2026.*

| | FTMO 2-Step 10k Swing (MT5) | LucidFlex 25K (NinjaTrader 8) |
|---|---|---|
| **Fase** | Challenge, desde el 23-nov-2026 | Evaluación |
| **Versión** | EA propio v3.11 | — |
| **Activas** | Donchian JPY y BTC · Range Breakout JPY · Gotobi · Gotobi post-fixing | Overnight Bias · Gotobi post-fixing · Turn of the month |
| **Otros** | 4 componentes externos con su propia gestión de lote | — |
| **En pausa** | Donchian oro, por tamaño de cuenta (24-dic-2026) ⁴ | — |
| **En reserva** | Breakout propio en oro (no se opera) | — |
| **Fuera** | Williams BTC (retirada el 21-dic-2026) · Williams USTEC · ORB DAX | Tendencia ER (bajaba el aprobado simulado del 61 % al 44 %) |

⁴ Con 10.000 $ y el oro a los precios de 2026, el lote que le toca es menor que el mínimo de 0,01, así que arriesgaba más de lo previsto. Volverá con una cuenta mayor; su réplica sigue en el repositorio.

En real hay muy pocas operaciones: todavía no demuestran nada.

## 🛡️ Gestión de riesgo (cuenta FTMO)

El objetivo es no acercarse a los límites de FTMO (−5 % diario y −10 % total) aunque llegue una mala racha.

| Regla | Valor |
|---|---|
| **Riesgo base** | 0,6 % por operación, ajustado con un peso distinto para cada estrategia |
| **Recorte por pérdidas** | La mitad del riesgo al perder un 2 % y una cuarta parte al perder un 4 %, sobre el balance inicial |
| **Riesgo abierto máximo** | 3,5 % entre las posiciones de las estrategias propias |
| **Corte diario** | −4 %, antes del límite de FTMO |
| **Corte total** | −9 %, antes del límite de FTMO |

**Componentes externos:** la cuenta incluye además 4 EAs comerciales con su propia gestión de lote. No son estrategias propias: sus resultados van siempre aparte ([cuenta completa](#cuenta-completa)), y los recortes por pérdidas no les afectan.

*El Montecarlo principal aplica los recortes por pérdidas y los cortes propios, solo con las estrategias propias.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cartera_edge_dark.png">
  <img src="docs/cartera_edge_light.png" alt="Cartera FTMO: equity acumulada y drawdown, backtest MT5">
</picture>

**Cartera actual:** 5 estrategias propias · riesgo base 0,60 % por operación · sin interés compuesto · backtest MT5 (OHLC 1 min), de enero de 2020 a diciembre de 2026. Sin Donchian oro (en pausa) ni los componentes externos.

<img src="docs/cartera_metricas_dark.png" alt="Cartera FTMO: rentabilidad mensual, total por año y métricas por estrategia">

---

## 🎲 Montecarlo · FTMO Challenge

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cartera_montecarlo_dark.png">
  <img src="docs/cartera_montecarlo_light.png" alt="Simulación de Montecarlo: abanico a un año, drawdown máximo y probabilidad de aprobar FTMO según el riesgo">
</picture>

La serie diaria de las 5 estrategias propias se remuestrea por bloques de 10 días (conservando las rachas perdedoras y la volatilidad agrupada) para generar **10.000 trayectorias posibles** desde el balance inicial, con la gestión de riesgo descrita arriba.

Un backtest siempre es optimista, así que la simulación se repite conservando solo una parte de su ganancia media. **El caso base es el 50 %**, el que muestran los gráficos.

| Ganancia del backtest que se conserva | Aprueba las dos fases | Toca el corte total | Mediana para aprobar | Aprueba en un año |
|---|---|---|---|---|
| 100 % | > 99,9 % | < 0,1 % | 182 días | 75 % |
| 75 % | 99,8 % | < 0,1 % | 241 días | 53 % |
| **50 % (base)** | **94,7 %** | **0,1 %** | **346 días** | **30 %** |
| 25 % | 63,4 % | 2,3 % | 466 días | 14 % |

Días de trading. Cada fase (+10 % y +5 %) tiene un máximo de 1.000 días: FTMO no pone límite, pero la trayectoria que no acaba en ese plazo cuenta como no aprobada.

En el caso base, la rentabilidad mediana a un año es del **+9,5 %**, con un **83 %** de años positivos y un drawdown máximo mediano del **−5,1 %** (−8,8 % en el 5 % peor). Subir el riesgo al 1,20 % por operación baja la mediana a 193 días, pero multiplica las veces que se toca el corte total (del 0,1 % al 5,6 %).

*Limitaciones: la simulación solo puede ser tan buena como el backtest que remuestrea. Usa cierres diarios, así que no ve las caídas intradía que se recuperan antes del cierre: la probabilidad real de tocar un corte es algo mayor. Tampoco tiene en cuenta el lote mínimo de 0,01: en una cuenta de 10.000 $, cuando el riesgo está recortado, algunas operaciones (sobre todo en BTC) arriesgan más de lo previsto. Repitiendo el cálculo con lotes reales, el caso base baja menos de un punto y el corte total sube del 0,1 % al 0,4 %.*

<a id="cuenta-completa"></a>

### Cuenta completa: estrategias propias y componentes externos

La cuenta real también opera los 4 componentes externos. Esta tabla separa las dos partes, con el mismo método y desde 10.000 $, pero con lotes reales y solo desde febrero de 2021, cuando ya hay datos de todos. Por eso la fila de las propias no coincide con la tabla de arriba.

| | Ganancia que se conserva | Aprueba las dos fases | Toca el corte total | Mediana para aprobar |
|---|---|---|---|---|
| **Solo las 5 propias** | 50 % | 92,1 % | 0,8 % | 373 días |
| | 25 % | 59,8 % | 7,2 % | 483 días |
| **Propias + 4 externos** | 50 % | 99,8 % | 0,2 % | 172 días |
| | 25 % | 90,5 % | 8,3 % | 294 días |

**La mejora depende de que los externos tengan ventaja real.** Si no ganaran nada y las propias conservaran el 50 %, la cuenta aprobaría el 74,1 % de las veces y tocaría el corte total el 24,9 %: peor que solo con las propias.

*Limitaciones: los externos se eligieron viendo este mismo periodo, dos de sus cuatro backtests no usan ticks reales y solo se cuentan resultados cerrados, sin la pérdida flotante. El código de este cálculo no se publica.*

---

## 📊 Datos y modelo de costes

| | |
|---|---|
| **Fuente** | Exportaciones de MetaTrader 5 (hora del servidor del bróker, NY+7) |
| **Timeframe** | Velas M5 (M1 en las réplicas de los componentes externos) |
| **Mercados** | XAUUSD, XAGUSD, USDJPY y cruces del yen, EURUSD, GBPUSD, BTCUSD, US500, USTEC, DE40, USOIL |
| **Desarrollo / Validación** | 2020–2023 / 2024–2026 (la validación nunca se usa para ajustar) |
| **Costes** | Spread con un mínimo realista (el export lo subestima) + slippage + comisión, por símbolo |
| **Swaps** | Swap por noche con el día de swap triple (miércoles; viernes en cripto) |
| **Unidad de resultado** | **R** (beneficio ÷ distancia al stop inicial), para comparar mercados y años |

## 🔬 Metodología

1. **Réplica fiel** — cada estrategia se programa en Python con las reglas exactas de su EA de MT5, en un formato de operaciones común a todas.
2. **Simulación conservadora** — si en la misma vela se tocan SL y TP, cuenta el SL. Las órdenes stop entran al peor precio entre el nivel y la apertura.
3. **Controles al azar** — mismas salidas y filtros, pero entradas o dirección al azar. La estrategia tiene que superar lo que gana la suerte, no el cero.
4. **Test de permutación (MCPT)** — la estrategia completa se ejecuta en mercados falsos creados barajando las velas (por hora del día en las intradía), que conservan la volatilidad pero destruyen cualquier patrón real.
5. **Intervalo de confianza por bootstrap** de la esperanza en R.
6. **Registro de pruebas** — cada variante se guarda en `informes/registro_pruebas.csv`; la t exigida crece con el número de pruebas (Bonferroni).
7. **Validación una sola vez** — el periodo 2024–2026 solo sirve para confirmar, nunca para elegir parámetros.

```mermaid
flowchart LR
    A[Export MT5<br/>CSV M5] --> B[core/datos.py<br/>validación + costes]
    B --> C[estrategias/*.py<br/>réplica vela a vela]
    C --> D{Desarrollo 2020–23<br/>¿supera el control al azar<br/>y el MCPT?}
    D -- no --> X[❌ Descartada]
    D -- sí --> E[Validación 2024–26<br/>una sola vez]
    E --> F[Strategy Tester MT5<br/>OHLC 1 min]
    F --> G[Cuenta demo]
```

## 📈 Resultados

### Estrategias (periodo de desarrollo 2020–2023)

| Estrategia | Mercado | Ops | E[R] | t | p azar | p MCPT | Veredicto |
|---|---|---|---|---|---|---|---|
| **Ruptura Donchian** (solo compras, filtro ADX) | XAUUSD | 310 | +0,166 | 2,19 | 0,43 | 0,01 | ⚠️ Pasa el MCPT, no el control al azar |
| **Gotobi** (días de fixing de Tokio) | USDJPY | 280 | +0,066 | 3,74 | 0,003 ¹ | — | ✅ Fuerte y estable |
| **Range Breakout** (rango 03:00–06:00, OCO, ventas al 50 %) | USDJPY | 970 | +0,109 | 2,47 | 0,01 | 0,01 | ✅ Pasa los dos controles |
| **Overnight Bias ORB** (versión antigua ²) | USTEC | 543 | +0,206 | 3,26 | 0,059 | 0,01 | ⚠️ En el límite del control al azar |

¹ Control de Gotobi: la misma estrategia en el mismo número de días hábiles al azar.

² No es la versión que se opera: tiene otro rango nocturno, otra entrada, otro stop y otra salida. La actual está en la [sección de LucidFlex](#lucidflex).

### Estudiadas y retiradas

| Estrategia | Mercado | Ops | E[R] | t | p azar | p MCPT | Motivo |
|---|---|---|---|---|---|---|---|
| **Williams volatility breakout** | BTCUSD | 725 | +0,068 | 2,07 | 0,024 | 0,038 | Retirada el 21-dic-2026: pasa los dos controles, pero no mejora el Montecarlo de la cartera |
| **Williams volatility breakout** | USTEC | 780 | +0,034 | 1,37 | 0,073 | 0,115 | Fuera de la cartera: no pasa los controles |

### Cartera Donchian (oro + JPY + BTC, mismo riesgo por estrategia)

| | R total | DD máx (R) | R/DD | Sharpe anual | Meses positivos | Años positivos | R desarrollo | R validación |
|---|---|---|---|---|---|---|---|---|
| Donchian oro | 89,0 | 26,7 | 3,3 | 1,14 | 52 % | 5/7 | 26,0 | 63,0 |
| Donchian JPY | 109,5 | 18,9 | 5,8 | 1,05 | 62 % | 6/7 | 80,3 | 29,2 |
| Donchian BTC | 58,6 | 30,2 | 1,9 | 0,53 | 57 % | 6/7 | 50,3 | 8,4 |
| **Cartera** | **257,2** | **21,3** | **12,1** | **1,44** | **65 %** | **7/7** | **156,6** | **100,6** |

La correlación diaria entre los tres componentes es ≤ 0,07, por eso el drawdown de la cartera (21 R) es menor que el del oro o el BTC por separado. La Donchian de oro está en pausa en la cuenta real por el lote mínimo, no por sus resultados.

![Cartera Donchian: equity, drawdown, R por año y correlación diaria (gris = validación)](informes/cartera_donchian.png)

### Componentes externos reconstruidos: ruptura de giros

**No son ideas propias.** Los 4 componentes externos de la cuenta son EAs comerciales. Con ingeniería inversa reconstruí en Python 23 de sus estrategias, a partir solo de las operaciones de sus backtests y de las velas, sin abrir los programas. Son aproximaciones: **la cuenta opera los componentes originales, no estas réplicas**.

| Mercado | Código | Estrategias | Entradas del original que reproduce |
|---|---|---|---|
| Petróleo | [`ruptura_giros_petroleo.py`](estrategias/ruptura_giros_petroleo.py) | 3 | 248 de 253 (98 %) |
| Oro | [`ruptura_giros_oro.py`](estrategias/ruptura_giros_oro.py) | 5 | 1.009 de 1.033 (98 %) |
| Divisas | [`ruptura_giros_divisas.py`](estrategias/ruptura_giros_divisas.py) | 9 | 1.472 de 1.519 (97 %) |
| Nasdaq | [`ruptura_giros_nasdaq.py`](estrategias/ruptura_giros_nasdaq.py) | 6 | 4.707 de 4.733 (99 %) |

Los cuatro comparten la idea: marcan el último máximo y mínimo de giro sin romper, ponen órdenes stop cerca de esos niveles, salen rápido si la ruptura falla y cierran antes de las noticias importantes. Esa parte común está en [`core/giros.py`](core/giros.py); cada archivo añade su forma de gestionar la posición.

**Los parámetros exactos no se publican**, porque son de productos a la venta: el código trae valores de ejemplo inventados, y los resultados de estas tablas no salen de ellos.

**Lo que hace dudar de todas estas cifras:**
- **Sobreajuste probable.** Los parámetros de petróleo, Nasdaq y parte de las divisas vienen ya optimizados sobre casi estos mismos años; en el oro no se sabe. Además, salvo en el oro, las estrategias se eligieron entre muchas más. No hay una validación limpia.
- **Reproducir el backtest no demuestra que gane.** Solo indica que la lógica está bien entendida.
- **Faltan costes.** Ninguna réplica incluye el swap.

En las pruebas al azar, las salidas y los costes son los mismos y solo cambian las entradas (200 tandas por estrategia). Por el riesgo de sobreajuste, ninguna réplica se usa en la cuenta.

#### Petróleo (USOIL, 2021–2026)

| | A | B | C |
|---|---|---|---|
| Entradas del original que reproduce | 111 de 111 | 86 de 90 | 51 de 52 |
| Entradas de más | 0 | 23 | 2 |
| Operaciones (2021–2026) | 116 | 113 | 54 |
| Media por operación | +0,45 % | +0,47 % | +1,31 % |
| PF | 2,60 | 3,17 | 3,05 |
| PF con 0,12 $ más de spread | 2,39 | 1,54 | 2,41 |
| PF mediano con entradas al azar y las mismas salidas | 0,95 | 0,88 | 0,87 |

- **Fuera de la optimización hay poco.** Desde julio de 2026, la B y la C se quedan en un PF de 1,1, y la A solo tiene 8 operaciones.
- **La prueba en Brent no convence.** La A, sin cambiar nada, da un PF de 1,31 en el Brent (94 operaciones, t 1,0), frente a 2,84 en el WTI en las mismas fechas.
- **La B es frágil.** Con la mitad de la distancia mínima de entrada, el PF baja a 1,21.
- **Faltan datos.** No hay operaciones entre septiembre y mediados de diciembre de 2023, porque al histórico le faltan velas.
- Ninguna tanda al azar igualó la media de ninguna de las tres.

#### Oro (XAUUSD, 2020–2026)

| | A | B | C | D | E |
|---|---|---|---|---|---|
| Operaciones | 198 | 130 | 198 | 386 | 906 |
| Media por operación | +0,21 % | +0,19 % | +0,05 % | +0,12 % | +0,05 % |
| PF | 2,44 | 2,54 | 1,51 | 1,67 | 1,67 |
| PF hasta 2023 / desde 2024 | 1,59 / 4,34 | 1,49 / 5,26 | 1,29 / 2,03 | 1,39 / 2,11 | 1,42 / 2,19 |
| PF con 0,50 $ más de spread | 2,06 | 1,84 | 1,28 | 1,41 | 1,34 |
| PF con 1 $ más de spread | 1,59 | 1,57 | 0,96 | 1,34 | 1,12 |
| PF mediano con entradas al azar | 1,18 | 1,06 | 1,04 | 1,12 | 0,87 |

- **Depende mucho de la subida del oro desde 2024.** Hasta 2023 el PF es bastante menor, y en 2021 las cinco juntas pierden (PF 0,79).
- **La C es la más floja:** con 1 $ más de spread deja de ganar.
- **La D y la E tienen menos respaldo.** El backtest original no las operó hasta octubre de 2023; lo anterior solo sale de la réplica.
- Ninguna tanda al azar igualó la media de ninguna de las cinco. No incluye comisión.

#### Divisas (USDJPY, EURUSD y GBPUSD, 2020–2026)

Con comisión, 0,2 pips de deslizamiento por orden stop y el peor orden de precios dentro de cada minuto.

| | Mercado | Ops | Media por operación | PF | PF con más costes ⁵ | PF mediano al azar | Tandas al azar que la igualan |
|---|---|---|---|---|---|---|---|
| A | USDJPY | 672 | +0,053 % | 1,37 | 1,27 | 1,05 | 0,5 % |
| B | USDJPY | 88 | +0,121 % | 1,94 | 1,74 | 1,13 | 0 % |
| C | USDJPY | 94 | +0,115 % | 1,78 | 1,78 | 1,22 | **12,5 %** |
| D | USDJPY | 164 | +0,035 % | 1,19 | 1,12 | 1,04 | **24 %** |
| E | EURUSD | 86 | +0,149 % | 2,29 | 2,07 | 0,85 | 0,5 % |
| F | EURUSD | 103 | +0,098 % | 1,81 | 1,55 | 0,85 | 0 % |
| G | EURUSD | 135 | +0,057 % | 1,41 | 1,23 | 0,86 | 0 % |
| H | GBPUSD | 108 | +0,123 % | 1,71 | 1,65 | 1,08 | 1 % |
| I | GBPUSD | 57 | +0,132 % | 2,11 | 1,92 | 1,00 | 0 % |

⁵ 0,5 pips de deslizamiento y 0,5 pips más de spread.

- **La C y la D no se distinguen del azar.** La mayoría de sus operaciones son compras de USDJPY, en unos años en los que el yen cayó mucho.
- **Son las que más ganan de su componente**, elegidas viendo este mismo periodo: sus cifras son optimistas.
- **Faltan datos.** Entre enero y septiembre de 2021 el histórico trae un spread falso, así que ese tramo no cuenta.

#### Nasdaq (USTEC, de octubre de 2021 a 2026)

"Con costes" supone un spread de al menos 1,5 puntos y 1 punto de deslizamiento al entrar y al salir, salvo en el take profit.

| | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| Operaciones, con costes | 855 | 848 | 509 | 1.308 | 793 | 502 |
| Media por operación, con costes | +0,020 % | +0,036 % | +0,070 % | +0,014 % | +0,022 % | +0,041 % |
| PF sin costes extra | 1,60 | 1,38 | 1,49 | 1,45 | 1,29 | 1,64 |
| PF con costes | 1,29 | 1,26 | 1,39 | 1,19 | 1,17 | 1,45 |
| PF con costes hasta 2023 / desde 2024 | 1,38 / 1,22 | 1,29 / 1,23 | 1,68 / 1,16 | 1,24 / 1,14 | 1,29 / 1,06 | 1,91 / 1,13 |
| PF con costes y el peor orden de precios al entrar | 0,89 | 1,24 | 1,39 | 1,15 | 1,13 | 1,40 |
| PF mediano con entradas al azar | 0,69 | 0,89 | 0,92 | 0,71 | 0,77 | 0,79 |

- **La ventaja encoge.** Las seis juntas, con costes, pasan de un PF de 1,41 en 2023 a 1,11 en 2024, 1,19 en 2025 y 1,17 en 2026.
- **La ganancia por operación es muy pequeña**, así que depende de que los costes reales no superen los supuestos.
- **La A no es fiable con estos datos.** Su resultado depende del orden de los precios dentro del minuto, que las velas M1 no muestran: en el peor caso pierde.
- Ninguna tanda al azar igualó la media de ninguna de las seis.

<a id="lucidflex"></a>

## 🏦 Segunda cuenta · LucidFlex 25K (futuros)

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

## 🧠 Conclusiones

1. **La diversificación hace el trabajo.** Ninguna de las tres Donchian es excepcional por sí sola; juntas llegan a R/DD 12 con todos los años en positivo.
2. **La optimización casi nunca sobrevive a la validación.** Se han probado decenas de variantes por estrategia (TP, break-even, trailing, franjas horarias, filtros de tendencia y volatilidad); casi ninguna mejora las reglas originales fuera de muestra.
3. **Los controles cambian las conclusiones.** Donchian oro, Williams en USTEC y Overnight Bias tienen buena curva de equity, pero no superan con claridad sus controles al azar.
4. **Los costes deciden en las ventajas pequeñas.** Williams en BTC pierde unos dos tercios de su ventaja si el spread se duplica.

## 🚀 Inicio rápido

```bash
git clone https://github.com/K4iserDev/Quant_Research.git
cd Quant_Research

python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate         # macOS / Linux

pip install -r requirements.txt
```

Los datos de mercado no se incluyen (ver [`data/README.md`](data/README.md)). Exporta velas M5 desde MetaTrader 5 a `data/raw/` y después:

```bash
python -m core.datos                  # valida los CSV, aplica costes y genera data/*.parquet
python -m estrategias.donchian_oro    # ejecuta una estrategia e imprime su resumen
```

Los informes y la investigación están en `notebooks/`.

## 🗂️ Estructura del proyecto

```
Quant_Research/
├── core/
│   ├── datos.py          # carga de CSV de MT5, control de calidad y modelo de costes por símbolo
│   ├── motor.py          # formato común de operaciones, ADX, swaps y métricas
│   ├── giros.py          # piezas comunes de las réplicas de ruptura de giros
│   ├── stats.py          # control al azar, permutación de velas, MCPT e IC por bootstrap
│   ├── lab.py            # registro de pruebas y umbral de Bonferroni
│   └── graficos.py       # gráficos estándar de los informes
├── estrategias/          # un fichero por estrategia (simulación vela a vela)
├── herramientas/         # conversor Dukascopy → MT5 y gráficos del README (equity, métricas, Montecarlo)
│                         # y revisión real frente a backtest
├── notebooks/
│   ├── investigacion_*.ipynb   # investigación: variantes y controles
│   └── informe_*.ipynb         # informe final de cada estrategia
├── informes/             # gráficos y registro de pruebas
├── data/                 # datos de mercado (ignorados por git, salvo el calendario de noticias; ver data/README.md)
├── revision/             # plantilla de la revisión; las operaciones reales están ignoradas por git
└── requirements.txt
```

## 🧠 Decisiones de diseño

- **Resultados en R, no en dinero.** La volatilidad ha cambiado mucho entre 2020 y 2026; la R permite comparar mercados, años y estrategias.
- **Peor caso dentro de la vela.** Con velas M5 no se sabe qué se tocó antes, el máximo o el mínimo, así que la simulación asume siempre lo desfavorable.
- **Un único formato de operaciones.** Las métricas, gráficos, controles y la cartera funcionan con cualquier estrategia sin código extra.
- **Permutaciones por hora en las estrategias intradía.** Un barajado normal destruye el perfil de volatilidad del día y hace el test demasiado fácil de pasar.

## ⚠️ Limitaciones conocidas

- Velas M5, no ticks: la ejecución dentro de la vela es aproximada (el backtest de la cartera en MT5 usa OHLC de 1 minuto, tampoco ticks reales).
- El backtest de MT5 deja crecer el balance de 10.000 $ a unos 55.000 $, así que apenas muestra el efecto del lote mínimo que sí tiene una cuenta de 10.000 $.
- Los costes se modelan a partir del export de un solo bróker; otros brókers pueden diferir.
- Una única fuente de datos: falta un holdout independiente (Dukascopy).
- Los Expert Advisors de MQL5 están en un repositorio privado.

## 🔍 Revisión real frente a backtest

`herramientas/revision_backtest.py` cruza las operaciones reales (MT5 y NinjaTrader 8) con el backtest de cada estrategia y avisa de las que se desvían:

- **Rendimiento:** compara E[R], PF, winrate y DD reales con 5.000 muestras del backtest con el mismo número de operaciones, para separar la mala suerte normal de un problema.
- **Frecuencia:** avisa si faltan o sobran operaciones, que suele ser un fallo de ejecución.
- **Mismo periodo:** si el backtest cubre las fechas reales, compara operaciones y R de ese tramo.

Cada estrategia queda como OK, VIGILAR, DESVÍO o POCAS OPS (menos de 10 operaciones reales).

```bash
# En el equipo con MT5 abierto (pip install MetaTrader5)
python herramientas/exportar_mt5_real.py revision/datos/mt5_real.csv 2026-01-01
# Copia revision/config_ejemplo.json como revision/config_revision.json y rellénalo
python herramientas/revision_backtest.py revision/config_revision.json
```

## 🛣️ Hoja de ruta

- [ ] Holdout independiente con datos de Dukascopy
- [ ] Mismo formato de salida y controles en todas las estrategias
- [ ] Comparación con MT5 y ticks reales para todas las estrategias
- [ ] Reconstruir en Python la cartera FTMO con los mismos controles, salvo Gotobi post-fixing, cuyas reglas no se publican

---

**Autor:** Asier Martin · [GitHub](https://github.com/K4iserDev) · [LinkedIn](https://www.linkedin.com/in/asier-martin01)
