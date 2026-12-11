"""Donchian oro: XAUUSD M5, solo compras.
Entrada: Buy Stop en el máximo de las últimas N_ENT velas.
Salida: SL + trailing en el mínimo de las últimas N_SAL velas (solo sube). Sin TP.
Filtro: ADX(14) diario del día anterior > ADX_MIN. Una operación a la vez."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import COLUMNAS, adx, resumen

N_ENT, N_SAL, ADX_MIN = 288, 144, 20


def señales(df: pd.DataFrame, n_ent=N_ENT, n_sal=N_SAL, adx_min=ADX_MIN) -> pd.DataFrame:
    """Niveles de entrada y de trailing para ambos lados y filtro ADX (todo con datos pasados)."""
    df = df.copy()
    df["nivel"] = df["high"].rolling(n_ent).max().shift(1)          # máximo N_ENT velas (entrada compra)
    df["trail"] = df["low"].rolling(n_sal).min().shift(1)           # mínimo N_SAL velas (trailing compra)
    df["nivel_v"] = df["low"].rolling(n_ent).min().shift(1)         # mínimo N_ENT velas (entrada venta)
    df["trail_v"] = df["high"].rolling(n_sal).max().shift(1)        # máximo N_SAL velas (trailing venta)
    d = df.resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    adx_ayer = adx(d).shift(1)                                       # ADX del día anterior
    df["filtro"] = (adx_ayer.reindex(df.index.normalize()).values > adx_min) if adx_min else True
    return df


def simular(df: pd.DataFrame, nombre="Donchian oro", simbolo="XAUUSD", aleatorio=None,
            lado="compra", tp=None) -> pd.DataFrame:
    """Recorre las velas y devuelve las operaciones en el formato común (precios bid).
    lado: 'compra' o 'venta'. tp: take profit en múltiplos de R (None = sin TP).
    aleatorio: array booleano opcional para entrar a mercado en esas velas en vez de en la
    ruptura (control contra el azar)."""
    s = 1 if lado == "compra" else -1                                # signo de la operación
    o = df["open"].values
    lejos = df["high"].values if s == 1 else df["low"].values        # extremo a favor (ruptura y TP)
    contra = df["low"].values if s == 1 else df["high"].values       # extremo en contra (SL)
    nivel = (df["nivel"] if s == 1 else df["nivel_v"]).values
    trail = (df["trail"] if s == 1 else df["trail_v"]).values
    filtro, coste, t = df["filtro"].values, df["coste"].values, df.index
    ops, dentro = [], False
    for i in range(len(df)):
        if not dentro:
            if aleatorio is not None:                                # control: entrada al azar
                senal = aleatorio[i] and filtro[i] and s * (o[i] - trail[i]) > 0
                ent = o[i]
            else:                                                    # ruptura del nivel
                senal = (filtro[i] and not np.isnan(nivel[i]) and s * (lejos[i] - nivel[i]) >= 0
                         and s * (nivel[i] - trail[i]) > 0)
                ent = (max(o[i], nivel[i]) if s == 1 else min(o[i], nivel[i])) if senal else 0.0
            if senal:
                sl0 = sl = trail[i]
                obj = ent + s * tp * abs(ent - sl0) if tp else None  # objetivo a tp·R
                i_ent, dentro = i, True
                if s * (contra[i] - sl) <= 0:                        # peor caso: SL en la misma vela
                    sal = min(o[i], sl) if s == 1 else max(o[i], sl)
                    ops.append((i_ent, ent, sl0, i, sal, "SL misma vela", coste[i_ent]))
                    dentro = False
            continue
        sl = max(sl, trail[i]) if s == 1 else min(sl, trail[i])      # trailing: solo a favor
        if s * (contra[i] - sl) <= 0:                                # SL primero (peor caso)
            sal = min(o[i], sl) if s == 1 else max(o[i], sl)
            ops.append((i_ent, ent, sl0, i, sal, "SL/trailing", coste[i_ent]))
            dentro = False
        elif obj is not None and s * (lejos[i] - obj) >= 0:          # take profit
            sal = max(o[i], obj) if s == 1 else min(o[i], obj)
            ops.append((i_ent, ent, sl0, i, sal, "TP", coste[i_ent]))
            dentro = False
    r = pd.DataFrame(ops, columns=["i_ent", "p_entrada", "sl_inicial", "i_sal", "p_salida", "motivo", "coste"])
    r["t_entrada"], r["t_salida"] = t[r.i_ent], t[r.i_sal]
    r["riesgo"] = s * (r.p_entrada - r.sl_inicial)                   # R en precio
    r["R_bruto"] = s * (r.p_salida - r.p_entrada) / r.riesgo
    r["coste_R"] = r.coste / r.riesgo
    r["R_neto"] = r.R_bruto - r.coste_R
    r["estrategia"], r["simbolo"], r["direccion"] = nombre, simbolo, lado
    return r[COLUMNAS]


if __name__ == "__main__":
    ops = simular(señales(cargar("XAUUSD", "M5")))
    for k, v in resumen(ops).items():
        print(f"{k:>12}: {v}")