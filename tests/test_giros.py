"""Réplicas de ruptura de giros, con parámetros y velas M1 inventados: no son los de los componentes reales."""
import numpy as np
import pandas as pd
import pytest

from core import giros
from core.giros import SL, TP, giro
from estrategias import ruptura_giros_divisas as divisas
from estrategias import ruptura_giros_nasdaq as nasdaq
from estrategias import ruptura_giros_oro as oro
from estrategias import ruptura_giros_petroleo as petroleo

DIA = "2024-01-09"
COMUN = dict(marco_h=1, izq=20, der=1, vida=50, desf_compra=0.0, desf_venta=0.0, paso=30)
NFP = {"NFP": ("17:32", "19:00")}


def _petroleo(m1, calendario):
    cfg = petroleo.Config(**COMUN, dist_compra=0.005, dist_venta=0.005, tp=0.01, sl=0.02, inicio="10:00",
                          fin_pendientes="20:00", cierre_viernes="21:30", noticias=NFP, max_spread=1, min_caro=5)
    return petroleo.simular(petroleo.Mercado(m1), cfg, calendario)


def _oro(m1, calendario):
    cfg = oro.Config(**COMUN, separacion=5, caduca_h=24, una_orden=True, sl=40, tp=20, marco_sl_h=1, velas_sl=1,
                     margen_sl=1e6, noticias=NFP)
    return oro.simular(giros.Mercado(m1, 0.01), cfg, calendario)


def _divisas(m1, calendario):
    cfg = divisas.Config(par="EURUSD", **COMUN, dist_compra=0.1, dist_venta=0.1, tp=1, sl=2, max_spread=1e9, min_caro=5,
                         cierre_viernes="21:30", noticias=NFP)
    return divisas.simular(giros.Mercado(m1, 0.00001), cfg, calendario, deslizamiento=0)


def _nasdaq(m1, calendario):
    cfg = nasdaq.Config(**COMUN, sl=2, tp=1, inicio="10:00", fin="22:00", cierre_viernes="22:00", noticias=NFP)
    return nasdaq.simular(giros.Mercado(m1, 0.01), cfg, calendario)


TODAS = pytest.mark.parametrize("replica", [_petroleo, _oro, _divisas, _nasdaq])


def dibuja(velas, despues, entrada=(2000, 2021, 2000, 2021), dias=("2024-01-08", "2024-01-10")):
    """Precio plano en 2.000 con un giro en 2.020 a las 05:30 y ruptura a las 17:30. SL a 40 y TP a 20 del nivel."""
    cambios = {f"{DIA} 05:30": (2000, 2020, 2000, 2000), f"{DIA} 17:30": entrada}
    return velas(*dias, 2000, {**cambios, **{f"{DIA} {k}": v for k, v in despues.items()}}, minutos=1)


def calendario(*fechas):
    return pd.DataFrame({"fecha": pd.to_datetime(list(fechas)), "tipo": ["NFP"] * len(fechas)})


def test_giro_el_mas_reciente_sin_romper():
    x = np.array([1.0, 1, 9, 1, 1, 5, 1, 1, 1])
    fin = len(x) - 1
    assert giro(x, fin, len(x), -np.inf, 2, 2, 50) == 5                 # el 5 es más reciente que el 9
    assert giro(x, fin, len(x), 6.0, 2, 2, 50) == 2                     # la vela en curso (6) rompe el 5, no el 9
    assert giro(x, fin, len(x), 10.0, 2, 2, 50) == -1                   # y si llega a 10, no queda ninguno
    assert giro(x, fin, len(x), -np.inf, 4, 2, 50) == -1                # con 4 a la izquierda, el 9 tapa al 5


def test_giro_necesita_confirmacion_y_caduca():
    x = np.array([1.0, 1, 1, 9, 1, 1])
    assert giro(x, 5, 6, -np.inf, 2, 2, 50) == 3
    assert giro(x, 5, 6, -np.inf, 2, 3, 50) == -1                       # solo hay dos velas después
    y = np.r_[x, np.linspace(0.9, 0.1, 9)]
    assert giro(y, len(y) - 1, len(y), -np.inf, 2, 2, 5) == -1          # ya ha pasado su vida


