# Este archivo queda fuera de la licencia MIT del proyecto (ver «Licencia» en README_es.md).
"""Ruptura de giros en el Nasdaq (USTEC M1): reconstrucción de seis estrategias de un componente externo comercial.

ORIGEN: esta lógica NO es una idea propia. Es ingeniería inversa de un EA comercial que opera en la cuenta: las reglas
se dedujeron solo de las órdenes y operaciones de su backtest y de las velas, sin abrir ni descompilar el programa.
Es una aproximación, no una copia exacta. La cuenta real opera el componente original, no este código.
PARÁMETROS: los reales no se publican. EJEMPLO solo sirve para probar el código, con valores redondos elegidos a mano;
los resultados del README NO salen de él, sino de un archivo privado (data/giros_nasdaq.json).
Aviso: los reales vienen ya optimizados sobre todo el periodo de datos, así que no hay validación limpia.

Lógica (hora de servidor, Nueva York + 7 h). Las distancias son % de ref, la apertura de la vela diaria anterior:
1. Giro: el último máximo (o mínimo) sin romper en velas de varias horas (core/giros.py).
2. Entrada: Buy Stop en máximo + desf_compra y Sell Stop en mínimo + desf_venta, solo dentro de la sesión. Las órdenes
   se revisan cada 'paso' minutos. Una posición a la vez.
3. SL y TP fijos desde el nivel. Una vez por minuto, al abrir la vela M1, puede asegurar parte de la ganancia, mover un
   trailing o, si va muy en contra, bajar el TP a un rebote para salir perdiendo menos (rescate).
4. Corte rápido: si la vela de la entrada cierra en contra y al otro lado del nivel, sale. Se mira en varios marcos.
5. Cierra el viernes por la noche y antes de NFP, CPI y Fed.
Dentro de cada minuto el precio sigue el orden del probador de MT5 en OHLC de 1 minuto: apertura, extremo contrario al
cierre, el otro extremo y cierre. Con adverso=True, el extremo malo de la vela de entrada llega después de entrar.

Datos: velas M1 en data/USTEC_M1.parquet y fechas de las noticias en data/calendario_usa.csv.
Uso: python -m estrategias.ruptura_giros_nasdaq"""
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
    FIN,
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

DESDE = "2021-10-01"                                                    # antes, el export solo trae velas de una hora
SPREAD_MIN, DESLIZAMIENTO = 1.5, 1.0                                    # costes del README, en puntos del índice
MAX_VELAS = 12_000                                                      # duración máxima de una operación, en velas M1


@dataclass(frozen=True)
class Config:
    """Parámetros de una estrategia. Las distancias son % de ref."""
    marco_h: int                       # velas de los giros, en horas
    izq: int                           # velas anteriores que supera el giro
    der: int                           # velas siguientes que lo confirman
    vida: int                          # velas que vale el nivel una vez confirmado
    paso: int                          # minutos entre revisiones de las órdenes
    desf_compra: float
    desf_venta: float
    sl: float
    tp: float
    inicio: str                        # sesión en la que puede entrar
    fin: str
    cierre_viernes: str
    cortes: tuple = ()                 # velas del corte rápido, en minutos
    asegurar: tuple = (0.0, 0.0)       # (ganancia que lo activa, ganancia que asegura); 0 = no se usa
    trailing: tuple = (0.0, 0.0)       # (activación, distancia)
    rescate: tuple = (0.0, 0.0)        # (pérdida que lo activa, rebote que espera)
    noticias: dict = field(default_factory=dict)                        # tipo -> (hora de cierre, hora de vuelta)

    def salidas(self) -> np.ndarray:
        return np.array([self.sl, self.tp, *self.asegurar, *self.trailing, *self.rescate], float)


