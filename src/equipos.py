"""Equipos: varios agentes (de cualquier mercado) que comparten UNA cartera de 100 € ficticios.

Todos los equipos buscan lo mismo: GANAR LO MÁXIMO cumpliendo las condiciones de config.json → objetivo_equipo
(ganar más de la mitad de las semanas, una rentabilidad anual mínima y una caída máxima). Cada agente operó por separado en sus exámenes; aquí el
algoritmo busca qué agentes JUNTOS cumplen esas condiciones y forma los equipos con ellos.

Lo único que cambia entre equipos es la PRUDENCIA al priorizar operaciones. Cada día, al cierre:
  - Cada agente con una operación abierta estima la probabilidad de que acabe en ganancia y cuánto suele ganar
    cuando gana. Lo saca de su propio historial (2022 en adelante, solo operaciones ya cerradas antes de ese día),
    sobre todo de las que abrió en el mismo tipo de mercado (alcista, lateral o bajista).
  - Prioridad = probabilidad^prudencia × ganancia media.
      prudencia 1 (Halcón): 30 % de ganar un 10 % (3,0) < 90 % de ganar un 8 % (7,2);
                            60 % de ganar un 2 % (1,2) > 90 % de ganar un 0,65 % (0,6)
      prudencia 2 (Lobo) y 3 (Tortuga): la probabilidad pesa cada vez más.
  - Las operaciones abiertas se reparten el dinero según su prioridad (con un tope por agente); los que esperan
    señal se quedan una pequeña reserva para poder entrar; lo demás espera en USDC (sigue el cambio USDC/EUR).
  - Mover dinero de un agente a otro cuesta comisiones (se descuentan).
  - Como mucho 2 agentes del mismo mercado por equipo (MAX_POR_ACTIVO), para repartir el riesgo.
  - Filtro de tendencia: el equipo no pone dinero en una compra si su activo cierra por debajo de su media de 50 días
    (ni en un corto si cierra por encima). El agente sigue con su operación; el equipo espera fuera hasta que la
    tendencia vuelva a acompañar. (Laboratorio 25/10/2026: con 2019–2023 sube los equipos que cumplen y baja las caídas.)
Una semana solo es buena si el equipo GANA; si se queda igual o pierde, es mala.
Cada lunes se vuelven a buscar los equipos con todos los agentes que haya: si uno nuevo lo hace mejor, entra; el dinero de cada equipo sigue.
"""
import datetime as dt
import itertools
import zlib

import numpy as np

from backtest import run

# el podio: 1º, 2º y 3º en la prueba de 2026
TIPOS = {
    "halcon": dict(nombre="Equipo Halcón", puesto=1),
    "lobo": dict(nombre="Equipo Lobo", puesto=2),
    "tortuga": dict(nombre="Equipo Tortuga", puesto=3),
}
PRUDENCIAS = {1: "nada conservador: prioriza por probabilidad × ganancia",
              2: "algo conservador: da más peso a la probabilidad",
              3: "muy conservador: prioriza las operaciones más seguras"}
PARAMS = [dict(reserva=r, cap=c, modo=m) for r, c, m in itertools.product([0.1, 0.25, 0.5], [0.35, 0.6, 1.0], ["prioridad", "kelly"])]
HIST = "2022-01-01"                 # desde aquí se recuerdan las operaciones de cada agente para estimar probabilidades
P1 = ("2024-01-01", "2025-12-31")   # se buscan con estos años
P2_FROM = "2026-01-01"              # y deben cumplir también en 2026 hasta hoy
SELECCION_DESDE = "2023-01-01"      # los equipos se forman mirando los 3 últimos años cerrados (2023–25). Laboratorio 08/12/2026 (banco
                                    # "a fecha", 2019–23): con 3 años el equipo gana bastante más que con 4–5 (2022 +18 % frente a +5 %,
                                    # 2023 +38 % frente a +19 %) y cumple igual; con 1 año, peor. Antes (04/12): 2022–25, porque con solo
                                    # 2024–25 los cortos nunca entraban; eso lo cubre ahora MIN_CORTOS (siempre 1 corto en el equipo).
MIN_CORTOS = 1                      # cada equipo empieza con el mejor agente en corto (si hay), para poder ganar cuando baja.
                                    # Prueba 04/12/2026 eligiendo el 18/10 y mirando el vivo 19/10–3/12: +7,8 % y 100 % de semanas en verde
                                    # frente a +7,3 % / 86 % del modo anterior; 2022–23 +54 % (antes +12 %) y caída máx 8 % (antes 14 %)
MIN_MIEMBROS = 3                    # al menos 3 agentes por equipo, para repartir el riesgo y poder comparar equipos
MAX_MIEMBROS = 6
MAX_POR_ACTIVO = 2                  # como mucho 2 agentes del mismo mercado (BTC, ETH...) en un equipo (0 = sin límite).
                                    # Laboratorio 27/10/2026: con 2019–2023 más equipos cumplen el año siguiente y nunca menos.
COSTE_REPARTO = 0.002               # coste de mover dinero entre agentes en euros (comisión limitada 0,15 % + deslizamiento 0,05 %)
COSTE_REPARTO_USDC = True           # si se cotiza en USDC, el coste de mover dinero es el de los pares USDC (comisión + deslizamiento de
                                    # config.json → usdc: 0,05 + 0,03 = 0,08 %), igual que pagan los agentes (laboratorio 14/11/2026)
COSTE_USDC_VIVO = "2026-11-14"      # en el simulado en vivo ya hecho (hasta el 13/11) se mantiene el 0,2 %, para no reescribir sus resultados
GOOD = 0.0001                       # una semana es buena solo si gana (más de un 0,01 %)
TENDENCIA_DIAS = 50                 # filtro de tendencia: media de 50 días del activo (0 = sin filtro)
TENDENCIA_PENDIENTE = 10            # además la media tiene que ir a favor (subir/bajar en 10 días); si no, no hay tendencia clara y se espera fuera (0 = sin esta condición)
PESO_MAQUINA = 0.0                  # peso de la máquina del tiempo en la probabilidad (laboratorio 03/11/2026: solo historial cumple más veces; 0,5 = mitad y mitad)
MAQUINA_VIVO = ("2026-10-19", "2026-11-04")  # en el simulado en vivo ya hecho se mantiene la mezcla antigua (0,5) para no reescribir sus resultados
ASEGURAR_GANANCIA = 0.10            # cuando una operación ya gana un 10 % para el agente, el equipo vende la mitad de su parte y deja correr el resto (laboratorio 05/11/2026; 0 = no)
ASEGURAR_QUEDA = 0.5                # parte que el equipo deja en la operación después de asegurar
ASEGURAR_VIVO = ("2026-10-19", "2026-11-05")  # en el simulado en vivo ya hecho (hasta el 04/11) no se aplica, para no reescribir sus resultados
ASEGURAR_USDC_VIVO = "2026-11-28"   # la mitad vendida al asegurar espera en USDC (sigue el cambio USDC/EUR, laboratorio 27/11/2026); en el simulado en vivo ya hecho (hasta el 27/11) no se aplica
ENTRADA_SIGUIENTE = True            # (laboratorio 16/12/2026) si el agente da la orden en la última vela del día (los diarios, siempre), el equipo ya entra
                                    # ese cierre, como el agente; antes esperaba al cierre siguiente y perdía el primer día. Banco a fecha 2019–23: cumplen 78 → 80 de 90,
                                    # 2023 +26 → +54 %, 2022 meses en verde 8,6 → 9,7 y caída 16 → 13 % (rentabilidad +54 → +49 %), 2018 −0,3 → +3,4 %.
