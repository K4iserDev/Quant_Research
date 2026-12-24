# Este archivo queda fuera de la licencia MIT del proyecto (ver «Licencia» en README_es.md).
"""Ruptura de giros en divisas (EURUSD, GBPUSD y USDJPY, M1): nueve estrategias de un componente externo comercial.

ORIGEN: esta lógica NO es una idea propia. Es ingeniería inversa de un EA comercial que opera en la cuenta: las reglas
se dedujeron solo de las órdenes y operaciones de su backtest y de las velas, sin abrir ni descompilar el programa.
Es una aproximación, no una copia exacta. La cuenta real opera el componente original, no este código.
PARÁMETROS: los reales no se publican. EJEMPLO solo sirve para probar el código, con valores redondos elegidos a mano;
los resultados del README NO salen de él, sino de un archivo privado (data/giros_divisas.json).
Aviso: se reconstruyeron de entre las que más ganan en este mismo periodo, así que sus cifras son optimistas.

Lógica (hora de servidor, Nueva York + 7 h). Las distancias son % de ref, la apertura de la vela diaria anterior:
1. Giro: el último máximo (o mínimo) sin romper en velas de una hora a un día (core/giros.py).
2. Entrada: Buy Stop en máximo - desf_compra y Sell Stop en mínimo + desf_venta (positivo = entra antes de la rotura).
   La orden solo se pone si el precio está al menos a dist_compra / dist_venta del nivel; una vez puesta, sigue ahí.
3. Las órdenes se revisan cada 'paso' minutos y al acabar una noticia. Un spread alto las quita hasta la siguiente.
4. SL y TP fijos desde el nivel. Opcionales: asegurar parte de la ganancia y rescate (si va muy en contra, el TP baja a
   un rebote desde el peor precio).
5. Corte rápido: si la vela de la entrada cierra en contra y al otro lado del nivel, sale. Se mira en uno o dos marcos.
6. Cierra el viernes por la noche y antes de NFP, CPI y Fed.
Ejecución prudente: cuando hay posición, cada vela M1 toca antes su extremo malo, y los huecos se pagan. Con
prudente=False copia al probador de MT5 en OHLC de 1 minuto, que ejecuta todo al precio exacto de la orden.

Datos: velas M1 en data/{EURUSD,GBPUSD,USDJPY}_M1.parquet y fechas de las noticias en data/calendario_usa.csv.
Uso: python -m estrategias.ruptura_giros_divisas"""
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import SPECS, cargar
from core.giros import (
    CIERRE,
    CORTE,
    NUNCA,
    PROTEGIDO,
    RESCATE,
    SEMANA,
    SL,
    TP,
    Mercado,
    cargar_configs,
    control_azar,
    formato_comun,
    giro,
    hm,
    leer_calendario,
    resumen_pct,
)

DESDE = "2020-03-16"                                                    # antes faltan velas para ver los giros
HUECO = ("2020-12-24", "2021-10-11")                                    # tramo con spread fijo y falso en el export
DESLIZAMIENTO = 2                                                       # puntos por orden stop (0,2 pips)
COMISION = 6.0                                                          # $ de ida y vuelta por lote de 100.000


@dataclass(frozen=True)
class Config:
    """Parámetros de una estrategia. Las distancias son % de ref."""
    par: str
    marco_h: int                       # velas de los giros, en horas
    izq: int                           # velas anteriores que supera el giro
    der: int                           # velas siguientes que lo confirman
    vida: int                          # velas que vale el nivel una vez confirmado
    desf_compra: float
    desf_venta: float
    dist_compra: float
    dist_venta: float
    tp: float
    sl: float
    paso: int                          # minutos entre revisiones de las órdenes
    max_spread: float                  # en puntos: quita las órdenes si el spread lo supera...
    min_caro: int                      # ...durante estas velas M1 seguidas
    cierre_viernes: str
    cortes: tuple = ()                 # velas del corte rápido, en minutos
    asegurar: tuple = (NUNCA, 0.0)     # (ganancia que lo activa, ganancia que asegura)
    rescate: tuple = (NUNCA, 0.0)      # (pérdida que lo activa, rebote que espera)
    noticias: dict = field(default_factory=dict)                        # tipo -> (hora de cierre, hora de vuelta)
    inicio_min: int = 60               # minuto del día antes del que nunca opera (apertura del mercado)
    inicio_lunes_min: int = 60