# Valores inventados para probar el código: no son los de la réplica ni dan los resultados del README
EJEMPLO = {
    "Ejemplo": Config(
        marco_h=6, izq=5, der=5, vida=30, paso=30, desf_compra=0.0, desf_venta=0.0, sl=1.0, tp=2.0, inicio="17:00",
        fin="22:00", cierre_viernes="22:00", cortes=(20,), asegurar=(1.0, 0.1),
        noticias={"NFP": ("15:00", "17:00"), "CPI": ("15:00", "17:00"), "FED": ("20:00", "24:00")}),
}


@njit(cache=True)
def _salida(T, SP, REF, ABS, BLOQ, i0, q0, s, nivel, p, cortes, adverso):
    """Sigue una operación desde el precio siguiente al de entrada. Devuelve vela, turno en ella, precio y motivo."""
    sl_ini, tp_ini, aseg_desde, aseg, tr_desde, tr_dist, resc_desde, resc_reb = p
    r = REF[i0] / 100
    sl, tp, peor = nivel - s * sl_ini * r, nivel + s * tp_ini * r, 0.0
    if adverso and q0 > 0:
        extremo = min(T[i0, 1], T[i0, 2]) if s > 0 else max(T[i0, 1], T[i0, 2]) + SP[i0]
        if s * (extremo - sl) <= 0:
            return i0, 3, sl, SL
    pendiente = np.ones(len(cortes), np.bool_)
    q = q0 + 1
    for i in range(i0, min(len(T), i0 + MAX_VELAS)):
        while q < 4:
            precio = T[i, q] + (0 if s > 0 else SP[i])
            if s * (precio - sl) <= 0:
                return i, q, sl, SL
            if s * (precio - tp) >= 0:
                return i, q, tp, TP
            if q == 0:                                                  # solo gestiona al abrir cada vela M1
                for j in range(len(cortes)):
                    if pendiente[j] and ABS[i] // cortes[j] != ABS[i0] // cortes[j]:
                        pendiente[j] = False
                        a = i0
                        while a > 0 and ABS[a - 1] // cortes[j] == ABS[i0] // cortes[j]:
                            a -= 1
                        cierre = T[i - 1, 3]
                        if s * (cierre - nivel) < 0 and s * (cierre - T[a, 0]) < 0:
                            return i, 0, precio, CORTE
                if BLOQ[i]:
                    return i, 0, precio, CIERRE
                ganancia = s * (precio - nivel) / r
                peor = min(peor, ganancia)
                if resc_desde > 0 and peor <= -resc_desde:
                    tp = s * min(s * tp, s * (nivel + s * (peor + resc_reb) * r))
                if aseg_desde > 0 and ganancia >= aseg_desde:
                    sl = s * max(s * sl, s * (nivel + s * aseg * r))
                if tr_desde > 0 and ganancia >= tr_desde:
                    sl = s * max(s * sl, s * (precio - s * tr_dist * r))
            q += 1
        q = 0
    return i, 3, T[i, 3], FIN


@njit(cache=True)
def _simular(T, SP, REF, ABS, BLOQ, SESION, REVISA, maximos, minimos, CERRADAS, SUBE, BAJA, izq, der, vida, desf_c,
             desf_v, p, cortes, adverso, desde):
    filas, orden, i = [], np.zeros(3), desde                            # orden[lado + 1]: nivel pendiente, 0 si no hay
    while i < len(T):
        if not SESION[i]:
            orden[:] = 0
            i += 1
            continue
        toca, lado = -1, 0
        for q in range(4):
            if q == 1 and REVISA[i]:                                    # la orden nueva vale después de la apertura
                for s in (1, -1):
                    x, en_curso, desf = (maximos, SUBE[i], desf_c) if s > 0 else (minimos, BAJA[i], desf_v)
                    k, nuevo = giro(x, CERRADAS[i] - 1, CERRADAS[i], en_curso, izq, der, vida), 0.0
                    if k >= 0:
                        nuevo = round(s * x[k] + desf * REF[i] / 100, 2)
                        if s * (nuevo - T[i, 0] - (SP[i] if s > 0 else 0)) <= 0 and orden[s + 1] != nuevo:
                            nuevo = 0.0                                 # el precio ya está al otro lado
                    orden[s + 1] = nuevo
            for s in (1, -1):
                if orden[s + 1] > 0 and s * (T[i, q] + (SP[i] if s > 0 else 0) - orden[s + 1]) >= 0:
                    toca, lado = q, s
                    break
            if toca >= 0:
                break
        if toca < 0:
            i += 1
            continue
        nivel = orden[lado + 1]
        j, qs, precio, motivo = _salida(T, SP, REF, ABS, BLOQ, i, toca, lado, nivel, p, cortes, adverso)
        filas.append((i, lado, nivel, nivel - lado * p[0] * REF[i] / 100, j, precio, motivo))
        orden[:] = 0
        i = j if qs == 0 and j > i else j + 1
    return filas


