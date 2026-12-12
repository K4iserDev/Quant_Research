"""Gotobi USDJPY (réplica de Cartera_10_FTMO v2.23, bloque 4).
Días gotobi (fecha de Tokio): 5, 10, 15, 20, 25 y último día del mes; si cae en fin de semana, el hábil anterior
(la lista de festivos japoneses del EA está vacía, así que solo se ajustan los fines de semana).
Entrada: compra a las 00:00 de Tokio del día gotobi (17:00/18:00 servidor del día anterior).
Stop de emergencia: 1 × ATR(14) diario de ayer (iATR de MT5 = media simple del rango verdadero).
Salida: 09:55 de Tokio (justo antes del fixing de las 09:55). Pasa el rollover de las 00:00 servidor: cobra swap.
R = distancia al stop (1 ATR). Peor caso intrabarra: si una vela toca el stop, cuenta el stop."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import cargar, SPECS
from core.motor import COLUMNAS, resumen, añadir_swap

SALIDA_TOKIO = "09:55"
SL_ATR = 1.0
MAX_SPREAD = 0.030


def hora_tokio(idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Hora del servidor (Nueva York + 7 h, con el horario de verano de EE. UU.) -> hora de Tokio (sin zona)."""
    ny = (idx - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=False, nonexistent="shift_forward")
    return ny.tz_convert("Asia/Tokyo").tz_localize(None)


def festivos_japon(años) -> set:
    """Festivos nacionales de Japón + cierres bancarios de fin de año (31-dic, 2 y 3-ene): no hay fixing."""
    import holidays                                                    # pip install holidays
    f = {pd.Timestamp(d) for d in holidays.Japan(years=años)}
    for a in años:
        f |= {pd.Timestamp(a, 12, 31), pd.Timestamp(a, 1, 2), pd.Timestamp(a, 1, 3)}
    return f


def dias_gotobi(inicio, fin, festivos=False) -> pd.Series:
    """Fechas gotobi entre inicio y fin -> tipo ('5-20', '25' o 'fin de mes').
    Si el día no es hábil (fin de semana y, con festivos=True, festivo japonés), pasa al hábil anterior."""
    años = range(pd.Timestamp(inicio).year - 1, pd.Timestamp(fin).year + 2)
    fest = festivos_japon(años) if festivos else set()
    out = {}
    for mes in pd.period_range(inicio, fin, freq="M"):
        for d, tipo in [(5, "5-20"), (10, "5-20"), (15, "5-20"), (20, "5-20"), (25, "25"),
                        (mes.days_in_month, "fin de mes")]:
            f = pd.Timestamp(mes.year, mes.month, d)
            while f.weekday() >= 5 or f in fest:                       # no hábil -> día anterior
                f -= pd.Timedelta(days=1)
            if f not in out or tipo == "fin de mes":                   # si coinciden, manda fin de mes
                out[f] = tipo
    return pd.Series(out).sort_index()