ENTRADA_VIVO = ("2026-10-19", "2026-12-16")  # en el simulado en vivo ya hecho (hasta el 15/12) no se aplica, para no reescribir sus resultados
DINERO_USDC = True                  # el dinero que el equipo no reparte espera en USDC (como en Bitvavo) y sigue el cambio USDC/EUR (laboratorio 07/11/2026)
DINERO_USDC_VIVO = "2026-11-07"     # en el simulado en vivo ya hecho (hasta el 06/11) no se aplica, para no reescribir sus resultados
REPARTO_MEDIO = True                # el equipo reparte cada día la MEDIA de las partes de las 18 formas de repartir (PARAMS), en vez de
                                    # quedarse con la que mejor fue en 2024–25 (laboratorio 08/11/2026: con 2019–2023 más equipos cumplen fuera del
                                    # año de formación y caen menos). Las formas siguen sirviendo para buscar miembros distintos. False = como antes.
BOLSA = True                        # BOLSA COMÚN (laboratorio 05/12/2026, pedido de Abril): nadie guarda reserva. Cuando un agente abre una
                                    # operación (y la tendencia la deja), el equipo coge de la caja libre min(tope, riesgo / distancia al stop)
                                    # de la cartera; la operación sale al cerrar el agente, si la tendencia la bloquea o, si no va ganando, a
                                    # los BOLSA_PLAZO días (las que ganan siguen). 2018–23: podios que cumplen 167 → 196 de 360, 2022 1 → 29,
                                    # 2023 18 → 25. False = reparto de antes (PARAMS + reserva).
BOLSA_RIESGO = {1: 0.02, 2: 0.015, 3: 0.01}  # parte de la cartera que se arriesga por operación (regla del 1–2 %) según la prudencia
BOLSA_PLAZO = 4                     # días máximos de una operación que no va ganando. Laboratorio 10/12/2026: con la ventana de 3 años
                                    # (banco a fecha 2019–23) 4 días en vez de 7: 2022 equipos que cumplen 3 → 11 de 18 (+12 → +24 %), 2023 igual
                                    # (18 de 18, +26 %); 2–4 días ayudan en 2022, 5–14 no. Coste: algo menos en los años muy alcistas.
BOLSA_SIGUE_SI_GANA = True          # al llegar al plazo, si la operación va ganando, sigue hasta que el agente cierre o la tendencia la bloquee
BOLSA_COSTE = 0.0008                # coste de entrar o salir antes que el agente (comisión + deslizamiento USDC)
BOLSA_PARAMS = [dict(tope=c, rmult=r, bolsa=True, plazo=BOLSA_PLAZO) for c in (0.3, 0.45, 0.6) for r in (0.75, 1.0, 1.5)]
BOLSA_PLAZO_ANTES = 7               # plazo de los periodos en vivo hechos antes del 10/12/2026 (sin 'plazo' en sus params: no se reescriben)
BLOQUEADO = -1.0                    # valor de P para una operación a la que el equipo no da dinero (va contra la tendencia)


# ------------------------------------------------------------------ lo que sabe cada agente de sus operaciones

_MV0, _MV1 = (dt.date.fromisoformat(x) for x in MAQUINA_VIVO)
_AV0, _AV1 = (dt.date.fromisoformat(x) for x in ASEGURAR_VIVO)
_AUV = dt.date.fromisoformat(ASEGURAR_USDC_VIVO)
_CV = dt.date.fromisoformat(COSTE_USDC_VIVO)
_EV0, _EV1 = (dt.date.fromisoformat(x) for x in ENTRADA_VIVO)


def fx_returns(ac, days, desde=None):
    """Por día: cuánto cambia (en euros) 1 USDC respecto al día anterior. Ceros si no se cotiza en USDC
    (o antes de `desde`)."""
    out = np.zeros(len(days))
    fx = getattr(ac.daily.I, "fx", None)
    if not DINERO_USDC or not ac.cfg.get("cotizar_en_usdc") or fx is None or not len(days):
        return out
    by_day = {}
    for t, v in zip(ac.daily.ts, fx):
        by_day[t.date()] = float(v)
    keys = sorted(by_day)
    lv, j, last = [], 0, by_day[keys[0]]
    for d in days:
        while j < len(keys) and keys[j] <= d:
            last = by_day[keys[j]]
            j += 1
        lv.append(last)
    lv = np.array(lv)
    out[1:] = lv[1:] / lv[:-1] - 1
    if desde is not None:
        d0 = dt.date.fromisoformat(desde)
        out[[k for k, d in enumerate(days) if d < d0]] = 0.0
    return out


def regime_at(mk):
    """Tipo de mercado en cada vela: 0 lateral, 1 alcista, 2 bajista (media de 50 días y eficiencia de 14 días)."""
    I = mk.I
    ma, er = I.sma(50 * mk.bpd), I.er(14 * mk.bpd)
    with np.errstate(invalid="ignore"):
        trend = np.nan_to_num(er) > 0.25
        return np.where(trend & (I.c > ma), 1, np.where(trend & (I.c < ma), 2, 0))


def time_machine(mk, j, side, tp, sl, horizon, n, rng):
    """"Máquina del tiempo": repite miles de veces lo que podría pasar después de la vela j, juntando al azar
    movimientos reales de los últimos 30 días. Devuelve (prob. de llegar al objetivo, prob. de tocar el stop,
    prob. de que al final del plazo siga abierta y en ganancia)."""
    c = mk.I.c
    look = 30 * mk.bpd
    if j < look + 1 or tp <= 0 or sl <= 0:
        return None
    lr = np.diff(np.log(c[j - look:j + 1])) * side
    paths = np.cumsum(rng.choice(lr, size=(n, horizon)), axis=1)
    up, dn = np.log(1 + tp), np.log(1 - min(sl, 0.95))
    hit_up = np.where((paths >= up).any(1), (paths >= up).argmax(1), horizon + 1)
    hit_dn = np.where((paths <= dn).any(1), (paths <= dn).argmax(1), horizon + 1)
    win = hit_up < hit_dn
    lose = hit_dn < hit_up
    still = ~win & ~lose
    return float(win.mean()), float(lose.mean()), float((still & (paths[:, -1] > 0)).mean())


