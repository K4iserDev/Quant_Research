"""Revisión de la cartera en real frente a su backtest.

Cruza las operaciones reales (MT5 y NinjaTrader 8) con el backtest de cada estrategia y calcula
PF, winrate, E[R], DD en R y frecuencia de operaciones. Marca las estrategias que se desvían.

Cómo se decide si una estrategia se desvía
    Se remuestrean del backtest muchas muestras del mismo tamaño que el real (bootstrap) y se mira en qué
    percentil cae lo real. Con pocas operaciones el real puede ser malo sin que el edge haya desaparecido;
    el percentil dice si es mala suerte normal o algo raro.
      · E[R], PF y winrate por debajo del percentil 5 → DESVÍO · por debajo del 15 → VIGILAR
      · DD en R por encima del percentil 95 → DESVÍO · por encima del 85 → VIGILAR
      · Frecuencia: nº de operaciones reales fuera del 95 % central de las ventanas del backtest de la misma
        duración → DESVÍO (el EA no opera o opera de más: suele ser un fallo de ejecución, no de edge)
      · Si el backtest llega hasta el final del periodo real, se añade el mismo tramo exacto (ops y R) para ver
        la diferencia de ejecución operación a operación en agregado
    Con menos de MIN_OPS operaciones reales solo se avisa (POCAS OPS); la frecuencia se evalúa siempre.

Formatos de entrada
    · Backtest MT5: informe HTML del Strategy Tester (UTF-16). Si un informe tiene varias estrategias,
      se separan por el comentario de la orden de entrada.
    · Real MT5: CSV de herramientas/exportar_mt5_real.py (posiciones con magic, comentario y SL inicial).
    · NinjaTrader 8 (real y backtest): CSV exportado de la pestaña Trades (Trade Performance o Strategy Analyzer).

Uso
    python herramientas/revision_backtest.py revision/config_revision.json
    (plantilla en revision/config_ejemplo.json; el resto de la carpeta revision/ no se sube a git)
"""
import json
import re
import sys
from datetime import datetime
from html import unescape
from pathlib import Path

import numpy as np
import pandas as pd

MIN_OPS = 10            # por debajo, no se da veredicto de rendimiento (solo de frecuencia)
N_BOOT = 5000
P_DESVIO, P_VIGILAR = 5, 15


# ───────────────────────── lectura: informe del Strategy Tester (MT5) ─────────────────────────

def _num(s):
    """'10 000.00' / '-0.71' / '' → float."""
    s = str(s).replace("\xa0", "").replace(" ", "").strip()
    return float(s) if s not in ("", "-") else np.nan


def _tablas_tester(ruta):
    """Devuelve las filas (listas de celdas) de las secciones Orders y Deals del informe."""
    raw = Path(ruta).read_bytes()
    txt = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8", "ignore")
    filas, seccion = {"Orders": [], "Deals": []}, None
    for tr in re.finditer(r"<tr[^>]*>(.*?)</tr>", txt, re.S | re.I):
        celdas = [unescape(re.sub(r"<[^>]+>", "", c)).strip()
                  for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr.group(1), re.S | re.I)]
        if len(celdas) == 1 and celdas[0] in filas:
            seccion = celdas[0]
        elif seccion and celdas and re.match(r"\d{4}\.\d{2}\.\d{2}", celdas[0]):
            filas[seccion].append(celdas)
    return filas


