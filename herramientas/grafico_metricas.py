"""Panel de métricas de la Cartera FTMO en tema oscuro (para el README).

Arriba: rentabilidad mensual (mapa de calor) + total por año.
Abajo: métricas por estrategia (Sharpe en barras; win rate, PF y máx. DD en texto).

Entrada: serie diaria de la Cartera en % de la cuenta (columna 'Cartera').
Salida: docs/cartera_metricas_dark.png
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

SERIE = sys.argv[1] if len(sys.argv) > 1 else "data/cartera_diaria.parquet"
OUT = sys.argv[2] if len(sys.argv) > 2 else "docs"

BG, INK, INK2, GRID = "#191919", "#efefef", "#9c9c9c", "#303030"
AZUL, ROJO, MEDIO = "#338ced", "#eb6263", "#383838"


def es(x, d=1):
    """Número con coma decimal y signo menos tipográfico (formato español)."""
    return f"{x:.{d}f}".replace(".", ",").replace("-", "−")


d = pd.read_parquet(SERIE)
r = d["Cartera"].astype(float)
NOMBRES = {"Donchian oro": "Donchian Oro", "Donchian JPY": "Donchian JPY", "Donchian BTC": "Donchian BTC",
           "Gotobi": "Gotobi", "Gotobi post-fixing": "Gotobi post-fixing",
           "Range Breakout": "Range Breakout JPY"}
filas = []
for c, nom in NOMBRES.items():
    x = d[c].astype(float)
    eq_ = x.cumsum()
    filas.append((nom, x.mean() * 252, x.mean() / x.std() * np.sqrt(252), (eq_ - eq_.cummax()).min(), x.min()))
EST = pd.DataFrame(filas, columns=["est", "anual", "sharpe", "dd", "peor"]).sort_values("sharpe")
mes = r.resample("ME").sum()
M = mes.groupby([mes.index.year, mes.index.month]).sum().unstack()
M = M.reindex(columns=range(1, 13))
anio = r.groupby(r.index.year).sum()

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
fig = plt.figure(figsize=(12, 9.6), dpi=150, facecolor=BG)
gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.15], width_ratios=[12, 1.6],
                      hspace=0.42, wspace=0.04, left=0.17, right=0.95, top=0.86, bottom=0.07)
fig.text(0.04, 0.955, "Cartera FTMO · métricas", color=INK, fontsize=17, fontweight="bold")
fig.text(0.04, 0.925, "6 estrategias propias · riesgo base 0,60 % · sin interés compuesto · backtest MT5 (OHLC 1 min)",
         color=INK2, fontsize=11)

# --- Mapa de calor mensual ---
ax = fig.add_subplot(gs[0, 0])
lim = np.nanmax(np.abs(M.values))
cmap = LinearSegmentedColormap.from_list("div", [ROJO, MEDIO, AZUL])
cmap.set_bad(BG)
ax.imshow(np.ma.masked_invalid(M.values), cmap=cmap, norm=TwoSlopeNorm(0, -lim, lim), aspect="auto")
for i in range(M.shape[0]):
    for j in range(12):
        v = M.values[i, j]
        if np.isfinite(v):
            ax.text(j, i, es(v), ha="center", va="center", color=INK, fontsize=9.5)
ax.set_xticks(range(12), ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"])
ax.set_yticks(range(M.shape[0]), M.index)
ax.tick_params(colors=INK2, length=0)
ax.set_xticks(np.arange(-.5, 12, 1), minor=True)
ax.set_yticks(np.arange(-.5, M.shape[0], 1), minor=True)
ax.grid(which="minor", color=BG, linewidth=2)
ax.tick_params(which="minor", length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.set_title("Rentabilidad mensual (% de la cuenta)", color=INK, fontsize=12, loc="left", pad=10, fontweight="bold")

axa = fig.add_subplot(gs[0, 1])
lim_a = anio.abs().max()
axa.imshow(anio.values.reshape(-1, 1), cmap=cmap, norm=TwoSlopeNorm(0, -lim_a, lim_a), aspect="auto")
for i, v in enumerate(anio.values):
    axa.text(0, i, f"+{es(v, 0)}" if v > 0 else es(v, 0), ha="center", va="center", color=INK,
             fontsize=10.5, fontweight="bold")
axa.set_xticks([0], ["Año"])
axa.set_yticks([])
axa.tick_params(colors=INK2, length=0)
for s in axa.spines.values():
    s.set_visible(False)

# --- Métricas por estrategia ---
ax2 = fig.add_subplot(gs[1, :])
ax2.set_facecolor(BG)
y = np.arange(len(EST))
ax2.barh(y, EST.sharpe, height=0.55, color=AZUL)
ax2.set_yticks(y, EST.est, color=INK)
ax2.tick_params(colors=INK2, length=0)
ax2.tick_params(axis="y", colors=INK)
ax2.set_xlim(0, EST.sharpe.max() * 2.0)
ax2.set_ylim(-0.6, len(EST) - 0.1)
ax2.grid(axis="x", color=GRID, linewidth=0.8)
ax2.set_axisbelow(True)
for s in ax2.spines.values():
    s.set_visible(False)
ax2.set_xticks([0, 0.5, 1, 1.5], ["0", "0,5", "1", "1,5"])
ax2.set_ylim(-0.6, len(EST) + 0.3)
x_txt = EST.sharpe.max() * 1.2
cols = [("Sharpe", 0), ("% / año", 0), ("Máx. DD", 0.3), ("Peor día", 0.6)]
for i, row in enumerate(EST.itertuples()):
    ax2.text(row.sharpe + 0.03, i, es(row.sharpe, 2), va="center", color=INK, fontsize=10)
    vals = [f"+{es(row.anual, 1)} %", f"{es(row.dd, 1)} %", f"{es(row.peor, 2)} %"]
    for (_, off), v in zip(cols[1:], vals):
        ax2.text(x_txt + off * EST.sharpe.max() * 1.1, i, v, va="center", color=INK, fontsize=10)
for lab, off in cols[1:]:
    ax2.text(x_txt + off * EST.sharpe.max() * 1.1, len(EST) - 0.35, lab, color=INK2, fontsize=10, va="bottom")
ax2.set_title(f"Por estrategia · Sharpe anualizado (barras) · {r.index[0]:%m/%Y}–{r.index[-1]:%m/%Y}",
              color=INK, fontsize=12, loc="left", pad=18, fontweight="bold")

fig.savefig(f"{OUT}/cartera_metricas_dark.png", facecolor=BG)
print("guardado", f"{OUT}/cartera_metricas_dark.png")