def trend_by_day(ac, ag, dias=TENDENCIA_DIAS, pend=TENDENCIA_PENDIENTE):
    """Por fecha: +1 si el activo del agente cierra el día por encima de su media de `dias` días y esa media sube
    respecto a hace `pend` días; -1 si cierra por debajo y la media baja; 0 si no hay tendencia clara."""
    if not dias:
        return {}
    a = ag.get("activo", ac.cfg["mercado"])
    d1 = ac.daily if a == ac.cfg["mercado"] else ac.otros[a]["1d"]
    c = np.asarray(d1.I.c, float)
    ma = np.convolve(c, np.ones(dias) / dias, "full")[:len(c)]
    out = {}
    for i in range(dias - 1 + pend, len(c)):
        t = 1 if c[i] > ma[i] else -1
        if pend and (ma[i] - ma[i - pend]) * t <= 0:
            t = 0
        out[d1.ts[i].date()] = t
    return out


def trade_plan(ag, mk, j, gw, gl):
    """Objetivo, stop y plazo de la operación abierta (de su regla; si no tiene, de su historial o de la volatilidad)."""
    rule = ag.get("regla") if ag.get("eleccion") == "propia" else None
    atr = mk.I.atr(14)[j] / mk.I.c[j] if not np.isnan(mk.I.atr(14)[j]) else 0.02
    tp = rule["tp"] if rule and isinstance(rule.get("tp"), (int, float)) and rule["tp"] > 0 else (gw or 2 * atr)
    if rule and rule.get("stop"):
        sl = rule["stop"] * atr
    elif rule and rule.get("trail"):
        sl = rule["trail"]
    else:
        sl = gl or 1.5 * atr
    days = rule.get("hold") if rule and rule.get("hold") else 5
    return tp, sl, max(1, int(days * mk.bpd))


def series(ac, ag, start, variante=None):
    """Desde `start`, por día: rentabilidad, exposición al cierre, y para la operación abierta al cierre
    la probabilidad estimada de acabar ganando (P) y la ganancia media cuando gana (G).
    variante: None, "comisiones_x2" (paga el doble de comisiones) o "vela_tarde" (entra y sale una vela más tarde)."""
    mk = ac.m(ag)
    h = mk.idx(HIST)
    if h >= mk.n - 1:
        return None
    w = ac.exposure(ag)
    cfg = ac.run_cfg(ag)  # comisiones de su mercado (13/12/2026: el oro paga las de Binance)
    if variante == "comisiones_x2":
        cfg = dict(cfg, fee=cfg["fee"] * 2, slip=cfg["slip"] * 2, maker=cfg.get("maker", cfg["fee"]) * 2)
    elif variante == "vela_tarde":
        w = np.r_[0.0, np.asarray(w)[:-1]]
    r = run(mk.I, w, h, mk.n - 1, cfg)
    reg = regime_at(mk)
    trades, open_i = [], None  # (vela de entrada, vela de salida, resultado)
    for t in r.trades:
        if t["side"] in ("compra", "corto") and open_i is None:
            open_i = t["i"]
        if "pnl" in t and open_i is not None:
            trades.append((open_i, t["i"], t["pnl_pct"]))
            open_i = None
    still_open = open_i
    s0 = dt.date.fromisoformat(start)
    days, vals, expo, last_bar = [], [], [], []
    prev_d = None
    for k, v in enumerate(r.eq):
        j = h + k
        d = mk.ts[j].date()
        if d != prev_d:
            days.append(d)
            vals.append(v)
            expo.append(abs(float(w[j])))
            last_bar.append(j)
            prev_d = d
        else:
            vals[-1], expo[-1], last_bar[-1] = v, abs(float(w[j])), j
    vals = np.array(vals)
    ret = np.r_[vals[0] / cfg["cap"] - 1, vals[1:] / vals[:-1] - 1]
    # (13/12/2026) La bolsa común cobra BOLSA_COSTE (comisión USDC de Bitvavo) al entrar; si el mercado del agente es más
    # caro (oro en Binance), la diferencia se descuenta el día siguiente a cada entrada del agente.
    extra = (cfg["fee"] + cfg["slip"]) / 100 - BOLSA_COSTE
    if extra > 0:
        e_ = np.abs(np.asarray(expo))
        for n_ in range(1, len(days)):
            if e_[n_ - 1] > 0.05 and (n_ < 2 or e_[n_ - 2] <= 0.05):
                ret[n_] -= extra * e_[n_ - 1]
    P = np.zeros(len(days))
    G = np.zeros(len(days))
    L = np.zeros(len(days))  # lo que pierde si sale por el stop
    rng = np.random.default_rng(zlib.crc32(ag["id"].encode()))
    tend = trend_by_day(ac, ag)
    seguro, hit = {}, set()  # día -> operación en la que el equipo ya aseguró la mitad (al cierre de ese día)
    for n_, j in enumerate(last_bar):
        if days[n_] < s0 - dt.timedelta(days=1) or expo[n_] <= 0.05:
            continue
        cur = next((tr for tr in trades if tr[0] <= j < tr[1]), None)
        entry = cur[0] if cur else (still_open if still_open is not None and still_open <= j else None)
        if entry is None and ENTRADA_SIGUIENTE and abs(float(w[j])) > 0.05 and not (_EV0 <= days[n_] < _EV1):
            entry = j  # la orden se ha dado en la última vela del día y se ejecuta en la siguiente: el equipo entra ya, como el agente
        if entry is None:
            continue
        if ASEGURAR_GANANCIA and (entry in hit or r.eq[j - h] / r.eq[max(entry - h, 0)] - 1 >= ASEGURAR_GANANCIA):
            hit.add(entry)
            seguro[n_] = entry
        past = [tr for tr in trades if tr[1] <= j]
        same = [tr for tr in past if reg[tr[0]] == reg[entry]]
        p_all = (sum(tr[2] > 0 for tr in past) + 1) / (len(past) + 2)
        p = (sum(tr[2] > 0 for tr in same) + 2 * p_all) / (len(same) + 2)
        gw = [tr[2] for tr in same if tr[2] > 0]
        if len(gw) < 2:
            gw = [tr[2] for tr in past if tr[2] > 0]
        gl = [-tr[2] for tr in past if tr[2] < 0]
        tp, sl, hz = trade_plan(ag, mk, j, float(np.mean(gw)) if gw else None, float(np.mean(gl)) if gl else None)
        last = n_ == len(last_bar) - 1
        antes = days[n_] < _MV1  # hasta el fin del tramo antiguo se calcula como antes (misma secuencia al azar)
        tm = time_machine(mk, j, 1 if w[j] > 0 else -1, tp, sl, hz, 2000 if last else 300, rng) if (PESO_MAQUINA or last or antes) else None
        p_mc = (tm[0] + tm[2]) if tm else p
        pw = 0.5 if _MV0 <= days[n_] < _MV1 else PESO_MAQUINA
        P[n_] = (1 - pw) * p + pw * p_mc  # su historial (y, si el peso > 0, la máquina del tiempo)
        G[n_] = tp
        L[n_] = sl
        tv = tend.get(days[n_])
        if tv is not None and tv * (1 if w[j] > 0 else -1) <= 0:
            P[n_] = BLOQUEADO  # va contra la tendencia diaria de su activo (o no hay tendencia clara): el equipo no le da dinero
        if last:
            ac.__dict__.setdefault("_tm_info", {})[ag["id"]] = dict(historial=round(p, 3), maquina=round(p_mc, 3),
                                                                     objetivo=round(tp, 4), stop=round(sl, 4),
                                                                     asegurada=n_ in seguro)
    # Asegurar la mitad: desde el día siguiente a que la operación gane un 10 %, el equipo solo tiene en ella
    # ASEGURAR_QUEDA de su parte (el resto, vendido, espera en USDC) y paga la venta una vez.
    coste = (cfg["fee"] + cfg["slip"]) / 100
    fxa = fx_returns(ac, days)  # la parte vendida espera en USDC, como el resto del dinero sin repartir
    for n_ in range(1, len(days)):
        e_ = seguro.get(n_ - 1)
        if e_ is None or _AV0 <= days[n_] < _AV1:
            continue
        fx_n = 0.0 if _AV0 <= days[n_] < _AUV else fxa[n_]
        ret[n_] = ASEGURAR_QUEDA * ret[n_] + (1 - ASEGURAR_QUEDA) * fx_n - (0 if seguro.get(n_ - 2) == e_ else (1 - ASEGURAR_QUEDA) * coste)
        expo[n_ - 1] *= ASEGURAR_QUEDA
    keep = [k for k, d in enumerate(days) if d >= s0]
    return [days[k] for k in keep], ret[keep], np.array(expo)[keep], P[keep], G[keep], L[keep]


