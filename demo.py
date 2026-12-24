"""Demo sin datos de mercado: el robot Range Breakout sobre velas INVENTADAS.

    python demo.py

Genera dos años de un mercado que se mueve totalmente al azar, pasa por él la estrategia con sus costes y la compara
con entrar en dirección al azar. El resultado no dice nada del robot: en un mercado al azar no hay ventaja que
encontrar y lo normal es perder los costes. Sirve para ver cómo funciona el proyecto y, de paso, que el motor no
fabrica ganancias donde no las hay. Guarda el gráfico en demo.png."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from core.datos import aplicar_costes
from core.graficos import contra_azar, equity
from core.motor import resumen
from estrategias.range_breakout_jpy import simular

SEMILLA, TANDAS = 7, 100
AVISO = "DATOS INVENTADOS: este resultado no significa nada sobre el robot"


def velas_inventadas(semilla: int = SEMILLA) -> pd.DataFrame:
    """Velas M5 de un paseo aleatorio, de lunes a viernes, con más movimiento de día que de noche."""
    rng = np.random.default_rng(semilla)
    idx = pd.date_range("2021-01-04", "2023-01-01", freq="5min", inclusive="left")
    idx = idx[idx.day_of_week < 5]
    vol = np.where((idx.hour >= 9) & (idx.hour < 20), 1.6e-4, 0.8e-4) / 12 ** 0.5       # por paso de 5 segundos
    pasos = rng.normal(0, vol[:, None], (len(idx), 60))
    precio = (150 * np.exp(np.cumsum(pasos))).reshape(pasos.shape).round(3)
    df = pd.DataFrame({"open": precio[:, 0], "high": precio.max(axis=1), "low": precio.min(axis=1),
                       "close": precio[:, -1]}, index=idx)
    df["spread_pts"] = 5
    return aplicar_costes(df, "USDJPY")                                 # costes reales sobre precios falsos


def main():
    print(f"\n*** {AVISO} ***\n")
    df = velas_inventadas()
    ops = simular(df, simbolo="INVENTADO")
    print(f"{len(df):,} velas M5 inventadas · {len(ops)} operaciones\n".replace(",", "."))
    columnas = ["t_entrada", "direccion", "p_entrada", "sl_inicial", "p_salida", "R_neto", "motivo"]
    print(ops[columnas].head(5).to_string(index=False, float_format="{:.3f}".format))
    print()
    for k, v in resumen(ops).items():
        print(f"{k:>12}: {v}")

    print(f"\nControl: la misma entrada con la dirección al azar, {TANDAS} veces...")
    rng = np.random.default_rng(0)
    azar = np.array([simular(df, aleatorio=rng).R_neto.mean() for _ in range(TANDAS)])
    real = ops.R_neto.mean()
    p = ((azar >= real).sum() + 1) / (TANDAS + 1)
    print(f"  robot {real:+.3f} R por operación · azar {azar.mean():+.3f} R · p = {p:.2f}")
    print("  " + ("No se distingue del azar, como debe ser en un mercado inventado." if p > 0.05 else
                  "Parece mejor que el azar, pero solo es suerte: pasa en 1 de cada 20 mercados inventados."))

    fig, ax = plt.subplots(2, 1, figsize=(10, 8))
    equity(ops, ax=ax[0])
    contra_azar(azar, real, p, "Control: dirección al azar", ax=ax[1])
    fig.suptitle(AVISO, color="#dc2626", weight="bold")
    fig.tight_layout()
    fig.savefig("demo.png", dpi=110)
    print(f"\nGráfico guardado en demo.png\n\n*** {AVISO} ***")


if __name__ == "__main__":
    main()
