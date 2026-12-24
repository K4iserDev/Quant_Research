"""Ruptura de giros en petróleo (USOIL M1): reconstrucción de tres estrategias de un componente externo comercial.

ORIGEN: esta lógica NO es una idea propia. Es ingeniería inversa de un EA comercial que opera en la cuenta: las reglas
se dedujeron solo de las órdenes y operaciones de su backtest y de las velas, sin abrir ni descompilar el programa.
Es una aproximación, no una copia exacta. La cuenta real opera el componente original, no este código.
PARÁMETROS: los reales no se publican. EJEMPLO solo sirve para probar el código, con valores redondos elegidos a mano;
los resultados del README NO salen de él, sino de un archivo privado (data/giros_petroleo.json).
Aviso: los reales vienen ya optimizados sobre casi todo el periodo de datos, así que no hay validación limpia.

Lógica (hora de servidor, Nueva York + 7 h). ref = apertura de la vela diaria anterior:
1. Giro: máximo (o mínimo) de una vela de varias horas que supera a las 'izq' velas anteriores y a las 'der' siguientes.
   Vale el más reciente que no se haya roto, durante 'vida' velas más.
2. Entrada: Buy Stop en máximo - desf_compra * ref y Sell Stop en mínimo + desf_venta * ref (un desfase positivo entra
   ANTES de la rotura). La orden solo se pone si el precio está al menos a dist_compra / dist_venta * ref del nivel.
3. Las órdenes se revisan cada 'paso' minutos desde 'inicio' hasta 'fin_pendientes'. Una posición a la vez.
4. TP = tp * ref desde el nivel. SL = sl * nivel. Opcionales: trailing y rescate (si la pérdida pasa de un punto,
   el TP baja a un rebote fijo desde el peor precio y sale perdiendo menos).
5. Corte rápido: si la vela de la entrada cierra en contra y al otro lado del nivel, sale.
6. Cierra el viernes por la noche y antes de NFP, CPI y Fed.
Peor caso intrabarra: si en la misma vela M1 se tocan SL y TP, cuenta el SL. R = distancia al SL inicial.
No incluye swap, así que los resultados son algo optimistas.

Datos: velas M1 de USOIL en data/USOIL_M1.parquet y fechas de las noticias en data/calendario_usa.csv.
Uso: python -m estrategias.ruptura_giros_petroleo"""
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from core.datos import LIMPIO, cargar
from core.motor import COLUMNAS, resumen

NUNCA = 24 * 60                                                         # minutos del día
PRIVADO = LIMPIO / "giros_petroleo.json"                                # parámetros reales, fuera de git
HUECO = ("2023-08-31", "2023-12-15")                                    # el export casi no trae velas en ese tramo


def hm(texto: str) -> int:
    h, m = texto.split(":")
    return int(h) * 60 + int(m)


@dataclass(frozen=True)
class Config:
    """Parámetros de una estrategia. Las distancias son fracciones de ref; el SL, del nivel."""
    marco_h: int                       # velas de los giros, en horas
    izq: int                           # velas anteriores que supera el giro
    der: int                           # velas siguientes que lo confirman
    vida: int                          # velas que vale el nivel una vez confirmado
    desf_compra: float
    desf_venta: float
    dist_compra: float
    dist_venta: float
    tp: float
    sl: float
    inicio: str                        # primera revisión de órdenes del día
    paso: int                          # minutos entre revisiones
    fin_pendientes: str
    cierre_viernes: str
    noticias: dict                     # tipo -> (hora de cierre, hora de vuelta)
    max_spread: float                  # quita las órdenes si el spread lo supera...
    min_caro: int                      # ...durante estas velas M1 seguidas
    corte_min: int = 0                 # vela del corte rápido, en minutos; 0 = sin corte
    trailing: tuple = ()               # (activación, distancia)
    rescate: tuple = ()                # (pérdida que lo activa, rebote que espera)
    inicio_min: int = 60               # minuto del día antes del que nunca opera (apertura del mercado)
    inicio_lunes_min: int = 60


# Valores inventados para probar el código: no son los de la réplica ni dan los resultados del README
EJEMPLO = {
    "Ejemplo": Config(
        marco_h=6, izq=10, der=10, vida=50, desf_compra=0.0, desf_venta=0.0, dist_compra=0.01, dist_venta=0.01,
        tp=0.02, sl=0.04, inicio="10:00", paso=30, fin_pendientes="20:00", cierre_viernes="21:30", max_spread=0.002,
        min_caro=5, noticias={"NFP": ("15:00", "17:00"), "CPI": ("15:00", "17:00"), "FED": ("20:00", "24:00")}),
}


