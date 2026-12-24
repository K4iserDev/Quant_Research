"""Utilidades comunes del motor: indicadores y formato común de resultados."""
import numpy as np
import pandas as pd

COLUMNAS = ["estrategia", "simbolo", "direccion", "t_entrada", "p_entrada", "sl_inicial",
            "t_salida", "p_salida", "riesgo", "R_bruto", "coste_R", "R_neto", "motivo"]


def velas_diarias(df: pd.DataFrame) -> pd.DataFrame:
    """Velas diarias (día de servidor) a partir de velas intradía; quita los días sin datos."""
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    return df.resample("D").agg({c: f for c, f in agg.items() if c in df}).dropna()


def rango_verdadero(d: pd.DataFrame) -> pd.Series:
    """True range: máximo de (high - low, |high - cierre anterior|, |low - cierre anterior|)."""
    h, l, c = d["high"], d["low"], d["close"]
    return pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)


def atr_diario(df: pd.DataFrame, n: int = 14, metodo: str = "sma") -> pd.Series:
    """ATR(n) diario con el valor de AYER en cada fecha (sin mirar el futuro).
    metodo: "sma" (media simple, como iATR de MT5) o "wilder" (media exponencial 1/n)."""
    tr = rango_verdadero(velas_diarias(df))
    atr = tr.rolling(n).mean() if metodo == "sma" else tr.ewm(alpha=1 / n, adjust=False).mean()
    return atr.shift(1)


def adx(d: pd.DataFrame, n: int = 14) -> pd.Series:
    """ADX de Wilder sobre velas (columnas high, low, close)."""
    h, l = d["high"], d["low"]
    up, dn = h.diff(), -l.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)                     # +DM
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)                     # -DM
    tr = rango_verdadero(d)

    def w(x):                                                           # suavizado Wilder
        return pd.Series(x, index=d.index).ewm(alpha=1 / n, adjust=False).mean()

    atr = w(tr)
    pdi, ndi = 100 * w(pdm) / atr, 100 * w(ndm) / atr
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi)
    return w(dx)


def diario(trades: pd.DataFrame) -> pd.Series:
    """Retornos diarios en R (suma de R_neto por día de cierre)."""
    return trades.groupby(trades["t_salida"].dt.normalize())["R_neto"].sum()


def drawdown(equity: pd.Series) -> pd.Series:
    """Caída desde el máximo anterior (0 o negativa). El saldo inicial, 0, también cuenta como máximo: si la primera
    operación pierde, esa pérdida ya es drawdown."""
    return equity - equity.cummax().clip(lower=0)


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
        "max_DD_R": round(-drawdown(eq).min(), 1),
        "R_por_año": R.groupby(trades.t_salida.dt.year).sum().round(1).to_dict(),
    }


def añadir_swap(trades: pd.DataFrame, spec: dict) -> pd.DataFrame:
    """Suma el swap a R_neto. Rollover a las 00:00 servidor; sin swap en fin de semana.
    spec: swap_l / swap_s; swap_tipo "puntos" (por defecto, × punto) o "pct" (% anual del precio, /360);
    swap_triple: día del cobro triple (2 = miércoles por defecto, 4 = viernes en cripto)."""
    sl, ss = spec.get("swap_l"), spec.get("swap_s")
    if sl is None or ss is None:
        return trades
    t = trades.copy()
    triple = spec.get("swap_triple", 2)
    def noches(a, b):
        dias = pd.date_range(a.normalize(), b.normalize() - pd.Timedelta(days=1), freq="D")  # rollovers cruzados
        return sum(3 if d.weekday() == triple else (1 if d.weekday() < 5 else 0) for d in dias)
    n = np.array([noches(a, b) for a, b in zip(t.t_entrada, t.t_salida)])
    tasa = np.where(t.direccion == "compra", sl, ss)
    if spec.get("swap_tipo") == "pct":
        por_noche = t.p_entrada * tasa / 100 / 360                                           # % anual del precio
    else:
        por_noche = tasa * spec["punto"]                                                     # puntos
    t["R_neto"] = t["R_neto"] + por_noche * n / t["riesgo"]
    return t