# Valores inventados para probar el código: no son los de la réplica ni dan los resultados del README
EJEMPLO = {
    "Ejemplo": Config(
        par="EURUSD", marco_h=6, izq=10, der=10, vida=50, desf_compra=0.0, desf_venta=0.0, dist_compra=0.1,
        dist_venta=0.1, tp=1.0, sl=0.5, paso=30, max_spread=30, min_caro=5, cierre_viernes="21:30", cortes=(20,),
        noticias={"NFP": ("15:00", "17:00"), "CPI": ("15:00", "17:00"), "FED": ("20:00", "24:00")}),
}


@njit(cache=True)
def _simular(O, H, L, C, SP, CARO, ABS, SEM, REF, BLOQ, ABIERTO, REVISA, maximos, minimos, CERRADAS, SUBE, BAJA, izq,
             der, vida, desf_c, desf_v, dist_c, dist_v, tp_ini, sl_ini, aseg_desde, aseg, resc_desde, resc_reb, cortes,
             min_caro, prudente, desl, forzadas):
    """forzadas: lado de la entrada obligada en cada vela M1 (vacío = reglas reales)."""
    azar = len(forzadas) > 0
    orden_c = orden_v = 0.0
    pos, ie, nivel, pe, sl, tp, sl0, ref, peor, m_sl, m_tp = 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, SL, TP
    abre, pendiente = np.zeros(len(cortes)), np.zeros(len(cortes), np.bool_)
    filas = []
    for i in range(1, len(O)):
        s = SP[i]
        nueva_semana = SEM[i] < SEM[i - 1]
        motivo = -1
        for w in range(len(cortes)):
            if ABS[i] // cortes[w] != ABS[i - 1] // cortes[w]:
                if pos and pendiente[w] and pos * (C[i - 1] - abre[w]) < 0 and pos * (C[i - 1] - nivel) < 0:
                    motivo = CORTE
                pendiente[w] = False
                abre[w] = O[i]
        if BLOQ[i]:
            motivo = CIERRE
        elif nueva_semana:                                              # festivo: no hubo cierre de viernes
            motivo = SEMANA
        if pos and motivo >= 0:
            filas.append((ie, pos, pe, sl0, i, O[i] if pos > 0 else O[i] + s, motivo))
            pos = 0
        if BLOQ[i] or nueva_semana or CARO[i] >= min_caro:
            orden_c = orden_v = 0.0
        if REVISA[i] and not azar and pos == 0 and CARO[i] == 0:
            k = CERRADAS[i]
            j = giro(maximos, k - 1, k, SUBE[i], izq, der, vida)
            if j >= 0:
                x = maximos[j] - desf_c * REF[i]
                if x - O[i] - s >= dist_c * REF[i] and x > O[i] + s:
                    orden_c = x
            j = giro(minimos, k - 1, k, BAJA[i], izq, der, vida)
            if j >= 0:
                x = -minimos[j] + desf_v * REF[i]
                if O[i] - x >= dist_v * REF[i] and x < O[i]:
                    orden_v = x
        alcista = C[i] >= O[i]
        for q in range(4):                                              # los cuatro precios de la vela
            if q == 0:
                p = O[i]
            elif q == 3:
                p = C[i]
            elif prudente and pos != 0:
                p = L[i] if (q == 1) == (pos > 0) else H[i]
            else:
                p = L[i] if (q == 1) == alcista else H[i]
            if pos == 0:
                lado = 0
                if azar:
                    if q == 0 and forzadas[i] != 0 and ABIERTO[i]:
                        lado = forzadas[i]
                        nivel = pe = p + s if lado > 0 else p
                elif orden_c > 0 and p + s >= orden_c:
                    lado, nivel = 1, orden_c
                    pe = (max(nivel, p + s) if prudente and q == 0 else nivel) + desl
                elif orden_v > 0 and p <= orden_v:
                    lado, nivel = -1, orden_v
                    pe = (min(nivel, p) if prudente and q == 0 else nivel) - desl
                if lado:
                    pos, ie, ref, peor, m_sl, m_tp = lado, i, REF[i], nivel, SL, TP
                    sl0 = sl = nivel - pos * sl_ini * ref
                    tp = nivel + pos * tp_ini * ref
                    pendiente[:] = True
                    orden_c = orden_v = 0.0
                continue
            b = p if pos > 0 else p + s                                 # precio al que se cierra
            if pos * (b - sl) <= 0:
                filas.append((ie, pos, pe, sl0, i, (b if prudente and q == 0 else sl) - pos * desl, m_sl))
                pos = 0
            elif pos * (b - tp) >= 0:
                filas.append((ie, pos, pe, sl0, i, tp, m_tp))
                pos = 0
            else:
                if m_sl == SL and pos * (b - nivel) >= aseg_desde * ref:
                    sl, m_sl = nivel + pos * aseg * ref, PROTEGIDO
                if pos * (b - peor) < 0:
                    peor = b
                    if pos * (nivel - peor) >= resc_desde * ref:
                        x = peor + pos * resc_reb * ref
                        if pos * (tp - x) > 0:
                            tp, m_tp = x, RESCATE
    return filas


