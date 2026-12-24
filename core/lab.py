"""Laboratorio de exploración: probar variantes rápido y registrar cada prueba (cuenta M)."""
import io
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
from core.motor import drawdown
from core.stats import ic_bootstrap

REGISTRO = Path(__file__).resolve().parents[1] / "1_investigacion" / "registro_pruebas.csv"


def probar(ops: pd.DataFrame, linea: str, variante: str, guardar: bool = True) -> pd.Series:
    """Resume una variante en una fila, la añade al registro y la devuelve.
    linea: línea de investigación (p. ej. 'oro_salida'); variante: descripción corta."""
    R = ops["R_neto"]
    n = len(R)
    top = R.sort_values(ascending=False)
    lo, hi = ic_bootstrap(R, n=2000) if n > 10 else (np.nan, np.nan)
    años = R.groupby(ops["t_salida"].dt.year).sum()
    fila = pd.Series({
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "linea": linea,
        "variante": variante,
        "ops": n,
        "E_R": round(R.mean(), 3),
        "IC_bajo": round(lo, 3),
        "t": round(R.mean() / R.std() * np.sqrt(n), 2) if n > 1 else np.nan,
        "total_R": round(R.sum(), 1),
        "sin_top1%": round(top.iloc[max(1, n // 100):].sum(), 1),
        "max_DD_R": round(-drawdown(R.cumsum()).min(), 1),
        "años_pos": f"{(años > 0).sum()}/{len(años)}",
    })
    if guardar and not _ya_registrada(fila):                          # re-ejecutar una celda no suma pruebas
        REGISTRO.parent.mkdir(exist_ok=True)
        pd.DataFrame([fila]).to_csv(REGISTRO, mode="a", header=not REGISTRO.exists(), index=False)
    return fila


def _ya_registrada(fila: pd.Series) -> bool:
    """True si el registro ya tiene una fila con el mismo resultado (todo igual salvo la fecha)."""
    if not REGISTRO.exists():
        return False
    cols = [c for c in fila.index if c != "fecha"]
    previas = pd.read_csv(REGISTRO, dtype=str)[cols]
    csv = pd.DataFrame([fila])[cols].to_csv(index=False)
    nueva = pd.read_csv(io.StringIO(csv), dtype=str)                    # mismo formato que el CSV
    return bool((previas == nueva.iloc[0]).all(axis=1).any())


def registro(linea: str = None) -> pd.DataFrame:
    """Tabla de todas las pruebas (o de una línea), con M acumulado."""
    if not REGISTRO.exists():
        print("M = 0 pruebas (registro vacío)")
        return pd.DataFrame()
    df = pd.read_csv(REGISTRO)
    if linea:
        df = df[df["linea"] == linea]
    print(f"M = {len(df)} pruebas" + (f" en '{linea}'" if linea else ""))
    return df


def t_exigida(M: int) -> float:
    """t mínima según el nº de pruebas (Bonferroni, dos colas al 5 %)."""
    from scipy.stats import norm
    return round(norm.ppf(1 - 0.025 / max(M, 1)), 2)
