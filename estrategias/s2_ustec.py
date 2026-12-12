"""S2 regresión lineal Nasdaq (réplica de Cartera_10_FTMO v2.23, bloque 2). USTEC H1, solo compras.
Tres canales de regresión sobre los cierres H1 cerrados: N = 25, 50 y 100 velas.
Entrada (a la apertura de la vela siguiente): pendiente > 0 y cierre > recta + 1,5 sigma. Hasta 2 posiciones por
canal, con al menos una vela entre entradas del mismo canal.
Stop inicial: 2 × ATR(14) H1 (R). Breakeven a +1R (entrada + spread). Desde +2R, trailing a 1R del máximo.
Salida del canal: si el último cierre queda por debajo de su recta, se cierran sus posiciones a la apertura.
Mantiene varias noches: paga swap (swap_pts por noche y por unidad, en puntos de índice; triple el VIERNES).
Swap FTMO US100.cash (dic-2026): largo -612,51 puntos (= -6,13 puntos de índice por noche), corto -4,89."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import COLUMNAS, resumen

CANALES, SIGMA, POS_CANAL, SL_ATR, BE_R, TRAIL_ACT, TRAIL_DIST = (25, 50, 100), 1.5, 2, 2.0, 1.0, 2.0, 1.0


def velas_h1(df: pd.DataFrame) -> pd.DataFrame:
    h = df.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last",
                               "spread": "first", "coste": "first"}).dropna()
    tr = pd.concat([h.high - h.low, (h.high - h.close.shift()).abs(), (h.low - h.close.shift()).abs()], axis=1).max(axis=1)
    h["atr"] = tr.rolling(14).mean()                                   # iATR de MT5: media simple
    return h


def regresion(y: np.ndarray):
    """Recta de mínimos cuadrados sobre y (y[0] el más antiguo): pendiente, valor en la última vela y sigma."""
    n = len(y); x = np.arange(n); xm = (n - 1) / 2
    b = ((x - xm) * y).sum() / ((x - xm) ** 2).sum(); a = y.mean() - b * xm
    res = y - (a + b * x)
    return b, a + b * (n - 1), np.sqrt((res ** 2).mean())


def noches(t0, t1, triple=4):
    dias = pd.date_range(t0.normalize(), t1.normalize() - pd.Timedelta(days=1), freq="D")
    return sum(3 if d.weekday() == triple else (1 if d.weekday() < 5 else 0) for d in dias)


def simular(df: pd.DataFrame, nombre="S2 USTEC", simbolo="USTEC", canales=CANALES, sigma=SIGMA, pos_canal=POS_CANAL,
            sl_atr=SL_ATR, be=BE_R, trail=(TRAIL_ACT, TRAIL_DIST), salida_recta=True, swap_pts=None, swap_frac=-6.1251 / 26317,
            aleatorio=None, prob=0.05, cerrar_viernes=None, horas=None, max_vol=None, sma_d1=None,
            margen_salida=0.0) -> pd.DataFrame:
    """swap_frac: swap por noche como fracción del precio de entrada (por defecto el de FTMO hoy: -6,13 puntos con
               el Nasdaq en 26.317 = -0,023 %/noche ≈ -8,5 % anual). Escala con el precio, más realista que fijo.
    swap_pts: alternativa en puntos fijos por noche (ignora swap_frac); swap_frac=None y swap_pts=None = sin swap.
    aleatorio: np.random.Generator -> control: en vez de la señal, entra al azar (probabilidad 'prob' por vela y
               canal) con las mismas salidas. Sirve para separar el edge de la subida del índice (beta).
    cerrar_viernes: None (real) o hora "HH:MM" del servidor -> el viernes a esa hora cierra todo y no abre más
                    hasta el lunes (evita el swap triple del fin de semana).
    horas: None (real) o (inicio, fin) en horas del servidor -> solo abre si la vela de entrada empieza en ese tramo
           (p. ej. (16, 23) = sesión cash de NY).
    max_vol: None (real) o k -> no abre si el ATR H1 actual supera k veces su media de 100 velas (latigazos).
    sma_d1: None (real) o N -> solo abre si el cierre diario de ayer está por encima de su media de N días.
    margen_salida: 0 (real) o k -> la salida del canal exige cerrar por debajo de recta - k·sigma."""
    h = velas_h1(df)
    O, H, L, C, A, SP, CO = (h[c].values for c in ("open", "high", "low", "close", "atr", "spread", "coste"))
    idx = h.index
    vol_rel = pd.Series(A, index=idx) / pd.Series(A, index=idx).rolling(100).mean()
    VR = vol_rel.values
    if sma_d1:
        cd = df["close"].resample("D").last().dropna()
        ok_sma = (cd > cd.rolling(sma_d1).mean()).shift(1).reindex(idx.normalize()).values
    abiertas = {n: [] for n in canales}                                 # posiciones por canal
    ultima = {n: -10 for n in canales}                                  # índice de la última entrada
    filas = []

    def cerrar(p, i, precio, motivo):
        R_bruto = (precio - p["ent"]) / p["R"]
        sw = 0.0
        if swap_pts is not None:
            sw = swap_pts * noches(idx[p["i"]], idx[i]) / p["R"]
        elif swap_frac is not None:
            sw = swap_frac * p["ent"] * noches(idx[p["i"]], idx[i]) / p["R"]
        filas.append([nombre, simbolo, "compra", idx[p["i"]], p["ent"], p["sl0"], idx[i], precio, p["R"],
                      R_bruto, p["coste"] / p["R"], R_bruto - p["coste"] / p["R"] + sw, motivo, p["canal"]])

    h_vie = int(cerrar_viernes[:2]) if cerrar_viernes else None
    for i in range(max(canales) + 2, len(h)):
        if h_vie is not None and idx[i].weekday() == 4 and idx[i].hour >= h_vie:
            for n in canales:                                           # viernes: cierra todo y no abre
                for p in abiertas[n]:
                    cerrar(p, i, O[i], "viernes")
                abiertas[n] = []
            continue
        # 1) gestión con las velas cerradas: BE y trailing (se aplica a la apertura de la vela i)
        for n in canales:
            for p in list(abiertas[n]):
                mejor = H[p["i"]:i].max(); g = (mejor - p["ent"]) / p["R"]
                nuevo = p["sl"]
                if be and g >= be:
                    nuevo = max(nuevo, p["ent"] + SP[i])
                if trail and g >= trail[0]:
                    nuevo = max(nuevo, mejor - trail[1] * p["R"])
                p["sl"] = nuevo
                if p["sl"] >= O[i]:                                     # el stop nuevo ya está por encima: cierra
                    cerrar(p, i, O[i], "trailing"); abiertas[n].remove(p)
        # 2) cada canal: salida bajo la recta y entrada
        for n in canales:
            b, recta, sg = regresion(C[i - n:i])
            c1 = C[i - 1]
            if abiertas[n] and salida_recta and c1 < recta - margen_salida * sg:
                for p in abiertas[n]:
                    cerrar(p, i, O[i], "recta")
                abiertas[n] = []
                continue
            senal = (aleatorio.random() < prob) if aleatorio is not None else (b > 0 and c1 - recta > sigma * sg)
            if senal and horas and not (horas[0] <= idx[i].hour < horas[1]):
                senal = False
            if senal and max_vol and not (VR[i - 1] <= max_vol):
                senal = False
            if senal and sma_d1 and not (ok_sma[i] == True):
                senal = False
            if senal and len(abiertas[n]) < pos_canal and i - ultima[n] >= 2:
                atr = A[i - 2]
                if np.isnan(atr) or atr <= 0:
                    continue
                R = sl_atr * atr
                abiertas[n].append({"i": i, "ent": O[i], "R": R, "sl": O[i] - R, "sl0": O[i] - R,
                                    "coste": CO[i], "canal": n})
                ultima[n] = i
        # 3) stops tocados dentro de la vela i (peor caso: el stop se ejecuta)
        for n in canales:
            for p in list(abiertas[n]):
                if L[i] <= p["sl"]:
                    precio = min(O[i], p["sl"]) if O[i] < p["sl"] else p["sl"]
                    cerrar(p, i, precio, "SL" if p["sl"] < p["ent"] else "BE/trailing")
                    abiertas[n].remove(p)
    t = pd.DataFrame(filas, columns=COLUMNAS + ["canal"])
    return t.sort_values("t_entrada").reset_index(drop=True)


if __name__ == "__main__":
    t = simular(cargar("USTEC", "M5"))
    print(resumen(t))