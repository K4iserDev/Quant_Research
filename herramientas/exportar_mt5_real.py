"""Exporta las posiciones cerradas de una cuenta MT5 a CSV para revision_backtest.py.

Se ejecuta en el equipo del terminal, con MT5 abierto y conectado a la cuenta (no pide ni guarda contraseñas).
Necesita el paquete oficial:  pip install MetaTrader5

Uso
    python herramientas/exportar_mt5_real.py revision/datos/mt5_real.csv 2026-01-01
    python herramientas/exportar_mt5_real.py revision/datos/mt5_demo.csv 2026-01-01 "C:/ruta/al/terminal64.exe"

Columnas: posicion, simbolo, tipo, vol, entrada, salida, p_ent, p_sal, sl (SL de la orden de entrada; vacío si el EA
lo puso después de abrir), magic, comentario (de la entrada), bruto, comision, swap, fee. Horas en hora del servidor.
"""
import sys
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import MetaTrader5 as mt5


def main():
    salida = sys.argv[1] if len(sys.argv) > 1 else "revision/datos/mt5_real.csv"
    desde = datetime.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else datetime.now() - timedelta(days=90)
    terminal = sys.argv[3] if len(sys.argv) > 3 else None
    if not (mt5.initialize(terminal) if terminal else mt5.initialize()):
        sys.exit(f"No se pudo conectar con el terminal MT5: {mt5.last_error()}")
    try:
        hasta = datetime.now() + timedelta(days=2)
        deals = mt5.history_deals_get(desde, hasta)
        orders = mt5.history_orders_get(desde - timedelta(days=30), hasta)
    finally:
        mt5.shutdown()
    if not deals:
        sys.exit("No hay operaciones en ese periodo.")
    d = pd.DataFrame([x._asdict() for x in deals])
    d = d[d["type"].isin([mt5.DEAL_TYPE_BUY, mt5.DEAL_TYPE_SELL])]
    sl_orden = {o.ticket: o.sl for o in orders or []}
    filas = []
    for pos, g in d.sort_values("time_msc").groupby("position_id"):
        ent = g[g["entry"] == mt5.DEAL_ENTRY_IN]
        sal = g[g["entry"].isin([mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_OUT_BY])]
        if ent.empty or sal.empty or sal["volume"].sum() + 1e-9 < ent["volume"].sum():
            continue                                    # abierta todavía o incompleta
        e0 = ent.iloc[0]
        sl = sl_orden.get(e0["order"], 0.0)
        filas.append({
            "posicion": pos, "simbolo": e0["symbol"],
            "tipo": "buy" if e0["type"] == mt5.DEAL_TYPE_BUY else "sell",
            "vol": ent["volume"].sum(),
            "entrada": pd.to_datetime(e0["time"], unit="s"),
            "salida": pd.to_datetime(sal["time"].max(), unit="s"),
            "p_ent": np.average(ent["price"], weights=ent["volume"]),
            "p_sal": np.average(sal["price"], weights=sal["volume"]),
            "sl": sl if sl > 0 else np.nan,
            "magic": int(e0["magic"]), "comentario": e0["comment"],
            "bruto": g["profit"].sum(), "comision": g["commission"].sum(),
            "swap": g["swap"].sum(), "fee": g["fee"].sum(),
        })
    df = pd.DataFrame(filas)
    df.to_csv(salida, index=False)
    print(f"{len(df)} posiciones cerradas → {salida}")
    print(df.groupby(["magic", "comentario"]).size().rename("ops").to_string())


if __name__ == "__main__":
    main()
