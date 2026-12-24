"""
Visualización y generación de gráficos
estadísticos para el análisis y evaluación
de estrategias y carteras.
"""
from itertools import cycle
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from core.datos import CORTE_VALIDACION
from core.motor import drawdown

AZUL, ROJO, GRIS, VERDE = "#2563eb", "#dc2626", "#9ca3af", "#16a34a"
PALETA = [AZUL, "#f59e0b", "#7c3aed", VERDE, ROJO, "#0891b2", "#db2777", "#65a30d", "#ea580c", "#475569"]


def equity(trades, corte_val=None, ax=None):
    """Curva de equity en R y drawdown; sombrea el tramo de validación si se indica la fecha de corte."""
    ax = ax or plt.subplots(figsize=(10, 4))[1]
    eq = trades.set_index("t_salida")["R_neto"].cumsum()
    dd = drawdown(eq)
    ax.plot(eq.index, eq.values, color=AZUL, lw=1.6, label="Equity (R)")
    ax.fill_between(dd.index, dd.values, 0, color=ROJO, alpha=0.25, label="Drawdown (R)")
    if corte_val is not None:
        ax.axvspan(np.datetime64(corte_val), eq.index.max(), color=GRIS, alpha=0.15, label="Validación")
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title("Equity y drawdown en R")
    ax.set_ylabel("R")
    ax.legend(loc="upper left")
    return ax


def r_por_año(trades, ax=None):
    """Barras de R neto por año (verde positivo, rojo negativo)."""
    ax = ax or plt.subplots(figsize=(6, 3.5))[1]
    s = trades.groupby(trades["t_salida"].dt.year)["R_neto"].sum()
    ax.bar(s.index.astype(str), s.values, color=[VERDE if v > 0 else ROJO for v in s.values])
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title("R neto por año")
    ax.set_ylabel("R")
    return ax


def distribucion_R(trades, ax=None):
    """Histograma del resultado por operación en R."""
    ax = ax or plt.subplots(figsize=(6, 3.5))[1]
    R = trades["R_neto"]
    ax.hist(R.clip(-2, 8), bins=60, color=AZUL, alpha=0.8)
    ax.axvline(R.mean(), color=ROJO, lw=1.5, label=f"E_R = {R.mean():+.3f}")
    ax.set_title("Resultado por operación (R, recortado a [-2, 8])")
    ax.legend()
    return ax


def contra_azar(valores, real, p, titulo, ax=None):
    """Histograma de un control (azar o MCPT) con la línea del resultado real y su p-valor."""
    ax = ax or plt.subplots(figsize=(6, 3.5))[1]
    ax.hist(valores, bins=30, color=GRIS, alpha=0.9, label="Azar / permutado")
    ax.axvline(real, color=VERDE if p <= 0.05 else ROJO, lw=2, label=f"Real {real:+.3f} · p = {p:.3f}")
    ax.set_title(titulo)
    ax.set_xlabel("E_R")
    ax.legend()
    return ax



def curvas(series: dict, titulo: str, corte_val=CORTE_VALIDACION, ax=None):
    """Varias curvas de equity (series diarias de R) en un mismo gráfico, con métricas en la leyenda."""
    ax = ax or plt.subplots(figsize=(11, 4.5))[1]
    fin = None
    for (nombre, s), col in zip(series.items(), cycle(PALETA)):
        eq = s.sort_index().cumsum()
        dd = -drawdown(eq).min()
        ax.plot(eq.index, eq.values, color=col, lw=1.5,
                label=f"{nombre}: {eq.iloc[-1]:+.0f} R · DD {dd:.0f} R · R/DD {eq.iloc[-1] / dd:.1f}")
        fin = eq.index.max() if fin is None else max(fin, eq.index.max())
    if corte_val is not None:
        ax.axvspan(pd.Timestamp(corte_val), fin, color=GRIS, alpha=0.15)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title(titulo, weight="bold")
    ax.set_ylabel("R")
    ax.legend(loc="upper left", fontsize=9)
    return ax


def panel_cartera(D, titulo="Cartera", corte_val=CORTE_VALIDACION):
    """Equity de la cartera y de cada componente, drawdown, R por año apilado y correlación.
    D: R diario, una columna por estrategia."""
    fig = plt.figure(figsize=(13, 10))
    gsp = fig.add_gridspec(3, 2, height_ratios=[2.2, 1, 1.4])
    ax1 = fig.add_subplot(gsp[0, :])
    ax2 = fig.add_subplot(gsp[1, :], sharex=ax1)
    ax3 = fig.add_subplot(gsp[2, 0])
    ax4 = fig.add_subplot(gsp[2, 1])
    colores = [c for c, _ in zip(cycle(PALETA), D.columns)]                  # un color por estrategia
    port = D.sum(axis=1)
    eq = port.cumsum()
    dd = drawdown(eq)
    for c, col in zip(D.columns, colores):
        ax1.plot(D[c].cumsum(), color=col, lw=1, alpha=0.8, label=f"{c} ({D[c].sum():+.0f} R)")
    ax1.plot(eq, color="black", lw=2, label=f"Cartera ({eq.iloc[-1]:+.0f} R · DD {-dd.min():.0f} R)")
    if corte_val is not None:
        ax1.axvspan(pd.Timestamp(corte_val), eq.index.max(), color=GRIS, alpha=0.15)
    ax1.axhline(0, color="black", lw=0.6)
    ax1.legend(loc="upper left", fontsize=9)
    ax1.set_ylabel("R")
    ax1.set_title(titulo, weight="bold")
    ax2.fill_between(dd.index, dd.values, 0, color=ROJO, alpha=0.35)
    ax2.set_ylabel("Drawdown (R)")
    y = D.groupby(D.index.year).sum()
    pos = np.zeros(len(y))
    neg = np.zeros(len(y))
    for c, col in zip(D.columns, colores):                  # barras apiladas: positivas arriba, negativas abajo
        v = y[c].values
        ax3.bar(y.index.astype(str), v, bottom=np.where(v >= 0, pos, neg), color=col, label=c)
        pos, neg = pos + v.clip(min=0), neg + v.clip(max=0)
    ax3.plot(y.index.astype(str), y.sum(axis=1).values, "ko-", ms=4, label="Cartera")
    ax3.axhline(0, color="black", lw=0.6)
    ax3.set_title("R por año")
    ax3.legend(fontsize=8)
    cr = D.corr()
    ax4.imshow(cr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    etiquetas = [c.replace("Donchian ", "") for c in cr.columns]
    ax4.set_xticks(range(len(cr)))
    ax4.set_xticklabels(etiquetas)
    ax4.set_yticks(range(len(cr)))
    ax4.set_yticklabels(etiquetas)
    for i in range(len(cr)):
        for j in range(len(cr)):
            ax4.text(j, i, f"{cr.values[i, j]:.2f}", ha="center", va="center", fontsize=10)
    ax4.set_title("Correlación diaria")
    fig.tight_layout()
    return fig
