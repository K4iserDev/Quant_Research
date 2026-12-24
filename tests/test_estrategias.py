"""Cada estrategia sobre velas dibujadas a mano: entrada, stop, costes y peor caso dentro de la vela."""
import numpy as np
import pandas as pd
import pytest

from estrategias import donchian_oro, gotobi_jpy, overnight_bias_ustec, range_breakout_jpy, williams

DIA = "2024-01-09"                                                      # martes


def h(hora, dia=DIA):
    return f"{dia} {hora}"


def unica(t):
    """La única operación que debe haber."""
    assert len(t) == 1, t
    return t.iloc[0]


# ── Range Breakout: rango 03:00-06:00 entre 99,9 y 100,1, así que 1R = 0,2 ──

RANGO = {h("03:00"): (100, 100.1, 99.9, 100)}


def rango(velas, cambios, coste=0.0, spread=0.0, **kw):
    return range_breakout_jpy.simular(
        velas(DIA, "2024-01-10", 100, {**RANGO, **cambios}, coste=coste, spread=spread), **kw)


def test_rango_compra_y_cierre_por_hora(velas):
    dentro = {h(f"{a:02d}:{b:02d}"): (100.3, 100.3, 100.3, 100.3) for a in range(7, 21) for b in range(0, 60, 5)}
    t = unica(rango(velas, {**dentro, h("07:00"): (100, 100.3, 100, 100.3)}, coste=0.02))
    assert (t.direccion, t.motivo) == ("compra", "cierre")
    assert (t.p_entrada, t.sl_inicial) == pytest.approx((100.1, 99.9))
    assert t.R_bruto == pytest.approx(1)                                # gana 0,2 con 0,2 de riesgo
    assert t.coste_R == pytest.approx(0.1)
    assert t.R_neto == pytest.approx(0.9)
    assert t.t_salida == pd.Timestamp(h("20:50"))                       # última vela antes de las 20:55


def test_rango_venta_pesa_la_mitad(velas):
    t = unica(rango(velas, {h("07:00"): (100, 100, 99.8, 99.9), h("07:05"): (99.9, 100.2, 99.9, 100)}, coste=0.02))
    assert (t.direccion, t.motivo) == ("venta", "SL")
    assert t.R_bruto == pytest.approx(-1)
    assert t.R_neto == pytest.approx((-1 - 0.1) / 2)


def test_rango_vela_que_toca_los_dos_lados_es_perdida(velas):
    t = unica(rango(velas, {h("07:00"): (100.05, 100.2, 99.8, 100.2)}))   # cierra arriba, pero pudo tocar el SL
    assert (t.direccion, t.motivo) == ("compra", "SL")
    assert t.R_bruto == pytest.approx(-1)


def test_rango_si_la_misma_vela_toca_stop_y_objetivo_cuenta_el_stop(velas):
    vela = {h("07:00"): (100, 100.15, 100, 100.15), h("07:05"): (100.15, 101, 99.8, 101)}
    assert unica(rango(velas, vela, tp=2)).motivo == "SL"


def test_rango_hueco_entra_y_sale_a_la_apertura(velas):
    t = unica(rango(velas, {h("07:00"): (100.2, 100.2, 100.2, 100.2), h("07:05"): (99.5, 99.5, 99.5, 99.5)}))
    assert t.p_entrada == pytest.approx(100.2)                          # peor que el nivel, 100,1
    assert t.p_salida == pytest.approx(99.5)                            # peor que el stop, 99,9
    assert t.R_bruto == pytest.approx(-0.7 / 0.3)


@pytest.mark.parametrize("cambios, spread", [
    ({h("03:00"): (100, 100.7, 99.9, 100), h("07:00"): (100, 101, 100, 101)}, 0),   # rango del 0,8 %: demasiado
    ({h("07:00"): (100, 100.2, 100, 100.2)}, 0.05),                    # spread demasiado alto a las 06:00
    ({}, 0),                                                           # no rompe ningún lado
])
def test_rango_dias_sin_operacion(velas, cambios, spread):
    assert rango(velas, cambios, spread=spread).empty


