"""Convierte velas M1 de Dukascopy (UTC, bid y ask) a CSV importable en MT5 como símbolo personalizado,
con la hora del servidor FTMO/IC (NY+7: UTC+2 en invierno, UTC+3 con el horario de verano de EE. UU.).

Uso:
    python herramientas/duka_a_mt5.py xauusd 0.01 [spread_fijo]
    (símbolo de Dukascopy en minúsculas, tamaño del punto del símbolo en MT5 y, opcional,
     un spread fijo en puntos que sustituye al de Dukascopy, p. ej. para BTC 2017-19)!data/README.md
Lee  data/raw/dukascopy/<sym>-m1-bid-*.csv y <sym>-m1-ask-*.csv
Crea data/raw/dukascopy/<SYM>_DUKA_M1_mt5.csv  (pestaña Bars del símbolo personalizado -> Import Bars)
Si no hay fichero ask, el spread queda a 0 y hay que fijarlo en la especificación del símbolo."""
import sys
from pathlib import Path
import pandas as pd

CARPETA = Path(__file__).resolve().parents[1] / "data" / "raw" / "dukascopy"


def leer(ruta: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta)
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    return df.set_index("timestamp")


def a_servidor(idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """UTC -> Nueva York -> +7 h (hora del servidor), sin zona horaria."""
    return idx.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)


def main(sym: str, punto: float, spread_fijo=None):
    bid_f = sorted(CARPETA.glob(f"{sym}-m1-bid-*.csv"))
    ask_f = sorted(CARPETA.glob(f"{sym}-m1-ask-*.csv"))
    if not bid_f:
        sys.exit(f"No encuentro {sym}-m1-bid-*.csv en {CARPETA}")
    bid = pd.concat(leer(f) for f in bid_f)
    bid = bid[~bid.index.duplicated()].sort_index()
    if ask_f:
        ask = pd.concat(leer(f) for f in ask_f)
        ask = ask[~ask.index.duplicated()].sort_index()
        spread = ((ask["open"].reindex(bid.index) - bid["open"]) / punto).round().clip(lower=0).fillna(0).astype(int)
    else:
        spread = pd.Series(0, index=bid.index)
    if spread_fijo is not None:
        spread = pd.Series(int(spread_fijo), index=bid.index)
    vol = bid["volume"] if "volume" in bid else pd.Series(0, index=bid.index)
    tickvol = (vol * 1e4).round().clip(lower=1).astype("int64")       # Dukascopy da volumen en millones: proxy de ticks
    bid = bid[(bid["high"] > bid["low"]) | (vol > 0)]                    # quita velas planas sin actividad (fines de semana)
    t = a_servidor(bid.index)
    out = pd.DataFrame({"<DATE>": t.strftime("%Y.%m.%d"), "<TIME>": t.strftime("%H:%M:%S"),
                        "<OPEN>": bid["open"].values, "<HIGH>": bid["high"].values, "<LOW>": bid["low"].values,
                        "<CLOSE>": bid["close"].values, "<TICKVOL>": tickvol.reindex(bid.index).values,
                        "<VOL>": 0, "<SPREAD>": spread.reindex(bid.index).values})
    destino = CARPETA / (f"{sym.upper()}_DUKA_M1_mt5.csv" if spread_fijo is None else f"{sym.upper()}_DUKA_SPR{int(spread_fijo)}_M1_mt5.csv")
    out.to_csv(destino, sep="\t", index=False)
    print(f"{destino.name}: {len(out):,} velas · {out['<DATE>'].iloc[0]} -> {out['<DATE>'].iloc[-1]} · "
          f"spread mediano {int(out['<SPREAD>'].median())} puntos")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(sys.argv[1].lower(), float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) == 4 else None)