def atr_diario(df: pd.DataFrame, n=14) -> pd.Series:
    """ATR(14) de MT5 (media SIMPLE del rango verdadero) por día de servidor; valor de AYER para cada fecha."""
    d = df.resample("D").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    tr = pd.concat([d.high - d.low, (d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean().shift(1)


def simular(df: pd.DataFrame, nombre="Gotobi JPY", simbolo="USDJPY", dias=None, salida=SALIDA_TOKIO,
            sl_atr=SL_ATR, aleatorio=None, con_swap=True, festivos=False,
            be=None, trail=None, tp=None) -> pd.DataFrame:
    """dias: None (gotobi reales) o lista de fechas de Tokio a operar (para controles).
    aleatorio: np.random.Generator -> sustituye los días gotobi por el mismo número de días hábiles al azar.
    salida: hora de Tokio de cierre ("09:55" = real).
    festivos: False (real: el EA no tiene festivos cargados) o True -> ajusta y excluye los festivos japoneses.
    be: None (real) o k -> al llegar a +k R, el stop pasa a la entrada.
    trail: None (real) o (activación, distancia) en R -> desde +activación R, stop a 'distancia' R del máximo.
           El stop se actualiza con la vela cerrada y aplica desde la siguiente.
    tp: None (real) o k en R (R = 1 ATR; p. ej. 0.1 ≈ 10 pips). Si una vela toca SL y TP, cuenta el SL.
    Devuelve además la columna 'tipo' ('5-20', '25', 'fin de mes'; 'otro' en controles)."""
    tk = hora_tokio(df.index)
    fecha_tk = pd.Series(tk.normalize(), index=df.index)
    habiles = pd.DatetimeIndex(sorted(set(fecha_tk[fecha_tk.dt.weekday < 5])))
    if festivos:
        habiles = habiles.difference(pd.DatetimeIndex(sorted(festivos_japon(range(habiles[0].year, habiles[-1].year + 1)))))
    tipos = dias_gotobi(df.index[0], df.index[-1], festivos)
    if dias is None:
        dias = tipos.index.intersection(habiles)
    if aleatorio is not None:
        dias = pd.DatetimeIndex(np.sort(aleatorio.choice(habiles, size=len(dias), replace=False)))
    atr = atr_diario(df)
    h_sal = pd.Timedelta(salida + ":00")
    filas = []
    O, H, L, C, SP, CO = (df[c].values for c in ("open", "high", "low", "close", "spread", "coste"))
    tk_arr = tk.values
    for dia in dias:
        i0 = np.searchsorted(tk_arr, np.datetime64(dia))                       # primera vela >= 00:00 Tokio
        i1 = np.searchsorted(tk_arr, np.datetime64(dia + h_sal))               # vela de las 09:55 Tokio
        if i0 >= len(df) or i1 >= len(df) or i1 <= i0 or tk[i0] >= dia + pd.Timedelta(hours=7.5):
            continue                                                           # sin datos en la ventana
        fin_ventana = np.searchsorted(tk_arr, np.datetime64(dia + pd.Timedelta(hours=7.5)))
        while i0 < min(i1, fin_ventana) and SP[i0] > MAX_SPREAD:              # como el EA: si el spread es alto,
            i0 += 1                                                            # reintenta hasta 7,5 h después
        if i0 >= min(i1, fin_ventana):
            continue
        a = atr.get(df.index[i0].normalize())
        if a is None or pd.isna(a) or a <= 0:
            continue
        ent = O[i0]; sl = ent - sl_atr * a; riesgo = ent - sl
        p_sal, motivo, j_sal = O[i1], "cierre", i1                             # sale a la apertura de la vela 09:55
        sl0, mejor = sl, ent
        for j in range(i0, i1):
            if L[j] <= sl:
                p_sal, motivo, j_sal = (min(O[j], sl) if j > i0 else sl), "SL", j
                break
            if tp and H[j] >= ent + tp * riesgo:                                # TP (después del SL: peor caso)
                p_sal, motivo, j_sal = (max(O[j], ent + tp * riesgo) if j > i0 else ent + tp * riesgo), "TP", j
                break
            if be or trail:                                                    # BE / trailing con la vela cerrada
                mejor = max(mejor, H[j]); g = (mejor - ent) / riesgo
                if be and g >= be:
                    sl = max(sl, ent)
                if trail and g >= trail[0]:
                    sl = max(sl, mejor - trail[1] * riesgo)
        R_bruto = (p_sal - ent) / riesgo
        coste_R = CO[i0] / riesgo
        filas.append([nombre, simbolo, "compra", df.index[i0], ent, sl0, df.index[j_sal], p_sal,
                      riesgo, R_bruto, coste_R, R_bruto - coste_R, motivo, tipos.get(dia, "otro")])
    t = pd.DataFrame(filas, columns=COLUMNAS + ["tipo"])
    return añadir_swap(t, SPECS[simbolo]) if con_swap and len(t) else t


if __name__ == "__main__":
    t = simular(cargar("USDJPY", "M5"))
    print(resumen(t))