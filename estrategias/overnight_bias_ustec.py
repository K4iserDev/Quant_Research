"""Overnight Bias Nasdaq (USTEC M5; FTMO: US100.cash). Hora del servidor = Nueva York + 7 h.
Rango nocturno: máximo/mínimo de 01:00 a 16:30 servidor (18:00 -> 09:30 ET).
Sesgo: si la apertura del cash (16:30) está en el tercio superior del rango nocturno -> solo largos;
       en el tercio inferior -> solo cortos; en el tercio medio no opera.
Entrada: orden stop en el máximo (largos) o mínimo (cortos) de los primeros 15 minutos (16:30-16:45).
Stop: el otro extremo de esos 15 minutos (1R). Sin TP. Cierre a las 22:55 (15:55 ET). Intradía: sin swap.
Peor caso intrabarra: si la vela de entrada toca también el stop, cuenta el stop."""
import sys
from pathlib import Path
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import COLUMNAS, resumen

NOCHE_INI, APERTURA, SALIDA = "01:00", "16:30", "22:55"
OR_MIN, TERCIO = 15, 1 / 3


def simular(df: pd.DataFrame, nombre="Overnight Bias USTEC", simbolo="USTEC", or_min=OR_MIN, tercio=TERCIO,
            salida=SALIDA, aleatorio=None, sin_sesgo=False) -> pd.DataFrame:
    """or_min: minutos del rango inicial (15 = real). tercio: umbral del sesgo (1/3 = real).
    aleatorio: np.random.Generator -> mismos días y misma ruptura, pero dirección al azar (control).
    sin_sesgo: True -> los días con sesgo opera la PRIMERA ruptura del rango inicial, en cualquier dirección."""
    filas = []
    k = or_min // 5                                                     # velas M5 del rango inicial
    for dia, g in df.groupby(df.index.normalize()):
        if dia.weekday() >= 5:
            continue
        noche = g.between_time(NOCHE_INI, APERTURA, inclusive="left")
        s = g.between_time(APERTURA, salida, inclusive="left")
        if len(noche) < 150 or len(s) <= k + 1 or s.index[0].strftime("%H:%M") != APERTURA:
            continue                                                    # día incompleto o sin apertura del cash
        nh, nl = noche["high"].max(), noche["low"].min()
        if nh <= nl:
            continue
        pos = (s["open"].iloc[0] - nl) / (nh - nl)                     # posición de la apertura en el rango nocturno
        if pos >= 1 - tercio:
            lado = "compra"
        elif pos <= tercio:
            lado = "venta"
        else:
            continue                                                    # tercio medio: no opera
        H, L, O, C = s["high"].values, s["low"].values, s["open"].values, s["close"].values
        orh, orl = H[:k].max(), L[:k].min()
        if orh <= orl:
            continue
        if aleatorio is not None:
            lado = "compra" if aleatorio.random() < 0.5 else "venta"
        # --- entrada: ruptura del rango inicial en la dirección del sesgo
        i_ent, ambos = None, False
        for i in range(k, len(s)):
            arriba, abajo = H[i] >= orh, L[i] <= orl
            if sin_sesgo:
                if arriba or abajo:
                    mas_cerca_arriba = abs(O[i] - orh) <= abs(O[i] - orl)          # si rompe ambos, el más cercano
                    lado = "compra" if (arriba and not abajo) or (arriba and abajo and mas_cerca_arriba) else "venta"
                    i_ent, ambos = i, arriba and abajo
                    break
            elif (arriba if lado == "compra" else abajo):
                i_ent, ambos = i, arriba and abajo
                break
        if i_ent is None:
            continue
        sg = 1 if lado == "compra" else -1
        ent = max(O[i_ent], orh) if sg == 1 else min(O[i_ent], orl)    # hueco: entra a la apertura de la vela
        sl = orl if sg == 1 else orh
        riesgo = abs(ent - sl)
        if riesgo <= 0:
            continue
        # --- salida: stop (peor caso) o cierre a las 22:55
        p_sal, motivo, i_sal = C[-1], "cierre", len(s) - 1
        for j in range(i_ent, len(s)):
            toca = (L[j] <= sl) if sg == 1 else (H[j] >= sl)
            if toca or (j == i_ent and ambos):
                p_sal, motivo, i_sal = ((min(O[j], sl) if sg == 1 else max(O[j], sl)) if j > i_ent else sl), "SL", j
                break
        R_bruto = sg * (p_sal - ent) / riesgo
        coste_R = s["coste"].iloc[0] / riesgo
        filas.append([nombre, simbolo, lado, s.index[i_ent], ent, sl, s.index[i_sal], p_sal,
                      riesgo, R_bruto, coste_R, R_bruto - coste_R, motivo])
    return pd.DataFrame(filas, columns=COLUMNAS)


if __name__ == "__main__":
    t = simular(cargar("USTEC", "M5"))
    print(resumen(t))
