"""Vigía de desplomes (31/12/2026, laboratorio): cartera SIMULADA aparte que mira el mercado cada hora.

Regla (elegida con 14 cripto a la vez en 2018-21, validada en 2022 y 2023; experimentos/registro.md 31/12 15:05 y 21:05):
  si una cripto cae más de un 15 % en 24 h (cierre de la última vela de 1 h cerrada frente al de 24 h antes) y su cierre
  diario de AYER está bajo su media de 50 días → comprar y vender 24 h después. El rebote dura horas, por eso hace falta
  mirar cada hora (con la ejecución diaria la ventaja se pierde).
  (01/01/2027 15:05) + «amplitud»: también compra una cripto que cae más de un 10 % en 24 h si a la vez caen más de un
  10 % al menos 7 de las 14 (desplome de todo el mercado; los desplomes en solitario no rebotan). Con 2018-25 la cartera
  pasa de +8,8 a +10,7 %/año en 2018-21, de +4,3 a +20,0 % en 2022, igual en 2023 y de +6,1 a +8,8 % en 2024-25
  (experimentos/banco/rebote1h*.py, registro.md).
Tamaño: 5 % del valor de la cartera por señal, como mucho 30 % abierto a la vez; comisión 0,08 % por lado (USDC/EUR de
Bitvavo + margen). Una operación a la vez por mercado. Precios: velas EUR de Bitvavo (si un mercado no existe en Bitvavo,
se salta y se anota). Solo dinero ficticio. Se ejecuta desde .github/workflows/vigia.yml (cada hora, scripts/vigia_bucle.py).
Estado: state/vigia.json. Uso: python3 -c "import sys; sys.path.insert(0,'src'); import vigia; vigia.run('.')"
"""
import datetime as dt
import json
import os

import data as datamod

MERCADOS = ["BTC", "ETH", "XRP", "SOL", "ADA", "ATOM", "AVAX", "DOGE", "DOT", "ETC", "LINK", "LTC", "TRX", "XLM"]
CAIDA, HORAS, FRAC, TOPE, COMISION, MEDIA = 0.15, 24, 0.05, 0.30, 0.0008, 50
CAIDA_AMPLITUD, N_AMPLITUD = 0.10, 7   # caída > 10 % con al menos 7 de las 14 cayendo > 10 % a la vez


def _velas(market, interval, n):
    rows = datamod._get(datamod.BITVAVO.format(market=market, interval=interval, end="").replace("limit=1440", f"limit={n}"))
    return sorted(datamod.parse_bitvavo(rows).items())


def señal(h1, d1, ahora):
    """h1, d1: listas [(datetime inicio, (o,h,l,c,v))] ordenadas. Devuelve (caída 24 h, bajo la media, precio actual, hora de cierre de la última vela)."""
    vivo = h1[-1][1][3] if h1 else None                                     # último precio (vela en curso incluida)
    h1 = [x for x in h1 if x[0] + dt.timedelta(hours=1) <= ahora]           # para la señal, solo velas cerradas
    d1 = [x for x in d1 if x[0] + dt.timedelta(days=1) <= ahora]
    if len(h1) < HORAS + 1 or len(d1) < MEDIA:
        return None
    c_now, t_now = h1[-1][1][3], h1[-1][0] + dt.timedelta(hours=1)
    previo = {t: v[3] for t, v in h1}.get(h1[-1][0] - dt.timedelta(hours=HORAS))
    if not previo:
        return None
    cierres = [v[3] for _, v in d1[-MEDIA:]]
    bajo = cierres[-1] < sum(cierres) / MEDIA                                 # cierre de ayer bajo su media de 50 días
    return c_now / previo - 1, bajo, vivo or c_now, t_now


def _valor(st, precios):
    return st["caja"] + sum(p["importe"] * precios.get(p["m"], p["precio"]) / p["precio"] for p in st["abiertas"])


