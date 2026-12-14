"""Overnight Bias ORB (reglas del vídeo de Matteo Cantié, NQ 15 min).

Hora servidor = CT + 8 (NY+7).
  Rango nocturno: 23:00 CT (07:00 srv) -> 08:30 CT (16:30 srv)
  Sesgo: apertura 16:30 srv en el tercio alto -> solo largos; tercio bajo -> solo cortos; medio -> no opera
  Opening range: vela M15 16:30-16:45 srv
  Entrada: primera M15 que CIERRA fuera del OR en la dirección del sesgo con ADX(14) M15 > 20,
           se entra en la apertura de la vela siguiente. 1 operación al día.
  SL = 0,3 x media de 15 sesiones del rango verdadero diario; TP = 3 x SL; cierre 14:30 CT (22:30 srv)
Resultado en R (coste incluido). SL/TP resueltos en M5, peor caso si ambos en la misma vela.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.datos import cargar, SPECS


def adx(df, n=14):
    """ADX de Wilder."""
    h, l, c = df.high, df.low, df.close
    up, dn = h.diff(), -l.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    a = 1 / n
    atr = tr.ewm(alpha=a, adjust=False).mean()
    pdi = 100 * pd.Series(pdm, df.index).ewm(alpha=a, adjust=False).mean() / atr
    mdi = 100 * pd.Series(mdm, df.index).ewm(alpha=a, adjust=False).mean() / atr
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi)
    return dx.ewm(alpha=a, adjust=False).mean()


def simular(df5, simbolo="USTEC", sesgo=True, adx_min=20, sl_frac=0.3, tp_mult=3.0,
            ini_rango="07:00", apertura="16:30", fin_or="16:45", salida="22:30",
            aleatorio=None, coste_mult=1.0, rng=None):
    """sesgo=False: opera la primera ruptura en cualquier dirección (control).
    aleatorio: si se da, invierte la dirección al azar con esa probabilidad (control placebo)."""
    s = SPECS[simbolo]
    coste = (s["suelo"] + s["slippage"]) * coste_mult
    m15 = df5.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    m15["adx"] = adx(m15)
    d1 = df5.resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    tr = pd.concat([d1.high - d1.low, (d1.high - d1.close.shift()).abs(),
                    (d1.low - d1.close.shift()).abs()], axis=1).max(axis=1)
    atr15 = tr.rolling(15).mean().shift(1)                      # solo sesiones anteriores
    rng = rng or np.random.default_rng(0)
    ops = []
    for dia, g5 in df5.groupby(df5.index.normalize()):
        if dia.weekday() > 4 or dia not in atr15.index or np.isnan(atr15.get(dia, np.nan)):
            continue
        noche = g5.between_time(ini_rango, "16:29")
        ab = g5.at_time(apertura)
        if len(noche) < 50 or ab.empty:
            continue
        hi, lo, o = noche.high.max(), noche.low.min(), ab.open.iloc[0]
        pos = (o - lo) / (hi - lo) if hi > lo else 0.5
        lado = 1 if pos >= 2 / 3 else (-1 if pos <= 1 / 3 else 0)
        if sesgo and lado == 0:
            continue
        g15 = m15.loc[dia + pd.Timedelta(apertura + ":00"): dia + pd.Timedelta(salida + ":00")]
        if len(g15) < 3:
            continue
        orh, orl = g15.high.iloc[0], g15.low.iloc[0]
        entrada = None
        for i in range(1, len(g15) - 1):
            b = g15.iloc[i]
            if b.adx <= adx_min:
                continue
            up, down = b.close > orh, b.close < orl
            if sesgo:
                ok = (lado == 1 and up) or (lado == -1 and down)
                d = lado
            else:
                ok = up or down
                d = 1 if up else -1
            if ok:
                entrada = (g15.index[i + 1], g15.open.iloc[i + 1], d)
                break
        if entrada is None:
            continue
        t0, p0, d = entrada
        if aleatorio is not None and rng.random() < aleatorio:
            d = -d
        r = sl_frac * atr15[dia]
        sl, tp = p0 - d * r, p0 + d * tp_mult * r
        tramo = g5.loc[t0: dia + pd.Timedelta(salida + ":00") - pd.Timedelta("5min")]
        px, motivo = None, "tiempo"
        for _, b in tramo.iterrows():
            toca_sl = (b.low <= sl) if d > 0 else (b.high >= sl)
            toca_tp = (b.high >= tp) if d > 0 else (b.low <= tp)
            if toca_sl:
                px, motivo = sl, "sl"
                break
            if toca_tp:
                px, motivo = tp, "tp"
                break
        if px is None:
            px = tramo.close.iloc[-1] if len(tramo) else p0
        R = (d * (px - p0) - coste) / r
        ops.append(dict(dia=dia, lado=d, pos=pos, entrada=t0, R=R, motivo=motivo, riesgo=r,
                        ret_pct=(d * (px - p0) - coste) / p0 * 100))
    return pd.DataFrame(ops)


def resumen(o):
    if o.empty:
        return {}
    gan, per = o.R[o.R > 0].sum(), -o.R[o.R < 0].sum()
    return dict(n=len(o), E=o.R.mean(), t=o.R.mean() / o.R.std() * np.sqrt(len(o)),
                acierto=(o.R > 0).mean() * 100, PF=gan / per if per else np.inf, total=o.R.sum())