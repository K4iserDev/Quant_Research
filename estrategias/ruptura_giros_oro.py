# Este archivo queda fuera de la licencia MIT del proyecto (ver «Licencia» en README_es.md).
"""Ruptura de giros en oro (XAUUSD M1): reconstrucción de cinco estrategias de un componente externo comercial.

ORIGEN: esta lógica NO es una idea propia. Es ingeniería inversa de un EA comercial que opera en la cuenta: las reglas
se dedujeron solo de las órdenes y operaciones de su backtest y de las velas, sin abrir ni descompilar el programa.
Es una aproximación, no una copia exacta. La cuenta real opera el componente original, no este código.
PARÁMETROS: los reales no se publican. EJEMPLO solo sirve para probar el código, con valores redondos elegidos a mano;
los resultados del README NO salen de él, sino de un archivo privado (data/giros_oro.json).
Aviso: no se sabe cuándo fijó el autor los reales, así que todo el periodo puede estar optimizado.

Lógica (hora de servidor, Nueva York + 7 h). Las distancias son $ para un oro a 2.000 $ y escalan con ref, la apertura
de la vela diaria anterior:
1. Giro: máximo (o mínimo) sin romper en velas de una hora a un día (core/giros.py). Si el más reciente está demasiado
   cerca del precio, prueba con el anterior.
2. Entrada: Buy Stop en máximo - desf_compra y Sell Stop en mínimo + desf_venta, a 'separacion' o más del precio. Se
   revisa cada 'paso' minutos y la orden caduca. Puede haber varias posiciones a la vez.
3. SL y TP fijos desde el nivel. El stop asegura parte de la ganancia, puede seguir al precio y nunca queda más lejos
   que el extremo de las últimas velas cerradas. Opcional: rescate (si va muy en contra, el TP baja a un rebote).
4. Corte rápido: si la vela de la entrada cierra en contra y al otro lado del nivel, sale. Se mira en varios marcos.
5. Cierra antes de las noticias. Mantiene posiciones el fin de semana.
Peor caso intrabarra: si en la misma vela M1 se tocan SL y TP, cuenta el SL. No incluye swap ni comisión.

Datos: velas M1 en data/XAUUSD_M1.parquet y fechas de las noticias en data/calendario_usa.csv.
Uso: python -m estrategias.ruptura_giros_oro"""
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
    NUNCA,
    SL,
    TP,
    Mercado,
    cargar_configs,
    control_azar,
    formato_comun,
    giro,
    leer_calendario,
    resumen_pct,
)

SUELO = 0.15                                                            # spread mínimo en $: el export trae velas a 0
ORO = 2000                                                              # precio del oro al que se dan las distancias


@dataclass(frozen=True)
class Config:
    """Parámetros de una estrategia. Las distancias son $ para un oro a 2.000 $."""
    marco_h: int                       # velas de los giros, en horas
    izq: int                           # velas anteriores que supera el giro
    der: int                           # velas siguientes que lo confirman
    vida: int                          # velas que vale el nivel una vez confirmado
    desf_compra: float
    desf_venta: float
    separacion: float                  # distancia mínima al precio para poner la orden
    paso: int                          # minutos entre revisiones de las órdenes
    caduca_h: int                      # horas que vive una orden
    una_orden: bool                    # True: el nivel nuevo sustituye a la orden anterior
    sl: float
    tp: float
    marco_sl_h: int                    # el stop no queda más lejos que el extremo de las últimas...
    velas_sl: int                      # ...'velas_sl' velas de 'marco_sl_h' horas...
    margen_sl: float                   # ...más este margen
    asegurar: tuple = (NUNCA, 0.0)     # (ganancia que lo activa, ganancia que asegura)
    trailing: tuple = (NUNCA, 0.0)     # (activación, distancia)
    tr_hasta: float = NUNCA            # a partir de esta ganancia deja de mover el stop
    rescate: tuple = (NUNCA, 0.0)      # (pérdida que lo activa, rebote que espera)
    gestion: int = 1                   # minutos entre revisiones del stop
    cortes: tuple = ()                 # velas del corte rápido, en minutos, de menor a mayor
    noticias: dict = field(default_factory=dict)                        # tipo -> (hora de cierre, hora de vuelta)

    def salidas(self) -> tuple:
        return tuple(float(z) for z in (self.sl, self.tp, *self.asegurar, *self.trailing, self.tr_hasta, *self.rescate,
                                        self.gestion, self.margen_sl))


