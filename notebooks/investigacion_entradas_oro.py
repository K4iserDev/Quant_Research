"""Fase 3 de la hipótesis C (M = 3), solo desarrollo 2020-2023."""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import resumen
from core.stats import ic_bootstrap, control_azar, mcpt
from estrategias.donchian_oro import señales, simular
from estrategias.entradas_oro import VARIANTES, ejecutar

dev = cargar("XAUUSD", "M5").loc[:"2023-12-31"]
sen = señales(dev)
for v in VARIANTES:
    ops = ejecutar(dev, v)
    r = resumen(ops)
    lo, hi = ic_bootstrap(ops.R_neto)
    e_azar, p_azar = control_azar(sen, simular, ops, n=50)
    res, p_mcpt = mcpt(dev, lambda d: ejecutar(d, v)["R_neto"].mean(), ops.R_neto.mean(), n=100)
    sin_adx = ejecutar(dev, v, adx_min=0)["R_neto"].mean()
    print(f"{v:>13} | ops {r['operaciones']:4d} | E_R {r['E_R']:+.3f} IC [{lo:+.3f}, {hi:+.3f}] | t {r['t']:.2f}"
          f" | azar {e_azar.mean():+.3f} p={p_azar:.2f} | MCPT p={p_mcpt:.2f} | sin ADX {sin_adx:+.3f}"
          f" | años {r['R_por_año']}")