def matrix(ac, agents, start, end, variante=None):
    """Por día y miembro: rentabilidad R, exposición E, probabilidad P y ganancia G (alineados por fecha)."""
    days = []
    d = dt.date.fromisoformat(start)
    while d <= end:
        days.append(d)
        d += dt.timedelta(days=1)
    pos = {d: k for k, d in enumerate(days)}
    out = [np.zeros((len(agents), len(days))) for _ in range(5)]
    cache = ac.__dict__.setdefault("_series_cache", {})
    for j, ag in enumerate(agents):
        key = (ag["id"], start, variante)
        if key not in cache:
            cache[key] = series(ac, ag, start, variante)
        s = cache[key]
        if s is None:
            continue
        for k_src, d in enumerate(s[0]):
            k = pos.get(d)
            if k is not None:
                for m in range(min(5, len(s) - 1)):
                    out[m][j, k] = s[m + 1][k_src]
    return (days, *out)


# ------------------------------------------------------------------ simular una cartera compartida

def alloc(P, G, prudencia, prm, L=None):
    """Parte de la cartera para cada miembro según la prioridad de su operación abierta.
    Las operaciones bloqueadas por el filtro de tendencia (P < 0) no reciben dinero; el resto se reparte entre los demás.
    Con prm["medio"]: la media de lo que darían todas las formas de repartir (PARAMS)."""
    if prm.get("medio"):
        return np.mean([alloc(P, G, prudencia, p, L) for p in PARAMS], axis=0)
    blk = np.asarray(P) < 0
    if blk.any():
        f = np.zeros(len(P))
        if (~blk).any():
            f[~blk] = _alloc(np.asarray(P)[~blk], np.asarray(G)[~blk], prudencia, prm, None if L is None else np.asarray(L)[~blk])
        return f
    return _alloc(P, G, prudencia, prm, L)


def _alloc(P, G, prudencia, prm, L=None):
    n = len(P)
    open_ = P > 0
    f = np.zeros(n)
    if not open_.any():
        return np.full(n, min(1.0 / n, prm["cap"]))  # nadie tiene operación: cada uno con su parte, por si entra
    if prm.get("modo") == "kelly" and L is not None:
        # medio Kelly: parte de la cartera según probabilidad, lo que gana si acierta y lo que pierde si falla
        with np.errstate(divide="ignore", invalid="ignore"):
            k = 0.5 * (P ** prudencia / np.maximum(L, 1e-4) - (1 - P ** prudencia) / np.maximum(G, 1e-4))
        k = np.where(open_, np.clip(np.nan_to_num(k), 0, prm["cap"]), 0.0)
        waiting = ~open_
        pool = 1.0 - (prm["reserva"] if waiting.any() else 0.0)
        if k.sum() > pool:
            k *= pool / k.sum()
        f = k
        if waiting.any():
            f[waiting] = prm["reserva"] / waiting.sum()
        return np.minimum(f, prm["cap"])
    score = np.where(open_, P ** prudencia * np.maximum(G, 0.0), 0.0)
    waiting = ~open_
    pool = 1.0 - (prm["reserva"] if waiting.any() else 0.0)
    if score.sum() > 0:
        f[open_] = pool * score[open_] / score.sum()
    if waiting.any():
        f[waiting] = prm["reserva"] / waiting.sum()
    return np.minimum(f, prm["cap"])


def coste_reparto(ac):
    """Coste por euro movido entre agentes: el de los pares USDC si se cotiza en USDC; si no, el de euros."""
    c = ac.cfg
    if COSTE_REPARTO_USDC and c.get("cotizar_en_usdc") and "usdc" in c:
        return (c["usdc"]["comision_pct"] + c["usdc"]["deslizamiento_pct"]) / 100
    return COSTE_REPARTO


def simulate(R, E, P, G, prudencia, prm, cap0=100.0, L=None, fx=None, coste=None):
    """Devuelve (curva de valor, reparto F[miembro, día]). El reparto de cada día se decide con el cierre anterior.
    fx: por día, cambio de 1 USDC en euros; el dinero que no se reparte espera en USDC y lo sigue (None = en euros).
    coste: coste por euro movido entre agentes (un número o uno por día; None = COSTE_REPARTO)."""
    if prm.get("bolsa"):
        return simulate_pool(R, E, P, G, prudencia, prm, cap0=cap0, L=L, fx=fx)
    n, T = R.shape
    coste = COSTE_REPARTO if coste is None else coste
    por_dia = np.ndim(coste) > 0
    val = np.empty(T)
    F = np.zeros((n, T))
    v = cap0
    f_prev = np.zeros(n)
    for t in range(T):
        f = (alloc(P[:, t - 1], G[:, t - 1], prudencia, prm, None if L is None else L[:, t - 1]) if t
             else alloc(np.zeros(n), np.zeros(n), prudencia, prm))
        turnover = float(np.sum(np.abs(f - f_prev) * E[:, t - 1])) if t else 0.0
        idle = max(0.0, 1.0 - float(f.sum())) * (float(fx[t]) if fx is not None else 0.0)
        v *= 1 + float(np.dot(f, R[:, t])) + idle - turnover * (float(coste[t]) if por_dia else coste)
        val[t] = v
        F[:, t] = f
        f_prev = f
    return val, F


