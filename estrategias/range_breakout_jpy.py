"""Range Breakout USDJPY v2 (réplica de la cartera FTMO, EA v3.11).
Rango: máximo/mínimo de 03:00 a 06:00 servidor. A las 06:00, de lunes a viernes, si rango <= 0,6 % del precio:
Buy Stop en el máximo (SL en el mínimo) y Sell Stop en el mínimo (SL en el máximo), OCO, 1 operación al día.
Las ventas van al 50 % del riesgo: su R_neto cuenta la mitad (R_bruto y coste_R quedan sin ponderar).
Sin TP. A las 20:55 se cierra la posición y se borra la orden. No pasa la noche (sin swap).
Simulación en M5: peor caso intrabarra (si en la vela de entrada también se toca el SL, cuenta el SL;
si en una vela se tocan ambos lados, se entra por el más cercano a la apertura y se cuenta como pérdida)."""
import sys
from pathlib import Path
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar
from core.motor import COLUMNAS, resumen, atr_diario, rango_verdadero

RANGO_INI, RANGO_FIN, SALIDA = "03:00", "06:00", "20:55"
MAX_RANGO_PCT = 0.6
MAX_SPREAD = 0.030                      # 30 puntos (0,030 JPY) a las 06:00
PESOS = {"compra": 1.0, "venta": 0.5}   # riesgo de cada lado (1 = riesgo completo)


