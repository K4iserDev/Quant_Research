"""Réplica (por comportamiento) de un EA comercial de ruptura de rango para XAUUSD y USDJPY. Uso personal.
Rango [ini, fin) en hora servidor. Tras 'fin' y hasta 'limite', entra a mercado cuando el precio rompe el máximo
(compra) o el mínimo (venta). Cada lado una vez al día: si la primera sale por SL, la ruptura contraria puede
entrar (stop and reverse). SL: extremo opuesto del rango ('opuesto') o a sl_pct % del precio ('pct'). Sin TP.
Cierre a la hora 'salida'. Filtro principal (deducido de sus operaciones): solo opera si el CUERPO de la vela
diaria de ayer |cierre - apertura| es menor que max_cuerpo_pct % del precio (día tranquilo -> ruptura hoy).
Opcionales: rango de ayer / media 20 días < max_ayer_atr; rango de ayer % < max_ayer_pct.
Peor caso intrabarra: SL antes que nada."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import COLUMNAS, resumen, velas_diarias

PRESETS = {
    "USDJPY": dict(ini="01:05", fin="06:40", limite="16:40", salida="18:20", sl="opuesto", sl_pct=None,
                   max_cuerpo_pct=0.35, max_ayer_atr=None, max_ayer_pct=None),
    "XAUUSD": dict(ini="02:20", fin="07:00", limite="12:20", salida="22:55", sl="pct", sl_pct=1.0,
                   max_cuerpo_pct=0.62, max_ayer_atr=None, max_ayer_pct=None),
}


def simular(df: pd.DataFrame, nombre="Rango Asia", simbolo="USDJPY", aleatorio=None, **cambios) -> pd.DataFrame:
    """Recorre los días y devuelve las operaciones en el formato común.
    simbolo: elige el preset (USDJPY o XAUUSD; admite sufijos como 'XAUUSD_duka').
    aleatorio: np.random.Generator -> misma entrada, dirección al revés con probabilidad 0,5 (control).
    cambios: sobrescribe cualquier parámetro del preset (ini, fin, limite, salida, sl, sl_pct, max_cuerpo_pct,
             max_ayer_atr, max_ayer_pct)."""
    p = {**PRESETS[simbolo.split("_")[0]], **cambios}
    D = velas_diarias(df)
    D = D[D.index.weekday < 5]
    rg = D.high - D.low
    ayer_atr = (rg / rg.rolling(20).mean().shift(1)).shift(1)
    ayer_pct = (rg / D.close * 100).shift(1)
    cuerpo = ((D.close - D.open).abs() / D.open * 100).shift(1)
    filas = []
    for dia, g in df.groupby(df.index.normalize()):
        if dia.weekday() >= 5 or dia not in D.index:
            continue
        r = g.between_time(p["ini"], p["fin"], inclusive="left")
        s = g.between_time(p["fin"], p["salida"], inclusive="left")
        if len(r) < 10 or len(s) < 2:
            continue
        if p.get("max_cuerpo_pct") and not (cuerpo.get(dia, np.nan) < p["max_cuerpo_pct"]):
            continue
        if p["max_ayer_atr"] and not (ayer_atr.get(dia, np.nan) < p["max_ayer_atr"]):
            continue
        if p["max_ayer_pct"] and not (ayer_pct.get(dia, np.nan) < p["max_ayer_pct"]):
            continue
        hi, lo = r.high.max(), r.low.min()
        H, L, O, C, idx = s.high.values, s.low.values, s.open.values, s.close.values, s.index
        lim = (s.index.strftime("%H:%M") < p["limite"]).sum()
        usados, i = set(), 0
        while i < lim and len(usados) < 2:
            lado = None
            for j in range(i, lim):
                up, dn = H[j] >= hi and "c" not in usados, L[j] <= lo and "v" not in usados
                if up or dn:
                    lado = "c" if (up and not dn) or (up and dn and abs(O[j] - hi) <= abs(O[j] - lo)) else "v"
                    i = j
                    break
            if lado is None:
                break
            usados.add(lado)
            sg = 1 if lado == "c" else -1
            ent = max(O[i], hi) if sg == 1 else min(O[i], lo)
            if aleatorio is not None and aleatorio.random() < 0.5:
                sg = -sg
            dist = (hi - lo) if p["sl"] == "opuesto" else ent * p["sl_pct"] / 100
            if p["sl"] == "opuesto":
                sl = lo if lado == "c" else hi
                if aleatorio is not None:
                    sl = ent - sg * abs(ent - sl)
            else:
                sl = ent - sg * dist
            riesgo = abs(ent - sl)
            if riesgo <= 0:
                break
            ps, mot, k = C[-1], "cierre", len(s) - 1
            for j in range(i, len(s)):
                if (L[j] <= sl) if sg == 1 else (H[j] >= sl):
                    ps, mot, k = (min(O[j], sl) if sg == 1 else max(O[j], sl)) if j > i else sl, "SL", j
                    break
            rb = sg * (ps - ent) / riesgo
            cr = s.coste.iloc[i] / riesgo
            filas.append([nombre, simbolo, "compra" if sg == 1 else "venta", idx[i], ent, sl, idx[k], ps,
                          riesgo, rb, cr, rb - cr, mot])
            if mot != "SL":
                break
            i = k + 1
    return pd.DataFrame(filas, columns=COLUMNAS)


if __name__ == "__main__":
    for sym in PRESETS:
        print(sym, resumen(simular(cargar(sym, "M5"), simbolo=sym)))