def pool_state(n, cash):
    return dict(st=np.zeros(n), age=np.zeros(n, int), done=np.zeros(n, bool), ent=np.zeros(n), cash=float(cash))


def pool_step(S, p, e, g, l, prudencia, prm):
    """Un día de la bolsa común con las señales del cierre anterior: salidas y entradas (modifica S)."""
    st, age, done, ent = S["st"], S["age"], S["done"], S["ent"]
    n = len(st)
    for j in range(n):
        if e[j] <= 0.05:
            done[j] = False
        if st[j] > 0:
            cerro, bloq = e[j] <= 0.05, p[j] < 0
            pz = prm.get("plazo", BOLSA_PLAZO_ANTES)
            plazo = bool(pz and age[j] >= pz)
            if plazo and BOLSA_SIGUE_SI_GANA and st[j] >= ent[j]:
                plazo = False
            if cerro or bloq or plazo:
                S["cash"] += st[j] * (1 - (0.0 if cerro else BOLSA_COSTE))
                st[j] = 0.0
                age[j] = 0
                if plazo and not cerro:
                    done[j] = True
    V = S["cash"] + st.sum()
    cand = [j for j in range(n) if st[j] == 0 and e[j] > 0.05 and p[j] > 0 and not done[j]]
    for j in sorted(cand, key=lambda j: -p[j] ** prudencia * max(g[j], 0)):
        lj = l[j] if l is not None and l[j] > 0 else 0.05
        x = min(min(prm.get("tope", 0.45), prm.get("rmult", 1.0) * BOLSA_RIESGO.get(prudencia, 0.015) / lj) * V, S["cash"])
        if x < 0.01 * V:
            break
        S["cash"] -= x
        st[j] = x * (1 - BOLSA_COSTE)
        age[j] = 0
        ent[j] = st[j]
    return S


def simulate_pool(R, E, P, G, prudencia, prm, cap0=100.0, L=None, fx=None, estado=None, previo=None):
    """Bolsa común (ver BOLSA). Devuelve (curva, parte de la cartera en cada miembro); deja el estado final en simulate_pool.fin.
    estado: estado de la bolsa al empezar (si no, todo en caja); previo: (P, E, G, L) del día anterior al primero, para decidir el día 0."""
    n, T = R.shape
    S = estado if estado is not None else pool_state(n, cap0)
    val = np.empty(T)
    F = np.zeros((n, T))
    for t in range(T):
        if t:
            pool_step(S, P[:, t - 1], E[:, t - 1], G[:, t - 1], None if L is None else L[:, t - 1], prudencia, prm)
        elif previo is not None:
            pool_step(S, previo[0], previo[1], previo[2], previo[3], prudencia, prm)
        V = S["cash"] + S["st"].sum()
        F[:, t] = S["st"] / V if V > 0 else 0.0
        S["st"] *= 1 + R[:, t]
        S["age"][S["st"] > 0] += 1
        if fx is not None:
            S["cash"] *= 1 + float(fx[t])
        val[t] = S["cash"] + S["st"].sum()
    simulate_pool.fin = S
    return val, F


def weekly(days, val, cap0=100.0):
    ends = {}
    for d, v in zip(days, val):
        ends[d.isocalendar()[:2]] = v
    vs = [cap0] + list(ends.values())
    return np.array(vs[1:]) / np.array(vs[:-1]) - 1


def stats(days, val, cap0=100.0):
    if not len(val):
        return dict(ret=0.0, verde=0.0, peor=0.0, dd=0.0, semanas=0)
    wk = weekly(days, val, cap0)
    peak = np.maximum.accumulate(np.r_[cap0, val])
    dd = float(np.max((peak - np.r_[cap0, val]) / peak))
    return dict(ret=float(val[-1] / cap0 - 1), verde=float(np.mean(wk > GOOD)) if len(wk) else 0.0,
                peor=float(wk.min()) if len(wk) else 0.0, dd=dd, semanas=int(len(wk)))


def annual(s):
    """Rentabilidad pasada a un año (con las semanas que dura el periodo)."""
    yrs = max(s["semanas"], 1) / 52.0
    return (1 + s["ret"]) ** (1 / yrs) - 1 if s["ret"] > -1 else -1.0


def fails(s, goal):
    """Qué condiciones del equipo no se cumplen (lista vacía = cumple todas)."""
    f = []
    a = annual(s)
    if a * 100 < goal.get("ganancia_minima_anual_pct", 0) or s["ret"] <= 0:
        f.append(f"gana un {a * 100:.1f} % al año (mínimo {goal.get('ganancia_minima_anual_pct', 0)} %)".replace(".", ","))
    if s["verde"] * 100 <= goal["semanas_en_verde_pct"]:
        f.append(f"gana solo el {s['verde'] * 100:.0f} % de las semanas (tiene que ser más del {goal['semanas_en_verde_pct']} %)")
    if s["dd"] * 100 > goal.get("caida_maxima_pct", 100):
        f.append(f"llega a caer un {s['dd'] * 100:.0f} % (máximo {goal.get('caida_maxima_pct')} %)")
    return f


def objective(s, goal):
    """Ganar lo máximo; si no cumple las condiciones, cuanto más lejos esté, peor."""
    miss = (max(0.0, goal["semanas_en_verde_pct"] / 100 + 0.01 - s["verde"]) * 2
            + max(0.0, goal.get("ganancia_minima_anual_pct", 0) / 100 - annual(s))
            + max(0.0, s["dd"] - goal.get("caida_maxima_pct", 100) / 100) * 2)
    return s["ret"] - 3 * miss


# ------------------------------------------------------------------ ¿suerte o habilidad?

def prob_cumplir(daily_ret, goal, n=2000, dias=91, bloque=7, seed=7):
    """Probabilidad de cumplir las condiciones en los próximos 3 meses: se construyen miles de trimestres posibles
    juntando semanas reales del equipo al azar (bloques de 7 días seguidos, para respetar las rachas)."""
    r = np.asarray(daily_ret, float)
    if len(r) < 60:
        return None
    rng = np.random.default_rng(seed)
    nb = dias // bloque
    starts = rng.integers(0, len(r) - bloque, size=(n, nb))
    ok = 0
    for row in starts:
        path = np.concatenate([r[a:a + bloque] for a in row])
        val = 100 * np.cumprod(1 + path)
        wk = val[bloque - 1::bloque] / np.r_[100, val[bloque - 1::bloque][:-1]] - 1
        peak = np.maximum.accumulate(np.r_[100, val])
        st = dict(ret=float(val[-1] / 100 - 1), verde=float(np.mean(wk > GOOD)), peor=float(wk.min()),
                  dd=float(np.max((peak - np.r_[100, val]) / peak)), semanas=len(wk))
        ok += not fails(st, goal)
    return ok / n


