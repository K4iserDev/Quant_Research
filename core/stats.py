"""Estadística común: controles contra el azar, MCPT e intervalo de confianza por bootstrap.
Todo trabaja sobre el formato común de operaciones (columna R_neto)."""
import numpy as np
import pandas as pd


def ic_bootstrap(R, n=5000, bloque=1, seed=0):
    """IC 95 % de la media de R remuestreando (por bloques si bloque > 1)."""
    R = np.asarray(R); rng = np.random.default_rng(seed)
    N = len(R); k = int(np.ceil(N / bloque)); medias = np.empty(n)
    for i in range(n):
        s = rng.integers(0, N - bloque + 1, k)                       # inicios de bloque
        idx = (s[:, None] + np.arange(bloque)).ravel()[:N]
        medias[i] = R[idx].mean()
    return np.percentile(medias, [2.5, 97.5])


def control_azar(df_sen, simular, ops_real, n=50, seed=0, col="R_neto"):
    """Mismas salidas y mismo filtro, pero entrando en velas al azar ("comprar sin la señal").
    La probabilidad de entrada se calibra para que el azar haga el mismo nº de operaciones que la estrategia.
    Devuelve el E_R de cada simulación y el p-valor de la estrategia frente al azar."""
    rng = np.random.default_rng(seed)
    objetivo = len(ops_real)
    lo, hi = 1e-6, 1.0
    for _ in range(14):                                               # bisección sobre la probabilidad
        prob = (lo * hi) ** 0.5
        k = len(simular(df_sen, aleatorio=rng.random(len(df_sen)) < prob))
        lo, hi = (prob, hi) if k < objetivo else (lo, prob)
    e_azar = []
    for _ in range(n):
        mask = rng.random(len(df_sen)) < prob
        e_azar.append(simular(df_sen, aleatorio=mask)[col].mean())
    e_azar = np.array(e_azar)
    p = ((e_azar >= ops_real[col].mean()).sum() + 1) / (n + 1)
    return e_azar, p


def permutar_velas(df, seed=0):
    """Mercado falso: baraja los huecos entre velas y el cuerpo de cada vela (en log).
    Conserva volatilidad, colas y deriva total; destruye cualquier patrón temporal."""
    rng = np.random.default_rng(seed)
    lo, lh, ll, lc = (np.log(df[c].values) for c in ("open", "high", "low", "close"))
    gap = lo[1:] - lc[:-1]                                            # apertura - cierre anterior
    hi, lw, cu = lh[1:] - lo[1:], ll[1:] - lo[1:], lc[1:] - lo[1:]    # vela relativa a su apertura
    p1, p2 = rng.permutation(len(gap)), rng.permutation(len(gap))
    gap, hi, lw, cu = gap[p1], hi[p2], lw[p2], cu[p2]
    c = np.concatenate([[lc[0]], lc[0] + np.cumsum(gap + cu)])        # cierres nuevos
    o = np.concatenate([[lo[0]], c[:-1] + gap])
    out = df.copy()
    out["open"], out["close"] = np.exp(o), np.exp(c)
    out["high"] = np.exp(np.concatenate([[lh[0]], o[1:] + hi]))
    out["low"] = np.exp(np.concatenate([[ll[0]], o[1:] + lw]))
    return out


def mcpt(df, pipeline, metrica_real, n=100):
    """Test de permutación: ejecuta la estrategia completa en n mercados falsos.
    pipeline(df) -> E_R. Devuelve los resultados permutados y el p-valor."""
    res = np.array([pipeline(permutar_velas(df, seed=s)) for s in range(n)])
    p = ((res >= metrica_real).sum() + 1) / (n + 1)
    return res, p

def permutar_por_hora(df, seed=0):
    """Mercado falso para estrategias intradía: baraja las velas entre días, dentro de la misma hora del día.
    Conserva el perfil intradía de volatilidad (p. ej. rango asiático tranquilo y expansión en Londres/NY)
    y destruye la continuidad de la dirección. Más exigente que permutar_velas para estrategias horarias."""
    rng = np.random.default_rng(seed)
    lo, lh, ll, lc = (np.log(df[c].values) for c in ("open", "high", "low", "close"))
    gap = np.r_[0.0, lo[1:] - lc[:-1]]                                # apertura - cierre anterior
    hi, lw, cu = lh - lo, ll - lo, lc - lo                            # vela relativa a su apertura
    franja = (df.index.hour * 60 + df.index.minute).values           # minuto del día
    idx = np.arange(len(df))
    for f in np.unique(franja):
        m = np.where(franja == f)[0]
        idx[m] = m[rng.permutation(len(m))]
    gap, hi, lw, cu = gap[idx], hi[idx], lw[idx], cu[idx]
    gap[0] = 0.0
    c = lc[0] - cu[0] + np.cumsum(gap + cu)                           # cierres nuevos (el primero no cambia)
    o = c - cu
    out = df.copy()
    out["open"], out["close"] = np.exp(o), np.exp(c)
    out["high"], out["low"] = np.exp(o + hi), np.exp(o + lw)
    return out