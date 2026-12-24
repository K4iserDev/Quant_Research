"""
Procesa los datos históricos de MT5: carga los CSV originales,
valida su calidad, aplica costes de ejecución realistas y
exporta los datos limpios en formato Parquet para el backtesting.
"""
from pathlib import Path
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
LIMPIO = RAIZ / "data"
ALIAS = {"US100.cash": "USTEC", "GER40.cash": "DE40"}                # nombres de FTMO que no coinciden con los de SPECS
CORTE_VALIDACION = "2024-01-01"                     # desarrollo: antes · validación: desde esta fecha

# Especificaciones por símbolo (precios en la divisa del símbolo)
#   punto      -> tamaño de 1 punto de MT5 (el spread del CSV viene en puntos)
#   suelo      -> spread mínimo realista en precio (el SPREAD del export lo subestima)
#   slippage   -> deslizamiento medio por operación en precio
#   comision   -> comisión ida y vuelta en precio (comision_pct: en % del precio, cripto)
#   swap_l/_s  -> swap por noche de compras/ventas en puntos (swap_tipo "pct": % anual)
#   swap_triple -> día del swap triple (2 = miércoles por defecto, 4 = viernes en cripto)

SPECS = {
    "XAUUSD": {"punto": 0.01,  "suelo": 0.20,  "slippage": 0.05, "comision": 0.03, "swap_l": -85, "swap_s": -27},
    "BTCUSD": {"punto": 0.01,  "suelo": 10.0,  "slippage": 5.0, "comision_pct": 0.065,
               "swap_l": -30, "swap_s": -30, "swap_tipo": "pct", "swap_triple": 4},
    "XAGUSD": {"punto": 0.001, "suelo": 0.02,  "slippage": 0.005},
    "US500":  {"punto": 0.01,  "suelo": 0.50,  "slippage": 0.10},
    "USDJPY": {"punto": 0.001, "suelo": 0.005, "slippage": 0.003, "comision": 0.017,
               "swap_l": 2.02, "swap_s": -19.15},
    "GBPJPY": {"punto": 0.001, "suelo": 0.008, "slippage": 0.004, "comision": 0.017,
               "swap_l": None, "swap_s": None},
    "EURJPY": {"punto": 0.001, "suelo": 0.005, "slippage": 0.003, "comision": 0.017,
               "swap_l": 4.122, "swap_s": -9.933},
    "AUDJPY": {"punto": 0.001, "suelo": 0.005, "slippage": 0.003, "comision": 0.017,
               "swap_l": 8.406, "swap_s": -13.486},
    "CADJPY": {"punto": 0.001, "suelo": 0.005, "slippage": 0.003, "comision": 0.017,
               "swap_l": 2.574, "swap_s": -6.446},
    "CHFJPY": {"punto": 0.001, "suelo": 0.008, "slippage": 0.004, "comision": 0.017,
               "swap_l": -10.637, "swap_s": 4.401},
    "EURUSD": {"punto": 0.00001, "suelo": 0.00005, "slippage": 0.00002, "comision": 0.00006},
    "GBPUSD": {"punto": 0.00001, "suelo": 0.00005, "slippage": 0.00002, "comision": 0.00006},
    "USTEC":  {"punto": 0.01,  "suelo": 1.00,  "slippage": 0.50},   # Nasdaq (FTMO: US100.cash)
    "DE40":   {"punto": 0.01,  "suelo": 1.20,  "slippage": 0.50},   # DAX (FTMO: GER40.cash)
    "USOIL":  {"punto": 0.001, "suelo": 0.03,  "slippage": 0.0},    # petróleo WTI (FTMO: USOIL.cash)
}


def cargar_mt5_csv(ruta) -> pd.DataFrame:
    """Lee un export de MT5 (tabulador, cabeceras <DATE> <TIME>...) y devuelve velas indexadas por hora."""
    df = pd.read_csv(ruta, sep="\t")
    df.columns = [c.strip("<>").lower() for c in df.columns]
    df.index = pd.to_datetime(df.pop("date") + " " + df.pop("time"),
                              format="%Y.%m.%d %H:%M:%S")               # unimos las fechas y la hora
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
    df["coste"] = (df["spread"] + s["slippage"] + s.get("comision", 0.0)
                   + df["close"] * s.get("comision_pct", 0.0) / 100)               # comisión en % del precio (cripto)
    return df


def preparar(simbolo: str, tf: str, ruta_csv) -> tuple[pd.DataFrame, dict]:
    """Carga el CSV de data/raw, lo valida, aplica costes y guarda el parquet limpio en data/."""
    df = cargar_mt5_csv(ruta_csv)
    informe = validar(df)
    df = df[~df.index.duplicated(keep="first")]                         # quita duplicados si los hay
    df = aplicar_costes(df, simbolo)
    df.to_parquet(LIMPIO / f"{simbolo}_{tf}.parquet")                  # datos listos para el motor
    return df, informe


def cargar(simbolo: str, tf: str) -> pd.DataFrame:
    """Lee el parquet limpio ya preparado."""
    return pd.read_parquet(LIMPIO / f"{simbolo}_{tf}.parquet")


if __name__ == "__main__":
    for csv in sorted([*RAW.glob("*_M5_*.csv"), *RAW.glob("*_M1_*.csv")]):   # todos los exports de MT5 en data/raw
        simbolo, tf = csv.name.split("_")[:2]
        simbolo = ALIAS.get(simbolo, simbolo.removesuffix(".cash"))
        if simbolo not in SPECS:
            print(f"{simbolo}: sin especificaciones en SPECS, se omite")
            continue
        df, inf = preparar(simbolo, tf, csv)
        print(f"{simbolo:7s} {tf} {inf['inicio']:%Y-%m-%d} → {inf['fin']:%Y-%m-%d} | velas {inf['velas']} | "
              f"duplicados {inf['duplicados']} | spread 0: {inf['spread_cero_%']} % | "
              f"coste medio {df['coste'].mean():.4f}")
