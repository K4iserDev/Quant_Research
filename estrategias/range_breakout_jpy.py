"""Range Breakout USDJPY v2 (réplica de Cartera_10_FTMO v2.23, bloque 6).
Rango: máximo/mínimo de 03:00 a 06:00 servidor. A las 06:00, de lunes a viernes, si rango <= 0,6 % del precio:
Buy Stop en el máximo (SL en el mínimo) y Sell Stop en el mínimo (SL en el máximo), OCO, 1 operación al día.
Sin TP. A las 20:55 se cierra la posición y se borra la orden. No pasa la noche (sin swap).
Simulación en M5: peor caso intrabarra (si en la vela de entrada también se toca el SL, cuenta el SL;
si en una vela se tocan ambos lados, se entra por el más cercano a la apertura y se cuenta como pérdida)."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import COLUMNAS, resumen

RANGO_INI, RANGO_FIN, SALIDA = "03:00", "06:00", "20:55"
MAX_RANGO_PCT = 0.6
MAX_SPREAD = 0.030                      # 30 puntos (0,030 JPY) a las 06:00


def simular(df: pd.DataFrame, nombre="Range Breakout JPY", simbolo="USDJPY", rango_ini=RANGO_INI,
            rango_fin=RANGO_FIN, salida=SALIDA, max_rango_pct=MAX_RANGO_PCT, lados=("compra", "venta"),
            aleatorio=None) -> pd.DataFrame:
    """aleatorio: None (reglas reales) o np.random.Generator -> dirección al azar con la misma entrada (control)."""
    filas = []
    n_rango = (pd.Timedelta(rango_fin + ":00") - pd.Timedelta(rango_ini + ":00")) / pd.Timedelta("5min")
    for dia, g in df.groupby(df.index.normalize()):
        if dia.weekday() >= 5:
            continue
        r = g.between_time(rango_ini, rango_fin, inclusive="left")
        s = g.between_time(rango_fin, salida, inclusive="left")
        if len(r) < 0.8 * n_rango or len(s) < 2:                      # día incompleto
            continue
        hi, lo = r["high"].max(), r["low"].min()
        rng = hi - lo
        if rng <= 0 or (max_rango_pct and rng > max_rango_pct / 100 * s["open"].iloc[0]):
            continue
        if s["spread"].iloc[0] > MAX_SPREAD:
            continue
        H, L, O, C = s["high"].values, s["low"].values, s["open"].values, s["close"].values
        coste = s["coste"].iloc[0]
        lado, i_ent = None, None
        for i in range(len(s)):
            arriba, abajo = H[i] >= hi and "compra" in lados, L[i] <= lo and "venta" in lados
            if arriba and abajo:                                       # ambos en la misma vela: el más cercano
                lado = "compra" if abs(O[i] - hi) <= abs(O[i] - lo) else "venta"
                i_ent, ambos = i, True
                break
            if arriba or abajo:
                lado, i_ent, ambos = ("compra" if arriba else "venta"), i, False
                break
        if lado is None:
            continue
        ent = (max(O[i_ent], hi) if lado == "compra" else min(O[i_ent], lo))   # hueco: entra a la apertura
        sl = lo if lado == "compra" else hi
        riesgo = abs(ent - sl)
        if aleatorio is not None and aleatorio.random() < 0.5:        # control: misma entrada, dirección al revés
            lado = "venta" if lado == "compra" else "compra"
            sl = ent + riesgo if lado == "venta" else ent - riesgo
            ambos = False
        sg = 1 if lado == "compra" else -1
        p_sal, motivo, i_sal = None, "cierre", len(s) - 1
        for j in range(i_ent, len(s)):
            toca_sl = (L[j] <= sl) if sg == 1 else (H[j] >= sl)
            if toca_sl or (j == i_ent and ambos):
                p_sal, motivo, i_sal = (min(O[j], sl) if sg == 1 else max(O[j], sl)) if j > i_ent else sl, "SL", j
                break
        if p_sal is None:
            p_sal = C[-1]                                              # cierre de la vela 20:50 = precio a las 20:55
        R_bruto = sg * (p_sal - ent) / riesgo
        coste_R = coste / riesgo
        filas.append([nombre, simbolo, lado, s.index[i_ent], ent, sl, s.index[i_sal], p_sal,
                      riesgo, R_bruto, coste_R, R_bruto - coste_R, motivo])
    return pd.DataFrame(filas, columns=COLUMNAS)


if __name__ == "__main__":
    t = simular(cargar("USDJPY", "M5"))
    print(resumen(t))