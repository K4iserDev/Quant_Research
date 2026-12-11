"""Fase 3 (investigación) de Donchian oro, solo con datos de desarrollo 2020-2023."""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import resumen
from core.stats import ic_bootstrap, control_azar, mcpt
from estrategias.donchian_oro import señales, simular

dev = cargar("XAUUSD", "M5").loc[:"2023-12-31"]                     # solo desarrollo
sen = señales(dev)
ops = simular(sen)
print("ESTRATEGIA (2020-2023)")
for k, v in resumen(ops).items():
    print(f"{k:>12}: {v}")
print("IC 95 % E_R:", ic_bootstrap(ops.R_neto).round(3))

e_azar, p_azar = control_azar(sen, simular, ops, n=50)
print(f"\nCONTROL AZAR: E_R azar medio {e_azar.mean():.3f} (máx {e_azar.max():.3f}) | p = {p_azar:.3f}")

pipe = lambda d: simular(señales(d))["R_neto"].mean()
res, p_mcpt = mcpt(dev, pipe, ops.R_neto.mean(), n=100)
print(f"MCPT: E_R permutado medio {res.mean():.3f} (máx {res.max():.3f}) | p = {p_mcpt:.3f}")