def leer_tester_mt5(ruta):
    """Informe HTML del Strategy Tester → una fila por posición cerrada.

    El informe no trae el id de posición. Cada salida se empareja con una posición abierta del mismo símbolo,
    lado y (si la hay) volumen; si hay varias, con la que mejor explica el beneficio de la salida. Si dos
    estrategias distintas lo explican igual de bien, se cuenta en 'ambiguas'.
    """
    t = _tablas_tester(ruta)
    sl_orden = {}
    for c in t["Orders"]:                       # Open Time|Order|Symbol|Type|Volume|Price|S/L|T/P|Time|State|Comment
        if len(c) >= 7:
            sl_orden[c[1]] = _num(c[6])
    abiertas, ops, ambiguas = [], [], 0
    valor = {}                                  # último valor del punto por lote visto en cada símbolo
    # Deals: Time|Deal|Symbol|Type|Direction|Volume|Price|Order|Commission|Swap|Profit|Balance|Comment
    for c in t["Deals"]:
        if len(c) < 12 or c[3] not in ("buy", "sell"):
            continue
        tiempo = pd.to_datetime(c[0], format="%Y.%m.%d %H:%M:%S")
        simbolo, tipo, direc, vol, precio = c[2], c[3], c[4], _num(c[5]), _num(c[6])
        comision, swap, beneficio = _num(c[8]), _num(c[9]), _num(c[10])
        comentario = c[12] if len(c) > 12 else ""
        if direc == "in":
            abiertas.append(dict(entrada=tiempo, simbolo=simbolo, lado=1 if tipo == "buy" else -1, vol=vol,
                                 p_ent=precio, sl=sl_orden.get(c[7], np.nan), comentario=comentario,
                                 comision=comision))
            continue
        lado_pos = 1 if tipo == "sell" else -1  # una venta de salida cierra una compra
        cand = [p for p in abiertas if p["simbolo"] == simbolo and p["lado"] == lado_pos]
        if not cand:
            continue
        cand = [p for p in cand if abs(p["vol"] - vol) < 1e-9] or cand
        pos, dudosa = _emparejar(cand, precio, vol, beneficio, valor.get(simbolo))
        ambiguas += dudosa
        mov = pos["lado"] * (precio - pos["p_ent"]) * vol
        if len(cand) == 1 and mov * beneficio > 0 and abs(beneficio) >= 1:
            valor[simbolo] = beneficio / mov
        parte = min(vol, pos["vol"]) / pos["vol"]
        ops.append(dict(entrada=pos["entrada"], salida=tiempo, simbolo=simbolo, lado=pos["lado"], vol=vol,
                        p_ent=pos["p_ent"], p_sal=precio, sl=pos["sl"], comentario=pos["comentario"],
                        bruto=beneficio, neto=beneficio + swap + comision + pos["comision"] * parte))
        pos["comision"] *= 1 - parte
        pos["vol"] -= vol
        if pos["vol"] <= 1e-9:
            abiertas.remove(pos)
    df = pd.DataFrame(ops)
    df.attrs["ambiguas"] = ambiguas
    return _r_por_sl(df)


def _emparejar(cand, precio, vol, beneficio, valor):
    """Posición que cierra una salida y si la elección es dudosa. Sin 'valor' del punto, la más antigua."""
    varias = len({p["comentario"] for p in cand}) > 1
    if len(cand) == 1 or valor is None:
        return cand[0], varias
    error = [abs(p["lado"] * (precio - p["p_ent"]) * vol * valor - beneficio) for p in cand]
    pos = cand[int(np.argmin(error))]
    otras = [e for p, e in zip(cand, error) if p["comentario"] != pos["comentario"]]
    # SUPUESTO: el valor del punto cambia poco entre operaciones (divisa cotizada distinta de la cuenta): 2 %
    margen = 0.02 + 0.02 * abs(beneficio)
    return pos, bool(otras) and min(otras) - min(error) < margen


def _r_por_sl(df):
    """Riesgo inicial en dinero = distancia al SL × valor del punto, deducido del propio trade.
    Valor por unidad de precio y lote: del trade si se movió lo bastante; si no, la mediana del símbolo."""
    if df.empty:
        df["riesgo"] = []
        return df
    mov = df["lado"] * (df["p_sal"] - df["p_ent"])
    dist = (df["p_ent"] - df["sl"]).abs()
    valor = (df["bruto"] / (mov * df["vol"])).where(mov.abs() > 0.1 * dist)
    mediana = valor.where(valor > 0).groupby(df["simbolo"]).transform("median")
    # fuera de [0,5×, 2×] la mediana del símbolo suele ser un emparejamiento dudoso: usamos la mediana
    valor = valor.where((valor > 0.5 * mediana) & (valor < 2 * mediana), mediana)
    df["riesgo"] = (dist * df["vol"] * valor).where((df["sl"] > 0) & (dist > 0))
    return df