def ataques(ac, mem, prm, k2, days):
    """Pruebas duras en 2026: si con ellas el equipo deja de ganar, probablemente tuvo suerte."""
    out = {}
    p1 = dt.date.fromisoformat(P1[0])  # las series de aquí empiezan en P1[0]; `days` puede empezar antes (2022)
    k2 = (days[k2] - p1).days
    days = [d for d in days if d >= p1]
    for var in ("comisiones_x2", "vela_tarde"):
        d, R, E, P, G, L = matrix(ac, mem, P1[0], days[-1], var)
        val, _ = simulate(R[:, k2:], E[:, k2:], P[:, k2:], G[:, k2:], prm["prudencia"], prm, L=L[:, k2:], fx=fx_returns(ac, d)[k2:], coste=coste_reparto(ac))
        out[var] = float(val[-1] / 100 - 1) if len(val) else 0.0
    d, R, E, P, G, L = matrix(ac, mem, P1[0], days[-1])
    val, _ = simulate(R[:, k2:], E[:, k2:], P[:, k2:], G[:, k2:], prm["prudencia"], prm, L=L[:, k2:], fx=fx_returns(ac, d)[k2:], coste=coste_reparto(ac))
    rets = np.r_[val[0] / 100 - 1, val[1:] / val[:-1] - 1] if len(val) else np.array([])
    months = {}
    for dd_, r_ in zip(days[k2:], rets):
        months.setdefault((dd_.year, dd_.month), []).append(r_)
    gains = {m: np.prod(1 + np.array(v)) - 1 for m, v in months.items()}
    if gains:
        best = max(gains, key=gains.get)
        out["sin_mejor_mes"] = float(np.prod([1 + g for m, g in gains.items() if m != best]) - 1)
    return out


# ------------------------------------------------------------------ formar equipos

def build(ac, last_day, log=print):
    """1) Pasan todos los agentes que ganaron dinero (tras comisiones) en su examen de 2024–25.
    2) Con ellos se forman equipos usando los 3 últimos años cerrados, 2023–25 (los que más ganan cumpliendo las
       condiciones), empezando por el mejor agente en corto, con cada grado de prudencia.
    3) Cada equipo hace la prueba de 2026 (enero–hoy).
    4) Se quedan los 3 mejores (podio): primero los que ganan más semanas, y entre parecidos, el que más gana.
    Devuelve dict puesto -> propuesta."""
    goal = ac.cfg.get("objetivo_equipo", {"semanas_en_verde_pct": 50, "ganancia_minima_anual_pct": 10, "caida_maxima_pct": 25})
    # todos los agentes examinados; abajo se quedan los que ganan dinero en 2024–25 con las condiciones de hoy (comisiones, USDC...)
    cands = [a for a in ac.state["agents"] if a.get("exam") and a["status"] != "retirado" and ac.has_market(a)]
    seen, uniq = set(), []
    for a in cands:  # fuera clones
        f = a.get("firma2026") or a["id"]
        if f in seen:
            continue
        seen.add(f)
        uniq.append(a)
    cands = uniq
    if len(cands) < 2:
        return {t: dict(motivo="Todavía no hay al menos 2 agentes que ganaran dinero en su examen.") for t in TIPOS}
    days, R, E, P, G, L = matrix(ac, cands, SELECCION_DESDE, last_day)
    FX = fx_returns(ac, days)
    p1_end = dt.date.fromisoformat(P1[1])
    k1 = sum(1 for d in days if d <= p1_end)
    k0 = sum(1 for d in days if d < dt.date.fromisoformat(P1[0]))  # inicio de 2024 (para "gana en 2024–25")
    def is_short(a):
        return a.get("lado") == "corto" and a["status"] != "suspendido"
    # pasan los que ganan en 2024–25 y, además, los gemelos en corto aprobados (ganan cuando el mercado baja,
    # así que en los años alcistas de 2024–25 es normal que pierdan)
    keep = [j for j in range(len(cands)) if np.prod(1 + R[j, k0:k1]) - 1 > 0 or is_short(cands[j])]
    cands = [cands[j] for j in keep]
    R, E, P, G, L = R[keep], E[keep], P[keep], G[keep], L[keep]
    if len(cands) < 2:
        return {t: dict(motivo="Todavía no hay al menos 2 agentes que ganen dinero en 2024–25.") for t in TIPOS}
    k2 = days.index(dt.date.fromisoformat(P2_FROM)) if dt.date.fromisoformat(P2_FROM) in days else k1
    with np.errstate(invalid="ignore", divide="ignore"):
        sharpe = np.nan_to_num(R[:, :k1].mean(axis=1) / R[:, :k1].std(axis=1))
    chosen = []
    for j in np.argsort(-sharpe):  # los 24 mejores en 2024–25, sin dos que se muevan casi igual
        if len(chosen) >= 24:
            break
        if is_short(cands[j]) or R[j, :k1].std() == 0 or R[j, k0:k1].sum() <= 0:
            continue
        if any(np.corrcoef(R[j, :k1], R[i, :k1])[0, 1] > 0.9 for i in chosen):
            continue
        chosen.append(int(j))
    # y hasta 8 gemelos en corto (los que más ganaron en 2022–23), para que el equipo pueda ganar cuando baja
    with np.errstate(invalid="ignore", divide="ignore"):
        sharpe = np.nan_to_num(R[:, :k1].mean(axis=1) / R[:, :k1].std(axis=1))
    shorts = sorted([j for j in range(len(cands)) if is_short(cands[j]) and R[j, :k1].std() > 0], key=lambda j: -sharpe[j])
    for j in shorts:
        if sum(is_short(cands[i]) for i in chosen) >= 8:
            break
        if any(np.corrcoef(R[j, :k1], R[i, :k1])[0, 1] > 0.9 for i in chosen):
            continue
        chosen.append(int(j))
    log(f"Equipos: {len(cands)} agentes ganan dinero en 2024–25 con las condiciones de hoy; se combinan los {len(chosen)} mejores y distintos.")
    teams = []
    for pr in PRUDENCIAS:
        for prm in (BOLSA_PARAMS if BOLSA else PARAMS):
            team, cur = [], -1e9
            if MIN_CORTOS:  # empieza con el agente en corto que mejor funciona en el equipo en 2023–25
                best = None
                for j in [c for c in chosen if is_short(cands[c])]:
                    v, _ = simulate(R[[j], :k1], E[[j], :k1], P[[j], :k1], G[[j], :k1], pr, prm, L=L[[j], :k1], fx=FX[:k1], coste=coste_reparto(ac))
                    sc = objective(stats(days[:k1], v), goal)
                    if best is None or sc > best[0]:
                        best = (sc, j)
                if best:
                    team = [best[1]]
            while len(team) < MAX_MIEMBROS:  # elige con 2023–25: va añadiendo al que más mejora al equipo
                add = None
                for j in chosen:
                    if j in team:
                        continue
                    act = cands[j].get("activo", ac.cfg["mercado"])
                    if MAX_POR_ACTIVO and sum(cands[i].get("activo", ac.cfg["mercado"]) == act for i in team) >= MAX_POR_ACTIVO:
                        continue  # ya tiene bastantes de ese mercado: así el equipo reparte el riesgo
                    idx = team + [j]
                    val, _ = simulate(R[idx, :k1], E[idx, :k1], P[idx, :k1], G[idx, :k1], pr, prm, L=L[idx, :k1], fx=FX[:k1], coste=coste_reparto(ac))
                    sc = objective(stats(days[:k1], val), goal)
                    if add is None or sc > add[0]:
                        add = (sc, j)
                if add is None or (len(team) >= MIN_MIEMBROS and add[0] <= cur + 1e-4):
                    break
                cur, team = add[0], team + [add[1]]
            if len(team) < MIN_MIEMBROS:
                continue
            prm_t = dict(prudencia=pr, medio=True) if REPARTO_MEDIO and not BOLSA else dict(prm, prudencia=pr)
            if REPARTO_MEDIO and not BOLSA and any(sorted(t["team"]) == sorted(team) and t["prm"]["prudencia"] == pr for t in teams):
                continue  # con el reparto medio, los mismos miembros y prudencia dan el mismo equipo
            v1, _ = simulate(R[team, k0:k1], E[team, k0:k1], P[team, k0:k1], G[team, k0:k1], pr, prm_t, L=L[team, k0:k1], fx=FX[k0:k1], coste=coste_reparto(ac))
            v2, _ = simulate(R[team, k2:], E[team, k2:], P[team, k2:], G[team, k2:], pr, prm_t, L=L[team, k2:], fx=FX[k2:], coste=coste_reparto(ac))
            s1, s2 = stats(days[k0:k1], v1), stats(days[k2:], v2)
            teams.append(dict(team=team, prm=prm_t, s1=s1, s2=s2, f1=fails(s1, goal), f2=fails(s2, goal),
                              rank=s2["verde"] + 2 * s2["ret"]))
    teams.sort(key=lambda t: (not t["f2"], t["rank"]), reverse=True)  # primero los que cumplen en 2026, luego semanas ganadas + ganancia
    # a los mejores candidatos se les hacen los ataques y se calcula su probabilidad de cumplir en 3 meses
    seen = []
    for t in teams:
        if len(seen) >= 10:
            break
        key = (tuple(sorted(t["team"])), t["prm"]["prudencia"])
        if key in seen:
            continue
        seen.append(key)
        mem = [cands[j] for j in t["team"]]
        t["ataques"] = ataques(ac, mem, t["prm"], k2, days)
        t["ataques_ok"] = all(v > 0 for v in t["ataques"].values())
        tt = t["team"]
        vall, _ = simulate(R[tt, k0:], E[tt, k0:], P[tt, k0:], G[tt, k0:], t["prm"]["prudencia"], t["prm"], L=L[tt, k0:], fx=FX[k0:], coste=coste_reparto(ac))
        t["prob"] = prob_cumplir(np.r_[vall[0] / 100 - 1, vall[1:] / vall[:-1] - 1], goal)
    teams.sort(key=lambda t: (not t["f2"], t.get("ataques_ok", False), (t.get("prob") or 0) + t["rank"]), reverse=True)
    podium, used = [], []
    for t in teams:  # 3 equipos distintos (si hay)
        key = (sorted(t["team"]), t["prm"]["prudencia"])
        if sorted(t["team"]) in [u[0] for u in used]:
            continue
        used.append(key)
        podium.append(t)
        if len(podium) == 3:
            break
    for t in teams:  # si no hay 3 grupos distintos, completa con otra prudencia
        if len(podium) == 3:
            break
        key = (sorted(t["team"]), t["prm"]["prudencia"])
        if key not in used:
            used.append(key)
            podium.append(t)
    out = {}
    for (slot, info), t in zip(TIPOS.items(), podium + [None] * 3):
        if t is None:
            out[slot] = dict(motivo="No hay suficientes combinaciones distintas.")
            continue
        out[slot] = dict(miembros=[cands[j]["id"] for j in t["team"]], params=t["prm"],
                         pruebas=dict(p1=t["s1"], p2=t["s2"], prob=t.get("prob"), ataques=t.get("ataques")),
                         cumple="; ".join(t["f2"]) or None)
        log(f"{info['nombre']} ({info['puesto']}º): {', '.join(cands[j]['name'] + ' (' + cands[j].get('activo', 'BTC-EUR').split('-')[0] + ')' for j in t['team'])} | "
            f"prudencia {t['prm']['prudencia']} | 2024–25 {t['s1']['ret'] * 100:+.1f} % | 2026 {t['s2']['ret'] * 100:+.1f} %, "
            f"ganó {t['s2']['verde'] * 100:.0f} % de las semanas, caída máx {t['s2']['dd'] * 100:.0f} %")
    return out


