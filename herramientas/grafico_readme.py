"""Gráfico del edge de la Cartera FTMO para el README (versión clara y oscura).

Entrada: serie diaria de la Cartera en % de una cuenta de 10k (riesgo base 0,60 %, sin compuesto).
Salida: docs/cartera_edge_light.png y cartera_edge_dark.png
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

SERIE = sys.argv[1] if len(sys.argv) > 1 else "data/cartera_diaria.parquet"
OUT = sys.argv[2] if len(sys.argv) > 2 else "docs"

TEMAS = {
    "light": dict(bg="#ffffff", ink="#191919", ink2="#666666", grid="#e7e7e7", serie="#257de0", dd="#dc3c3d"),
    "dark":  dict(bg="#191919", ink="#efefef", ink2="#9c9c9c", grid="#303030", serie="#338ced", dd="#dc3c3d"),
}

d = pd.read_parquet(SERIE)
r = (d["Cartera"] if "Cartera" in d else d.iloc[:, 0]).astype(float)   # % de la cuenta por día
eq = r.cumsum()
dd = eq - eq.cummax()

# métricas
anual = r.mean() * 252
sharpe = r.mean() / r.std() * np.sqrt(252)
mes = r.resample("ME").sum()
años = r.groupby(r.index.year).sum()


def es(x, d=1):
    """Número con coma decimal y signo menos tipográfico (formato español)."""
    return f"{x:.{d}f}".replace(".", ",").replace("-", "−")

stats = [
    (f"+{anual:.0f} %", "al año"),
    (es(sharpe), "Sharpe"),
    (f"{es(dd.min())} %", "máx. drawdown"),
    (f"{es(r.min())} %", "peor día"),
    (f"{(mes > 0).mean() * 100:.0f} %", "meses positivos"),
    (f"{(años > 0).sum()}/{len(años)}", "años positivos"),
]

for nombre, t in TEMAS.items():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig = plt.figure(figsize=(12, 6.4), dpi=150, facecolor=t["bg"])
    gs = fig.add_gridspec(2, 1, height_ratios=[3.2, 1], hspace=0.12, left=0.09, right=0.97, top=0.74, bottom=0.08)
    ax, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    fig.text(0.09, 0.945, "Cartera FTMO · equity acumulada", color=t["ink"], fontsize=17, fontweight="bold")
    fig.text(0.09, 0.905, f"6 estrategias propias · riesgo base 0,60 % · sin interés compuesto · "
                          f"backtest MT5 {r.index[0]:%m/%Y}–{r.index[-1]:%m/%Y}",
             color=t["ink2"], fontsize=11)
    x0 = 0.09
    for v, k in stats:
        fig.text(x0, 0.83, v, color=t["ink"], fontsize=15, fontweight="bold")
        fig.text(x0, 0.795, k, color=t["ink2"], fontsize=10)
        x0 += 0.148

    for a in (ax, ax2):
        a.set_facecolor(t["bg"])
        for s in a.spines.values():
            s.set_visible(False)
        a.tick_params(colors=t["ink2"], length=0)
        a.grid(axis="y", color=t["grid"], linewidth=0.8)
        a.set_axisbelow(True)

    ax.fill_between(eq.index, 0, eq.values, color=t["serie"], alpha=0.12, linewidth=0)
    ax.plot(eq.index, eq.values, color=t["serie"], linewidth=2)
    ax.set_ylabel("% de la cuenta", color=t["ink2"])
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f} %" if v else "0 %")
    ax.set_ylim(min(0, eq.min()) - 3, eq.max() * 1.12)
    ax.annotate(f"{eq.iloc[-1]:+.0f} %", (eq.index[-1], eq.max()), xytext=(0, 10), textcoords="offset points",
                ha="right", color=t["ink"], fontsize=12, fontweight="bold")
    ax.set_xticklabels([])
    ax.set_xlim(eq.index[0], eq.index[-1])

    ax2.fill_between(dd.index, dd.values, 0, color=t["dd"], alpha=0.35, linewidth=0)
    ax2.plot(dd.index, dd.values, color=t["dd"], linewidth=1)
    ax2.yaxis.set_major_locator(plt.MultipleLocator(2))
    ax2.set_ylabel("Drawdown", color=t["ink2"])
    ax2.yaxis.set_major_formatter(lambda v, _: f"{v:.0f} %".replace("-", "−"))
    ax2.set_xlim(eq.index[0], eq.index[-1])
    ax2.xaxis.set_major_locator(mdates.YearLocator())
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.savefig(f"{OUT}/cartera_edge_{nombre}.png", facecolor=t["bg"])
    plt.close(fig)
    print("guardado", f"{OUT}/cartera_edge_{nombre}.png")
print(dict(stats))