def test_rango_break_even_mueve_el_stop_pero_no_el_riesgo(velas):
    vela = {h("07:00"): (100, 100.35, 100, 100.3), h("07:05"): (100.3, 100.3, 100, 100)}
    t = unica(rango(velas, vela, be=1))
    assert t.p_salida == pytest.approx(100.1)
    assert t.sl_inicial == pytest.approx(99.9)


# ── Donchian con canales de 3 y 2 velas ──

def donchian(velas, cambios, lado="compra", coste=0.0, **kw):
    base = {h("00:00"): (100, 101, 99, 100), h("00:05"): (100, 101, 99, 100), h("00:10"): (100, 101, 99, 100)}
    df = velas(DIA, h("01:00"), 100, {**base, **cambios}, coste=coste)
    return donchian_oro.simular(donchian_oro.señales(df, n_ent=3, n_sal=2, adx_min=0), lado=lado, **kw)


def test_donchian_canal_sin_la_vela_actual(velas):
    df = velas(DIA, h("00:25"), 100, {h("00:15"): (100, 500, 1, 100)})
    s = donchian_oro.señales(df, n_ent=3, n_sal=2, adx_min=0)
    assert np.isnan(s.nivel.iloc[2])
    assert (s.nivel.iloc[3], s.trail.iloc[3]) == (100, 100)             # la vela del pico no se ve a sí misma
    assert (s.nivel.iloc[4], s.trail.iloc[4]) == (500, 1)


def test_donchian_compra_y_trailing(velas):
    t = unica(donchian(velas, {
        h("00:15"): (100, 102, 100, 102),                              # rompe 101: entra con SL en 99 (1R = 2)
        h("00:20"): (102, 105, 102, 105),
        h("00:25"): (105, 106, 104, 106),                              # el stop ya está en 100
        h("00:30"): (106, 106, 101, 101)}, coste=0.1).iloc[:1])         # el stop sube a 102 y salta
    assert (t.p_entrada, t.sl_inicial, t.riesgo) == (101, 99, 2)
    assert (t.p_salida, t.motivo) == (102, "trailing")
    assert t.R_neto == pytest.approx(1 / 2 - 0.1 / 2)


def test_donchian_venta_es_el_espejo(velas):
    t = unica(donchian(velas, {h("00:15"): (100, 100, 98, 98), h("00:20"): (98, 102, 98, 98)}, "venta").iloc[:1])
    assert (t.p_entrada, t.sl_inicial, t.p_salida) == (99, 101, 101)
    assert t.R_bruto == -1


def test_donchian_stop_en_la_vela_de_entrada(velas):
    t = unica(donchian(velas, {h("00:15"): (100, 110, 98, 110)}).iloc[:1])
    assert (t.motivo, t.R_bruto) == ("SL", -1)
    assert t.t_entrada == t.t_salida


# ── Overnight Bias: noche entre 90 y 110; los primeros 15 minutos marcan el rango ──

def noche(velas, apertura, cambios, **kw):
    df = velas(DIA, "2024-01-10", apertura, {h("02:00"): (100, 110, 90, 100), **cambios})
    return overnight_bias_ustec.simular(df, **kw)


def test_overnight_solo_compra_arriba_y_solo_vende_abajo(velas):
    compra = unica(noche(velas, 105, {h("16:30"): (105, 106, 104, 105), h("17:00"): (105, 107, 105, 107)}))
    venta = unica(noche(velas, 95, {h("16:30"): (95, 96, 94, 95), h("17:00"): (95, 95, 93, 93)}))
    assert (compra.direccion, compra.p_entrada, compra.sl_inicial) == ("compra", 106, 104)
    assert (venta.direccion, venta.p_entrada, venta.sl_inicial) == ("venta", 94, 96)
    assert compra.R_bruto == pytest.approx(-0.5)                        # sale por hora a 105


