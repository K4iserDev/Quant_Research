"""Configuración de las tres Donchian de la Cartera_10_FTMO tras la revalidación.
Cada entrada: símbolo, filtro ADX, take profit, peso de cada lado (1 = riesgo completo)
y si se bloquean las entradas en fin de semana (hora servidor)."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar, SPECS, CORTE_VALIDACION
from core.motor import añadir_swap, diario                             # diario se reexporta para los notebooks
from estrategias.donchian_oro import señales, simular

CARTERA = {
    "Donchian oro": {"simbolo": "XAUUSD", "adx_min": 20, "tp": None, "lados": {"compra": 1.0}, "sin_finde": False},
    "Donchian JPY": {"simbolo": "USDJPY", "adx_min": 0,  "tp": None, "lados": {"compra": 1.0, "venta": 0.5},
                     "sin_finde": False},
    "Donchian BTC": {"simbolo": "BTCUSD", "adx_min": 0,  "tp": None, "lados": {"compra": 1.0}, "sin_finde": True},
}


def operaciones(nombre: str, **cambios) -> pd.DataFrame:
    """Operaciones de una estrategia de la cartera, con costes, swap y peso por lado aplicado a R_neto.
    cambios: sobrescribe la configuración (p. ej. tp=3, lados={'compra': 1.0} o sin_finde=False)."""
    cfg = {**CARTERA[nombre], **cambios}
    sym, sp = cfg["simbolo"], SPECS[cfg["simbolo"]]
    sen = señales(cargar(sym, "M5"), adx_min=cfg["adx_min"])
    if cfg.get("sin_finde"):                                             # no abre operaciones sábado ni domingo
        finde = sen.index.weekday >= 5
        for col in ("nivel", "nivel_v"):
            v = sen[col].values.copy()
            v[finde] = np.nan
            sen[col] = v
    partes = []
    for lado, peso in cfg["lados"].items():
        t = simular(sen, nombre=nombre, simbolo=sym, lado=lado, tp=cfg["tp"])
        t = añadir_swap(t, sp)
        t["R_neto"] = t["R_neto"] * peso                                 # riesgo reducido en ese lado
        partes.append(t)
    return pd.concat(partes).sort_values("t_salida").reset_index(drop=True)


def cartera_diaria(**cambios_por_estrategia) -> pd.DataFrame:
    """R diario de cada Donchian (columnas) en un mismo calendario. Mismo riesgo por estrategia."""
    cols = {n: diario(operaciones(n, **cambios_por_estrategia.get(n, {}))) for n in CARTERA}
    D = pd.DataFrame(cols).fillna(0.0).sort_index()
    return D.loc[:D.apply(lambda s: s.ne(0)[::-1].idxmax()).min()]   # hasta el último día con datos de todas


def metricas(s: pd.Series) -> dict:
    """Métricas de una serie diaria de R."""
    eq = s.cumsum()
    dd = (eq.cummax() - eq).max()
    m = s.resample("ME").sum()
    y = s.groupby(s.index.year).sum()
    return {"total_R": round(s.sum(), 1), "max_DD_R": round(dd, 1), "R/DD": round(s.sum() / dd, 1),
            "Sharpe_anual": round(s.mean() / s.std() * np.sqrt(252), 2),
            "meses_pos_%": round((m > 0).mean() * 100), "años_pos": f"{(y > 0).sum()}/{len(y)}",
            "peor_dia_R": round(s.min(), 1), "peor_mes_R": round(m.min(), 1),
            "desarrollo_R": round(s[s.index < CORTE_VALIDACION].sum(), 1),
            "validación_R": round(s[s.index >= CORTE_VALIDACION].sum(), 1)}


if __name__ == "__main__":
    D = cartera_diaria()
    print(pd.DataFrame({**{c: metricas(D[c]) for c in D.columns}, "CARTERA": metricas(D.sum(axis=1))}).T)
