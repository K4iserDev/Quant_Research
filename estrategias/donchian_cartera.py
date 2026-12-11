"""Configuración de las tres Donchian de la Cartera_10_FTMO tras la revalidación.
Cada entrada: símbolo, filtro ADX, take profit y peso de cada lado (1 = riesgo completo)."""
import pandas as pd
from core.datos import cargar, SPECS
from core.motor import añadir_swap
from estrategias.donchian_oro import señales, simular

CARTERA = {
    "Donchian oro": {"simbolo": "XAUUSD", "adx_min": 20, "tp": None, "lados": {"compra": 1.0}},
    "Donchian JPY": {"simbolo": "USDJPY", "adx_min": 0,  "tp": None, "lados": {"compra": 1.0, "venta": 0.5}},
    "Donchian BTC": {"simbolo": "BTCUSD", "adx_min": 0,  "tp": None, "lados": {"compra": 1.0}},
}


def operaciones(nombre: str, **cambios) -> pd.DataFrame:
    """Operaciones de una estrategia de la cartera, con costes, swap y peso por lado aplicado a R_neto.
    cambios: sobrescribe la configuración (p. ej. tp=3 o lados={'compra': 1.0})."""
    cfg = {**CARTERA[nombre], **cambios}
    sym, sp = cfg["simbolo"], SPECS[cfg["simbolo"]]
    sen = señales(cargar(sym, "M5"), adx_min=cfg["adx_min"])
    partes = []
    for lado, peso in cfg["lados"].items():
        t = simular(sen, nombre=nombre, simbolo=sym, lado=lado, tp=cfg["tp"])
        t = añadir_swap(t, sp.get("swap_l"), sp.get("swap_s"), sp["punto"])
        t["R_neto"] = t["R_neto"] * peso                                 # riesgo reducido en ese lado
        partes.append(t)
    return pd.concat(partes).sort_values("t_salida").reset_index(drop=True)


def diario(t: pd.DataFrame) -> pd.Series:
    """R por día de cierre."""
    return t.groupby(t["t_salida"].dt.normalize())["R_neto"].sum()