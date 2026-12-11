"""Fase 2 - Datos y costes: carga del export de MT5, validación y modelo de costes."""
from pathlib import Path
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]         
RAW = RAIZ / "data" / "raw"                      
LIMPIO = RAIZ / "data"                               

# Especificaciones por símbolo (precios en la divisa del símbolo)
#   punto      -> tamaño de 1 punto de MT5 (el spread del CSV viene en puntos)
#   suelo      -> spread mínimo realista en precio (el campo SPREAD del export subestima)
#   slippage   -> deslizamiento medio por operación en precio

SPECS = {
    "XAUUSD": {"punto": 0.01, "suelo": 0.20, "slippage": 0.05},
}


def cargar_mt5_csv(ruta) -> pd.DataFrame:
    """Lee un export de MT5 (tabulador, cabeceras <DATE> <TIME>...) y devuelve velas indexadas por hora."""
    df = pd.read_csv(ruta, sep="\t")
    df.columns = [c.strip("<>").lower() for c in df.columns]            # <OPEN> -> open
    df.index = pd.to_datetime(df.pop("date") + " " + df.pop("time"),
                              format="%Y.%m.%d %H:%M:%S")               # une fecha y hora
    df.index.name = "time"
    df = df.rename(columns={"spread": "spread_pts"}).drop(columns="vol", errors="ignore")
    return df.sort_index()


def validar(df: pd.DataFrame, minutos: int = 5) -> dict:
    """Informe de calidad: rango, duplicados, huecos y spread a 0."""
    paso = df.index.to_series().diff()
    vela = pd.Timedelta(minutes=minutos)
    huecos = paso[(paso > vela) & (paso < pd.Timedelta(days=2))]        # dentro de la semana
    return {
        "inicio": df.index.min(),
        "fin": df.index.max(),
        "velas": len(df),
        "duplicados": int(df.index.duplicated().sum()),
        "huecos": len(huecos),
        "hueco_max": huecos.max() if len(huecos) else pd.Timedelta(0),
        "spread_cero_%": round((df["spread_pts"] == 0).mean() * 100, 2),
        "velas_rollover": int((df.index.hour == 0).sum()),             # 00:00-00:59 servidor
        "velas_por_año": df.groupby(df.index.year).size().to_dict(),
    }


def aplicar_costes(df: pd.DataFrame, simbolo: str) -> pd.DataFrame:
    """Añade spread en precio (con suelo) y coste total por operación (spread + slippage)."""
    s = SPECS[simbolo]
    df = df.copy()
    df["spread"] = (df["spread_pts"] * s["punto"]).clip(lower=s["suelo"])   # spread real >= suelo
    df["coste"] = df["spread"] + s["slippage"]                                # coste de ida y vuelta en precio
    return df


def preparar(simbolo: str, tf: str, ruta_csv) -> tuple[pd.DataFrame, dict]:
    """Carga el CSV, guarda el original en data/raw, valida, aplica costes y guarda el limpio."""
    RAW.mkdir(parents=True, exist_ok=True)
    df = cargar_mt5_csv(ruta_csv)
    df.to_parquet(RAW / f"{simbolo}_{tf}.parquet")                     # copia original
    informe = validar(df)
    df = df[~df.index.duplicated(keep="first")]                         # quita duplicados si los hay
    df = aplicar_costes(df, simbolo)
    df.to_parquet(LIMPIO / f"{simbolo}_{tf}.parquet")                  # datos listos para el motor
    return df, informe


def cargar(simbolo: str, tf: str) -> pd.DataFrame:
    """Lee el parquet limpio ya preparado."""
    return pd.read_parquet(LIMPIO / f"{simbolo}_{tf}.parquet")


def coste_en_R(coste: float, riesgo: float) -> float:
    """Coste de una operación expresado en R (riesgo = distancia entrada-SL en precio)."""
    return coste / riesgo


if __name__ == "__main__":
    csv = next((RAIZ / "data"/ "raw").glob("XAUUSD_M5_*.csv"))                # export manual de MT5
    df, inf = preparar("XAUUSD", "M5", csv)
    for k, v in inf.items():
        print(f"{k:>15}: {v}")
    print(df[["close", "spread", "coste"]].tail())