def test_overnight_no_opera_en_el_tercio_central_ni_contra_el_sesgo(velas):
    assert noche(velas, 100, {h("16:30"): (100, 101, 99, 100), h("17:00"): (100, 105, 95, 100)}).empty
    assert noche(velas, 105, {h("16:30"): (105, 106, 104, 105), h("17:00"): (105, 105, 100, 105)}).empty


def test_overnight_peor_caso(velas):
    t = unica(noche(velas, 105, {h("16:30"): (105, 106, 104, 105), h("17:00"): (105, 109, 103, 109)}))
    assert (t.motivo, t.R_bruto) == ("SL", -1)


# ── Williams: rango de ayer 10, así que las órdenes van a ±5 de la apertura ──

def dos_dias(velas, cambios, **kw):
    return williams.simular(velas("2024-01-08", "2024-01-10", 100, {
        "2024-01-08 02:00": (100, 105, 95, 100), **cambios}), **kw)


def test_williams_niveles_y_perdida(velas):
    t = unica(dos_dias(velas, {h("03:00"): (100, 106, 100, 105), h("03:05"): (105, 105, 94, 95)}))
    assert (t.direccion, t.p_entrada, t.sl_inicial, t.riesgo) == ("compra", 105, 95, 10)
    assert (t.motivo, t.R_bruto) == ("SL", -1)


def test_williams_conserva_el_stop_inicial_al_moverlo(velas):
    t = unica(dos_dias(velas, {h("03:00"): (105, 116, 105, 115), h("03:05"): (115, 115, 100, 100)}, be=1))
    assert t.p_salida == 105                                            # sale en break-even
    assert t.sl_inicial == 95                                           # pero el stop inicial era 95


# ── Gotobi ──

def test_dias_gotobi_reales():
    enero = gotobi_jpy.dias_gotobi("2024-01-01", "2024-01-31")
    assert [d.day for d in enero.index] == [5, 10, 15, 19, 25, 31]      # el 20 fue sábado
    mayo = gotobi_jpy.dias_gotobi("2023-05-01", "2023-05-31")
    assert mayo.index[0] == pd.Timestamp("2023-05-02")                  # del 3 al 5 de mayo es festivo en Japón


@pytest.mark.parametrize("servidor, tokio", [
    ("2024-01-10 17:00", "2024-01-11 00:00"),                          # invierno en Nueva York
    ("2024-07-10 18:00", "2024-07-11 00:00"),                          # verano
])
def test_hora_de_tokio(servidor, tokio):
    assert gotobi_jpy.hora_tokio(pd.DatetimeIndex([servidor]))[0] == pd.Timestamp(tokio)


def test_gotobi_entra_sale_y_paga_el_swap(velas):
    # 1 de rango cada día -> 1R = 1. El 10-ene es gotobi: entra el 9 a las 17:00 y sale el 10 a las 02:55 (servidor)
    dias = pd.bdate_range("2023-12-11", "2024-01-10")
    cambios = {d + pd.Timedelta(hours=10): (100, 100.5, 99.5, 100) for d in dias}
    cambios[pd.Timestamp("2024-01-10 02:55")] = (100.3, 100.3, 100.3, 100.3)
    df = velas("2023-12-11", "2024-01-10 12:00", 100, cambios, coste=0.02)
    t = gotobi_jpy.simular(df[df.index.day_of_week < 5]).iloc[-1]
    assert (t.t_entrada, t.t_salida) == (pd.Timestamp("2024-01-09 17:00"), pd.Timestamp("2024-01-10 02:55"))
    assert t.riesgo == pytest.approx(1)
    assert t.R_bruto == pytest.approx(0.3)
    assert t.R_neto == pytest.approx(0.3 - 0.02 + 0.00202)              # una noche de swap a favor: 2,02 puntos
