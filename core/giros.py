# Este archivo queda fuera de la licencia MIT del proyecto (ver «Licencia» en README_es.md).
"""Piezas comunes de las réplicas de ruptura de giros (estrategias/ruptura_giros_*.py).

Las cuatro comparten la señal: el último máximo o mínimo de giro que sigue sin romperse. Aquí están esa búsqueda, las
velas M1 preparadas para numba, las ventanas de noticias, el formato común de operaciones y el control al azar.
Las salidas van en cada módulo, porque cada componente original gestiona la posición de otra manera."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from core.datos import LIMPIO
from core.motor import COLUMNAS

NUNCA = 1e9                                                             # activación de una regla que no se usa
FIN, SL, TP, CORTE, CIERRE, SEMANA, PROTEGIDO, RESCATE = range(8)       # motivos de salida
MOTIVOS = ("fin de datos", "sl", "tp", "corte", "noticia o viernes", "semana", "protegido", "rescate")


def hm(texto: str) -> int:
    """"HH:MM" -> minuto del día."""
    h, m = texto.split(":")
    return int(h) * 60 + int(m)


def cargar_configs(archivo: str, clase, ejemplo: dict) -> dict:
    """Parámetros reales si existe data/<archivo>, que git ignora; si no, avisa y devuelve los de ejemplo."""
    ruta: Path = LIMPIO / archivo
    if not ruta.exists():
        print("Parámetros de EJEMPLO: estos resultados no son los del README")
        return ejemplo
    return {n: clase(**c) for n, c in json.loads(ruta.read_text(encoding="utf-8")).items()}


def leer_calendario() -> pd.DataFrame:
    return pd.read_csv(LIMPIO / "calendario_usa.csv", parse_dates=["fecha"])


@njit(cache=True)
def giro(x, desde, cerradas, techo, izq, der, vida):
    """Índice del giro más reciente de x, de 'desde' hacia atrás, que sigue sin romperse; -1 si no hay.

    x: máximos de las velas (para mínimos, cambiados de signo). cerradas: velas ya cerradas. techo: máximo de lo que
    viene después de 'desde', incluida la vela en curso. Un giro supera a las 'izq' velas anteriores, se confirma tras
    'der' velas y vale 'vida' velas más."""
    for i in range(desde, max(-1, cerradas - 1 - der - vida), -1):
        if cerradas - 1 - i >= der and i >= izq and x[i] >= techo and x[i] >= x[i - izq:i].max():
            return i
        techo = max(techo, x[i])
    return -1


class Mercado:
    """Velas M1 en matrices, con lo que comparten todas las simulaciones."""

    def __init__(self, m1: pd.DataFrame, punto: float, suelo: float = 0.0, extra: float = 0.0):
        """suelo: spread mínimo en precio. extra: spread que se suma a todas las velas (prueba de costes)."""
        self.m1, self.idx = m1, m1.index
        self.O, self.H, self.L, self.C = (m1[c].to_numpy(float) for c in ("open", "high", "low", "close"))
        self.sp_real = np.maximum(m1["spread_pts"].to_numpy(float) * punto, suelo)
        self.sp = self.sp_real + extra
        self.min = (self.idx.hour * 60 + self.idx.minute).to_numpy(np.int64)
        self.sem = self.idx.day_of_week.to_numpy(np.int64)
        self.abs = self.idx.to_numpy("datetime64[m]").astype(np.int64)  # minutos desde 1970
        self.dia = self.idx.normalize()
        apertura = m1["open"].groupby(self.dia).first()
        self.ref = apertura.shift(1).reindex(self.dia).to_numpy(float)  # apertura de la vela diaria anterior
        self._velas = {}

    def velas(self, horas: int) -> tuple:
        """Máximos y mínimos (con el signo cambiado); por minuto, velas cerradas y extremos de la vela en curso."""
        if horas not in self._velas:
            v = self.m1.resample(f"{horas}h").agg({"high": "max", "low": "min"}).dropna()
            cerradas = np.searchsorted(v.index, self.idx, side="right") - 1
            en_curso = []
            for c, s in (("high", 1), ("low", -1)):
                extremo = (s * self.m1[c]).groupby(cerradas).cummax()
                en_curso.append(extremo.groupby(cerradas).shift(1).fillna(-np.inf).to_numpy())
            self._velas[horas] = (v["high"].to_numpy(float), -v["low"].to_numpy(float), cerradas, *en_curso)
        return self._velas[horas]

    def bloqueado(self, calendario: pd.DataFrame, noticias: dict) -> np.ndarray:
        """Velas dentro de una ventana de noticias. noticias: tipo -> (hora de cierre, hora de vuelta)."""
        fuera = np.zeros(len(self.idx), bool)
        for tipo, (a, b) in noticias.items():
            fechas = calendario.fecha[calendario.tipo == tipo]
            fuera |= self.dia.isin(fechas) & (self.min >= hm(a)) & (self.min < hm(b))
        return fuera


def formato_comun(nombre: str, simbolo: str, mer: Mercado, filas: list, deslizamiento=0.0,
                  comision=None) -> pd.DataFrame:
    """Pasa las filas (vela, lado, precio de entrada, SL inicial, vela de salida, precio, motivo) al formato del repo.

    Los precios ya incluyen el spread. deslizamiento: en precio, al entrar y al salir, salvo en el TP (orden límite).
    comision: función del precio de entrada que da la comisión de ida y vuelta en precio."""
    if not filas:
        return pd.DataFrame(columns=COLUMNAS)
    i, lado, pe, sl, j, ps, motivo = (np.array(c) for c in zip(*filas))
    i, j, motivo = i.astype(int), j.astype(int), motivo.astype(int)
    riesgo = np.abs(pe - sl)
    extra = deslizamiento * np.where(motivo == TP, 1, 2) + (comision(pe) if comision else 0.0)
    coste = (mer.sp[i] + extra) / riesgo
    neto = (lado * (ps - pe) - extra) / riesgo
    t = pd.DataFrame(dict(zip(COLUMNAS, [nombre, simbolo, np.where(lado > 0, "compra", "venta"), mer.idx[i], pe, sl,
                                         mer.idx[j], ps, riesgo, neto + coste, coste, neto,
                                         np.array(MOTIVOS)[motivo]])))
    return t[motivo != FIN].sort_values("t_entrada", kind="stable", ignore_index=True)


def pct(ops: pd.DataFrame) -> pd.Series:
    """Resultado de cada operación en % del precio de entrada, con los costes incluidos."""
    return ops.R_neto * ops.riesgo / ops.p_entrada * 100


def resumen_pct(ops: pd.DataFrame) -> dict:
    """Las métricas del README. En %, porque con stops tan distintos R no permite comparar estrategias."""
    x = pct(ops)
    t = x.mean() / x.std() * len(x) ** 0.5
    return {"ops": len(x), "media_%": round(float(x.mean()), 3), "t": round(float(t), 2),
            "PF": round(float(x[x > 0].sum() / -x[x < 0].sum()), 2),
            "acierto_%": round(float((x > 0).mean() * 100), 1)}


def mover_semanas(mer: Mercado, ops: pd.DataFrame, rng: np.random.Generator, semanas: int = 8) -> tuple:
    """Control: cada entrada, con su lado y su hora, movida al azar de 1 a 'semanas' semanas. Devuelve velas M1 y lados.

    Al quedarse cerca de la fecha original, la tendencia de fondo del mercado ya va descontada."""
    salto = rng.integers(1, semanas + 1, len(ops)) * rng.choice([-7, 7], len(ops))
    velas = mer.idx.searchsorted(ops.t_entrada + pd.to_timedelta(salto, unit="D"))
    vale = (velas < len(mer.idx)) & ~np.isnan(mer.ref[np.minimum(velas, len(mer.idx) - 1)])
    return velas[vale], np.where(ops.direccion == "compra", 1, -1)[vale]


def control_azar(mer: Mercado, ops: pd.DataFrame, simula, tandas: int = 200, semilla: int = 0) -> dict:
    """simula: función que recibe unas entradas y devuelve sus operaciones, con las mismas salidas y costes que ops."""
    rng, real = np.random.default_rng(semilla), pct(ops).mean()
    azar = [simula(mover_semanas(mer, ops, rng)) for _ in range(tandas)]
    return {"PF_azar_mediana": round(float(np.median([resumen_pct(a)["PF"] for a in azar])), 2),
            "tandas_que_igualan": int(sum(pct(a).mean() >= real for a in azar)), "tandas": tandas}