# ───────────────────────── lectura: export real de MT5 (exportar_mt5_real.py) ─────────────────────────

def leer_real_mt5(ruta):
    df = pd.read_csv(ruta, parse_dates=["entrada", "salida"])
    df["comentario"] = df["comentario"].fillna("").astype(str)
    df["lado"] = np.where(df["tipo"] == "buy", 1, -1)
    df["neto"] = df["bruto"] + df["swap"] + df["comision"] + df.get("fee", 0)
    return _r_por_sl(df)


# ───────────────────────── lectura: NinjaTrader 8 (pestaña Trades → CSV) ─────────────────────────

def _num_nt(s):
    """'$1,234.50' / '($12.50)' / '-12,50 €' → float (acepta coma decimal)."""
    s = str(s).strip()
    neg = s.startswith("(") or s.startswith("-")
    s = re.sub(r"[^\d,.]", "", s)
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    return (-1 if neg else 1) * float(s) if s else np.nan


def leer_nt8(ruta):
    df = pd.read_csv(ruta, sep=None, engine="python")
    df.columns = [c.strip() for c in df.columns]
    out = pd.DataFrame({
        "entrada": pd.to_datetime(df["Entry time"], dayfirst=True, errors="coerce"),
        "salida": pd.to_datetime(df["Exit time"], dayfirst=True, errors="coerce"),
        "simbolo": df["Instrument"].astype(str),
        "estrategia_nt": df.get("Strategy", pd.Series("", index=df.index)).fillna("").astype(str),
        "comentario": df.get("Entry name", pd.Series("", index=df.index)).fillna("").astype(str),
        "lado": np.where(df["Market pos."].astype(str).str.lower().str.startswith("long"), 1, -1),
        "vol": df["Qty"].map(_num_nt),
        "neto": df["Profit"].map(_num_nt),       # SUPUESTO: 'Profit' ya es neto de comisiones
    })
    out["riesgo"] = np.nan                        # NT8 no guarda el stop: el R se fija por estrategia
    return out


# ───────────────────────── métricas ─────────────────────────

def pf(r):
    if len(r) == 0:
        return np.nan
    g, p = r[r > 0].sum(), -r[r < 0].sum()
    return g / p if p > 0 else np.inf


def dd(r):
    eq = np.cumsum(r)
    return float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)) if len(r) else 0.0


def metricas(r):
    r = np.asarray(r, float)
    return dict(ops=len(r), PF=pf(r), WR=(r > 0).mean() * 100 if len(r) else np.nan,
                E_R=r.mean() if len(r) else np.nan, DD_R=dd(r), total_R=r.sum())


def percentiles(r_bt, r_real, seed=0):
    """Percentil de cada métrica real dentro de N_BOOT muestras del backtest con el mismo nº de operaciones."""
    rng = np.random.default_rng(seed)
    n = len(r_real)
    m = rng.choice(np.asarray(r_bt), size=(N_BOOT, n), replace=True)
    sim = {
        "E_R": m.mean(1),
        "WR": (m > 0).mean(1) * 100,
        "PF": np.array([pf(x) for x in m]),
        "DD_R": np.array([dd(x) for x in m]),
    }
    real = metricas(r_real)
    return {k: (sim[k] < real[k]).mean() * 100 + (sim[k] == real[k]).mean() * 50 for k in sim}


def pct_frecuencia(salidas_bt, n_real, dias):
    """Percentil del nº de operaciones reales entre todas las ventanas de 'dias' del backtest (una por semana).
    Empírico en vez de Poisson: la frecuencia cambia con el régimen de mercado y Poisson marca de más."""
    t = np.sort(salidas_bt.to_numpy())
    ini = pd.date_range(t[0], t[-1] - pd.Timedelta(days=dias), freq="7D").to_numpy()
    if len(ini) < 10:
        return np.nan
    cuentas = np.searchsorted(t, ini + pd.Timedelta(days=dias)) - np.searchsorted(t, ini)
    return (cuentas < n_real).mean() * 100 + (cuentas == n_real).mean() * 50


