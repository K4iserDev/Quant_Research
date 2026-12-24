"""Métricas, swaps, indicadores y costes, con resultados calculados a mano."""
import numpy as np
import pandas as pd
import pytest

from core.datos import SPECS, aplicar_costes, cargar_mt5_csv, validar
from core.lab import t_exigida
from core.motor import adx, añadir_swap, atr_diario, diario, drawdown, rango_verdadero, resumen


def ops(R, fechas=None, **columnas):
    """Operaciones mínimas en formato común."""
    fechas = pd.to_datetime(fechas if fechas is not None else pd.date_range("2024-01-01", periods=len(R), freq="D"))
    return pd.DataFrame({"t_entrada": fechas, "t_salida": fechas, "R_neto": [float(r) for r in R], **columnas})


def una(entrada, salida, direccion="compra", precio=100.0, riesgo=1.0):
    return pd.DataFrame({"t_entrada": [pd.Timestamp(entrada)], "t_salida": [pd.Timestamp(salida)],
                         "direccion": [direccion], "p_entrada": [precio], "riesgo": [riesgo], "R_neto": [0.0]})


# ── métricas ──

def test_resumen_a_mano():
    # equity: 2, 1, 4, 2, 3  ->  ganado 6, perdido 3, peor caída de 4 a 2
    r = resumen(ops([2, -1, 3, -2, 1]))
    assert r["operaciones"] == 5
    assert r["total_R"] == 3
    assert r["PF"] == 2.0
    assert r["win_rate_%"] == 60
    assert r["E_R"] == 0.6
    assert r["max_DD_R"] == 2
    assert r["t"] == 0.65                                               # 0,6 / desv. típica 2,0736 · raíz de 5
    assert r["R_por_año"] == {2024: 3.0}


def test_drawdown_cuenta_las_perdidas_del_principio():
    # 0 -> -1 -> -3 -> 0: la peor caída es de 3 desde el saldo inicial, no de 2 desde la primera pérdida
    assert resumen(ops([-1, -2, 3]))["max_DD_R"] == 3
    assert drawdown(pd.Series([-1.0, -3.0, 0.0])).tolist() == [-1, -3, 0]


def test_diario_suma_por_dia_de_cierre():
    t = ops([1, 2, -4], ["2024-01-02 10:00", "2024-01-02 20:00", "2024-01-03 09:00"])
    assert diario(t).tolist() == [3, -4]


def test_t_exigida_crece_con_las_pruebas():
    assert t_exigida(1) == 1.96
    assert t_exigida(10) == 2.81
    assert t_exigida(100) == 3.48


# ── swaps ──

PUNTOS = {"punto": 0.01, "swap_l": -10, "swap_s": 5}                    # -0,10 por noche en compras, +0,05 en ventas


@pytest.mark.parametrize("entrada, salida, noches", [
    ("2024-01-09 10:00", "2024-01-09 23:00", 0),                       # martes, cierra el mismo día
    ("2024-01-09 10:00", "2024-01-10 01:00", 1),                       # martes a miércoles
    ("2024-01-10 10:00", "2024-01-11 01:00", 3),                       # la noche del miércoles es triple
    ("2024-01-12 10:00", "2024-01-15 01:00", 1),                       # viernes a lunes: el fin de semana no cobra
    ("2024-01-08 10:00", "2024-01-15 10:00", 7),                       # una semana entera: siete noches
])
def test_swap_noches(entrada, salida, noches):
    assert añadir_swap(una(entrada, salida), PUNTOS).R_neto[0] == pytest.approx(-0.10 * noches)


def test_swap_de_venta_y_riesgo():
    t = añadir_swap(una("2024-01-09 10:00", "2024-01-10 01:00", "venta", riesgo=0.5), PUNTOS)
    assert t.R_neto[0] == pytest.approx(0.05 / 0.5)                     # se cobra, y se mide en R