def cargar_configs() -> dict:
    """Parámetros reales si existe el archivo privado; si no, los de ejemplo."""
    if not PRIVADO.exists():
        return EJEMPLO
    return {n: Config(**c) for n, c in json.loads(PRIVADO.read_text(encoding="utf-8")).items()}


def giros(x: np.ndarray, izq: int, der: int, vida: int) -> list:
    """Para mínimos de x: índices de los giros sin romper cuando ya han cerrado k velas, del más viejo al más nuevo."""
    n = len(x)
    vigente = [()] * (n + 1)
    vivos = []
    for k in range(1, n + 1):
        ultimo = x[k - 1]
        vivos = [i for i in vivos if x[i] <= ultimo and k - i <= der + vida]
        i = k - 1 - der
        if i >= izq and x[i] <= x[i - izq:i].min() and x[i] <= x[i + 1:k].min():
            vivos.append(i)
        vigente[k] = tuple(vivos)
    return vigente


class Mercado:
    """Velas M1 en matrices, con lo que comparten todas las simulaciones."""

    def __init__(self, m1: pd.DataFrame, spread_extra: float = 0.0):
        self.idx = m1.index
        self.O, self.H, self.L, self.C = (m1[c].to_numpy(float) for c in ("open", "high", "low", "close"))
        self.sp = m1["spread"].to_numpy(float) + spread_extra
        self.min = (m1.index.hour * 60 + m1.index.minute).to_numpy()
        dias = m1.index.normalize()
        corte = np.flatnonzero(np.r_[True, dias[1:] != dias[:-1]])
        self.ini, self.fin, self.dias = corte, np.r_[corte[1:], len(m1)], dias[corte]
        apertura = pd.Series(self.O[corte], self.dias)
        self.ref = apertura.shift(1).to_numpy()
        self.m1 = m1
        self._caros = {}

    def minutos_caros(self, tope: float) -> np.ndarray:
        """Velas M1 seguidas, contando la actual, con el spread por encima de tope * ref."""
        if tope not in self._caros:
            alto = self.sp > tope * np.nan_to_num(np.repeat(self.ref, self.fin - self.ini), nan=1e9)
            n = np.arange(len(alto))
            self._caros[tope] = n - np.maximum.accumulate(np.where(alto, -1, n))
        return self._caros[tope]

    def velas(self, horas: int) -> pd.DataFrame:
        return self.m1.resample(f"{horas}h").agg({"high": "max", "low": "min"}).dropna()


def desfase_horario(dia: pd.Timestamp) -> int:
    """1 si EE. UU. ya ha cambiado la hora y Europa no (o al revés): esas semanas las noticias van una hora antes."""
    horas = [dia.tz_localize(z).utcoffset().total_seconds() / 3600 for z in ("Europe/London", "America/New_York")]
    return int(horas[0] - horas[1] != 5)


def bloqueos(cfg: Config, calendario: pd.DataFrame) -> dict:
    """Ventanas sin operar por día: {día: [(minuto de cierre, minuto de vuelta)]}."""
    salida = {}
    for f in calendario.itertuples():
        if f.tipo in cfg.noticias:
            a, b = map(hm, cfg.noticias[f.tipo])
            d = 60 * desfase_horario(f.fecha)
            salida.setdefault(f.fecha, []).append((max(a - d, 0), b if b == NUNCA else b - d))
    return salida