# ------------------------------------------------------------------ el día a día de los equipos

def update(ac, log=print):
    """Crea los equipos si no existen o están vacíos (se reintenta cada día), los rehace el día 1 de cada mes
    y calcula su cartera."""
    st = ac.state
    last_day = ac.daily.ts[-1].date()
    start = last_day + dt.timedelta(days=1)
    teams = st.setdefault("equipos", {})
    for k in [k for k in teams if k not in TIPOS]:
        teams.pop(k)
    cond = "usdc" if ac.cfg.get("cotizar_en_usdc") else "eur"
    if SELECCION_DESDE != P1[0] or MIN_CORTOS:
        cond += f"|{SELECCION_DESDE[:4]}+corto"  # al cambiar la ventana, los equipos se rehacen la próxima noche
    if BOLSA:
        cond += "|bolsa" + (f"{BOLSA_PLAZO}d" if BOLSA_PLAZO != 7 else "")
    if ENTRADA_SIGUIENTE:
        cond += "|ent1"  # (16/12/2026) el equipo entra el mismo cierre que el agente: los equipos se rehacen esa noche
    if any(a.get("estilo") == "ruptura" for a in st["agents"]):
        cond += "|rup" + ("2" if any(a.get("estilo") == "ruptura" and a.get("tf") == "1h" for a in st["agents"]) else "")  # (12/12/2026 21:05) llegan los de 1 h: se rehacen  # (12/12/2026) llegan los agentes de ruptura con volumen: los equipos se rehacen esa noche  # (10/12/2026) al cambiar el plazo se rehacen; bolsa común (05/12/2026): los equipos se rehacen la próxima noche  # nueva forma de elegir (04/12/2026): los equipos se rehacen la próxima noche sin esperar al lunes
    # se rehacen si no existen, el día 1 de cada mes, o si han cambiado las condiciones (por ejemplo, pasar a USDC)
    need = {t for t in TIPOS if t not in teams or not teams[t].get("periodos") or start.weekday() == 0
            or teams[t]["periodos"][-1].get("condiciones", "eur") != cond}
    if need:
        props = build(ac, last_day, log)
        for t in need:
            p = props[t]
            tm = teams.setdefault(t, dict(id=t, inicio=None, capital_inicial=ac.cfg["saldo_inicial_eur"], periodos=[]))
            if "miembros" not in p:
                if not tm["periodos"]:
                    tm["vacio"] = p["motivo"]
                continue  # si ya tenía miembros, sigue con ellos
            tm.pop("vacio", None)
            if tm["periodos"] and tm["periodos"][-1]["miembros"] == p["miembros"] and tm["periodos"][-1]["params"] == p["params"]:
                tm["periodos"][-1]["condiciones"] = cond
                continue
            if tm["inicio"] is None:
                tm["inicio"] = start.isoformat()
            tm["periodos"].append(dict(desde=start.isoformat(), condiciones=cond, **p))
            names = ", ".join(f"{a['name']} ({a.get('activo', 'BTC-EUR').split('-')[0]})" for i in p["miembros"]
                              for a in st["agents"] if a["id"] == i)
            ac.notify(TIPOS[t]["nombre"], f"Equipo desde el {start.strftime('%d/%m')}: {names}.")
    for t, tm in teams.items():
        if tm.get("periodos"):
            tm.update(track(ac, tm, last_day))


