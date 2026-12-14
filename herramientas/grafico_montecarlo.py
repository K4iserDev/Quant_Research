"""Simulación de Montecarlo de la Cartera_10_FTMO para el README (versión clara y oscura).

Remuestrea la serie diaria real de la cartera por bloques de días (conserva las rachas y la volatilidad agrupada)
y genera miles de trayectorias posibles. Mide:
  - el abanico de resultados a un año y la distribución del drawdown máximo;
  - la probabilidad de aprobar el FTMO Challenge 2-Step: fase 1 (+10 %) y verificación (+5 %), sin tocar
    la pérdida diaria máxima (−5 % del capital inicial) ni la pérdida máxima (−10 %), con 4 días mínimos;
  - cómo cambia esa probabilidad con el riesgo por operación (la serie se escala: no hay interés compuesto).
Limitación: solo hay cierres diarios, así que una caída intradía que se recupera antes del cierre no se ve
(la probabilidad real de tocar el límite diario es algo mayor).

Entrada: serie diaria de la Cartera en % de la cuenta (columna 'Cartera').
Salida: docs/cartera_montecarlo_light.png y cartera_montecarlo_dark.png
Uso: python herramientas/grafico_montecarlo.py [serie.parquet] [carpeta_salida]
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SERIE = sys.argv[1] if len(sys.argv) > 1 else "data/cartera_diaria.parquet"
OUT = sys.argv[2] if len(sys.argv) > 2 else "docs"

N, BLOQUE, SEED = 10_000, 20, 0           # trayectorias, días por bloque, semilla
DIAS_AÑO, HORIZONTE = 252, 504            # un año de trading; tiempo máximo para cada fase del challenge
RIESGO_BASE = 0.60                        # % por operación con el que se generó la serie
OBJETIVOS = (10.0, 5.0)                   # fase 1 y verificación (% del capital inicial)
MAX_DIARIA, MAX_TOTAL, MIN_DIAS = 5.0, 10.0, 4

TEMAS = {
    "light": dict(bg="#ffffff", ink="#191919", ink2="#666666", grid="#e7e7e7", serie="#257de0", dd="#dc3c3d",
                  ok="#1f9d55", fino="#257de0", a90=0.12, a50=0.22),
    "dark":  dict(bg="#191919", ink="#efefef", ink2="#9c9c9c", grid="#303030", serie="#338ced", dd="#dc3c3d",
                  ok="#3fbf7f", fino="#338ced", a90=0.22, a50=0.40),
}


def es(x, d=1):
    """Número con coma decimal y signo menos tipográfico (formato español)."""
    return f"{x:.{d}f}".replace(".", ",").replace("-", "−")


def trayectorias(r: np.ndarray, n: int, dias: int, rng) -> np.ndarray:
    """n trayectorias de 'dias' rentabilidades diarias, remuestreando bloques consecutivos de la serie real."""
    k = -(-dias // BLOQUE)                                               # bloques por trayectoria
    inicios = rng.integers(0, len(r) - BLOQUE + 1, size=(n, k))
    idx = (inicios[:, :, None] + np.arange(BLOQUE)).reshape(n, -1)[:, :dias]
    return r[idx]


def fase(R: np.ndarray, objetivo: float) -> tuple[np.ndarray, np.ndarray]:
    """Resultado de una fase del challenge por trayectoria: 1 aprueba, −1 suspende, 0 sin resolver; y días usados."""
    eq = R.cumsum(axis=1)
    dia = np.arange(1, R.shape[1] + 1)
    falla = (R <= -MAX_DIARIA) | (eq <= -MAX_TOTAL)
    aprueba = (eq >= objetivo) & (dia >= MIN_DIAS)
    def primero(m):                                                      # primer día en que se cumple (o el final)
        return np.where(m.any(axis=1), m.argmax(axis=1), R.shape[1])

    i_f, i_a = primero(falla), primero(aprueba)
    res = np.where(i_a < i_f, 1, np.where(i_f < i_a, -1, 0))
    return res, np.minimum(i_a, i_f) + 1


def challenge(r: np.ndarray, escala: float, rng) -> dict:
    """Probabilidades del challenge completo (fase 1 + verificación) con la serie escalada por 'escala'."""
    r1, d1 = fase(trayectorias(r, N, HORIZONTE, rng) * escala, OBJETIVOS[0])
    r2, d2 = fase(trayectorias(r, N, HORIZONTE, rng) * escala, OBJETIVOS[1])
    total = (r1 == 1) & (r2 == 1)
    return {"fase1": (r1 == 1).mean(), "total": total.mean(), "suspende": 1 - total.mean(),
            "dias_f1": np.median(d1[r1 == 1]) if (r1 == 1).any() else np.nan,
            "dias_total": np.median((d1 + d2)[total]) if total.any() else np.nan}


d = pd.read_parquet(SERIE)
r = (d["Cartera"] if "Cartera" in d else d.iloc[:, 0]).astype(float).to_numpy()   # % de la cuenta por día
rng = np.random.default_rng(SEED)

# --- un año de trading
A = trayectorias(r, N, DIAS_AÑO, rng)
eq = A.cumsum(axis=1)
dd = (eq - np.maximum.accumulate(np.maximum(eq, 0), axis=1)).min(axis=1)        # drawdown máx. (desde 0 inicial)
final = eq[:, -1]
toca_limite = (eq.min(axis=1) <= -MAX_TOTAL) | (A.min(axis=1) <= -MAX_DIARIA)  # pérdida máx. o diaria de FTMO
bandas = np.percentile(eq, [5, 25, 50, 75, 95], axis=0)

# --- FTMO Challenge 2-Step con el riesgo base y con otros riesgos
base = challenge(r, 1.0, rng)
riesgos = [0.30, 0.45, 0.60, 0.75, 0.90, 1.20]
sens = pd.DataFrame([challenge(r, x / RIESGO_BASE, rng) for x in riesgos], index=riesgos)

stats = [
    (f"{base['total'] * 100:.0f} %", "aprueba fase 1 + 2"),
    (f"{base['dias_total']:.0f} días", "mediana para aprobar"),
    (f"+{es(np.median(final))} %", "mediana a 1 año"),
    (f"{(final > 0).mean() * 100:.0f} %", "años positivos"),
    (f"{es(np.median(dd))} %", "DD máx. mediano"),
    (f"{es(toca_limite.mean() * 100)} %", "toca un límite FTMO"),
]

for nombre, t in TEMAS.items():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig = plt.figure(figsize=(12, 9.6), dpi=150, facecolor=t["bg"])
    gs = fig.add_gridspec(2, 2, height_ratios=[1.35, 1], width_ratios=[1.15, 1], hspace=0.42, wspace=0.18,
                          left=0.08, right=0.97, top=0.79, bottom=0.07)
    ax, ax2, ax3 = fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])

    fig.text(0.08, 0.955, "Cartera_10_FTMO · simulación de Montecarlo", color=t["ink"], fontsize=17,
             fontweight="bold")
    fig.text(0.08, 0.925, f"{N:,} trayectorias".replace(",", ".") + f" · bootstrap por bloques de {BLOQUE} días · "
             f"riesgo base {es(RIESGO_BASE, 2)} % · reglas FTMO Challenge 2-Step", color=t["ink2"], fontsize=11)
    x0 = 0.08
    for v, k in stats:
        fig.text(x0, 0.865, v, color=t["ink"], fontsize=15, fontweight="bold")
        fig.text(x0, 0.835, k, color=t["ink2"], fontsize=9.5)
        x0 += 0.148

    for a in (ax, ax2, ax3):
        a.set_facecolor(t["bg"])
        for s in a.spines.values():
            s.set_visible(False)
        a.tick_params(colors=t["ink2"], length=0)
        a.grid(axis="y", color=t["grid"], linewidth=0.8)
        a.set_axisbelow(True)

    # abanico a un año
    x = np.arange(1, DIAS_AÑO + 1)
    for i in rng.choice(N, 40, replace=False):
        ax.plot(x, eq[i], color=t["fino"], alpha=0.10, linewidth=0.8)
    ax.fill_between(x, bandas[0], bandas[4], color=t["serie"], alpha=t["a90"], linewidth=0, label="90 % de los casos")
    ax.fill_between(x, bandas[1], bandas[3], color=t["serie"], alpha=t["a50"], linewidth=0, label="50 % de los casos")
    ax.plot(x, bandas[2], color=t["serie"], linewidth=2.2, label="Mediana")
    ax.axhline(OBJETIVOS[0], color=t["ok"], linewidth=1, linestyle="--")
    ax.axhline(-MAX_TOTAL, color=t["dd"], linewidth=1, linestyle="--")
    ax.text(DIAS_AÑO, OBJETIVOS[0], " objetivo fase 1", color=t["ok"], va="bottom", ha="right", fontsize=9.5)
    ax.text(DIAS_AÑO, -MAX_TOTAL, " pérdida máxima FTMO", color=t["dd"], va="bottom", ha="right", fontsize=9.5)
    ax.axhline(0, color=t["ink2"], linewidth=0.6)
    ax.set_xlim(1, DIAS_AÑO)
    ax.set_xlabel("Días de trading", color=t["ink2"])
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f} %".replace("-", "−") if v else "0 %")
    leg = ax.legend(loc="upper left", frameon=False, fontsize=9.5)
    for tx in leg.get_texts():
        tx.set_color(t["ink"])
    ax.set_title("Un año de trading: % de la cuenta", color=t["ink"], fontsize=12, loc="left", fontweight="bold")

    # drawdown máximo a un año
    ax2.hist(dd, bins=60, color=t["dd"], alpha=0.75)
    ax2.axvline(-MAX_TOTAL, color=t["ink"], linewidth=1, linestyle="--")
    ax2.set_ylim(0, ax2.get_ylim()[1] * 1.15)                                         # hueco para el texto
    ax2.axvline(np.median(dd), color=t["ink2"], linewidth=1)
    ax2.text(0.02, 0.92, f"mediana {es(np.median(dd))} % · 5 % peor: {es(np.percentile(dd, 5))} %",
             transform=ax2.transAxes, color=t["ink2"], fontsize=9.5)
    ax2.xaxis.set_major_formatter(lambda v, _: f"{v:.0f} %".replace("-", "−"))
    ax2.set_yticks([])
    ax2.set_title("Drawdown máximo en un año", color=t["ink"], fontsize=12, loc="left", fontweight="bold")

    # probabilidad de aprobar según el riesgo
    xr = np.arange(len(riesgos))
    cols = [t["serie"] if abs(v - RIESGO_BASE) > 1e-9 else t["ok"] for v in riesgos]
    ax3.bar(xr, sens["total"] * 100, color=cols, width=0.6)
    for i, (p, dias) in enumerate(zip(sens["total"], sens["dias_total"])):
        ax3.text(i, p * 100 + 1.5, f"{p * 100:.0f} %", ha="center", color=t["ink"], fontsize=10, fontweight="bold")
        ax3.text(i, 2, f"{dias:.0f} d" if np.isfinite(dias) else "", ha="center", color=t["bg"], fontsize=8.5)
    ax3.set_xticks(xr, [f"{es(v, 2)} %" for v in riesgos])
    ax3.set_ylim(0, 110)
    ax3.yaxis.set_major_formatter(lambda v, _: f"{v:.0f} %")
    ax3.set_xlabel("Riesgo por operación (verde = actual · días = mediana para aprobar)", color=t["ink2"],
                   fontsize=9.5)
    ax3.set_title("Aprueba fase 1 + 2 según el riesgo", color=t["ink"], fontsize=12, loc="left", fontweight="bold")

    fig.savefig(f"{OUT}/cartera_montecarlo_{nombre}.png", facecolor=t["bg"])
    plt.close(fig)
    print("guardado", f"{OUT}/cartera_montecarlo_{nombre}.png")

print([f"{v} {k}" for v, k in stats])
print(sens.round(3))
