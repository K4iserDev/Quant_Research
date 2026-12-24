[← Volver al README](../../README_es.md) · [Read in English](../en/external_components.md)

# Componentes externos reconstruidos: ruptura de giros

**No son ideas propias.** Los 4 componentes externos de la cuenta son EAs comerciales. Con ingeniería inversa reconstruí en Python 23 de sus estrategias, a partir solo de las operaciones de sus backtests y de las velas, sin abrir los programas. Son aproximaciones: **la cuenta opera los componentes originales, no estas réplicas**.

| Mercado | Código | Estrategias | Entradas del original que reproduce |
|---|---|---|---|
| Petróleo | [`ruptura_giros_petroleo.py`](../../estrategias/ruptura_giros_petroleo.py) | 3 | 248 de 253 (98 %) |
| Oro | [`ruptura_giros_oro.py`](../../estrategias/ruptura_giros_oro.py) | 5 | 1.009 de 1.033 (98 %) |
| Divisas | [`ruptura_giros_divisas.py`](../../estrategias/ruptura_giros_divisas.py) | 9 | 1.472 de 1.519 (97 %) |
| Nasdaq | [`ruptura_giros_nasdaq.py`](../../estrategias/ruptura_giros_nasdaq.py) | 6 | 4.707 de 4.733 (99 %) |

Los cuatro comparten la idea: marcan el último máximo y mínimo de giro sin romper, ponen órdenes stop cerca de esos niveles, salen rápido si la ruptura falla y cierran antes de las noticias importantes. Esa parte común está en [`core/giros.py`](../../core/giros.py); cada archivo añade su forma de gestionar la posición.

**Los parámetros exactos no se publican**, porque son de productos a la venta: el código trae valores de ejemplo inventados, y los resultados de estas tablas no salen de ellos.

**Lo que hace dudar de todas estas cifras:**
- **Sobreajuste probable.** Los parámetros de petróleo, Nasdaq y parte de las divisas vienen ya optimizados sobre casi estos mismos años; en el oro no se sabe. Además, salvo en el oro, las estrategias se eligieron entre muchas más. No hay una validación limpia.
- **Reproducir el backtest no demuestra que gane.** Solo indica que la lógica está bien entendida.
- **Faltan costes.** Ninguna réplica incluye el swap.

En las pruebas al azar, las salidas y los costes son los mismos y solo cambian las entradas (200 tandas por estrategia). Por el riesgo de sobreajuste, ninguna réplica se usa en la cuenta.

## Petróleo (USOIL, 2021–2026)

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

## Oro (XAUUSD, 2020–2026)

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
- **La B, la C y la D son algo optimistas.** En 34 operaciones, el mismo minuto que activa la entrada también toca el stop, y la réplica no lo cuenta. En el peor caso, sus PF bajan a 2,26, 1,42 y 1,54.

## Divisas (USDJPY, EURUSD y GBPUSD, 2020–2026)

Con comisión, 0,2 pips de deslizamiento por orden stop y, después de entrar, el peor orden de precios dentro de cada minuto.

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
- **La A es algo optimista.** En 10 operaciones, el minuto de entrada también toca el stop y la réplica no lo cuenta. En el peor caso, su PF baja a 1,28.
- **Faltan datos.** Entre enero y septiembre de 2021 el histórico trae un spread falso, así que ese tramo no cuenta.

## Nasdaq (USTEC, de octubre de 2021 a 2026)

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