def simular(mer: Mercado, cfg: Config, calendario: pd.DataFrame, nombre="Giros petróleo", simbolo="USOIL",
            entradas: dict = None) -> pd.DataFrame:
    """entradas: None (reglas reales) o {día: (índice de vela, lado)} -> mismas salidas con otras entradas (control)."""
    fin_pendientes, cierre_viernes = hm(cfg.fin_pendientes), hm(cfg.cierre_viernes)
    velas = mer.velas(cfg.marco_h)
    cierre_vela = (velas.index + pd.Timedelta(hours=cfg.marco_h)).to_numpy()
    hi, lo = velas["high"].to_numpy(), velas["low"].to_numpy()
    g_max, g_min = giros(-hi, cfg.izq, cfg.der, cfg.vida), giros(lo, cfg.izq, cfg.der, cfg.vida)
    no_operar = bloqueos(cfg, calendario)
    O, H, L, C, SP, M = mer.O, mer.H, mer.L, mer.C, mer.sp, mer.min
    caros = mer.minutos_caros(cfg.max_spread)
    tiempos = mer.idx.to_numpy()
    filas, pos = [], None

    def cerrar(i, precio, motivo):
        nonlocal pos
        s, pe = pos["s"], pos["pe"]
        riesgo = abs(pe - pos["sl"])
        R, coste = s * (precio - pe) / riesgo, SP[pos["i"]] / riesgo     # el precio ya incluye el spread
        filas.append([nombre, simbolo, "compra" if s > 0 else "venta", mer.idx[pos["i"]], pe, pos["sl"], mer.idx[i],
                      precio, riesgo, R + coste, coste, R, motivo])
        pos = None

    for d, dia in enumerate(mer.dias):
        ref, a, b = mer.ref[d], mer.ini[d], mer.fin[d]
        if np.isnan(ref) or b - a < 60:
            continue
        ventanas = no_operar.get(dia, [])
        cierres = [x for x, _ in ventanas] + ([cierre_viernes] if dia.weekday() == 4 else [])
        inicio = max(hm(cfg.inicio), cfg.inicio_lunes_min if dia.weekday() == 0 else cfg.inicio_min)
        pasos = [inicio] + [p for p in range(0, fin_pendientes, cfg.paso) if p > inicio]
        pasos += [y for _, y in ventanas if inicio < y < fin_pendientes]
        pasos = [p for p in sorted(set(pasos)) if not any(x <= p < y for x, y in ventanas)]
        topes = sorted(set(pasos + [x for x, _ in ventanas] + [fin_pendientes]))
        i_paso = a + np.searchsorted(M[a:b], pasos)
        siguiente = {p: a + np.searchsorted(M[a:b], next(t for t in topes if t > p)) for p in pasos}

        finales = {a + np.searchsorted(M[a:b], x) for x, _ in ventanas}
        i = a
        if pos and dia.weekday() < pos["semana"]:                      # festivo: no hubo cierre de viernes
            cerrar(a, O[a] + (SP[a] if pos["s"] < 0 else 0), "semana")
        n = 0
        viva = {1: None, -1: None}                                          # nivel de la orden puesta en cada lado
        while True:
            if pos is None and entradas is not None:
                if dia not in entradas or entradas[dia][0] < i:
                    break
                j, s = entradas[dia]
                opciones = [(j, s, O[j] + (SP[j] if s > 0 else 0))]
            elif pos is None:
                while n < len(pasos) and i_paso[n] < i:
                    n += 1
                if n == len(pasos):
                    break
                j, fin = i_paso[n], siguiente[pasos[n]]
                n += 1
                if fin in finales:
                    viva_sig = {1: None, -1: None}
                else:
                    viva_sig = viva
                if j >= fin:
                    continue
                caro = np.flatnonzero(caros[j:fin] >= cfg.min_caro)
                if len(caro):                                           # la orden cae y se repone en el paso siguiente
                    fin, viva_sig = j + caro[0], {1: None, -1: None}
                    if fin == j:
                        viva = viva_sig
                        continue
                k = np.searchsorted(cierre_vela, tiempos[j], side="right")
                abre = np.searchsorted(tiempos, cierre_vela[k - 1])     # vela en curso: también puede romper el giro
                opciones = []
                for s in (1, -1):
                    if s > 0:
                        roto = H[abre:j].max() if j > abre else -np.inf
                        cand = [round(hi[g] - cfg.desf_compra * ref, 3) for g in g_max[k] if hi[g] >= roto]
                        hueco, minimo = (cand[-1] - O[j] - SP[j] if cand else -1), cfg.dist_compra * ref
                    else:
                        roto = L[abre:j].min() if j > abre else np.inf
                        cand = [round(lo[g] + cfg.desf_venta * ref, 3) for g in g_min[k] if lo[g] <= roto]
                        hueco, minimo = (O[j] - cand[-1] if cand else -1), cfg.dist_venta * ref
                    if cand and hueco >= minimo:
                        viva[s] = cand[-1]                              # si no hay hueco, sigue la orden anterior
                    if viva[s] is None:
                        continue
                    toca = H[j:fin] + SP[j:fin] >= viva[1] if s > 0 else L[j:fin] <= viva[-1]
                    t = np.flatnonzero(toca)
                    if len(t):
                        opciones.append((j + t[0], s, viva[s]))
                if not opciones:
                    viva = viva_sig
                    continue
            if pos is None:
                viva = {1: None, -1: None}
                i, s, nivel = min(opciones)
                pe = max(nivel, O[i] + SP[i]) if s > 0 else min(nivel, O[i])
                pos = dict(i=i, s=s, nivel=nivel, pe=pe, ref=ref, tp=nivel + s * cfg.tp * ref,
                           sl=nivel * (1 - s * cfg.sl), semana=dia.weekday(), mejor=pe, peor=pe)
                if cfg.corte_min:
                    c0 = M[i] - M[i] % cfg.corte_min
                    e = a + np.searchsorted(M[a:b], c0 + cfg.corte_min)
                    pos["corte"] = (a + np.searchsorted(M[a:b], c0), e)
                # El TP dentro de la propia vela M1 de entrada no se puede ordenar: solo cuenta desde la siguiente
                i += 1
                continue

            pos["semana"] = dia.weekday()
            s, limite, motivo = pos["s"], b, None
            for x in cierres:
                q = a + np.searchsorted(M[a:b], x)
                if i <= q < limite:
                    limite, motivo = q, "viernes" if x == cierre_viernes else "noticia"
            c = pos.pop("corte", None)
            if c and i <= c[1] <= limite and c[1] < b:
                fin_vela = C[c[1] - 1]
                if s * (fin_vela - O[c[0]]) < 0 and s * (fin_vela - pos["nivel"]) < 0:
                    limite, motivo = c[1], "corte"
            seg = slice(i, limite)
            alto, bajo = (H[seg], L[seg]) if s > 0 else (H[seg] + SP[seg], L[seg] + SP[seg])
            fav, con = (alto, bajo) if s > 0 else (bajo, alto)
            sl = np.full(len(fav), pos["sl"])
            if cfg.trailing and len(fav):
                act, dist = (z * pos["ref"] for z in cfg.trailing)
                previo = np.r_[pos["mejor"], fav[:-1]]
                mejor = s * np.maximum.accumulate(s * np.r_[pos["mejor"], previo])[1:]
                activo = s * (mejor - pos["nivel"]) >= act
                sl = np.where(activo, s * np.maximum(s * sl, s * (mejor - s * dist)), sl)
                pos["mejor"] = s * max(s * mejor[-1], s * fav[-1])
            t_sl = np.flatnonzero(s * (con - sl) <= 0)
            tp = np.full(len(fav), pos["tp"])
            if cfg.rescate and len(fav):
                act, rebote = (z * pos["ref"] for z in cfg.rescate)
                peor = s * np.minimum.accumulate(s * np.r_[pos["peor"], con])
                hundido = s * (peor[:-1] - pos["nivel"]) <= -act
                tp = np.where(hundido, s * np.minimum(s * tp, s * (peor[:-1] + s * rebote)), tp)
                pos["peor"] = peor[-1]
            t_tp = np.flatnonzero(s * (fav - tp) >= 0)
            i_sl, i_tp = (t[0] if len(t) else len(fav) for t in (t_sl, t_tp))
            ap = O + SP if s < 0 else O
            if min(i_sl, i_tp) < len(fav):
                if i_sl <= i_tp:
                    z = i + i_sl
                    cerrar(z, s * min(s * sl[i_sl], s * ap[z]), "sl")
                else:
                    z = i + i_tp
                    cerrar(z, s * max(s * tp[i_tp], s * ap[z]), "tp")
                i = z + 1
            elif limite < b:
                cerrar(limite, ap[limite], motivo)
                i = limite
            else:
                break
    return pd.DataFrame(filas, columns=COLUMNAS)


