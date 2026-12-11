"""Hipótesis C: en el oro, con ADX > 20, ¿importa la entrada o basta con el trailing de 144?
Tres entradas (M = 3), misma salida y mismo filtro que Donchian oro."""
import numpy as np
import pandas as pd
from estrategias.donchian_oro import señales, simular

VARIANTES = ["ruptura", "apertura_dia", "cruce_media"]


def mascara(sen: pd.DataFrame, variante: str):
    """Velas en las que se entra a mercado en la apertura (None = ruptura con Buy Stop)."""
    if variante == "ruptura":
        return None
    if variante == "apertura_dia":                                   # primera vela de cada día
        dia = sen.index.normalize()
        return np.r_[True, dia[1:] != dia[:-1]]
    if variante == "cruce_media":                                    # cierre cruza por encima de la SMA 288
        sma = sen["close"].rolling(288).mean()
        cruce = (sen["close"] > sma) & (sen["close"].shift(1) <= sma.shift(1))
        return cruce.shift(1, fill_value=False).values               # entra en la vela siguiente
    raise ValueError(variante)


def ejecutar(df: pd.DataFrame, variante: str, **kw) -> pd.DataFrame:
    """Señales + simulación de una variante de entrada."""
    sen = señales(df, **kw)
    return simular(sen, nombre=f"Oro ADX {variante}", aleatorio=mascara(sen, variante))