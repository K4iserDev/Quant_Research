"""ORB DAX (réplica de Cartera_10_FTMO v2.23, bloque 5). DE40 M5 (FTMO: GER40.cash). Hora del servidor (NY+7).
Rango: máximo/mínimo de 09:00 a 09:30 servidor (08:00-08:30 CET, antes de la apertura de Xetra).
A las 09:30, una vez al día: no opera si AYER fue NR7 (rango diario menor o igual que los 6 anteriores) ni si el
spread > 3 puntos. Buy Stop en el máximo (SL en el mínimo) y Sell Stop en el mínimo (SL en el máximo), OCO,
1 operación al día. Sin TP. A las 18:30 se cierra todo. Intradía: sin swap.
Peor caso intrabarra: si en la vela de entrada también se toca el SL, cuenta el SL."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import COLUMNAS, resumen

RANGO_INI, RANGO_FIN, SALIDA, MAX_SPREAD = "09:00", "09:30", "18:30", 3.0


def nr7_ayer(df: pd.DataFrame) -> pd.Series:
    """True si el rango diario de AYER fue el menor (o igual) de los últimos 7 días (días de servidor)."""
    d = df.resample("D").agg({"high": "max", "low": "min"}).dropna()
    r = d.high - d.low
    nr7 = r <= r.rolling(7).min()
    return nr7.shift(1)


def diario_ayer(df: pd.DataFrame) -> pd.DataFrame:
    """ATR14 diario, cierre y SMA50 de AYER (sin mirar el futuro)."""
    d = df.resample("D").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    tr = pd.concat([d.high - d.low, (d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs()], axis=1).max(axis=1)
    return pd.DataFrame({"atr": tr.rolling(14).mean(), "close": d.close, "sma": d.close.rolling(50).mean()}).shift(1)


def simular(df: pd.DataFrame, nombre="ORB DAX", simbolo="DE40", rango_ini=RANGO_INI, rango_fin=RANGO_FIN,
            salida=SALIDA, usar_nr7=True, lados=("compra", "venta"), aleatorio=None, tp=None,
            be=None, trail=None, sl_frac=1.0, limite_entrada=None, min_rango_atr=None, max_rango_atr=None,
            tendencia=False, confirmar=False) -> pd.DataFrame:
    """aleatorio: np.random.Generator -> control: misma entrada, dirección al revés con probabilidad 0,5.
    tp: múltiplo del riesgo.  be: a +be R el SL pasa a entrada.  trail: (activar_R, distancia_R).
    sl_frac: SL a esa fracción del rango desde la entrada (1 = lado contrario, 0,5 = mitad).
    limite_entrada: "HH:MM", no entra después.  min/max_rango_atr: rango / ATR diario de ayer.
    tendencia: solo compras si ayer cerró sobre la SMA50 y solo ventas si cerró debajo.
    confirmar: entra solo si una vela M5 CIERRA fuera del rango, a la apertura de la siguiente."""
    nr7 = nr7_ayer(df) if usar_nr7 else None
    dia_ = diario_ayer(df)
    n_rango = (pd.Timedelta(rango_fin + ":00") - pd.Timedelta(rango_ini + ":00")) / pd.Timedelta("5min")
    filas = []
    for dia, g in df.groupby(df.index.normalize()):
        if dia.weekday() >= 5:
            continue
        r = g.between_time(rango_ini, rango_fin, inclusive="left")
        s = g.between_time(rango_fin, salida, inclusive="left")
        if len(r) < n_rango or len(s) < 2:
            continue                                                       # rango incompleto (como el EA)
        if nr7 is not None and nr7.get(dia) == True:
            continue                                                       # ayer NR7: no opera
        if s["spread"].iloc[0] > MAX_SPREAD:
            continue
        hi, lo = r["high"].max(), r["low"].min()
        if hi <= lo:
            continue
        info = dia_.loc[dia] if dia in dia_.index else None
        if (min_rango_atr or max_rango_atr) and (info is None or np.isnan(info.atr)):
            continue
        if min_rango_atr and (hi - lo) / info.atr < min_rango_atr:
            continue
        if max_rango_atr and (hi - lo) / info.atr > max_rango_atr:
            continue
        lados_dia = lados
        if tendencia:
            if info is None or np.isnan(info.sma):
                continue
            lados_dia = tuple(x for x in lados if x == ("compra" if info.close > info.sma else "venta"))
        n_ent = len(s) if limite_entrada is None else int((s.index.strftime("%H:%M") < limite_entrada).sum())
        H, L, O, C = s["high"].values, s["low"].values, s["open"].values, s["close"].values
        lado, i_ent, ambos = None, None, False
        for i in range(n_ent if not confirmar else 0):
            arriba, abajo = H[i] >= hi and "compra" in lados_dia, L[i] <= lo and "venta" in lados_dia
            if arriba and abajo:
                lado = "compra" if abs(O[i] - hi) <= abs(O[i] - lo) else "venta"; i_ent, ambos = i, True; break
            if arriba or abajo:
                lado, i_ent = ("compra" if arriba else "venta"), i; break
        if confirmar:
            for i in range(min(n_ent, len(s) - 1)):
                if C[i] > hi and "compra" in lados_dia:
                    lado, i_ent = "compra", i + 1; break
                if C[i] < lo and "venta" in lados_dia:
                    lado, i_ent = "venta", i + 1; break
        if lado is None:
            continue
        if confirmar:
            ent = O[i_ent]
        else:
            ent = max(O[i_ent], hi) if lado == "compra" else min(O[i_ent], lo)
        dist = sl_frac * (hi - lo)
        sl = ent - dist if lado == "compra" else ent + dist
        riesgo = abs(ent - sl)
        if aleatorio is not None and aleatorio.random() < 0.5:
            lado = "venta" if lado == "compra" else "compra"
            sl = ent + riesgo if lado == "venta" else ent - riesgo; ambos = False
        sg = 1 if lado == "compra" else -1
        obj = ent + sg * tp * riesgo if tp else None
        p_sal, motivo, i_sal = C[-1], "cierre", len(s) - 1
        mejor = ent
        for j in range(i_ent, len(s)):
            if j > i_ent:                                                  # gestión con el extremo de la vela anterior
                mejor = max(mejor, H[j - 1]) if sg == 1 else min(mejor, L[j - 1])
                avance = sg * (mejor - ent) / riesgo
                if be is not None and avance >= be:
                    sl = max(sl, ent) if sg == 1 else min(sl, ent)
                if trail is not None and avance >= trail[0]:
                    nuevo = mejor - sg * trail[1] * riesgo
                    sl = max(sl, nuevo) if sg == 1 else min(sl, nuevo)
            if ((L[j] <= sl) if sg == 1 else (H[j] >= sl)) or (j == i_ent and ambos):
                p_sal, motivo, i_sal = ((min(O[j], sl) if sg == 1 else max(O[j], sl)) if j > i_ent else sl), "SL", j; break
            if obj is not None and ((H[j] >= obj) if sg == 1 else (L[j] <= obj)):
                p_sal, motivo, i_sal = ((max(O[j], obj) if sg == 1 else min(O[j], obj)) if j > i_ent else obj), "TP", j; break
        R_bruto = sg * (p_sal - ent) / riesgo
        coste_R = s["coste"].iloc[0] / riesgo
        filas.append([nombre, simbolo, lado, s.index[i_ent], ent, sl, s.index[i_sal], p_sal,
                      riesgo, R_bruto, coste_R, R_bruto - coste_R, motivo])
    return pd.DataFrame(filas, columns=COLUMNAS)


if __name__ == "__main__":
    print(resumen(simular(cargar("DE40", "M5"))))