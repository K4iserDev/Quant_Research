[← Volver al README](../../README_es.md) · [Read in English](../en/montecarlo.md)

# 🎲 Montecarlo · FTMO Challenge

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../cartera_montecarlo_dark.png">
  <img src="../cartera_montecarlo_light.png" alt="Simulación de Montecarlo: abanico a un año, drawdown máximo y probabilidad de aprobar FTMO según el riesgo">
</picture>

La serie diaria de las 5 estrategias propias se remuestrea por bloques de 10 días (conservando las rachas perdedoras y la volatilidad agrupada) para generar **10.000 trayectorias posibles** desde el balance inicial, con la [gestión de riesgo de la cartera](../../3_cartera/README_es.md#gestion-de-riesgo).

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

## Cuenta completa: estrategias propias y componentes externos

La cuenta real también opera los 4 componentes externos. Esta tabla separa las dos partes, con el mismo método y desde 10.000 $, pero con lotes reales y solo desde febrero de 2021, cuando ya hay datos de todos. Por eso la fila de las propias no coincide con la tabla de arriba.

| | Ganancia que se conserva | Aprueba las dos fases | Toca el corte total | Mediana para aprobar |
|---|---|---|---|---|
| **Solo las 5 propias** | 50 % | 92,1 % | 0,8 % | 373 días |
| | 25 % | 59,8 % | 7,2 % | 483 días |
| **Propias + 4 externos** | 50 % | 99,8 % | 0,2 % | 172 días |
| | 25 % | 90,5 % | 8,3 % | 294 días |

**La mejora depende de que los externos tengan ventaja real.** Si no ganaran nada y las propias conservaran el 50 %, la cuenta aprobaría el 74,1 % de las veces y tocaría el corte total el 24,9 %: peor que solo con las propias.

*Limitaciones: los externos se eligieron viendo este mismo periodo, dos de sus cuatro backtests no usan ticks reales y solo se cuentan resultados cerrados, sin la pérdida flotante. El código de este cálculo no se publica.*