@TODAS
def test_ruptura_y_objetivo(velas, replica):
    t = replica(dibuja(velas, {"17:31": (2021, 2045, 2015, 2041)}), calendario())
    assert len(t) == 1
    t = t.iloc[0]
    assert (t.direccion, t.motivo) == ("compra", "tp")
    assert t.t_entrada == pd.Timestamp(f"{DIA} 17:30")
    assert (t.p_entrada, t.p_salida) == (2020, 2040)
    assert t.R_neto == pytest.approx(20 / t.riesgo, abs=1e-4)


@TODAS
def test_si_la_vela_toca_stop_y_objetivo_cuenta_el_stop(velas, replica):
    t = replica(dibuja(velas, {"17:31": (2021, 2045, 1970, 2041)}), calendario()).iloc[0]
    assert t.motivo == "sl"
    assert t.p_salida == pytest.approx(t.sl_inicial)
    assert t.R_neto == pytest.approx(-1, abs=1e-4)


@TODAS
def test_cierra_antes_de_la_noticia(velas, replica):
    m1 = dibuja(velas, {"17:31": (2021, 2022, 2019, 2021), "17:32": (2025, 2060, 2025, 2060)})
    t = replica(m1, calendario(DIA)).iloc[0]
    assert t.motivo.startswith("noticia")
    assert (t.t_salida, t.p_salida) == (pd.Timestamp(f"{DIA} 17:32"), 2025)   # a la apertura, sin ver el 2.060


@TODAS
def test_no_entra_durante_la_noticia(velas, replica):
    m1 = dibuja(velas, {"17:40": (2000, 2021, 2000, 2021), "17:41": (2021, 2045, 2015, 2041)},
                entrada=(2000, 2000, 2000, 2000))
    assert len(replica(m1, calendario())) == 1
    assert replica(m1, calendario(DIA)).empty


@pytest.mark.parametrize("replica", [_petroleo, _oro])
def test_limitacion_conocida_stop_en_la_vela_de_entrada(velas, replica):
    # La vela M1 que activa la compra también toca el stop, y la réplica sigue dentro: es optimista en ese caso.
    # Está cuantificado en docs/es/componentes_externos.md. Si algún día se cambia, este test avisa
    t = replica(dibuja(velas, {"17:31": (2021, 2045, 2015, 2041)}, entrada=(2000, 2021, 1970, 2021)), calendario())
    assert t.iloc[0].motivo == "tp"


def test_formato_comun_costes(velas):
    m1 = velas(DIA, "2024-01-10", 100, minutos=1)
    m1["spread_pts"] = 10                                               # 0,10
    mer = giros.Mercado(m1, 0.01)
    filas = [(0, 1, 100.1, 98.1, 5, 102.1, TP), (10, 1, 100.1, 98.1, 15, 98.1, SL)]
    t = giros.formato_comun("x", "X", mer, filas, deslizamiento=0.05, comision=lambda p: 0.02 * p / 100.1)
    # riesgo 2. El TP es una orden límite: solo desliza al entrar. El stop desliza al entrar y al salir
    assert t.R_neto.tolist() == pytest.approx([(2 - 0.05 - 0.02) / 2, (-2 - 0.10 - 0.02) / 2])
    assert (t.R_bruto - t.coste_R).tolist() == pytest.approx(t.R_neto.tolist())
    assert t.coste_R.tolist() == pytest.approx([(0.10 + 0.07) / 2, (0.10 + 0.12) / 2])


def test_ejemplos_publicos_no_se_confunden_con_los_reales(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(giros, "LIMPIO", tmp_path)                      # carpeta sin parámetros privados
    assert giros.cargar_configs("giros_oro.json", oro.Config, oro.EJEMPLO) is oro.EJEMPLO
    assert "EJEMPLO" in capsys.readouterr().out