def veredicto(n, n_r, pct, pct_freq, mismo=None):
    """n = operaciones reales; n_r = las que se pueden medir en R.
    mismo = (ops_bt, R_bt, R_real) en el mismo tramo, si el backtest lo cubre.
    SUPUESTO: >20 % de diferencia en nº de ops (y al menos 3) → DESVÍO; perder >0,15 R por operación
    frente al backtest del mismo tramo → VIGILAR (deslizamiento, spreads o filtros distintos)."""
    motivos, nivel = [], 0
    if mismo is not None:
        ops_bt, r_bt, r_real = mismo
        if abs(n - ops_bt) >= 3 and abs(n - ops_bt) > 0.2 * max(ops_bt, 1):
            motivos.append(f"ops {n} vs {ops_bt} en bt")
            nivel = 2
        elif n_r and ops_bt and r_real / n_r - r_bt / ops_bt < -0.15:
            motivos.append("ejecución peor que bt")
            nivel = 1
    elif not np.isnan(pct_freq) and (pct_freq < P_DESVIO / 2 or pct_freq > 100 - P_DESVIO / 2):
        motivos.append("pocas ops" if pct_freq < 50 else "demasiadas ops")
        nivel = 2
    if n_r < MIN_OPS:
        return ("DESVÍO" if nivel == 2 else "VIGILAR" if nivel == 1 else "POCAS OPS"), motivos
    for k in ("E_R", "PF", "WR"):
        if pct[k] < P_DESVIO:
            motivos.append(k)
            nivel = 2
        elif pct[k] < P_VIGILAR:
            motivos.append(f"{k}?")
            nivel = max(nivel, 1)
    if pct["DD_R"] > 100 - P_DESVIO:
        motivos.append("DD")
        nivel = 2
    elif pct["DD_R"] > 100 - P_VIGILAR:
        motivos.append("DD?")
        nivel = max(nivel, 1)
    return ["OK", "VIGILAR", "DESVÍO"][nivel], motivos


# ───────────────────────── selección de operaciones por estrategia ─────────────────────────

def filtrar(df, sel):
    """sel: {'comentario': regex, 'magic': int|[int], 'simbolo': regex, 'estrategia': regex (NT8)}."""
    sel = {k: v for k, v in sel.items() if v not in (None, "", [])}
    m = pd.Series(True, index=df.index)
    if "comentario" in sel:
        m &= df["comentario"].str.contains(sel["comentario"], regex=True, na=False)
    if "magic" in sel and "magic" in df:
        mg = sel["magic"] if isinstance(sel["magic"], list) else [sel["magic"]]
        m &= df["magic"].isin(mg)
    if "simbolo" in sel:
        m &= df["simbolo"].str.contains(sel["simbolo"], regex=True, na=False)
    if "estrategia" in sel and "estrategia_nt" in df:
        m &= df["estrategia_nt"].str.contains(sel["estrategia"], regex=True, na=False)
    return df[m].sort_values("salida")


def a_R(df, unidad):
    """Operaciones en R. unidad = 'sl' (riesgo inicial real) o un importe fijo por lote/contrato."""
    if unidad == "sl":
        return (df["neto"] / df["riesgo"]).dropna().to_numpy()
    return (df["neto"] / (unidad * df["vol"])).to_numpy()


def unidad_R(bt, cfg_est):
    """Decide la unidad de R. SUPUESTO: si el backtest tiene SL en >90 % de las operaciones y la fuente real
    también, se usa el SL. Si no, 1R = pérdida media por lote/contrato del backtest (o 'R_por_lote' fijo)."""
    if "R_por_lote" in cfg_est:
        return float(cfg_est["R_por_lote"])
    if cfg_est.get("unidad_R", "auto") == "sl":
        return "sl"
    if bt["riesgo"].notna().mean() > 0.9 and cfg_est.get("unidad_R", "auto") == "auto":
        return "sl"
    perd = bt[bt["neto"] < 0]
    return float((-perd["neto"] / perd["vol"]).mean())


# ───────────────────────── programa ─────────────────────────

