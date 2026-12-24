"""Simulación de Montecarlo del FTMO Challenge 2-Step a partir de la serie diaria de la cartera (en % de la cuenta).

La usa herramientas/grafico_montecarlo.py, que explica el modelo. Está aparte para poder comprobarla con tests."""
import numpy as np

N, BLOQUE, SEED = 10_000, 10, 0           # trayectorias, días por bloque, semilla
DIAS_AÑO, HORIZONTE = 252, 1000           # un año de trading; máximo por fase (si no acaba, no aprueba)
OBJETIVOS = (10.0, 5.0)                   # fase 1 y verificación (% del capital inicial)
MIN_DIAS = 4
RECORTES = ((-2.0, 0.50), (-4.0, 0.25))   # (pérdida sobre el balance inicial, factor de riesgo)
CORTE_DIARIO, CORTE_TOTAL = -4.0, -9.0    # cortes propios, antes de los límites de FTMO (-5 % y -10 %)


def recortar_edge(r: np.ndarray, edge: float) -> np.ndarray:
    """Baja la media diaria hasta conservar solo 'edge' de la ganancia media; la volatilidad no cambia."""
    return r - (1 - edge) * r.mean()


def paso(eq: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Resultado del día con los recortes por pérdidas y el corte diario."""
    f = np.ones_like(eq)
    for nivel, factor in RECORTES:
        f[eq <= nivel] = factor
    return np.maximum(x * f, CORTE_DIARIO)


def trayectorias(r: np.ndarray, dias: int, rng) -> np.ndarray:
    """Equity acumulada (N x dias), remuestreando bloques consecutivos de la serie real."""
    eq, out = np.zeros(N), np.empty((N, dias))
    for d in range(dias):
        if d % BLOQUE == 0:
            ini = rng.integers(0, len(r) - BLOQUE + 1, N)
        eq = eq + paso(eq, r[ini + d % BLOQUE])
        out[:, d] = eq
    return out


def fase(r: np.ndarray, objetivo: float, rng) -> tuple[np.ndarray, np.ndarray]:
    """Resultado de una fase por trayectoria: 1 aprueba, -1 suspende, 0 sin resolver; y días usados."""
    eq, res, dias = np.zeros(N), np.zeros(N, int), np.full(N, HORIZONTE)
    viva = np.ones(N, bool)
    for d in range(HORIZONTE):
        if d % BLOQUE == 0:
            ini = rng.integers(0, len(r) - BLOQUE + 1, N)
        eq = np.where(viva, eq + paso(eq, r[ini + d % BLOQUE]), eq)
        falla = viva & (eq <= CORTE_TOTAL)
        aprueba = viva & ~falla & (eq >= objetivo) & (d + 1 >= MIN_DIAS)
        res[falla], res[aprueba] = -1, 1
        dias[falla | aprueba] = d + 1
        viva &= ~(falla | aprueba)
        if not viva.any():
            break
    return res, dias


def challenge(r: np.ndarray) -> dict:
    """Probabilidades del challenge completo (fase 1 + verificación)."""
    rng = np.random.default_rng(SEED)
    r1, d1 = fase(r, OBJETIVOS[0], rng)
    r2, d2 = fase(r, OBJETIVOS[1], rng)
    ok = (r1 == 1) & (r2 == 1)
    return {"total": ok.mean(), "suspende": ((r1 == -1) | ((r1 == 1) & (r2 == -1))).mean(),
            "en_un_año": (ok & (d1 + d2 <= DIAS_AÑO)).mean(),
            "dias_total": np.median((d1 + d2)[ok]) if ok.any() else np.nan}