@njit(cache=True)
def _forzadas(T, SP, REF, ABS, BLOQ, velas, lados, p, cortes):
    filas = []
    for i, s in zip(velas, lados):
        if BLOQ[i]:
            continue
        nivel = T[i, 0] + (SP[i] if s > 0 else 0)
        j, _, precio, motivo = _salida(T, SP, REF, ABS, BLOQ, i, 0, s, nivel, p, cortes, False)
        filas.append((i, s, nivel, nivel - s * p[0] * REF[i] / 100, j, precio, motivo))
    return filas


def precios_minuto(mer: Mercado) -> np.ndarray:
    """Los cuatro precios de cada vela M1 en el orden del probador de MT5."""
    alcista = mer.C >= mer.O
    return np.column_stack([mer.O, np.where(alcista, mer.L, mer.H), np.where(alcista, mer.H, mer.L), mer.C])


def simular(mer: Mercado, cfg: Config, calendario: pd.DataFrame, nombre="Giros Nasdaq", simbolo="USTEC", entradas=None,
            adverso=False, deslizamiento=0.0) -> pd.DataFrame:
    """entradas: None (reglas reales) o (velas M1, lados) -> mismas salidas con otras entradas (control)."""
    cierre = (mer.sem == 4) & (mer.min >= hm(cfg.cierre_viernes))
    bloqueado = mer.bloqueado(calendario, cfg.noticias) | cierre
    comun = precios_minuto(mer), mer.sp, mer.ref, mer.abs, bloqueado
    salidas, cortes = cfg.salidas(), np.array(cfg.cortes, np.int64)
    if entradas is not None:
        filas = _forzadas(*comun, *entradas, salidas, cortes)
    else:
        sesion = (mer.min >= hm(cfg.inicio)) & (mer.min < hm(cfg.fin)) & ~bloqueado
        revisa = (mer.min % cfg.paso == 0) | (mer.min == hm(cfg.inicio)) | np.r_[False, bloqueado[:-1] & ~bloqueado[1:]]
        filas = _simular(*comun, sesion, revisa, *mer.velas(cfg.marco_h), cfg.izq, cfg.der, cfg.vida, cfg.desf_compra,
                         cfg.desf_venta, salidas, cortes, adverso, int(mer.idx.searchsorted(pd.Timestamp(DESDE))))
    return formato_comun(nombre, simbolo, mer, filas, deslizamiento)


if __name__ == "__main__":
    velas_m1, noticias = cargar("USTEC", "M1"), leer_calendario()
    punto = SPECS["USTEC"]["punto"]
    limpio, caro = Mercado(velas_m1, punto), Mercado(velas_m1, punto, suelo=SPREAD_MIN)
    for estrategia, config in cargar_configs("giros_nasdaq.json", Config, EJEMPLO).items():
        def con_costes(entradas=None, adverso=False, c=config, n=estrategia):
            return simular(caro, c, noticias, n, entradas=entradas, adverso=adverso, deslizamiento=DESLIZAMIENTO)
        ops = con_costes()
        print(f"{estrategia} | sin costes extra {resumen_pct(simular(limpio, config, noticias, estrategia))}")
        print(f"  con costes {resumen_pct(ops)} | peor orden {resumen_pct(con_costes(adverso=True))['PF']}")
        print(f"  {control_azar(caro, ops, con_costes)}")