def cargar(ruta, tipo, cache):
    clave = (str(ruta), tipo)
    if clave not in cache:
        lector = {"tester_mt5": leer_tester_mt5, "real_mt5": leer_real_mt5, "nt8": leer_nt8}[tipo]
        cache[clave] = lector(ruta)
    return cache[clave]


def tipo_de(ruta, tipo=None):
    if tipo:
        return tipo
    return "tester_mt5" if str(ruta).lower().endswith((".html", ".htm")) else "nt8"


def revisar(cfg, base):
    cache, filas, avisos = {}, [], []
    desde = pd.Timestamp(cfg["desde"])
    hasta = pd.Timestamp(cfg.get("hasta") or datetime.now())
    meses = (hasta - desde).days / 30.44
    fuentes = {k: (base / v["archivo"], v["tipo"]) for k, v in cfg["fuentes_real"].items()}
    for nombre, e in cfg["estrategias"].items():
        bt_cfg, re_cfg = e["backtest"], e["real"]
        if not bt_cfg.get("archivo") or not (base / bt_cfg["archivo"]).exists():
            avisos.append(f"{nombre}: falta el backtest ({bt_cfg.get('archivo') or 'sin archivo en la config'})")
            continue
        ruta_bt = base / bt_cfg["archivo"]
        bt = filtrar(cargar(ruta_bt, tipo_de(ruta_bt, bt_cfg.get("tipo")), cache), bt_cfg)
        ruta_re, tipo_re = fuentes[re_cfg["fuente"]]
        if not any(re_cfg.get(k) not in (None, "", []) for k in ("comentario", "magic", "estrategia")):
            avisos.append(f"{nombre}: falta decir cómo reconocer sus operaciones reales (magic o comentario)")
            continue
        if not ruta_re.exists():
            avisos.append(f"{nombre}: falta el archivo real {ruta_re.name}")
            continue
        real = filtrar(cargar(ruta_re, tipo_re, cache), re_cfg)
        real = real[(real["salida"] >= desde) & (real["salida"] <= hasta)]
        if bt.empty:
            avisos.append(f"{nombre}: el backtest no tiene operaciones con ese filtro")
            continue
        unidad = unidad_R(bt, e)
        if unidad == "sl" and real["riesgo"].isna().mean() > 0.5:
            unidad = unidad_R(bt, {**e, "unidad_R": "perdida"})
            avisos.append(f"{nombre}: el real no trae SL inicial; 1R = pérdida media por lote del backtest")
        r_bt, r_re = a_R(bt, unidad), a_R(real, unidad)
        mb, mr = metricas(r_bt), metricas(r_re)
        meses_bt = (bt["salida"].max() - bt["salida"].min()).days / 30.44
        esperado = len(bt) / meses_bt * meses if meses_bt > 0 else np.nan
        pct_freq = pct_frecuencia(bt["salida"], len(real), (hasta - desde).days)
        pct = percentiles(r_bt, r_re) if len(r_re) else dict.fromkeys(["E_R", "PF", "WR", "DD_R"], np.nan)
        # mismo periodo: si el backtest llega hasta el final del real, comparamos también en ese tramo exacto
        bt_todo = cargar(ruta_bt, tipo_de(ruta_bt, bt_cfg.get("tipo")), cache)
        bt_per = bt[(bt["salida"] >= desde) & (bt["salida"] <= hasta)]
        cubre = bt_todo["salida"].max() >= hasta - pd.Timedelta(days=3)
        mismo = (len(bt_per), a_R(bt_per, unidad).sum(), mr["total_R"]) if cubre else None
        estado, motivos = veredicto(len(real), len(r_re), pct, pct_freq, mismo)
        if len(r_re) < len(real):
            avisos.append(f"{nombre}: {len(real) - len(r_re)} operaciones reales sin SL inicial, fuera del cálculo "
                          "en R")
        filas.append({
            "estrategia": nombre, "estado": estado, "motivos": ", ".join(motivos),
            "unidad_R": "SL" if unidad == "sl" else f"{unidad:.2f}/lote",
            "ops_bt": mb["ops"], "ops_real": len(real), "ops_esperadas": round(esperado, 1),
            "pct_frecuencia": pct_freq,
            "PF_bt": mb["PF"], "PF_real": mr["PF"], "pct_PF": pct["PF"],
            "WR_bt": mb["WR"], "WR_real": mr["WR"], "pct_WR": pct["WR"],
            "E_R_bt": mb["E_R"], "E_R_real": mr["E_R"], "pct_E_R": pct["E_R"],
            "DD_R_bt": mb["DD_R"], "DD_R_real": mr["DD_R"], "pct_DD_R": pct["DD_R"],
            "R_real": mr["total_R"],
            "R_bt_mismo_periodo": a_R(bt_per, unidad).sum() if cubre else np.nan,
            "ops_bt_mismo_periodo": len(bt_per) if cubre else np.nan,
        })
        amb = bt_todo.attrs.get("ambiguas", 0)
        if amb and "comentario" in bt_cfg:
            avisos.append(f"{ruta_bt.name}: {amb} salidas emparejadas con duda (varias estrategias en el mismo "
                          "símbolo); si molesta, haz un backtest por estrategia")
    return pd.DataFrame(filas), sorted(set(avisos))


