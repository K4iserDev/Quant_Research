"""Velas a medida para los tests: cada caso dibuja a mano el camino del precio y sabe qué debe salir."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def velas():
    """Fábrica de velas planas en 'precio'. cambios: {hora: (open, high, low, close)}."""
    def crear(inicio, fin, precio, cambios=None, minutos=5, coste=0.0, spread=0.0):
        idx = pd.date_range(inicio, fin, freq=f"{minutos}min", inclusive="left")
        df = pd.DataFrame(float(precio), index=idx, columns=["open", "high", "low", "close"])
        for hora, ohlc in (cambios or {}).items():
            assert pd.Timestamp(hora) in idx, f"{hora} no está en las velas del test"
            df.loc[pd.Timestamp(hora), ["open", "high", "low", "close"]] = [float(x) for x in ohlc]
        df["spread_pts"], df["spread"], df["coste"] = 0, float(spread), float(coste)
        return df
    return crear