def run(root, ahora=None, log=print, fetch=_velas):
    ahora = ahora or dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    path = os.path.join(root, "state", "vigia.json")
    st = json.load(open(path)) if os.path.exists(path) else {
        "inicio": ahora.strftime("%Y-%m-%d %H:%M"), "capital": 100.0, "caja": 100.0, "abiertas": [], "cerradas": [],
        }
    st["regla"] = ("caída > 15 % en 24 h (o > 10 % si al menos 7 de las 14 caen > 10 % a la vez) con el cierre de ayer "
                   "bajo la media de 50 días → comprar y vender a las 24 h; 5 % por señal, tope 30 %")
    info, precios, sigs, cands = {}, {}, [], []
    for b in MERCADOS:
        mk = f"{b}-EUR"
        try:
            h1, d1 = fetch(mk, "1h", HORAS + 6), fetch(mk, "1d", MEDIA + 3)
        except Exception as ex:  # noqa: BLE001
            info[b] = f"sin datos ({str(ex)[:60]})"
            continue
        s = señal(h1, d1, ahora)
        if not s:
            info[b] = "pocas velas"
            continue
        caida, bajo, precio, t_now = s
        precios[b] = precio
        info[b] = f"24 h {100 * caida:+.1f} %{' · bajo la media' if bajo else ''}"
        cands.append((caida, bajo, b, precio, t_now))
    n_caen = sum(1 for c in cands if c[0] < -CAIDA_AMPLITUD)
    for caida, bajo, b, precio, t_now in cands:
        if not bajo:
            continue
        if caida < -CAIDA:
            sigs.append((caida, b, precio, t_now, "desplome"))
        elif caida < -CAIDA_AMPLITUD and n_caen >= N_AMPLITUD:
            sigs.append((caida, b, precio, t_now, f"amplitud ({n_caen} de {len(cands)} caen > 10 %)"))
    # 1) cerrar las que cumplen 24 h
    for p in list(st["abiertas"]):
        if p["m"] in precios and dt.datetime.fromisoformat(p["salida"]) <= ahora:
            r = precios[p["m"]] / p["precio"] - 1
            st["caja"] += p["importe"] * (1 + r) * (1 - COMISION)
            st["abiertas"].remove(p)
            st["cerradas"].append(dict(p, precio_salida=precios[p["m"]], cierre=ahora.strftime("%Y-%m-%d %H:%M"),
                                       resultado_pct=round(100 * (r - 2 * COMISION), 2)))
            log(f"Vigía: vende {p['m']} {100 * r:+.1f} %")
    # 2) abrir señales nuevas (la caída más fuerte primero)
    V = _valor(st, precios)
    for caida, b, precio, t_now, motivo in sorted(sigs):
        if any(p["m"] == b for p in st["abiertas"]):
            continue
        abierto = sum(p["importe"] for p in st["abiertas"])
        x = min(FRAC * V, st["caja"], max(TOPE * V - abierto, 0))
        if x < 0.001 * V:
            break
        st["caja"] -= x
        st["abiertas"].append({"m": b, "entrada": ahora.strftime("%Y-%m-%d %H:%M"), "precio": precio,
                               "importe": round(x * (1 - COMISION), 6), "caida_24h_pct": round(100 * caida, 1), "motivo": motivo,
                               "salida": (t_now + dt.timedelta(hours=HORAS)).isoformat(timespec="minutes")})
        log(f"Vigía: compra {b} ({100 * caida:+.1f} % en 24 h, {motivo}) por {x:.2f} €")
    st["valor"] = round(_valor(st, precios), 4)
    st["ultima_mirada"] = ahora.strftime("%Y-%m-%d %H:%M")
    st["miradas"] = (st.get("miradas", []) + [st["ultima_mirada"]])[-48:]   # para comprobar que de verdad mira cada hora
    st["mercados"] = info
    st["cerradas"] = st["cerradas"][-300:]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(st, open(path, "w"), ensure_ascii=False, indent=1)
    log(f"Vigía: valor {st['valor']:.2f} € · abiertas {len(st['abiertas'])} · señales {len(sigs)}")
    return st
