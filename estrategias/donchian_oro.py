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
    """Añade el nivel de entrada, el nivel de trailing y el filtro ADX (todo con datos pasados)."""
    df = df.copy()
    df["nivel"] = df["high"].rolling(n_ent).max().shift(1)          # máximo de las N_ENT velas anteriores
    df["trail"] = df["low"].rolling(n_sal).min().shift(1)           # mínimo de las N_SAL velas anteriores
    d = df.resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    adx_ayer = adx(d).shift(1)                                       # ADX del día anterior
    df["filtro"] = (adx_ayer.reindex(df.index.normalize()).values > adx_min) if adx_min else True
    return df


def simular(df: pd.DataFrame, nombre="Donchian oro", simbolo="XAUUSD", aleatorio=None) -> pd.DataFrame:
    """Recorre las velas y devuelve las operaciones en el formato común (precios bid).
    aleatorio: array booleano opcional; si se pasa, entra a mercado en esas velas en vez de en la ruptura
    (control "comprar al azar" con la misma salida)."""
    o, h, l = df["open"].values, df["high"].values, df["low"].values
    nivel, trail = df["nivel"].values, df["trail"].values
    filtro, coste, t = df["filtro"].values, df["coste"].values, df.index
    ops, dentro = [], False
    for i in range(len(df)):
        if not dentro:
            if aleatorio is not None:                                # control: entrada al azar
                senal = aleatorio[i] and filtro[i] and trail[i] < o[i]
                ent = o[i]
            else:                                                    # estrategia: ruptura del máximo
                senal = filtro[i] and not np.isnan(nivel[i]) and h[i] >= nivel[i] and trail[i] < nivel[i]
                ent = max(o[i], nivel[i]) if senal else 0.0          # Buy Stop (con hueco, en la apertura)
            if senal:
                sl0 = sl = trail[i]
                i_ent, dentro = i, True
                if l[i] <= sl:                                       # peor caso: SL en la misma vela
                    ops.append((i_ent, ent, sl0, i, min(o[i], sl), "SL misma vela", coste[i_ent]))
                    dentro = False
            continue
        sl = max(sl, trail[i])                                       # trailing: solo sube
        if l[i] <= sl:
            ops.append((i_ent, ent, sl0, i, min(o[i], sl), "SL/trailing", coste[i_ent]))
            dentro = False
    r = pd.DataFrame(ops, columns=["i_ent", "p_entrada", "sl_inicial", "i_sal", "p_salida", "motivo", "coste"])
    r["t_entrada"], r["t_salida"] = t[r.i_ent], t[r.i_sal]
    r["riesgo"] = r.p_entrada - r.sl_inicial                         # R en precio
    r["R_bruto"] = (r.p_salida - r.p_entrada) / r.riesgo
    r["coste_R"] = r.coste / r.riesgo
    r["R_neto"] = r.R_bruto - r.coste_R
    r["estrategia"], r["simbolo"], r["direccion"] = nombre, simbolo, "compra"
    return r[COLUMNAS]


if __name__ == "__main__":
    ops = simular(señales(cargar("XAUUSD", "M5")))
    for k, v in resumen(ops).items():
        print(f"{k:>12}: {v}")