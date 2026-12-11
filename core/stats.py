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


def control_azar(df_sen, simular, ops_real, n=50, seed=0):
    """Mismas salidas y mismo filtro, pero entrando en velas al azar ("comprar sin la señal").
    Devuelve el E_R de cada simulación y el p-valor de la estrategia frente al azar."""
    rng = np.random.default_rng(seed)
    duracion = (ops_real.t_salida - ops_real.t_entrada).mean() / (df_sen.index[1] - df_sen.index[0])
    libres = df_sen["filtro"].sum() - len(ops_real) * duracion       # velas disponibles para entrar
    prob = len(ops_real) / max(libres, 1)                             # prob. de entrar por vela
    e_azar = []
    for _ in range(n):
        mask = rng.random(len(df_sen)) < prob
        e_azar.append(simular(df_sen, aleatorio=mask)["R_neto"].mean())
    e_azar = np.array(e_azar)
    p = ((e_azar >= ops_real["R_neto"].mean()).sum() + 1) / (n + 1)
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