"""La demo: velas coherentes y repetibles, y un motor que no fabrica ganancias en un mercado al azar."""
import numpy as np
import pandas as pd

import demo
from estrategias.range_breakout_jpy import simular


def test_velas_inventadas_coherentes_y_repetibles():
    df = demo.velas_inventadas()
    assert (df.high >= df[["open", "close"]].max(axis=1)).all()
    assert (df.low <= df[["open", "close"]].min(axis=1)).all()
    assert (df.index.day_of_week < 5).all()
    pd.testing.assert_frame_equal(df, demo.velas_inventadas())


def test_en_un_mercado_al_azar_no_hay_ventaja():
    # 8 mercados inventados, sin costes: la media tiene que ser compatible con cero
    R = np.concatenate([simular(demo.velas_inventadas(s)).R_bruto for s in range(8)])
    assert len(R) > 3000
    assert abs(R.mean()) < 3 * R.std() / len(R) ** 0.5