def velas_seguidas(alto: np.ndarray) -> np.ndarray:
    """Velas M1 seguidas, contando la actual, en las que se cumple la condición."""
    n = np.arange(len(alto))
    return n - np.maximum.accumulate(np.where(alto, -1, n))


def simular(mer: Mercado, cfg: Config, calendario: pd.DataFrame, nombre="Giros divisas", entradas=None, prudente=True,
            deslizamiento=DESLIZAMIENTO) -> pd.DataFrame:
    """entradas: None (reglas reales) o (velas M1, lados) -> mismas salidas con otras entradas (control)."""
    punto = SPECS[cfg.par]["punto"]
    bloqueado = mer.bloqueado(calendario, cfg.noticias) | ((mer.sem == 4) & (mer.min >= hm(cfg.cierre_viernes)))
    inicio = np.where(mer.sem == 0, max(cfg.inicio_lunes_min, cfg.inicio_min), cfg.inicio_min)
    abierto = ~np.isnan(mer.ref) & ~bloqueado & (mer.min >= inicio) & (mer.sem <= 4)
    antes = np.r_[-1, np.where(mer.dia[1:] == mer.dia[:-1], mer.min[:-1], -1)]
    revisa = abierto & ((mer.min // cfg.paso != antes // cfg.paso) | (antes < inicio) | np.r_[False, bloqueado[:-1]])
    forzadas = np.zeros(0, np.int64)
    if entradas is not None:
        forzadas = np.zeros(len(mer.idx), np.int64)
        forzadas[entradas[0]] = entradas[1]
    caro = velas_seguidas(mer.m1["spread_pts"].to_numpy() > cfg.max_spread)
    distancias = np.array([cfg.desf_compra, cfg.desf_venta, cfg.dist_compra, cfg.dist_venta, cfg.tp, cfg.sl,
                           *cfg.asegurar, *cfg.rescate]) * 0.01
    filas = _simular(mer.O, mer.H, mer.L, mer.C, mer.sp, caro, mer.abs, mer.sem, mer.ref, bloqueado, abierto, revisa,
                     *mer.velas(cfg.marco_h), cfg.izq, cfg.der, cfg.vida, *distancias, np.array(cfg.cortes, np.int64),
                     cfg.min_caro, prudente, deslizamiento * punto, forzadas)

    def comision(precio):                                               # en yenes la comisión en $ crece con el precio
        return COMISION / 100_000 * (precio if cfg.par.startswith("USD") else 1.0)
    t = formato_comun(nombre, cfg.par, mer, filas, comision=comision)
    e = t.t_entrada
    return t[((e >= DESDE) & (e < HUECO[0])) | (e >= HUECO[1])].reset_index(drop=True)


if __name__ == "__main__":
    noticias, configs = leer_calendario(), cargar_configs("giros_divisas.json", Config, EJEMPLO)
    for par in sorted({c.par for c in configs.values()}):
        velas_m1, u = cargar(par, "M1"), SPECS[par]["punto"]
        normal, caro = Mercado(velas_m1, u), Mercado(velas_m1, u, extra=5 * u)
        for estrategia, config in configs.items():
            if config.par == par:
                ops = simular(normal, config, noticias, estrategia)
                peor = resumen_pct(simular(caro, config, noticias, estrategia, deslizamiento=5))["PF"]
                azar = control_azar(normal, ops, lambda e, c=config, m=normal: simular(m, c, noticias, entradas=e))
                print(f"{estrategia} ({par}): {resumen_pct(ops)}\n  PF con más costes {peor} | {azar}")
