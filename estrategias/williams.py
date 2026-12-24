"""Williams volatility breakout (réplica de Cartera_10_FTMO v2.23, bloque 8).
BTCUSD y USTEC M5, hora del servidor (NY+7).
Día de trading = de 01:00 a 23:50 servidor (como el EA). Apertura = open de la vela M5 de las 01:00.
Rango de ayer = máximo - mínimo del día hábil anterior (01:00 -> 00:00); los fines de semana no cuentan ni se opera.
Buy Stop en apertura + k·rango (SL en apertura - k·rango) y Sell Stop en apertura - k·rango (SL en apertura + k·rango).
OCO, 1 operación al día, sin TP. Cierre a las 23:50. Intradía: sin swap.
Peor caso intrabarra: si en la vela de entrada también se toca el SL, cuenta el SL."""
import sys
from pathlib import Path
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import COLUMNAS, resumen

INICIO, SALIDA, K = "01:00", "23:50", 0.5


def simular(df: pd.DataFrame, nombre="Williams", simbolo="BTCUSD", k=K, k_sl=None, inicio=INICIO, salida=SALIDA,
            lados=("compra", "venta"), aleatorio=None, tp=None, be=None, trail=None, filtro=None) -> pd.DataFrame:
    """k: distancia de las órdenes (x rango de ayer).  k_sl: distancia del SL desde la apertura (None = el otro
    extremo, -k).  aleatorio: np.random.Generator -> misma entrada, dirección al revés con probabilidad 0,5.
    tp: múltiplo del riesgo.  be: a +be R el SL pasa a entrada.  trail: (activar_R, distancia_R).
    filtro: función(dia, info) -> bool para descartar días (info = dict con rango, apertura, ...)."""
    k_sl = k if k_sl is None else k_sl
    filas, rango_prev = [], None
    for dia, g in df.groupby(df.index.normalize()):
        if dia.weekday() >= 5:
            continue
        s = g.between_time(inicio, salida, inclusive="left")
        d = g.between_time(inicio, "23:59")
        rango_hoy = (d["high"].max() - d["low"].min()) if len(d) >= 24 else None
        rango, rango_prev = rango_prev, (rango_hoy if rango_hoy else rango_prev)
        if rango is None or rango <= 0 or len(s) < 2 or s.index[0].strftime("%H:%M") != inicio:
            continue
        ap = s["open"].iloc[0]
        if filtro is not None and not filtro(dia, {"rango": rango, "apertura": ap}):
            continue
        up, dn = ap + k * rango, ap - k * rango
        H, L, O, C = s["high"].values, s["low"].values, s["open"].values, s["close"].values
        lado, i_ent, ambos = None, None, False
        for i in range(len(s)):
            arriba, abajo = H[i] >= up and "compra" in lados, L[i] <= dn and "venta" in lados
            if arriba and abajo:
                lado = "compra" if abs(O[i] - up) <= abs(O[i] - dn) else "venta"
                i_ent, ambos = i, True
                break
            if arriba or abajo:
                lado, i_ent = ("compra" if arriba else "venta"), i
                break
        if lado is None:
            continue
        ent = max(O[i_ent], up) if lado == "compra" else min(O[i_ent], dn)
        sl = ap - k_sl * rango if lado == "compra" else ap + k_sl * rango
        if (lado == "compra" and sl >= ent) or (lado == "venta" and sl <= ent):
            continue
        riesgo = abs(ent - sl)
        if aleatorio is not None and aleatorio.random() < 0.5:
            lado = "venta" if lado == "compra" else "compra"
            sl = ent + riesgo if lado == "venta" else ent - riesgo
            ambos = False
        sg = 1 if lado == "compra" else -1
        obj, sl0 = ent + sg * tp * riesgo if tp else None, sl
        p_sal, motivo, i_sal, mejor = C[-1], "cierre", len(s) - 1, ent
        for j in range(i_ent, len(s)):
            if j > i_ent:
                mejor = max(mejor, H[j - 1]) if sg == 1 else min(mejor, L[j - 1])
                av = sg * (mejor - ent) / riesgo
                if be is not None and av >= be:
                    sl = max(sl, ent) if sg == 1 else min(sl, ent)
                if trail is not None and av >= trail[0]:
                    nv = mejor - sg * trail[1] * riesgo
                    sl = max(sl, nv) if sg == 1 else min(sl, nv)
            if ((L[j] <= sl) if sg == 1 else (H[j] >= sl)) or (j == i_ent and ambos):
                p_sal, motivo, i_sal = ((min(O[j], sl) if sg == 1 else max(O[j], sl)) if j > i_ent else sl), "SL", j
                break
            if obj is not None and ((H[j] >= obj) if sg == 1 else (L[j] <= obj)):
                p_sal, motivo, i_sal = ((max(O[j], obj) if sg == 1 else min(O[j], obj)) if j > i_ent else obj), "TP", j
                break
        R_bruto = sg * (p_sal - ent) / riesgo
        coste_R = s["coste"].iloc[i_ent] / riesgo
        filas.append([nombre, simbolo, lado, s.index[i_ent], ent, sl0, s.index[i_sal], p_sal,
                      riesgo, R_bruto, coste_R, R_bruto - coste_R, motivo])
    return pd.DataFrame(filas, columns=COLUMNAS)


if __name__ == "__main__":
    for sym in ("BTCUSD", "USTEC"):
        print(sym, resumen(simular(cargar(sym, "M5"), simbolo=sym)))