def entradas_al_azar(mer: Mercado, ops: pd.DataFrame, rng: np.random.Generator) -> dict:
    """Control: las mismas horas y direcciones que las operaciones reales, repartidas en días al azar."""
    dias = rng.choice(len(mer.dias), len(ops), replace=False)
    minutos = ops.t_entrada.dt.hour * 60 + ops.t_entrada.dt.minute
    lados = np.where(ops.direccion == "compra", 1, -1)
    out = {}
    for d, m, s in zip(dias, minutos, lados):
        i = mer.ini[d] + np.searchsorted(mer.min[mer.ini[d]:mer.fin[d]], m)
        if i < mer.fin[d]:
            out[mer.dias[d]] = (i, s)
    return out


def pct(ops: pd.DataFrame) -> pd.Series:
    """Resultado de cada operación en % del precio de entrada, con el spread incluido."""
    signo = np.where(ops.direccion == "compra", 1, -1)
    return signo * (ops.p_salida / ops.p_entrada - 1) * 100


def operaciones(mer: Mercado, nombre: str, cfg: Config, calendario: pd.DataFrame, **kw) -> pd.DataFrame:
    """Operaciones de una estrategia, sin el hueco de datos de 2023."""
    t = simular(mer, cfg, calendario, nombre=nombre, **kw)
    return t[(t.t_entrada < HUECO[0]) | (t.t_entrada >= HUECO[1])].reset_index(drop=True)


if __name__ == "__main__":
    mercado = Mercado(cargar("USOIL", "M1"))
    noticias = pd.read_csv(LIMPIO / "calendario_usa.csv", parse_dates=["fecha"])
    configs = cargar_configs()
    if configs is EJEMPLO:
        print("Parámetros de EJEMPLO: estos resultados no son los del README")
    for estrategia, config in configs.items():
        ops = operaciones(mercado, estrategia, config, noticias)
        print(f"{estrategia}: {resumen(ops)} | media por operación {pct(ops).mean():+.2f} %")