def _f(x, d=2):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    if isinstance(x, float) and np.isinf(x):
        return "∞"
    return f"{x:.{d}f}".replace(".", ",") if isinstance(x, float) else str(x)


def informe_md(res, avisos, cfg):
    if res.empty:
        return "Sin estrategias que comparar.\n\n" + "\n".join(f"- {a}" for a in avisos)
    orden = {"DESVÍO": 0, "VIGILAR": 1, "POCAS OPS": 2, "OK": 3}
    res = res.sort_values("estado", key=lambda s: s.map(orden))
    lin = [f"# Revisión frente a backtest · {cfg['desde']} → {cfg.get('hasta') or 'hoy'}", "",
           "Percentil = dónde cae lo real entre 5.000 muestras del backtest con el mismo nº de operaciones "
           f"(DESVÍO < {P_DESVIO} %, VIGILAR < {P_VIGILAR} %; en DD al revés).", "",
           "| Estrategia | Estado | Motivo | Ops real / esperadas (pct) | PF bt → real (pct) | WR bt → real (pct) "
           "| E[R] bt → real (pct) | DD R bt → real (pct) | R real | Ops / R bt mismo periodo |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in res.iterrows():
        lin.append(
            f"| {r.estrategia} | **{r.estado}** | {r.motivos or ''} "
            f"| {r.ops_real} / {_f(r.ops_esperadas, 1)} ({_f(r.pct_frecuencia, 0)}) "
            f"| {_f(r.PF_bt)} → {_f(r.PF_real)} ({_f(r.pct_PF, 0)}) "
            f"| {_f(r.WR_bt, 1)} → {_f(r.WR_real, 1)} ({_f(r.pct_WR, 0)}) "
            f"| {_f(r.E_R_bt, 3)} → {_f(r.E_R_real, 3)} ({_f(r.pct_E_R, 0)}) "
            f"| {_f(r.DD_R_bt, 1)} → {_f(r.DD_R_real, 1)} ({_f(r.pct_DD_R, 0)}) "
            f"| {_f(r.R_real, 1)} | {_f(r.ops_bt_mismo_periodo, 0)} / {_f(r.R_bt_mismo_periodo, 1)} |")
    if avisos:
        lin += ["", "**Avisos**", ""] + [f"- {a}" for a in avisos]
    lin += ["", "*DD bt es el de toda la historia; el percentil lo compara con muestras del mismo tamaño que el "
            "real, que es lo justo.*"]
    return "\n".join(lin)


def main():
    ruta_cfg = Path(sys.argv[1] if len(sys.argv) > 1 else "revision/config_revision.json")
    cfg = json.loads(ruta_cfg.read_text(encoding="utf-8"))
    base = ruta_cfg.parent
    res, avisos = revisar(cfg, base)
    salida = base / "salida"
    salida.mkdir(exist_ok=True)
    sello = datetime.now().strftime("%Y%m%d")
    res.to_csv(salida / f"revision_{sello}.csv", index=False)
    md = informe_md(res, avisos, cfg)
    (salida / f"revision_{sello}.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