def test_swap_en_porcentaje_con_triple_el_viernes():
    cripto = {"swap_l": -36, "swap_s": -36, "swap_tipo": "pct", "swap_triple": 4}
    noche = 1000 * 0.36 / 360                                           # 1 por noche
    jueves = añadir_swap(una("2024-01-11 10:00", "2024-01-12 01:00", precio=1000), cripto)
    viernes = añadir_swap(una("2024-01-12 10:00", "2024-01-13 01:00", precio=1000), cripto)
    assert jueves.R_neto[0] == pytest.approx(-noche)
    assert viernes.R_neto[0] == pytest.approx(-3 * noche)


def test_sin_datos_de_swap_no_cambia_nada():
    t = una("2024-01-09", "2024-01-12")
    assert añadir_swap(t, {"punto": 0.01}).R_neto[0] == 0


# ── indicadores ──

def test_rango_verdadero_incluye_el_hueco():
    d = pd.DataFrame({"high": [10, 15], "low": [8, 14], "close": [9, 14.5]})
    assert rango_verdadero(d).tolist() == [2, 6]                        # 15 - 9 (cierre anterior), no 15 - 14


def test_atr_usa_solo_dias_anteriores(velas):
    # rangos diarios 1, 2, 3 y 100. El cuarto día no puede saber que ese mismo día se movió 100
    dias = pd.date_range("2024-01-08", periods=4)
    cambios = {d + pd.Timedelta(hours=1): (100, 100 + r, 100, 100) for d, r in zip(dias, (1, 2, 3, 100))}
    atr = atr_diario(velas(dias[0], dias[-1] + pd.Timedelta(days=1), 100, cambios), n=3)
    assert np.isnan(atr.iloc[2])
    assert atr.iloc[3] == pytest.approx(2)


def test_adx_de_una_tendencia_perfecta_es_100():
    sube = pd.DataFrame({"high": np.arange(2.0, 102), "low": np.arange(1.0, 101), "close": np.arange(1.5, 101)})
    assert adx(sube).iloc[-1] == pytest.approx(100)


# ── costes y lectura de datos ──

def test_costes_con_spread_minimo_y_slippage(velas):
    df = velas("2024-01-08", "2024-01-08 00:10", 2000)
    df["spread_pts"] = [0, 50]                                          # 0 -> se aplica el mínimo de 0,20; 50 -> 0,50
    c = aplicar_costes(df, "XAUUSD")
    fijo = SPECS["XAUUSD"]["slippage"] + SPECS["XAUUSD"]["comision"]
    assert c.spread.tolist() == pytest.approx([0.20, 0.50])
    assert c.coste.tolist() == pytest.approx([0.20 + fijo, 0.50 + fijo])


def test_comision_en_porcentaje_del_precio(velas):
    c = aplicar_costes(velas("2024-01-08", "2024-01-08 00:05", 100_000), "BTCUSD")
    assert c.coste.iloc[0] == pytest.approx(10 + 5 + 65)                # spread mínimo + slippage + 0,065 %


def test_lee_el_csv_de_mt5_y_cuenta_sus_defectos(tmp_path):
    csv = tmp_path / "X_M5_1.csv"
    csv.write_text("<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n"
                   "2024.01.08\t00:20:00\t1\t2\t0.5\t1.5\t9\t0\t0\n"     # desordenada, tras un hueco de 15 minutos
                   "2024.01.08\t00:00:00\t1\t2\t0.5\t1.5\t9\t0\t3\n"
                   "2024.01.08\t00:05:00\t1\t2\t0.5\t1.5\t9\t0\t3\n"
                   "2024.01.08\t00:05:00\t1\t2\t0.5\t1.5\t9\t0\t3\n")
    df = cargar_mt5_csv(csv)
    assert df.index.is_monotonic_increasing
    v = validar(df)
    assert (v["velas"], v["duplicados"], v["huecos"], v["spread_cero_%"]) == (4, 1, 1, 25)
    assert v["hueco_max"] == pd.Timedelta(minutes=15)
