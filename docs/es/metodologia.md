[← Volver al README](../../README_es.md) · [Read in English](../en/methodology.md)

# 🔬 Metodología, datos y limitaciones

## Metodología

1. **Réplica fiel** — cada estrategia se programa en Python con las reglas exactas de su EA de MT5, en un formato de operaciones común a todas.
2. **Simulación conservadora** — si en la misma vela se tocan SL y TP, cuenta el SL. Las órdenes stop entran al peor precio entre el nivel y la apertura.
3. **Controles al azar** — mismas salidas y filtros, pero entradas o dirección al azar. La estrategia tiene que superar lo que gana la suerte, no el cero.
4. **Test de permutación (MCPT)** — la estrategia completa se ejecuta en mercados falsos creados barajando las velas (por hora del día en las intradía), que conservan la volatilidad pero destruyen cualquier patrón real.
5. **Intervalo de confianza por bootstrap** de la esperanza en R.
6. **Registro de pruebas** — cada variante se guarda en [`1_investigacion/registro_pruebas.csv`](../../1_investigacion/registro_pruebas.csv); la t exigida crece con el número de pruebas (Bonferroni).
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

## Datos y modelo de costes

| | |
|---|---|
| **Fuente** | Exportaciones de MetaTrader 5 (hora del servidor del bróker, NY+7) |
| **Timeframe** | Velas M5 (M1 en las réplicas de los componentes externos) |
| **Mercados** | XAUUSD, XAGUSD, USDJPY y cruces del yen, EURUSD, GBPUSD, BTCUSD, US500, USTEC, DE40, USOIL |
| **Desarrollo / Validación** | 2020–2023 / 2024–2026 (la validación nunca se usa para ajustar) |
| **Costes** | Spread con un mínimo realista (el export lo subestima) + slippage + comisión, por símbolo |
| **Swaps** | Swap por noche con el día de swap triple (miércoles; viernes en cripto) |
| **Unidad de resultado** | **R** (beneficio ÷ distancia al stop inicial), para comparar mercados y años |

## Decisiones de diseño

- **Resultados en R, no en dinero.** La volatilidad ha cambiado mucho entre 2020 y 2026; la R permite comparar mercados, años y estrategias.
- **Peor caso dentro de la vela.** Con velas M5 no se sabe qué se tocó antes, el máximo o el mínimo, así que la simulación asume siempre lo desfavorable.
- **Un único formato de operaciones.** Las métricas, gráficos, controles y la cartera funcionan con cualquier estrategia sin código extra.
- **Permutaciones por hora en las estrategias intradía.** Un barajado normal destruye el perfil de volatilidad del día y hace el test demasiado fácil de pasar.

## Limitaciones conocidas

- Velas M5, no ticks: la ejecución dentro de la vela es aproximada (el backtest de la cartera en MT5 usa OHLC de 1 minuto, tampoco ticks reales).
- El backtest de MT5 deja crecer el balance de 10.000 $ a unos 55.000 $, así que apenas muestra el efecto del lote mínimo que sí tiene una cuenta de 10.000 $.
- Los costes se modelan a partir del export de un solo bróker; otros brókers pueden diferir.
- Una única fuente de datos: falta un holdout independiente (Dukascopy).
- Los Expert Advisors de MQL5 están en un repositorio privado.
