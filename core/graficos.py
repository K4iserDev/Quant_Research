"""Gráficos estándar del informe de cada estrategia (formato común de operaciones)."""
import numpy as np
import matplotlib.pyplot as plt

AZUL, ROJO, GRIS, VERDE = "#2563eb", "#dc2626", "#9ca3af", "#16a34a"


def equity(trades, corte_val=None, ax=None):
    """Curva de equity en R y drawdown; sombrea el tramo de validación si se indica la fecha de corte."""
    ax = ax or plt.subplots(figsize=(10, 4))[1]
    eq = trades.set_index("t_salida")["R_neto"].cumsum()
    dd = eq - eq.cummax()
    ax.plot(eq.index, eq.values, color=AZUL, lw=1.6, label="Equity (R)")
    ax.fill_between(dd.index, dd.values, 0, color=ROJO, alpha=0.25, label="Drawdown (R)")
    if corte_val is not None:
        ax.axvspan(np.datetime64(corte_val), eq.index.max(), color=GRIS, alpha=0.15, label="Validación")
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title("Equity y drawdown en R"); ax.set_ylabel("R"); ax.legend(loc="upper left")
    return ax


def r_por_año(trades, ax=None):
    """Barras de R neto por año (verde positivo, rojo negativo)."""
    ax = ax or plt.subplots(figsize=(6, 3.5))[1]
    s = trades.groupby(trades["t_salida"].dt.year)["R_neto"].sum()
    ax.bar(s.index.astype(str), s.values, color=[VERDE if v > 0 else ROJO for v in s.values])
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title("R neto por año"); ax.set_ylabel("R")
    return ax


def distribucion_R(trades, ax=None):
    """Histograma del resultado por operación en R."""
    ax = ax or plt.subplots(figsize=(6, 3.5))[1]
    R = trades["R_neto"]
    ax.hist(R.clip(-2, 8), bins=60, color=AZUL, alpha=0.8)
    ax.axvline(R.mean(), color=ROJO, lw=1.5, label=f"E_R = {R.mean():+.3f}")
    ax.set_title("Resultado por operación (R, recortado a [-2, 8])"); ax.legend()
    return ax


def contra_azar(valores, real, p, titulo, ax=None):
    """Histograma de un control (azar o MCPT) con la línea del resultado real y su p-valor."""
    ax = ax or plt.subplots(figsize=(6, 3.5))[1]
    ax.hist(valores, bins=30, color=GRIS, alpha=0.9, label="Azar / permutado")
    ax.axvline(real, color=VERDE if p <= 0.05 else ROJO, lw=2, label=f"Real {real:+.3f} · p = {p:.3f}")
    ax.set_title(titulo); ax.set_xlabel("E_R"); ax.legend()
    return ax

def curvas(series: dict, titulo: str, corte_val="2024-01-01", ax=None):
    """Varias curvas de equity (series diarias de R) en un mismo gráfico, con métricas en la leyenda."""
    import pandas as pd
    ax = ax or plt.subplots(figsize=(11, 4.5))[1]
    colores = [AZUL, VERDE, "#f59e0b", ROJO, "#7c3aed"]
    fin = None
    for (nombre, s), col in zip(series.items(), colores):
        eq = s.sort_index().cumsum()
        dd = (eq.cummax() - eq).max()
        ax.plot(eq.index, eq.values, color=col, lw=1.5,
                label=f"{nombre}: {eq.iloc[-1]:+.0f} R · DD {dd:.0f} R · R/DD {eq.iloc[-1] / dd:.1f}")
        fin = eq.index.max() if fin is None else max(fin, eq.index.max())
    if corte_val is not None:
        ax.axvspan(pd.Timestamp(corte_val), fin, color=GRIS, alpha=0.15)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title(titulo, weight="bold"); ax.set_ylabel("R"); ax.legend(loc="upper left", fontsize=9)
    return ax