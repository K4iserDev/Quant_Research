# 📊 Trading Bots Portfolio · De la idea a la cartera

*[Read in English](README.md)*

[![tests](https://github.com/asier-martin/trading-bots-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/asier-martin/trading-bots-portfolio/actions/workflows/tests.yml)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green?style=flat)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat&logo=numpy&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-estadística-8CAAE6?style=flat&logo=scipy&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-notebooks-F37626?style=flat&logo=jupyter&logoColor=white)
![MetaTrader 5](https://img.shields.io/badge/MetaTrader_5-datos_y_ejecución-1E88E5?style=flat)
![Status](https://img.shields.io/badge/estado-investigación-yellow?style=flat)

**Qué es:** el proyecto con el que investigo robots de trading, los pongo a prueba en Python y decido cuáles entran en mi cartera personal.

1. **[Investigación](#investigacion).** Parto de una idea o de un robot, programo sus reglas en Python y pruebo variantes. Todas quedan registradas, también las que fallan.
2. **[Validación](#validacion).** Comparo cada estrategia con entradas al azar y con mercados barajados, con costes realistas, y la compruebo en unos años que no se usaron para diseñarla.
3. **[Cartera](#cartera).** Decido qué se opera, con cuánto riesgo y qué se retira, según lo que aporta al conjunto.
4. **[Seguimiento](#seguimiento).** Comparo lo que hace la cuenta real con lo que decía el backtest.

**Dónde está hoy:** 5 estrategias propias activas en un challenge de FTMO de 10.000 $ y 3 en una cuenta de futuros en evaluación. En el caso base, que solo conserva la mitad de la ganancia del backtest, la simulación de las 5 de FTMO aprueba el challenge el **94,7 %** de las veces, con una mediana de 346 días de trading.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cartera_edge_dark.png">
  <img src="docs/cartera_edge_light.png" alt="Cartera FTMO: equity acumulada y drawdown, backtest MT5">
</picture>

*Backtest de las 5 estrategias propias activas en FTMO, de enero de 2020 a diciembre de 2026, con un riesgo base del 0,60 % por operación. [Más gráficos y métricas](docs/es/resultados.md).*

```mermaid
flowchart LR
    A[1 · Investigación<br/>reglas y variantes] --> B[2 · Validación<br/>azar, MCPT y años sin usar]
    B --> C[3 · Cartera<br/>¿mejora el conjunto?]
    C --> D[4 · Seguimiento<br/>real frente a backtest]
    B -- no convence --> X[Descartada]
    C -- no aporta --> Y[Retirada o en pausa]
    D -- se desvía --> C
```



<a id="investigacion"></a>

## 1 · Investigación

Los cuadernos de [`1_investigacion/`](1_investigacion) recogen las variantes probadas de cada idea: stops, objetivos, horarios y filtros. El [registro de pruebas](1_investigacion/registro_pruebas.csv) guarda cuántas se han hecho, porque cuantas más se prueban, más fácil es que una parezca buena por suerte.

| Idea | Mercados | Cuaderno |
|---|---|---|
| **Donchian:** seguir la ruptura del máximo o mínimo del último día | Oro, plata, BTC, S&P 500 y yen | [Oro](1_investigacion/investigacion_donchian_oro.ipynb) · [Otros mercados](1_investigacion/investigacion_mercados.ipynb) |
| **Gotobi:** los días de pago en Japón sube la demanda de dólares antes del fixing de Tokio | USDJPY | [Gotobi](1_investigacion/investigacion_gotobi.ipynb) |
| **Range Breakout:** ruptura del rango de la madrugada | USDJPY | [Range Breakout](1_investigacion/investigacion_range_breakout.ipynb) |
| **Overnight Bias:** la apertura de Nueva York dentro del rango nocturno marca la dirección | Nasdaq | [Overnight Bias](1_investigacion/investigacion_overnight_bias.ipynb) |
| **Williams:** ruptura de una parte del rango del día anterior | BTC y Nasdaq | [Williams](1_investigacion/investigacion_williams.ipynb) |

<a id="validacion"></a>

## 2 · Validación

Cada estrategia tiene que ganar más que la misma estrategia con entradas o dirección al azar, y más que en mercados falsos creados barajando las velas (MCPT). Un valor de p bajo indica que el resultado es difícil de conseguir por suerte; la referencia es 0,05. El periodo 2020–2023 sirve para diseñar y 2024–2026 solo para confirmar.

| Estrategia | Mercado | p azar | p MCPT | Veredicto | ¿En la cartera? |
|---|---|---|---|---|---|
| **Gotobi** | USDJPY | 0,003 | — | ✅ Fuerte y estable | Activa |
| **Range Breakout** | USDJPY | 0,01 | 0,01 | ✅ Pasa los dos controles | Activa |
| **Donchian JPY** | USDJPY | 0,05 / 0,02 ¹ | 0,01 | ⚠️ Los pasa, las compras por muy poco | Activa |
| **Donchian BTC** | BTCUSD | 0,069 | 0,02 | ⚠️ No llega en el control al azar | Activa |
| **Donchian oro** | XAUUSD | 0,43 | 0,01 | ⚠️ No pasa el control al azar | En pausa |
| **Williams** | BTCUSD | 0,024 | 0,038 | ✅ Pasa los dos, pero no mejora la cartera | Retirada |
| **Williams** | USTEC | 0,073 | 0,115 | ❌ No pasa ninguno | No |
| **Overnight Bias** (versión antigua) | USTEC | 0,059 | 0,01 | ⚠️ En el límite del control al azar | No, se opera otra versión |

¹ Compras / ventas.

Gotobi post-fixing y las tres estrategias de futuros tienen backtest, pero sus controles y sus reglas exactas no están publicados aquí.

### ¿Y si es suerte?

Quien prueba 200 ideas encuentra alguna buena por pura suerte, igual que quien tira muchas veces una moneda acaba viendo una racha de caras. Los p de la tabla no lo corrigen: miran cada prueba por separado.

El [registro](1_investigacion/registro_pruebas.csv) guarda 202 variantes. Para compensar todas a la vez (corrección de Bonferroni), una estrategia necesitaría una t de **3,66**, en lugar de la habitual de 1,96. La t mide cuánto se aleja el resultado de cero en comparación con su ruido.

| Estrategia | t en 2020–2023 | ¿Llega a 3,66? |
|---|---|---|
| **Gotobi** | 3,74 | ✅ Sí, por poco |
| **Overnight Bias** (versión antigua) | 3,26 | ❌ No |
| **Range Breakout** | 2,47 | ❌ No |
| **Donchian oro** | 2,19 | ❌ No |
| **Williams** BTC / USTEC | 2,07 / 1,37 | ❌ No |

Es un listón muy duro: trata las 202 variantes como ideas distintas, cuando muchas son casi iguales. No llegar no demuestra que una estrategia no funcione, sino que estos datos no bastan para descartar la suerte. Por eso las demás están en la cartera como apuestas razonables, no como ventajas demostradas, y por eso importa lo que hagan en real.

**Más detalle:** [informe de cada estrategia](2_validacion) · [tablas completas](docs/es/resultados.md) · [metodología, costes y limitaciones](docs/es/metodologia.md)

<a id="cartera"></a>

## 3 · Cartera

[`3_cartera/`](3_cartera/README_es.md) es mi cartera personal de robots. Cada uno tiene su ficha, con su idea, su resultado y el motivo por el que está activo, en pausa o retirado.

*Actualizado el 24-dic-2026.*

| | FTMO 2-Step 10k Swing (MT5) | LucidFlex 25K (NinjaTrader 8) |
|---|---|---|
| **Fase** | Challenge, desde el 23-nov-2026 | Evaluación |
| **Activas** | Donchian JPY y BTC · Range Breakout JPY · Gotobi · Gotobi post-fixing | Overnight Bias · Gotobi post-fixing · Turn of the month |
| **En pausa** | Donchian oro, por tamaño de cuenta | — |
| **Retiradas o descartadas** | Williams BTC · Williams USTEC · ORB DAX | Tendencia ER |

**Pasar los controles no basta, y fallar uno no siempre descarta.** Williams BTC los pasa y está fuera porque no mejora el conjunto. Las Donchian de oro y BTC no pasan el control al azar: las mantengo porque la correlación diaria entre las tres Donchian es de 0,07 como mucho y juntas caen menos que el oro o el BTC por separado. Es una decisión de cartera, no una prueba de que funcionen solas.

**Riesgo en FTMO:** 0,6 % base por operación, la mitad al perder un 2 % y una cuarta parte al perder un 4 %, con cortes propios antes de los límites de FTMO ([todas las reglas](3_cartera/README_es.md#gestion-de-riesgo)).

| Simulación desde 10.000 $ | Ganancia que se conserva | Aprueba las dos fases | Toca el corte total | Mediana |
|---|---|---|---|---|
| **Solo las 5 propias** | 50 % (base) | 94,7 % | 0,1 % | 346 días |
| | 25 % | 63,4 % | 2,3 % | 466 días |

Un backtest siempre es optimista, así que se repite conservando solo una parte de su ganancia: [Montecarlo completo](docs/es/montecarlo.md) · [cuenta de futuros](docs/es/lucidflex.md).

<a id="seguimiento"></a>

## 4 · Seguimiento

La pregunta que falta por responder es si la cuenta real se parece al backtest. Los datos de la cuenta se recogen de forma automática y cada semana se preparan en un informe, con ayuda de IA, que avisa si algo se desvía.
### Resultados reales del primer mes

*Operaciones cerradas del 23-nov al 24-dic-2026, solo de mis estrategias propias. No es el resultado de la cuenta entera. Se actualizará cada mes.*

| Estrategia | Operaciones | Resultado, % de la cuenta | R real / backtest ¹ | Percentil ² | Lectura |
|---|---|---|---|---|---|
| **Range Breakout** | 26 | +1,24 % | +4,83 / +5,11 | 61 | Normal |
| **Donchian BTC** | 12 | +0,54 % | +1,44 / +1,19 | 41 | Normal |
| **Gotobi** | 6 | −0,15 % | −0,21 / +0,28 | 20 | Pocas operaciones. Una entró casi 7 horas tarde y explica la diferencia |
| **Donchian JPY** | 24 | −0,94 % | −4,64 / −4,18 | 7 | Racha mala, y el backtest también pierde |
| **Gotobi post-fixing** | 0 | — | — | — | No ha operado: el backtest hizo 6 operaciones |
| **Donchian oro** (en pausa) | 8 | −2,38 % | −3,48 / −3,46 | 2 | Racha muy mala, con más riesgo del previsto por el lote mínimo |
| **Williams BTC** (retirada) | 16 | +0,80 % | — | — | Retirada: no mejora la cartera |
| Otras ya retiradas ³ | 27 | −1,24 % | — | — | Fuera de la cartera |
| **Total** | **119** | **−2,13 %** | | | |

¹ Suma de R en las operaciones que están en los dos sitios. 1 R es lo que se arriesga en cada una.<br>
² Lugar que ocupa el mes real entre todos los periodos igual de largos de su backtest: 50 es lo típico y menos de 5, muy raro.<br>
³ Williams USTEC, ORB DAX y otras pruebas propias.

**Qué se puede concluir:** la ejecución se parece mucho al backtest, porque las mismas operaciones dan casi el mismo resultado. **Qué no:** si las estrategias ganan dinero. Un mes es muy poco para saberlo.

**Para leerla bien:**

- Hasta el 14-dic las estrategias llevaban otros lotes. Eso cambia el porcentaje de la cuenta, pero no los R.
- Los R y el percentil no cuentan las posiciones que se cerraron todas a la vez el 27-nov y el 24-dic, porque esa salida no es de la estrategia.
- 7 operaciones reales no están en el backtest, y a las reales les faltan 2 del backtest, además de las 6 de Gotobi post-fixing.

### Cómo se revisa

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

## 🧠 Conclusiones

1. **La diversificación hace el trabajo.** Ninguna de las tres Donchian es excepcional por sí sola; juntas llegan a R/DD 12 con todos los años en positivo.
2. **La optimización casi nunca sobrevive a la validación.** Se han probado decenas de variantes por estrategia (TP, break-even, trailing, franjas horarias, filtros de tendencia y volatilidad); casi ninguna mejora las reglas originales fuera de muestra.
3. **Los controles cambian las conclusiones.** Donchian oro, Williams en USTEC y Overnight Bias tienen buena curva de equity, pero no superan con claridad sus controles al azar.
4. **Los costes deciden en las ventajas pequeñas.** Williams en BTC pierde unos dos tercios de su ventaja si el spread se duplica.

## 🚀 Inicio rápido

```bash
git clone https://github.com/asier-martin/trading-bots-portfolio.git
cd trading-bots-portfolio

python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate         # macOS / Linux

pip install -r requirements.txt
```

**Pruébalo sin datos de mercado:**

```bash
python demo.py
```

En menos de un minuto pasa un robot por dos años de velas **inventadas**, lo compara con el azar y guarda un gráfico en `demo.png`. El resultado no dice nada del robot: el mercado de la demo se mueve al azar y ahí no hay ventaja que encontrar.

**Con datos reales.** No se incluyen (ver [`data/README.md`](data/README.md)). Exporta velas M5 desde MetaTrader 5 a `data/raw/` y después:

```bash
python -m core.datos                  # valida los CSV, aplica costes y genera data/*.parquet
python -m estrategias.donchian_oro    # ejecuta una estrategia e imprime su resumen
```

Los cuadernos están en `1_investigacion/` y `2_validacion/`.

**Tests.** Comprueban con casos calculados a mano los stops, los costes, los swaps, el peor caso dentro de la vela, las métricas y el Montecarlo. GitHub los ejecuta con cada cambio:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## 🗂️ Estructura del proyecto

```
trading-bots-portfolio/
├── 1_investigacion/      # cuadernos con las variantes probadas y registro_pruebas.csv
├── 2_validacion/         # informe final de cada estrategia y sus figuras
├── 3_cartera/            # mi cartera de robots, una ficha por robot
│   ├── activas/          # los que se operan
│   ├── en_pausa/
│   └── retiradas/
├── estrategias/          # el código: un fichero por estrategia (simulación vela a vela)
├── core/
│   ├── datos.py          # carga de CSV de MT5, control de calidad y modelo de costes por símbolo
│   ├── motor.py          # formato común de operaciones, ADX, swaps y métricas
│   ├── montecarlo.py     # simulación del challenge de FTMO
│   ├── stats.py          # control al azar, permutación de velas, MCPT e IC por bootstrap
│   ├── lab.py            # registro de pruebas y umbral de Bonferroni
│   └── graficos.py       # gráficos estándar de los informes
├── herramientas/         # conversor Dukascopy → MT5, gráficos del README y revisión real frente a backtest
├── tests/                # casos con respuesta conocida, se ejecutan solos en GitHub
├── revision/             # plantilla de la revisión; las operaciones reales están ignoradas por git
├── data/                 # datos de mercado (ignorados por git; ver data/README.md)
├── docs/                 # detalle en español (es/) e inglés (en/) y gráficos del README
├── demo.py               # un robot sobre velas inventadas, sin datos de mercado
├── requirements.txt      # y requirements-dev.txt para los tests
└── LICENSE
```

## 🛣️ Hoja de ruta

- [ ] Holdout independiente con datos de Dukascopy
- [ ] Mismo formato de salida y controles en todas las estrategias
- [ ] Comparación con MT5 y ticks reales para todas las estrategias
- [ ] Reconstruir en Python la cartera FTMO con los mismos controles, salvo Gotobi post-fixing, cuyas reglas no se publican

## 📄 Licencia

[MIT](LICENSE): puedes usar, cambiar y compartir el código si mantienes el aviso de autoría. Se ofrece sin garantía, y nada de lo que hay aquí es una recomendación de inversión.

Los datos de mercado no se incluyen y son de sus dueños.

---

**Autor:** Asier Martin · [GitHub](https://github.com/asier-martin) · [LinkedIn](https://www.linkedin.com/in/asier-martin01)