def _now(mem, v, P, G, E, prm, L=None, estado=None):
    """Reparto de mañana (y para cada miembro, su probabilidad con el detalle de historial y máquina del tiempo)."""
    if prm.get("bolsa"):
        S = {k: (x.copy() if hasattr(x, "copy") else x) for k, x in (estado or pool_state(len(mem), v)).items()}
        pool_step(S, P, E, G, L, prm["prudencia"], prm)
        V = S["cash"] + S["st"].sum()
        fn = S["st"] / V if V > 0 else np.zeros(len(mem))
    else:
        fn = alloc(P, G, prm["prudencia"], prm, L)
    return [dict(id=a["id"], name=a["name"], activo=a.get("activo", "BTC-EUR"), tf=a["tf"],
                 euros=round(v * float(fn[j]), 2), invertido=round(v * float(fn[j]) * float(E[j]), 2),
                 posicion=round(float(E[j]), 2), prob=round(max(float(P[j]), 0.0), 3), ganancia=round(float(G[j]), 4),
                 contra_tendencia=bool(P[j] < 0),
                 detalle=getattr(_now, "info", {}).get(a["id"]))
            for j, a in enumerate(mem)]


def track(ac, tm, last_day):
    """Recorre la vida del equipo con los miembros de cada periodo y devuelve su situación."""
    by_id = {a["id"]: a for a in ac.state["agents"]}
    cap0 = tm["capital_inicial"]
    days_all, vals = [], []
    v = cap0
    ahora = None
    contrib = {}
    bolsa = {}  # bolsa común: id -> (euros, días, cortada, euros al entrar) que siguen de un periodo al siguiente
    for k, per in enumerate(tm["periodos"]):
        d0 = dt.date.fromisoformat(per["desde"])
        d1 = dt.date.fromisoformat(tm["periodos"][k + 1]["desde"]) - dt.timedelta(days=1) if k + 1 < len(tm["periodos"]) else last_day
        mem = [by_id[i] for i in per["miembros"] if i in by_id and ac.has_market(by_id[i])]
        if not mem:
            continue
        prm = per["params"]
        S0 = None
        if prm.get("bolsa"):  # sigue lo que ya estaba en operaciones de miembros que continúan; lo demás vuelve a la caja
            S0 = pool_state(len(mem), 0.0)
            dentro = 0.0
            for j, a in enumerate(mem):
                if a["id"] in bolsa:
                    S0["st"][j], S0["age"][j], S0["done"][j], S0["ent"][j] = bolsa[a["id"]]
                    dentro += S0["st"][j]
            fuera = sum(x[0] for i, x in bolsa.items() if i not in {a["id"] for a in mem})
            S0["cash"] = v - dentro - fuera * BOLSA_COSTE
        if d1 < d0:  # el equipo empieza mañana: solo se calcula cómo repartirá el dinero
            if k == len(tm["periodos"]) - 1:
                _, R0, E0, P0, G0, L0 = matrix(ac, mem, last_day.isoformat(), last_day)
                _now.info = getattr(ac, "_tm_info", {})
                ahora = _now(mem, v, P0[:, -1], G0[:, -1], E0[:, -1], prm, L0[:, -1], estado=S0)
            continue
        days, R, E, P, G, L = matrix(ac, mem, (d0 - dt.timedelta(days=1)).isoformat(), d1)
        if prm.get("bolsa"):
            val, F = simulate_pool(R[:, 1:], E[:, 1:], P[:, 1:], G[:, 1:], prm["prudencia"], prm, L=L[:, 1:],
                                   fx=fx_returns(ac, days, DINERO_USDC_VIVO)[1:], estado=S0,
                                   previo=(P[:, 0], E[:, 0], G[:, 0], L[:, 0]))
            Sf = simulate_pool.fin
            bolsa = {a["id"]: (float(Sf["st"][j]), int(Sf["age"][j]), bool(Sf["done"][j]), float(Sf["ent"][j]))
                     for j, a in enumerate(mem) if Sf["st"][j] > 0 or Sf["done"][j]}
        else:
            bolsa = {}
            val, F = simulate(R[:, 1:], E[:, 1:], P[:, 1:], G[:, 1:], prm["prudencia"], prm, cap0=v, L=L[:, 1:],
                              fx=fx_returns(ac, days, DINERO_USDC_VIVO)[1:],
                              coste=np.array([COSTE_REPARTO if d < _CV else coste_reparto(ac) for d in days[1:]]))
        days_all += days[1:]
        vals += [float(x) for x in val]
        if len(val):
            base = np.r_[v, val[:-1]]
            for j, a in enumerate(mem):
                contrib[a["id"]] = contrib.get(a["id"], 0.0) + float(np.sum(base * F[j] * R[j, 1:]))
            v = float(val[-1])
        if k == len(tm["periodos"]) - 1:
            _now.info = getattr(ac, "_tm_info", {})
            ahora = _now(mem, v, P[:, -1], G[:, -1], E[:, -1], prm, L[:, -1],
                         estado=simulate_pool.fin if prm.get("bolsa") else None)
    s = stats(days_all, np.array(vals), cap0)
    wk = []
    if vals:
        ends = {}
        for d, x in zip(days_all, vals):
            ends[d - dt.timedelta(days=d.weekday())] = (d, x)
        prev = cap0
        for monday in sorted(ends):
            d, x = ends[monday]
            wk.append(dict(inicio=monday.isoformat(), completa=d == monday + dt.timedelta(days=6),
                           eur=round(x - prev, 2), pct=round(x / prev - 1, 5)))
            prev = x
    step = max(1, len(vals) // 90)
    return dict(valor=round(v, 2), dias=len(vals), stats=s, semanas=wk[-26:], ahora=ahora,
                aportacion={i: round(x, 2) for i, x in contrib.items()},
                curva=[round(x, 2) for x in vals[::step]] + ([round(vals[-1], 2)] if vals and (len(vals) - 1) % step else []))
