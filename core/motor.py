"""Utilidades comunes del motor: indicadores y formato común de resultados."""
import numpy as np
import pandas as pd

COLUMNAS = ["estrategia", "simbolo", "direccion", "t_entrada", "p_entrada", "sl_inicial",
            "t_salida", "p_salida", "riesgo", "R_bruto", "coste_R", "R_neto", "motivo"]


def adx(d: pd.DataFrame, n: int = 14) -> pd.Series:
    """ADX de Wilder sobre velas (columnas high, low, close)."""
    h, l, c = d["high"], d["low"], d["close"]
    up, dn = h.diff(), -l.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)                     # +DM
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)                     # -DM
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    w = lambda x: pd.Series(x, index=d.index).ewm(alpha=1 / n, adjust=False).mean()   # suavizado Wilder
    atr = w(tr)
    pdi, ndi = 100 * w(pdm) / atr, 100 * w(ndm) / atr
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi)
    return w(dx)


def diario(trades: pd.DataFrame) -> pd.Series:
    """Retornos diarios en R (suma de R_neto por día de cierre)."""
    return trades.groupby(trades["t_salida"].dt.normalize())["R_neto"].sum()


def resumen(trades: pd.DataFrame) -> dict:
    """Métricas básicas de una lista de operaciones en formato común."""
    R = trades["R_neto"]
    eq = R.cumsum()
    return {
        "operaciones": len(R),
        "ops_año": round(len(R) / ((trades.t_salida.max() - trades.t_entrada.min()).days / 365.25), 1),
        "E_R": round(R.mean(), 4),
        "t": round(R.mean() / R.std() * np.sqrt(len(R)), 2),
        "win_rate_%": round((R > 0).mean() * 100, 1),
        "PF": round(R[R > 0].sum() / -R[R < 0].sum(), 2),
        "total_R": round(R.sum(), 1),
        "max_DD_R": round((eq.cummax() - eq).max(), 1),
        "R_por_año": R.groupby(trades.t_salida.dt.year).sum().round(1).to_dict(),
    }

def añadir_swap(trades: pd.DataFrame, swap_l, swap_s, punto: float) -> pd.DataFrame:
    """Suma el swap a R_neto. Swap en puntos por noche (rollover a las 00:00 servidor),
    triple el miércoles, sin swap en fin de semana. Si el swap es None, no hace nada."""
    if swap_l is None or swap_s is None:
        return trades
    t = trades.copy()
    def noches(a, b):
        dias = pd.date_range(a.normalize(), b.normalize() - pd.Timedelta(days=1), freq="D")   # días cuyo rollover se cruza
        return sum(3 if d.weekday() == 2 else (1 if d.weekday() < 5 else 0) for d in dias)
    n = np.array([noches(a, b) for a, b in zip(t.t_entrada, t.t_salida)])
    sw = np.where(t.direccion == "compra", swap_l, swap_s) * punto * n                         # swap total en precio
    t["R_neto"] = t["R_neto"] + sw / t["riesgo"]
    return t