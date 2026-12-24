"""Revisión de la cuenta real frente al backtest: lectura de números, riesgo y veredictos."""
import numpy as np
import pandas as pd
import pytest

from herramientas import revision_backtest as rev


@pytest.mark.parametrize("texto, numero", [
    ("$1,234.50", 1234.5), ("($12.50)", -12.5), ("-12,50 €", -12.5), ("1.234,50", 1234.5)])
def test_numeros_de_ninjatrader(texto, numero):
    assert rev._num_nt(texto) == numero


def test_numeros_de_mt5():
    assert rev._num("10 000.00") == 10000
    assert np.isnan(rev._num(""))


def test_metricas_a_mano():
    m = rev.metricas([-1, -2, 3, 3])
    assert (m["ops"], m["PF"], m["WR"], m["DD_R"], m["total_R"]) == (4, 2, 50, 3, 3)


def test_riesgo_deducido_del_stop():
    # 0,1 lotes, gana 2 de precio y 20 $: el punto vale 100 por lote. Stop a 1 -> 10 $ de riesgo -> +2R
    df = pd.DataFrame({"lado": [1], "p_ent": [100.0], "p_sal": [102.0], "sl": [99.0], "vol": [0.1], "bruto": [20.0],
                       "simbolo": ["X"], "neto": [20.0]})
    r = rev._r_por_sl(df)
    assert r.riesgo[0] == pytest.approx(10)
    assert rev.a_R(r, "sl")[0] == pytest.approx(2)


def test_veredictos():
    normal = {"E_R": 50, "PF": 50, "WR": 50, "DD_R": 50}
    assert rev.veredicto(20, 20, normal, 50)[0] == "OK"
    assert rev.veredicto(5, 5, normal, 50)[0] == "POCAS OPS"
    assert rev.veredicto(20, 20, {**normal, "PF": 10}, 50)[0] == "VIGILAR"
    assert rev.veredicto(20, 20, {**normal, "DD_R": 97}, 50)[0] == "DESVÍO"
    assert rev.veredicto(20, 20, normal, 1)[0] == "DESVÍO"              # opera mucho menos de lo normal