def simular(df: pd.DataFrame, nombre="Range Breakout JPY", simbolo="USDJPY", rango_ini=RANGO_INI,
            rango_fin=RANGO_FIN, salida=SALIDA, max_rango_pct=MAX_RANGO_PCT, lados=("compra", "venta"),
            aleatorio=None, tp=None, tendencia=None, confirmar=False, retest=False,
            min_rango_atr=None, be=None, trail=None, max_compresion=None, corte=None,
            mtf=None, max_spread=MAX_SPREAD, pesos=PESOS) -> pd.DataFrame:
    """aleatorio: None (reglas reales) o np.random.Generator -> dirección al azar con la misma entrada (control).
    tp: None (sin TP, real) o múltiplo del riesgo (p. ej. 2 = TP a 2R). Si en una vela se tocan SL y TP, cuenta el SL.
    tendencia: None (real) o N días -> si el cierre de ayer está por encima de su media de N días solo compra;
               si está por debajo, solo vende.
    confirmar: False (real, orden stop en el extremo) o True -> espera a que una vela M5 CIERRE fuera del rango
               y entra a la apertura de la vela siguiente (SL igual: el otro extremo del rango).
    retest: False (real) o True -> tras una vela que cierra fuera del rango, orden límite en el extremo roto;
            entra solo si el precio vuelve a tocarlo antes de tocar el SL (si no vuelve, no hay operación).
    min_rango_atr: None (real) o k -> no opera si el rango es menor que k × ATR(14) diario de ayer.
    be: None (real) o k -> al llegar a +k R, el SL pasa al precio de entrada.
    trail: None (real) o (activación, distancia) en R -> desde +activación R, SL a 'distancia' R del mejor precio.
           El stop se actualiza con la vela ya cerrada y aplica desde la siguiente (sin mirar dentro de la vela).
    max_compresion: None (real) o k -> a las 06:00 solo opera si rango / ATR M5 de las últimas 4 h < k.
    corte: None (real) o "HH:MM" -> si a esa hora no se ha activado ninguna orden, se borran (no hay operación).
    mtf: None (real) o (timeframe, n), p. ej. ("1h", 50) -> a las 06:00, si el último cierre COMPLETO de ese
         timeframe está por encima de su EMA(n) solo compra; si está por debajo, solo vende.
    max_spread: spread máximo a las 06:00 en precio (0,030 = 3 pips en USDJPY); None = sin filtro (otros símbolos).
    pesos: riesgo de cada lado, aplicado a R_neto (real: ventas al 50 %); None = los dos lados al 100 %."""
    filas = []
    alcista = None
    if tendencia:
        cierres = df["close"].resample("D").last().dropna()            # cierre diario (día de servidor)
        alcista = (cierres > cierres.rolling(tendencia).mean()).shift(1)  # dato de AYER: sin mirar el futuro
    atr_ayer = None
    if min_rango_atr:
        atr_ayer = atr_diario(df, 14, metodo="wilder")                 # ATR(14) Wilder de AYER
    atr_m5 = None
    if max_compresion:
        atr_m5 = rango_verdadero(df).rolling(48).mean()                 # ATR M5 de las últimas 48 velas (4 h)
    tf_alcista, tf_paso = None, None
    if mtf:
        tf_paso = pd.Timedelta(mtf[0])
        c_tf = df["close"].resample(mtf[0]).last().dropna()           # cierres del timeframe superior
        tf_alcista = c_tf > c_tf.ewm(span=mtf[1], adjust=False).mean()  # etiqueta = inicio de la vela
    n_rango = (pd.Timedelta(rango_fin + ":00") - pd.Timedelta(rango_ini + ":00")) / pd.Timedelta("5min")
    for dia, g in df.groupby(df.index.normalize()):
        if dia.weekday() >= 5:
            continue
        r = g.between_time(rango_ini, rango_fin, inclusive="left")    # velas del rango (03:00-05:55)
        s = g.between_time(rango_fin, salida, inclusive="left")       # velas de la sesión (06:00-20:50)
        if len(r) < 0.8 * n_rango or len(s) < 2:                      # día incompleto
            continue
        hi, lo = r["high"].max(), r["low"].min()
        rng = hi - lo
        if rng <= 0 or (max_rango_pct and rng > max_rango_pct / 100 * s["open"].iloc[0]):
            continue                                                   # filtro: rango > 0,6 % del precio
        if max_spread is not None and s["spread"].iloc[0] > max_spread:
            continue                                                   # filtro: spread alto a las 06:00
        if atr_ayer is not None:                                       # filtro: rango demasiado pequeño
            a = atr_ayer.get(dia)
            if a is None or pd.isna(a) or rng < min_rango_atr * a:
                continue
        if atr_m5 is not None:                                         # filtro: rango comprimido
            a = atr_m5.get(r.index[-1])                                 # ATR conocido al cierre del rango (05:55)
            if a is None or pd.isna(a) or rng / a >= max_compresion:
                continue
        lados_dia = lados
        if alcista is not None:                                        # filtro de tendencia D1
            a = alcista.get(dia)
            if a is None or pd.isna(a):
                continue
            lados_dia = tuple(x for x in lados if x == ("compra" if a else "venta"))
        if tf_alcista is not None:                                     # filtro multitimeframe
            a = tf_alcista.asof(s.index[0] - tf_paso)                  # última vela del TF superior ya CERRADA
            if pd.isna(a):
                continue
            lados_dia = tuple(x for x in lados_dia if x == ("compra" if a else "venta"))
        H, L, O, C = s["high"].values, s["low"].values, s["open"].values, s["close"].values
        coste = s["coste"].iloc[0]

        # --- entrada: primera ruptura del máximo o del mínimo (OCO, 1 operación al día)
        lado, i_ent, ambos = None, None, False
        if retest:                                                     # variante: cierre fuera y vuelta al nivel
            for i in range(len(s) - 1):
                if C[i] > hi and "compra" in lados_dia:
                    d = "compra"
                elif C[i] < lo and "venta" in lados_dia:
                    d = "venta"
                else:
                    d = None
                if d is None:
                    continue
                for j in range(i + 1, len(s)):
                    if (L[j] <= lo) if d == "compra" else (H[j] >= hi):
                        if (L[j] <= hi) if d == "compra" else (H[j] >= lo):     # vuelve al nivel y toca el SL
                            lado, i_ent, ambos = d, j, True
                        break                                          # sin retest antes del SL: no opera
                    if (L[j] <= hi) if d == "compra" else (H[j] >= lo):
                        lado, i_ent = d, j                             # la límite se llena
                        break
                break                                                  # solo la primera ruptura del día
        elif confirmar:                                                # variante: vela M5 que CIERRA fuera
            for i in range(len(s) - 1):
                if C[i] > hi and "compra" in lados_dia:
                    lado, i_ent = "compra", i + 1                      # entra en la apertura de la vela siguiente
                elif C[i] < lo and "venta" in lados_dia:
                    lado, i_ent = "venta", i + 1
                if lado:
                    break
        else:                                                          # real: orden stop en el extremo
            n_max = len(s) if corte is None else int((s.index < dia + pd.Timedelta(corte + ":00")).sum())
            for i in range(n_max):                                     # con corte: órdenes vivas solo hasta esa hora
                arriba, abajo = H[i] >= hi and "compra" in lados_dia, L[i] <= lo and "venta" in lados_dia
                if arriba and abajo:                                   # ambos en la misma vela: el más cercano
                    lado = "compra" if abs(O[i] - hi) <= abs(O[i] - lo) else "venta"
                    i_ent, ambos = i, True
                    break
                if arriba or abajo:
                    lado, i_ent = ("compra" if arriba else "venta"), i
                    break
        if lado is None:
            continue
        if retest:
            ent = min(O[i_ent], hi) if lado == "compra" else max(O[i_ent], lo)   # límite: el nivel o mejor (hueco)
        elif confirmar:
            ent = O[i_ent]                                             # apertura de la vela siguiente al cierre
        else:
            ent = max(O[i_ent], hi) if lado == "compra" else min(O[i_ent], lo)   # hueco: entra a la apertura
        sl = lo if lado == "compra" else hi                            # SL = el otro extremo del rango
        riesgo = abs(ent - sl)                                         # 1R
        if aleatorio is not None and aleatorio.random() < 0.5:        # control: misma entrada, dirección al revés
            lado = "venta" if lado == "compra" else "compra"
            sl = ent + riesgo if lado == "venta" else ent - riesgo
            ambos = False
        sg = 1 if lado == "compra" else -1

        # --- salida: SL (peor caso), TP opcional o cierre a las 20:55
        p_sal, motivo, i_sal = None, "cierre", len(s) - 1
        obj = ent + sg * tp * riesgo if tp else None                  # precio del TP
        sl0, mejor = sl, ent                                           # SL inicial y mejor precio alcanzado
        for j in range(i_ent, len(s)):
            toca_sl = (L[j] <= sl) if sg == 1 else (H[j] >= sl)
            if toca_sl or (j == i_ent and ambos):
                p_sal, motivo, i_sal = (min(O[j], sl) if sg == 1 else max(O[j], sl)) if j > i_ent else sl, "SL", j
                break
            if obj is not None and ((H[j] >= obj) if sg == 1 else (L[j] <= obj)):
                p_sal, motivo, i_sal = (max(O[j], obj) if sg == 1 else min(O[j], obj)) if j > i_ent else obj, "TP", j
                break
            if be or trail:                                            # BE / trailing con la vela cerrada
                mejor = max(mejor, H[j]) if sg == 1 else min(mejor, L[j])
                g = sg * (mejor - ent) / riesgo                        # beneficio máximo en R
                nuevo = sl
                if be and g >= be:
                    nuevo = max(nuevo, ent) if sg == 1 else min(nuevo, ent)
                if trail and g >= trail[0]:
                    cand = mejor - sg * trail[1] * riesgo
                    nuevo = max(nuevo, cand) if sg == 1 else min(nuevo, cand)
                sl = nuevo
        if p_sal is None:
            p_sal = C[-1]                                              # cierre de la vela 20:50 = precio a las 20:55

        R_bruto = sg * (p_sal - ent) / riesgo
        coste_R = coste / riesgo
        peso = pesos[lado] if pesos else 1.0                           # riesgo reducido en ese lado
        filas.append([nombre, simbolo, lado, s.index[i_ent], ent, sl0, s.index[i_sal], p_sal,
                      riesgo, R_bruto, coste_R, (R_bruto - coste_R) * peso, motivo])
    return pd.DataFrame(filas, columns=COLUMNAS)


if __name__ == "__main__":
    t = simular(cargar("USDJPY", "M5"))
    print(resumen(t))