# Valores inventados para probar el código: no son los de la réplica ni dan los resultados del README
EJEMPLO = {
    "Ejemplo": Config(
        marco_h=6, izq=10, der=10, vida=50, desf_compra=0.0, desf_venta=0.0, separacion=5, paso=30, caduca_h=24,
        una_orden=True, sl=20, tp=40, marco_sl_h=6, velas_sl=4, margen_sl=1.0, asegurar=(20, 2), cortes=(20,),
        noticias={"NFP": ("15:00", "17:00")}),
}


@njit(cache=True)
def _entradas(s, x, en_curso, CERRADAS, izq, der, vida, desf, sep, paso, caduca, una, O, H, L, SP, ABS, REF, BLOQ):
    """Entradas (vela, nivel, precio) de un lado; x son máximos, o mínimos cambiados de signo."""
    salida = []
    nivel, fin, de, n = np.zeros(60), np.zeros(60, np.int64), np.zeros(60, np.int64), 0        # órdenes vivas
    for i in range(1, len(O)):
        if np.isnan(REF[i]):
            continue
        u, k = REF[i] / ORO, CERRADAS[i]
        if BLOQ[i]:
            n = 0
            continue
        q = 0
        for w in range(n):
            if ABS[i] < fin[w]:
                nivel[q], fin[q], de[q] = nivel[w], fin[w], de[w]
                q += 1
        n = q
        if ABS[i] // paso != ABS[i - 1] // paso or BLOQ[i - 1]:
            j = giro(x, k - 1, k, en_curso[i], izq, der, vida)
            while j >= 0 and not (de[:n] == j).any():
                p = round(s * x[j] - s * desf * u, 2)
                if (p - O[i] - SP[i] if s > 0 else O[i] - p) >= sep * u:
                    if una:
                        n = 0
                    nivel[n], fin[n], de[n] = p, ABS[i] + caduca, j
                    n += 1
                    break
                j = giro(x, j - 1, k, x[j], izq, der, vida)             # demasiado cerca: prueba con el anterior
        q = 0
        for w in range(n):
            if (H[i] + SP[i] >= nivel[w]) if s > 0 else (L[i] <= nivel[w]):
                salida.append((i, nivel[w], max(nivel[w], O[i] + SP[i]) if s > 0 else min(nivel[w], O[i])))
            else:
                nivel[q], fin[q], de[q] = nivel[w], fin[w], de[w]
                q += 1
        n = q
    return salida


@njit(cache=True)
def _salida(i0, s, nivel, pe, u, p, cortes, MIN_SL, MAX_SL, BLOQ, O, H, L, C, SP, ABS):
    """Sigue una operación desde la vela siguiente a la de entrada. Devuelve vela, precio y motivo."""
    sl0, tp0, aseg_desde, aseg, tr_desde, tr_dist, tr_hasta, resc_desde, resc_reb, gestion, margen = p
    sl, tp = nivel - s * sl0 * u, nivel + s * tp0 * u
    abre, cierra = np.full(len(cortes), i0), np.full(len(cortes), i0 + 1)
    for w in range(len(cortes)):
        vela = ABS[i0] // cortes[w]
        while abre[w] > 0 and ABS[abre[w] - 1] // cortes[w] == vela:
            abre[w] -= 1
        while cierra[w] < len(O) and ABS[cierra[w]] // cortes[w] == vela:
            cierra[w] += 1
    for i in range(i0 + 1, len(O)):
        precio = O[i] if s > 0 else O[i] + SP[i]
        if s * (precio - sl) <= 0:
            return i, precio, SL
        if s * (precio - tp) >= 0:
            return i, precio, TP
        if BLOQ[i]:
            return i, precio, CIERRE
        toca = ABS[i] % gestion == 0
        for w in range(len(cortes)):
            if i == cierra[w] and s * (C[i - 1] - O[abre[w]]) < 0 and s * (C[i - 1] - nivel) < 0:
                if toca or i == cierra[-1]:
                    return i, precio, CORTE
        if toca:
            g = s * (precio - pe) / u
            if g >= aseg_desde:
                sl = s * max(s * sl, s * (pe + s * aseg * u))
            if tr_desde <= g < tr_hasta:
                sl = s * max(s * sl, s * (precio - s * tr_dist * u))
            z = MIN_SL[i] - margen * u if s > 0 else MAX_SL[i] + margen * u
            if s * (precio - z) > 0:
                sl = s * max(s * sl, s * z)
            if g <= -resc_desde:
                tp = s * min(s * tp, s * (precio + s * resc_reb * u))
        contra, favor = (L[i], H[i]) if s > 0 else (H[i] + SP[i], L[i] + SP[i])
        if s * (contra - sl) <= 0:                                      # si la vela toca los dos, cuenta el stop
            return i, sl, SL
        if s * (favor - tp) >= 0:
            return i, tp, TP
    return len(O) - 1, C[-1], FIN


