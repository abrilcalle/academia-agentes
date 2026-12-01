"""Datos externos que el precio no contiene (fase 4b de experimentos/direccion.md).

Solo se DESCARGAN y se guardan en data/externo/ para que el laboratorio pueda probar si dan
ventaja de 1-4 días con 2018-23. Todavía no los usa ningún agente ni equipo.

- Índice de miedo y codicia (alternative.me, diario desde 02/2018): fng_1d.csv (date,value).
- Financiación de los contratos perpetuos (funding rate):
  * BitMEX (XBTUSD desde 2016, ETHUSD desde 2018...), cada 8 h: funding_bitmex_<sym>.csv (ts,rate)
  * Binance USDⓈ-M (BTCUSDT desde 09/2019...), ficheros mensuales de data.binance.vision:
    funding_binance_<sym>.csv (ts,rate)

Todo es opcional y con tope de tiempo: si una fuente falla, se sigue sin ella.
"""
import csv
import datetime as dt
import io
import json
import os
import time
import urllib.request
import zipfile

UA = {"User-Agent": "academia-agentes/1.0"}
FNG = "https://api.alternative.me/fng/?limit=0&format=json"
BITMEX = "https://www.bitmex.com/api/v1/funding?symbol={sym}&count=500&reverse=false&startTime={start}"
BINANCE_ZIP = "https://data.binance.vision/data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{ym}.zip"
BITMEX_SYMS = {"btc": "XBTUSD", "eth": "ETHUSD", "xrp": "XRPUSD", "sol": "SOLUSD"}
BINANCE_SYMS = {"btc": "BTCUSDT", "eth": "ETHUSDT", "xrp": "XRPUSDT", "sol": "SOLUSDT"}
BINANCE_DESDE = {"btc": (2019, 9), "eth": (2019, 11), "xrp": (2020, 1), "sol": (2020, 9)}


def _raw(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _load(path):
    out = {}
    if os.path.exists(path):
        with open(path) as f:
            for row in csv.reader(f):
                if row and row[0] not in ("ts", "date"):
                    out[row[0]] = row[1]
    return out


def _save(path, rows, head):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        for k in sorted(rows):
            w.writerow([k, rows[k]])
    os.replace(tmp, path)


def parse_fng(payload):
    out = {}
    for d in payload.get("data", []):
        day = dt.datetime.fromtimestamp(int(d["timestamp"]), dt.timezone.utc).date().isoformat()
        out[day] = str(int(d["value"]))
    return out


def update_fng(folder, log=print):
    path = os.path.join(folder, "fng_1d.csv")
    rows = _load(path)
    new = parse_fng(json.loads(_raw(FNG).decode()))
    rows.update(new)
    _save(path, rows, ["date", "value"])
    log(f"Miedo y codicia: {len(rows)} días ({min(rows)} -> {max(rows)})")
    return rows


def parse_bitmex(items):
    out = {}
    for it in items:
        if it.get("fundingRate") is None:
            continue
        ts = it["timestamp"][:16]  # AAAA-MM-DDTHH:MM
        out[ts] = repr(float(it["fundingRate"]))
    return out


def update_bitmex(folder, asset, deadline, log=print, since="2018-01-01T00:00"):
    sym = BITMEX_SYMS[asset]
    path = os.path.join(folder, f"funding_bitmex_{asset}.csv")
    rows = _load(path)
    start = max(rows) if rows else since
    n = 0
    while time.time() < deadline:
        s = (dt.datetime.fromisoformat(start) + dt.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:00.000Z")
        items = json.loads(_raw(BITMEX.format(sym=sym, start=s)).decode())
        got = parse_bitmex(items)
        if not got:
            break
        rows.update(got)
        n += len(got)
        start = max(got)
        if len(items) < 500:
            break
        time.sleep(2.5)  # BitMEX sin clave: ~30 peticiones por minuto
    if rows:
        _save(path, rows, ["ts", "rate"])
        log(f"Financiación BitMEX {sym}: +{n} ({min(rows)} -> {max(rows)})")
    return rows


def parse_binance_zip(blob):
    out = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            text = z.read(name).decode()
            for row in csv.reader(io.StringIO(text)):
                if not row or not row[0].strip().isdigit():
                    continue  # cabecera
                ts = dt.datetime.fromtimestamp(int(row[0]) / 1000, dt.timezone.utc)
                ts = ts.replace(second=0, microsecond=0, tzinfo=None)
                out[ts.strftime("%Y-%m-%dT%H:%M")] = repr(float(row[-1]))
    return out


def update_binance(folder, asset, deadline, today, log=print):
    sym = BINANCE_SYMS[asset]
    path = os.path.join(folder, f"funding_binance_{asset}.csv")
    rows = _load(path)
    have = {k[:7] for k in rows}
    y, m = BINANCE_DESDE[asset]
    n = 0
    seguidos = 0
    while (y, m) < (today.year, today.month) and time.time() < deadline:
        ym = f"{y}-{m:02d}"
        last_full = (y, m) < ((today - dt.timedelta(days=40)).year, (today - dt.timedelta(days=40)).month)
        if ym not in have or not last_full:
            try:
                got = parse_binance_zip(_raw(BINANCE_ZIP.format(sym=sym, ym=ym)))
                rows.update(got)
                n += len(got)
                seguidos = 0
            except Exception:  # noqa: BLE001  (el mes aún no existe para ese contrato)
                seguidos += 1
                if seguidos >= 3 and not rows:
                    raise RuntimeError(f"data.binance.vision no responde para {sym}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    if rows:
        _save(path, rows, ["ts", "rate"])
        log(f"Financiación Binance {sym}: +{n} ({min(rows)} -> {max(rows)})")
    return rows


def update_all(root, today=None, budget_s=600, log=print):
    """Descarga lo que falte. Nunca lanza excepción: devuelve la lista de fuentes que fallaron."""
    folder = os.path.join(root, "data", "externo")
    today = today or dt.datetime.now(dt.timezone.utc).date()
    deadline = time.time() + budget_s
    fallos = []
    tareas = [("fng", lambda: update_fng(folder, log))]
    for a in BITMEX_SYMS:
        tareas.append((f"bitmex_{a}", lambda a=a: update_bitmex(folder, a, deadline, log)))
    for a in BINANCE_SYMS:
        tareas.append((f"binance_{a}", lambda a=a: update_binance(folder, a, deadline, today, log)))
    for name, fn in tareas:
        if time.time() > deadline:
            fallos.append(f"{name} (sin tiempo)")
            continue
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            fallos.append(f"{name} ({e.__class__.__name__}: {e})"[:160])
    if fallos:
        log("Datos externos que no se pudieron descargar: " + "; ".join(fallos))
    return fallos
