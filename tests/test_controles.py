"""Controles al azar, permutaciones y Montecarlo: que midan lo que dicen medir."""
import numpy as np
import pandas as pd
import pytest

from core import montecarlo as mc
from core.stats import control_azar, ic_bootstrap, mcpt, permutar_por_hora, permutar_velas


@pytest.fixture
def mercado():
    """Diez días de velas M5 inventadas."""
    rng = np.random.default_rng(1)
    idx = pd.date_range("2024-01-08", periods=2880, freq="5min")
    c = 100 * np.exp(np.cumsum(rng.normal(0, 1e-3, len(idx))))
    o = np.r_[100, c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.0005, "low": np.minimum(o, c) * 0.9995, "close": c},
                        index=idx)


@pytest.mark.parametrize("permutar", [permutar_velas, permutar_por_hora])
def test_permutar_conserva_el_mercado_y_cambia_el_orden(mercado, permutar):
    p = permutar(mercado, seed=3)
    # misma subida total; al permutar por hora se ancla el primer cierre y puede variar en lo que mide una vela
    assert p.close.iloc[-1] == pytest.approx(mercado.close.iloc[-1], rel=0.005)
    cuerpo, cuerpo_p = np.log(mercado.close / mercado.open), np.log(p.close / p.open)
    assert np.sort(cuerpo_p) == pytest.approx(np.sort(cuerpo))          # las mismas velas...
    assert not np.allclose(cuerpo_p, cuerpo)                            # ...en otro orden
    assert (p.high >= p[["open", "close"]].max(axis=1) - 1e-9).all()
    assert (p.low <= p[["open", "close"]].min(axis=1) + 1e-9).all()


def test_permutar_por_hora_no_mezcla_horas(mercado):
    p = permutar_por_hora(mercado, seed=3)
    for hora in ("00:00", "12:35"):
        a, b = (np.log(x.close / x.open).at_time(hora).to_numpy() for x in (mercado, p))
        assert np.sort(a) == pytest.approx(np.sort(b))


def test_mcpt_p_valor():
    df = pd.DataFrame({c: [1.0, 2.0, 3.0] for c in ("open", "high", "low", "close")})
    assert mcpt(df, lambda _: 0.0, 1.0, n=99)[1] == 0.01                # ningún mercado falso la iguala
    assert mcpt(df, lambda _: 1.0, 1.0, n=99)[1] == 1.0                 # todos la igualan


def test_control_azar_distingue_ventaja_de_suerte():
    velas = pd.DataFrame({"R_neto": np.random.default_rng(0).normal(0, 1, 5000)})

    def simular(df, aleatorio):
        return df[aleatorio]
    buenas = velas[velas.R_neto > 1].head(200)
    azar, p = control_azar(velas, simular, buenas, n=99)
    assert p == 0.01
    assert abs(azar.mean()) < 0.05                                      # entrar al azar no gana nada
    assert control_azar(velas, simular, velas.iloc[:200], n=99)[1] > 0.05


def test_ic_bootstrap():
    assert ic_bootstrap([0.5] * 50).tolist() == [0.5, 0.5]
    lo, hi = ic_bootstrap(np.random.default_rng(0).normal(0.2, 1, 1000))
    assert lo < 0.2 < hi
    assert hi - lo == pytest.approx(2 * 1.96 / 1000 ** 0.5, rel=0.1)    # el ancho que da la teoría


# ── Montecarlo de FTMO ──

def test_recortes_de_riesgo_y_corte_diario():
    eq = np.array([0.0, -1.99, -2.0, -3.99, -4.0, 0.0])
    x = np.array([-1.0, -1.0, -1.0, -1.0, -1.0, -7.0])
    assert mc.paso(eq, x).tolist() == [-1, -1, -0.5, -0.5, -0.25, -4]


def test_recortar_edge_baja_la_media_y_no_la_volatilidad():
    r = np.array([1.0, -0.5, 0.7])
    assert mc.recortar_edge(r, 0.5).mean() == pytest.approx(r.mean() / 2)
    assert mc.recortar_edge(r, 0.5).std() == pytest.approx(r.std())


def test_fases_con_resultado_seguro():
    # +1 % diario: 10 días la primera fase y 5 la verificación
    gana = mc.challenge(np.full(30, 1.0))
    assert (gana["total"], gana["suspende"], gana["dias_total"]) == (1, 0, 15)
    # -1 % diario: 2 días enteros, 4 a la mitad y 20 a la cuarta parte hasta el corte del -9 %
    res, dias = mc.fase(np.full(30, -1.0), 10, np.random.default_rng(0))
    assert (res == -1).all() and (dias == 26).all()


def test_minimo_de_cuatro_dias():
    res, dias = mc.fase(np.full(30, 6.0), 10, np.random.default_rng(0))
    assert (res == 1).all() and (dias == 4).all()                       # llega el segundo día, pero hay que esperar