def extremos_previos(mer: Mercado, horas: int, n: int) -> tuple:
    """Mínimo y máximo de las últimas n velas cerradas, para cada vela M1."""
    maximos, minimos, cerradas, *_ = mer.velas(horas)
    return (pd.Series(-minimos).rolling(n).min().shift(1).to_numpy()[cerradas],
            pd.Series(maximos).rolling(n).max().shift(1).to_numpy()[cerradas])


def simular(mer: Mercado, cfg: Config, calendario: pd.DataFrame, nombre="Giros oro", simbolo="XAUUSD",
            entradas=None) -> pd.DataFrame:
    """entradas: None (reglas reales) o (velas M1, lados) -> mismas salidas con otras entradas (control)."""
    bloqueado = mer.bloqueado(calendario, cfg.noticias)
    if entradas is not None:
        señales = [(i, s, *[mer.O[i] + (mer.sp[i] if s > 0 else 0)] * 2) for i, s in zip(*entradas) if not bloqueado[i]]
    else:
        maximos, minimos, cerradas, sube, baja = mer.velas(cfg.marco_h)
        señales = []
        for s, x, en_curso, desf in ((1, maximos, sube, cfg.desf_compra), (-1, minimos, baja, cfg.desf_venta)):
            entra = _entradas(s, x, en_curso, cerradas, cfg.izq, cfg.der, cfg.vida, desf, cfg.separacion, cfg.paso,
                              cfg.caduca_h * 60, cfg.una_orden, mer.O, mer.H, mer.L, mer.sp, mer.abs, mer.ref,
                              bloqueado)
            señales += [(i, s, nivel, pe) for i, nivel, pe in entra]
    extremos = extremos_previos(mer, cfg.marco_sl_h, cfg.velas_sl)
    p, cortes = cfg.salidas(), np.array(cfg.cortes, np.int64)
    filas = []
    for i, s, nivel, pe in señales:
        u = mer.ref[i] / ORO
        fin = _salida(i, s, nivel, pe, u, p, cortes, *extremos, bloqueado, mer.O, mer.H, mer.L, mer.C, mer.sp, mer.abs)
        filas.append((i, s, pe, nivel - s * cfg.sl * u, *fin))
    return formato_comun(nombre, simbolo, mer, filas)


if __name__ == "__main__":
    velas_m1, noticias = cargar("XAUUSD", "M1"), leer_calendario()
    mercados = {e: Mercado(velas_m1, SPECS["XAUUSD"]["punto"], SUELO, e) for e in (0.0, 0.5, 1.0)}
    for estrategia, config in cargar_configs("giros_oro.json", Config, EJEMPLO).items():
        ops = simular(mercados[0.0], config, noticias, estrategia)
        caros = {f"+{e} $": resumen_pct(simular(m, config, noticias))["PF"] for e, m in mercados.items() if e}
        azar = control_azar(mercados[0.0], ops, lambda e, c=config: simular(mercados[0.0], c, noticias, entradas=e))
        print(f"{estrategia}: {resumen_pct(ops)}\n  PF con más spread {caros} | {azar}")
