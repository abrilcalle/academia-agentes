"""Datos externos que el precio no contiene (fase 4b de experimentos/direccion.md).

Solo se DESCARGAN y se guardan en data/externo/ para que el laboratorio pueda probar si dan
ventaja de 1-4 días con 2018-23. Todavía no los usa ningún agente ni equipo.

- Índice de miedo y codicia (alternative.me, diario desde 02/2018): fng_1d.csv (date,value).
- Financiación de los contratos perpetuos (funding rate):
  * BitMEX (XBTUSD desde 2016, ETHUSD desde 2018...), cada 8 h: funding_bitmex_<sym>.csv (ts,rate)
  * Binance USDⓈ-M (ficheros mensuales de data.binance.vision, desde 01/2020):
    funding_binance_<sym>.csv (ts,rate)
  * Deribit (BTC-PERPETUAL y ETH-PERPETUAL desde 08/2018-2019), cada hora: funding_deribit_<sym>.csv
    (ts,rate = financiación de esa hora). BitMEX responde 403 desde GitHub (01/12/2026), Deribit lo sustituye.

- Bolsa y economía de EE. UU. (FRED, Reserva Federal de St. Louis, diario, sin clave; añadido el 08/12/2026 a
  petición de Abril: "que los agentes estén al día de todo"): Nasdaq (NASDAQCOM), S&P 500 (SP500), volatilidad VIX
  (VIXCLS), dólar (DTWEXBGS) y bono a 10 años (DGS10): fred_<serie>.csv (date,value).
  Si FRED no responde, la misma información llega de Yahoo Finance (09/12/2026): yahoo_<nombre>.csv (date,close)
  con nasdaq, sp500, vix, dolar (DXY), bono10 y oro (futuro del oro, desde 2015).
- Oro (08/12/2026, Abril): Bitvavo no tiene tokens de oro, así que el oro solo se usa como DATO. Precio diario de
  PAXG (token respaldado 1:1 por una onza de oro) en Binance spot, desde que cotiza (2019-2020): paxg_1d.csv (date,close).

- Noticias (09/12/2026, paso 2 del orden de Abril): GDELT DOC 2.0 (gratis, sin clave; las líneas de tiempo llegan
  hasta el 01/01/2017). Por tema (bitcoin, ethereum, solana, xrp, cripto en general), por día: tono medio de las
  noticias (gdelt_tono_<tema>.csv) y número de artículos (gdelt_vol_<tema>.csv), (date,value).

- Datos de la cadena y stablecoins (10/12/2026, paso 3 del orden de Abril), gratis y con historial:
  * Coin Metrics Community API (sin clave), por activo y día: direcciones activas, transacciones, MVRV, entradas y
    salidas de exchanges, saldo en exchanges... (solo las métricas que la versión gratuita da):
    cm_<activo>_<métrica>.csv (date,value).
  * DefiLlama: dinero total en stablecoins (USD) por día desde 2017: llama_stables.csv (date,value).

- Volatilidad implícita (26/12/2026): índice DVOL de Deribit (BTC, ETH; diario desde 03/2021): dvol_<activo>.csv.

- Atención del público (11/12/2026, sustituto de GDELT mientras GDELT dé 429): visitas diarias a los artículos de
  Wikipedia (API de Wikimedia, gratis, sin clave, desde 07/2015; una petición por artículo): wiki_<artículo>.csv
  (date,value) para Bitcoin, Ethereum, XRP (antes "Ripple (payment protocol)"), Solana y Cryptocurrency, en inglés.

- Bolsa, dólar y bono sin clave (11/12/2026, mientras no haya clave de FRED): BCE (EUR/USD), Tesoro de EE. UU.
  (bono a 2 y 10 años), Nasdaq.com (Nasdaq Composite) y CBOE (VXN): macro_<nombre>.csv.

Todo es opcional y con tope de tiempo: si una fuente falla, se sigue sin ella.
"""
import csv
import datetime as dt
import io
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

UA = {"User-Agent": "academia-agentes/1.0"}
FNG = "https://api.alternative.me/fng/?limit=0&format=json"
BITMEX = "https://www.bitmex.com/api/v1/funding?symbol={sym}&count=500&reverse=false&startTime={start}"
BINANCE_ZIP = "https://data.binance.vision/data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{ym}.zip"
BITMEX_SYMS = {"btc": "XBTUSD", "eth": "ETHUSD", "xrp": "XRPUSD", "sol": "SOLUSD"}
BINANCE_SYMS = {"btc": "BTCUSDT", "eth": "ETHUSDT", "xrp": "XRPUSDT", "sol": "SOLUSDT"}
BINANCE_DESDE = {"btc": (2020, 1), "eth": (2020, 1), "xrp": (2020, 1), "sol": (2020, 9)}  # el archivo empieza en 01/2020
DERIBIT = ("https://www.deribit.com/api/v2/public/get_funding_rate_history"
           "?instrument_name={sym}&start_timestamp={a}&end_timestamp={b}")
DERIBIT_SYMS = {"btc": "BTC-PERPETUAL", "eth": "ETH-PERPETUAL"}
# Volatilidad implícita de las opciones de Deribit (índice DVOL a 30 días, como el VIX de las cripto; BTC y ETH desde
# 03/2021), velas diarias: dvol_<activo>.csv (date,close). Añadido el 26/12/2026 para probar si los picos de miedo en
# las opciones avisan de suelos/rebotes (lo que faltó en el rebote del 19-25/12).
DVOL = ("https://www.deribit.com/api/v2/public/get_volatility_index_data"
        "?currency={cur}&start_timestamp={a}&end_timestamp={b}&resolution=1D")
DVOL_DESDE = dt.date(2021, 3, 1)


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


FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
FRED_API = ("https://api.stlouisfed.org/fred/series/observations?series_id={sid}&api_key={key}&file_type=json"
            "&observation_start={desde}")
FRED_SERIES = ["NASDAQCOM", "SP500", "VIXCLS", "DTWEXBGS", "DGS10"]


def parse_fred(text):
    out = {}
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 2 or not row[0][:1].isdigit():
            continue
        try:
            out[row[0]] = str(float(row[1]))
        except ValueError:  # "." = día sin dato (festivo)
            continue
    return out


UA_NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/120.0 Safari/537.36", "Accept": "text/csv,*/*"}


def _raw_nav(url, timeout=45, intentos=2):
    """Como _raw pero con cabecera de navegador y reintento (FRED se quedaba colgado desde GitHub el 09/12/2026)."""
    err = None
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers=UA_NAVEGADOR)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 + 3 * i)
    raise err


def update_fred(folder, sid, log=print):
    path = os.path.join(folder, f"fred_{sid.lower()}.csv")
    rows = _load(path)
    desde = (max(rows)[:4] + "-01-01") if rows else "2015-01-01"
    key = os.environ.get("FRED_API_KEY", "").strip()
    if key:  # API oficial con clave gratuita (la página de gráficos no responde desde GitHub, 09/12/2026)
        got = json.loads(_raw_nav(FRED_API.format(sid=sid, key=key, desde=desde), timeout=30))
        rows.update({o["date"]: str(float(o["value"])) for o in got.get("observations", []) if o.get("value") not in (".", None, "")})
    else:
        rows.update(parse_fred(_raw_nav(FRED.format(sid=sid) + f"&cosd={desde}", timeout=20, intentos=1).decode()))
    _save(path, rows, ["date", "value"])
    log(f"FRED {sid}: {len(rows)} días ({min(rows)} -> {max(rows)})")
    return rows


# Yahoo Finance (gráfico diario, sin clave): misma información que FRED desde otra fuente, por si FRED falla
# (09/12/2026: FRED se quedó sin responder desde GitHub). Además el oro (futuro GC=F) con historia desde 2000,
# más larga que PAXG. Fichero yahoo_<nombre>.csv (date,close).
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={a}&period2={b}&interval=1d"
YAHOO_SYMS = {"nasdaq": "^IXIC", "sp500": "^GSPC", "vix": "^VIX", "dolar": "DX-Y.NYB", "bono10": "^TNX", "oro": "GC=F"}


def parse_yahoo(payload):
    out = {}
    res = ((payload.get("chart") or {}).get("result") or [None])[0] or {}
    ts = res.get("timestamp") or []
    q = ((res.get("indicators") or {}).get("quote") or [{}])[0]
    cl = q.get("close") or []
    for t, c in zip(ts, cl):
        if c is None:
            continue
        out[dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d")] = repr(round(float(c), 6))
    return out


def update_yahoo(folder, name, today, log=print):
    from urllib.parse import quote
    path = os.path.join(folder, f"yahoo_{name}.csv")
    rows = _load(path)
    a = int(dt.datetime(2015, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    if rows:
        a = int(dt.datetime.fromisoformat(max(rows)).replace(tzinfo=dt.timezone.utc).timestamp()) - 20 * 86400
    b = int(dt.datetime.combine(today, dt.time(), dt.timezone.utc).timestamp()) + 86400
    url = YAHOO.format(sym=quote(YAHOO_SYMS[name]), a=a, b=b)
    got = parse_yahoo(json.loads(_raw_nav(url, timeout=30, intentos=1)))
    if not got:
        raise RuntimeError(f"Yahoo sin datos para {YAHOO_SYMS[name]}")
    rows.update(got)
    _save(path, rows, ["date", "close"])
    log(f"Yahoo {name}: {len(rows)} días ({min(rows)} -> {max(rows)})")
    return rows


# Otras fuentes sin clave (09/12/2026: desde GitHub FRED no responde y Yahoo da 429):
# - Stooq (CSV diario): Nasdaq, S&P 500, dólar (DXY), bono 10 años EE. UU., oro -> stooq_<nombre>.csv (date,close)
# - CBOE: historia oficial del VIX -> cboe_vix.csv (date,close)
STOOQ = "https://stooq.com/q/d/l/?s={sym}&i=d"
STOOQ_SYMS = {"nasdaq": "^ndq", "sp500": "^spx", "dolar": "dx.f", "bono10": "10usy.b", "oro": "xauusd"}
CBOE_VIX = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"


def parse_csv_close(text, col_fecha=0, col_close=None):
    out = {}
    rd = list(csv.reader(io.StringIO(text)))
    if not rd:
        return out
    head = [h.strip().lower() for h in rd[0]]
    ci = col_close if col_close is not None else (head.index("close") if "close" in head else len(head) - 1)
    for row in rd[1:]:
        if len(row) <= ci:
            continue
        f = row[col_fecha].strip()
        try:
            if "/" in f:  # CBOE: MM/DD/AAAA
                m, d, y = f.split("/")
                f = f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
            dt.date.fromisoformat(f)
            out[f] = repr(float(row[ci]))
        except ValueError:
            continue
    return out


def update_stooq(folder, name, log=print):
    path = os.path.join(folder, f"stooq_{name}.csv")
    rows = _load(path)
    got = parse_csv_close(_raw_nav(STOOQ.format(sym=STOOQ_SYMS[name]), timeout=30, intentos=1).decode(errors="replace"))
    got = {k: v for k, v in got.items() if k >= "2015-01-01"}
    if not got:
        raise RuntimeError(f"Stooq sin datos para {STOOQ_SYMS[name]}")
    rows.update(got)
    _save(path, rows, ["date", "close"])
    log(f"Stooq {name}: {len(rows)} días ({min(rows)} -> {max(rows)})")
    return rows


def update_cboe_vix(folder, log=print):
    path = os.path.join(folder, "cboe_vix.csv")
    rows = _load(path)
    got = parse_csv_close(_raw_nav(CBOE_VIX, timeout=30, intentos=1).decode(errors="replace"))
    if not got:
        raise RuntimeError("CBOE sin datos del VIX")
    rows.update({k: v for k, v in got.items() if k >= "2015-01-01"})
    _save(path, rows, ["date", "close"])
    log(f"CBOE VIX: {len(rows)} días ({min(rows)} -> {max(rows)})")
    return rows


# Bolsa, dólar y bono SIN clave (11/12/2026: la clave de FRED sigue pendiente; Yahoo y Stooq bloquean a GitHub).
# - BCE (Banco Central Europeo, gratis): cambio EUR/USD diario desde 1999 -> macro_eurusd.csv (date,value); el dólar
#   sube cuando EUR/USD baja.
# - Tesoro de EE. UU. (CSV por año, gratis): rentabilidad del bono a 2 y 10 años -> macro_bono2.csv / macro_bono10.csv
# - Nasdaq.com (API pública de la web): índice Nasdaq Composite (COMP) -> macro_nasdaq.csv
# - CBOE: volatilidad del Nasdaq (VXN) -> macro_vxn.csv
ECB_EURUSD = "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?format=csvdata&startPeriod={desde}"
TESORO = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all"
          "?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
NASDAQ_API = ("https://api.nasdaq.com/api/quote/{sym}/historical?assetclass=index&fromdate={a}&todate={b}"
              "&limit=9999")
NASDAQ_SYMS = {"nasdaq": "COMP"}  # SPX no lo da Nasdaq.com (11/12/2026)
CBOE_VXN = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv"


def update_ecb(folder, log=print):
    path = os.path.join(folder, "macro_eurusd.csv")
    rows = _load(path)
    desde = (max(rows)[:4] + "-01-01") if rows else "2015-01-01"
    txt = _raw_nav(ECB_EURUSD.format(desde=desde), timeout=40, intentos=2).decode(errors="replace")
    rd = list(csv.reader(io.StringIO(txt)))
    head = rd[0]
    it, iv = head.index("TIME_PERIOD"), head.index("OBS_VALUE")
    n0 = len(rows)
    for r in rd[1:]:
        try:
            rows[r[it]] = repr(float(r[iv]))
        except (ValueError, IndexError):
            continue
    if len(rows) == n0 and not rows:
        raise RuntimeError("BCE sin datos")
    _save(path, rows, ["date", "value"])
    log(f"BCE EUR/USD: {len(rows)} días ({min(rows)} -> {max(rows)})")
    return rows


def update_tesoro(folder, today, log=print):
    p2, p10 = os.path.join(folder, "macro_bono2.csv"), os.path.join(folder, "macro_bono10.csv")
    r2, r10 = _load(p2), _load(p10)
    y0 = int(max(r10)[:4]) if r10 else 2015
    for y in range(y0, today.year + 1):
        txt = _raw_nav(TESORO.format(y=y), timeout=40, intentos=2).decode(errors="replace")
        rd = list(csv.reader(io.StringIO(txt)))
        if not rd:
            continue
        head = [h.strip() for h in rd[0]]
        i2, i10 = head.index("2 Yr"), head.index("10 Yr")
        for r in rd[1:]:
            try:
                m, d, yy = r[0].split("/")
                f = f"{int(yy):04d}-{int(m):02d}-{int(d):02d}"
                if r[i2]:
                    r2[f] = repr(float(r[i2]))
                if r[i10]:
                    r10[f] = repr(float(r[i10]))
            except (ValueError, IndexError):
                continue
        time.sleep(1)
    if not r10:
        raise RuntimeError("Tesoro sin datos")
    _save(p2, r2, ["date", "value"])
    _save(p10, r10, ["date", "value"])
    log(f"Tesoro bono 10 años: {len(r10)} días ({min(r10)} -> {max(r10)})")
    return r10


def update_nasdaq_api(folder, name, today, log=print):
    path = os.path.join(folder, f"macro_{name}.csv")
    rows = _load(path)
    a = (dt.date.fromisoformat(max(rows)) - dt.timedelta(days=20)) if rows else dt.date(2015, 1, 1)
    url = NASDAQ_API.format(sym=NASDAQ_SYMS[name], a=a.isoformat(), b=today.isoformat())
    hdr = dict(UA_NAVEGADOR, Accept="application/json, text/plain, */*", Origin="https://www.nasdaq.com",
               Referer="https://www.nasdaq.com/")
    req = urllib.request.Request(url, headers=hdr)
    with urllib.request.urlopen(req, timeout=40) as r:
        payload = json.loads(r.read())
    filas = (((payload.get("data") or {}).get("tradesTable") or {}).get("rows") or [])
    n = 0
    for f in filas:
        try:
            m, d, y = f["date"].split("/")
            rows[f"{int(y):04d}-{int(m):02d}-{int(d):02d}"] = repr(float(str(f["close"]).replace(",", "")))
            n += 1
        except (KeyError, ValueError):
            continue
    if not n:
        raise RuntimeError(f"Nasdaq.com sin datos para {NASDAQ_SYMS[name]}")
    _save(path, rows, ["date", "close"])
    log(f"Nasdaq.com {name}: {len(rows)} días ({min(rows)} -> {max(rows)})")
    return rows


def update_cboe_vxn(folder, log=print):
    path = os.path.join(folder, "macro_vxn.csv")
    rows = _load(path)
    got = parse_csv_close(_raw_nav(CBOE_VXN, timeout=30, intentos=1).decode(errors="replace"))
    if not got:
        raise RuntimeError("CBOE sin datos del VXN")
    rows.update({k: v for k, v in got.items() if k >= "2015-01-01"})
    _save(path, rows, ["date", "close"])
    log(f"CBOE VXN: {len(rows)} días ({min(rows)} -> {max(rows)})")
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


PAXG_ZIP = "https://data.binance.vision/data/spot/monthly/klines/PAXGUSDT/1d/PAXGUSDT-1d-{ym}.zip"


def parse_klines_zip(blob):
    """Velas diarias de Binance spot: fecha -> cierre (marca de tiempo en ms o, desde 2025, en µs)."""
    out = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            for row in csv.reader(io.StringIO(z.read(name).decode())):
                if len(row) < 5 or not row[0].strip().isdigit():
                    continue
                t = int(row[0])
                t = t / 1e6 if t > 1e14 else t / 1e3
                out[dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()] = repr(float(row[4]))
    return out


def update_paxg(folder, deadline, today, log=print):
    path = os.path.join(folder, "paxg_1d.csv")
    rows = _load(path)
    have = {k[:7] for k in rows}
    y, m, n, fallos = 2019, 9, 0, 0
    lim = today - dt.timedelta(days=40)
    while (y, m) < (today.year, today.month) and time.time() < deadline:
        ym = f"{y}-{m:02d}"
        if ym not in have or (y, m) >= (lim.year, lim.month):
            try:
                got = parse_klines_zip(_raw(PAXG_ZIP.format(ym=ym)))
                rows.update(got)
                n += len(got)
            except Exception:  # noqa: BLE001  (mes sin fichero: aún no cotizaba)
                fallos += 1
                if fallos >= 15 and not rows:
                    raise RuntimeError("data.binance.vision no tiene PAXGUSDT")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    if rows:
        _save(path, rows, ["date", "close"])
        log(f"Oro (PAXG): +{n} días ({min(rows)} -> {max(rows)})")
    return rows


def parse_deribit(payload):
    out = {}
    for it in payload.get("result") or []:
        if it.get("interest_1h") is None:
            continue
        ts = dt.datetime.fromtimestamp(int(it["timestamp"]) / 1000, dt.timezone.utc)
        out[ts.strftime("%Y-%m-%dT%H:%M")] = repr(float(it["interest_1h"]))
    return out


def update_deribit(folder, asset, deadline, today, log=print, since=dt.date(2018, 8, 1)):
    sym = DERIBIT_SYMS[asset]
    path = os.path.join(folder, f"funding_deribit_{asset}.csv")
    rows = _load(path)
    # se vuelve a pedir el último tramo (los últimos días pueden estar incompletos)
    start = (dt.date.fromisoformat(max(rows)[:10]) - dt.timedelta(days=2)) if rows else since
    end = today + dt.timedelta(days=1)
    n = 0
    vacios = 0
    step = dt.timedelta(days=20)  # 480 horas por petición
    while start < end and time.time() < deadline:
        b = min(start + step, end)
        a_ms = int(dt.datetime.combine(start, dt.time(), dt.timezone.utc).timestamp() * 1000)
        b_ms = int(dt.datetime.combine(b, dt.time(), dt.timezone.utc).timestamp() * 1000)
        got = parse_deribit(json.loads(_raw(DERIBIT.format(sym=sym, a=a_ms, b=b_ms)).decode()))
        if got:
            rows.update(got)
            n += len(got)
            vacios = 0
        else:
            vacios += 1
            if vacios >= 40 and not rows:
                raise RuntimeError(f"Deribit sin datos para {sym}")
        start = b
        time.sleep(0.2)
    if rows:
        _save(path, rows, ["ts", "rate"])
        log(f"Financiación Deribit {sym}: +{n} ({min(rows)} -> {max(rows)})")
    return rows


def parse_dvol(payload):
    """Respuesta de get_volatility_index_data -> ({AAAA-MM-DD: cierre}, continuation)."""
    res = payload.get("result") or {}
    out = {}
    for it in res.get("data") or []:
        if len(it) < 5 or it[4] is None:
            continue
        day = dt.datetime.fromtimestamp(int(it[0]) / 1000, dt.timezone.utc).date().isoformat()
        out[day] = repr(float(it[4]))
    return out, res.get("continuation")


def update_dvol(folder, asset, deadline, today, log=print):
    path = os.path.join(folder, f"dvol_{asset}.csv")
    rows = _load(path)
    start = (dt.date.fromisoformat(max(rows)) - dt.timedelta(days=3)) if rows else DVOL_DESDE
    end = today + dt.timedelta(days=1)
    n = 0
    step = dt.timedelta(days=300)  # una vela por día: muy por debajo del máximo por petición
    while start < end and time.time() < deadline:
        b = min(start + step, end)
        a_ms = int(dt.datetime.combine(start, dt.time(), dt.timezone.utc).timestamp() * 1000)
        b_ms = int(dt.datetime.combine(b, dt.time(), dt.timezone.utc).timestamp() * 1000)
        for _ in range(20):  # si Deribit corta la respuesta, "continuation" dice hasta dónde seguir
            got, cont = parse_dvol(json.loads(_raw(DVOL.format(cur=asset.upper(), a=a_ms, b=b_ms)).decode()))
            rows.update(got)
            n += len(got)
            if not cont or not got or int(cont) <= a_ms or int(cont) >= b_ms:
                break
            b_ms = int(cont)
            time.sleep(0.2)
        start = b
        time.sleep(0.2)
    if not rows:
        raise RuntimeError(f"Deribit DVOL sin datos para {asset}")
    _save(path, rows, ["date", "close"])
    log(f"Volatilidad implícita DVOL {asset.upper()}: +{n} ({min(rows)} -> {max(rows)})")
    return rows


# Prima de Coinbase (27/12/2026): precio horario de BTC/ETH en Coinbase (USD) y en Binance (USDT). La diferencia
# (Coinbase / Binance - 1) mide si compran más los inversores de EE. UU. (CryptoQuant la usa como señal de suelos).
# cb_<a>_1h.csv y bn_<a>_1h.csv (ts,close), ts = AAAA-MM-DDTHH:00 UTC (apertura de la vela). Desde 2018.
CB_CANDLES = "https://api.exchange.coinbase.com/products/{sym}/candles?granularity=3600&start={a}&end={b}"
CB_SYMS = {"btc": "BTC-USD", "eth": "ETH-USD"}
BN_1H_ZIP = "https://data.binance.vision/data/spot/monthly/klines/{sym}/1h/{sym}-1h-{ym}.zip"
BN_1H_DAY_ZIP = "https://data.binance.vision/data/spot/daily/klines/{sym}/1h/{sym}-1h-{d}.zip"
BN_SYMS = {"btc": "BTCUSDT", "eth": "ETHUSDT"}
PRIMA_DESDE = dt.date(2018, 1, 1)


def parse_cb(payload):
    out = {}
    for it in payload or []:
        if len(it) < 5:
            continue
        ts = dt.datetime.fromtimestamp(int(it[0]), dt.timezone.utc)
        out[ts.strftime("%Y-%m-%dT%H:%M")] = repr(float(it[4]))
    return out


def update_coinbase(folder, asset, deadline, today, log=print):
    path = os.path.join(folder, f"cb_{asset}_1h.csv")
    rows = _load(path)
    start = (dt.datetime.fromisoformat(max(rows)) - dt.timedelta(hours=6)) if rows else \
        dt.datetime.combine(PRIMA_DESDE, dt.time())
    end = dt.datetime.combine(today + dt.timedelta(days=1), dt.time())
    n, vacios = 0, 0
    step = dt.timedelta(hours=300)  # máximo de Coinbase por petición
    while start < end and time.time() < deadline:
        b = min(start + step, end)
        url = CB_CANDLES.format(sym=CB_SYMS[asset], a=start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                b=b.strftime("%Y-%m-%dT%H:%M:%SZ"))
        got = {}
        for intento in range(3):
            try:
                got = parse_cb(json.loads(_raw(url).decode()))
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or intento == 2:
                    raise
                time.sleep(2)
        if got:
            rows.update(got)
            n += len(got)
        else:
            vacios += 1
            if vacios >= 30 and not rows:
                raise RuntimeError(f"Coinbase sin datos para {CB_SYMS[asset]}")
        start = b
        time.sleep(0.15)
    if rows:
        _save(path, rows, ["ts", "close"])
        log(f"Coinbase {CB_SYMS[asset]} 1h: +{n} ({min(rows)} -> {max(rows)})")
    return rows


# Posiciones con margen de Bitfinex (28/12/2026): tamaño total de los largos y de los cortos abiertos con margen
# (pos.size, en BTC/ETH), dato de POSICIONAMIENTO con historial gratis (el único: interés abierto y liquidaciones no lo
# son). API pública, solo resolución de 1 minuto (10.000 por petición ≈ 7 días): se guarda el valor de cada hora en
# bfx_<activo>_<long|short>_1h.csv (ts,size), incremental. Bitfinex da 429 tras ~20 peticiones seguidas por serie, así
# que el historial (≈ 420 peticiones por serie) se completa con el flujo datos-externos de cada hora.
BFX = ("https://api-pub.bitfinex.com/v2/stats1/pos.size:1m:{sym}:{lado}/hist"
       "?sort=1&limit=10000&start={a}")
BFX_SYMS = {"btc": "tBTCUSD", "eth": "tETHUSD"}
BFX_DESDE = dt.date(2018, 1, 1)


def parse_bfx(payload):
    out = {}
    for it in payload or []:
        if len(it) < 2 or it[1] is None:
            continue
        ts = dt.datetime.fromtimestamp(int(it[0]) / 1000, dt.timezone.utc)
        k = ts.strftime("%Y-%m-%dT%H:00")
        if k not in out:  # primer minuto de cada hora
            out[k] = repr(float(it[1]))
    return out


def update_bitfinex(folder, asset, lado, deadline, today, log=print):
    path = os.path.join(folder, f"bfx_{asset}_{lado}_1h.csv")
    rows = _load(path)
    start = (dt.datetime.fromisoformat(max(rows)) + dt.timedelta(hours=1)) if rows else \
        dt.datetime.combine(BFX_DESDE, dt.time())
    start = start.replace(tzinfo=dt.timezone.utc)
    end = dt.datetime.combine(today + dt.timedelta(days=1), dt.time(), dt.timezone.utc)
    n, pet = 0, 0
    while start < end and time.time() < deadline:
        url = BFX.format(sym=BFX_SYMS[asset], lado=lado, a=int(start.timestamp() * 1000))
        payload, err = None, None
        for intento in range(6):  # Bitfinex corta tras ~20 peticiones seguidas: esperar 65 s y seguir (28/12 15:05)
            try:
                payload = json.loads(_raw(url).decode())
                err = None
                break
            except urllib.error.HTTPError as e:
                err = e
                espera = min(65 * (intento + 1), 180)  # 28/12: el bloqueo dura más de 65 s (14:04 UTC: 2 intentos, nada)
                if e.code not in (429, 500, 502, 503) or time.time() + espera + 5 > deadline:
                    break
                time.sleep(espera)
        if err is not None:
            if rows:
                _save(path, rows, ["ts", "size"])
            raise RuntimeError(f"Bitfinex {lado}: {err} tras {pet} peticiones correctas (+{n} horas)")
        pet += 1
        if not payload:
            start += dt.timedelta(days=7)
            continue
        got = parse_bfx(payload)
        for k, v in got.items():
            rows.setdefault(k, v)
        n += len(got)
        last = dt.datetime.fromtimestamp(int(payload[-1][0]) / 1000, dt.timezone.utc)
        start = max(last + dt.timedelta(minutes=1), start + dt.timedelta(hours=1))
        if pet % 50 == 0 and rows:
            _save(path, rows, ["ts", "size"])
        time.sleep(4)  # 28/12 15:05: más despacio (con 2,5 s bloquea tras ~20)
    if rows:
        _save(path, rows, ["ts", "size"])
        log(f"Bitfinex {BFX_SYMS[asset]} {lado}: +{n} horas ({min(rows)} -> {max(rows)}, {pet} peticiones)")
    return rows


def parse_klines_1h_zip(blob):
    out = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            for row in csv.reader(io.StringIO(z.read(name).decode())):
                if len(row) < 5 or not row[0].strip().isdigit():
                    continue
                t = int(row[0])
                t = t / 1e6 if t > 1e14 else t / 1e3
                out[dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")] = repr(float(row[4]))
    return out


def update_binance_1h(folder, asset, deadline, today, log=print):
    sym = BN_SYMS[asset]
    path = os.path.join(folder, f"bn_{asset}_1h.csv")
    rows = _load(path)
    have = {}
    for k in rows:
        have[k[:7]] = have.get(k[:7], 0) + 1
    y, m, n = PRIMA_DESDE.year, PRIMA_DESDE.month, 0
    while (y, m) < (today.year, today.month) and time.time() < deadline:
        ym = f"{y}-{m:02d}"
        if have.get(ym, 0) < 600:  # mes incompleto o sin bajar
            try:
                got = parse_klines_1h_zip(_raw(BN_1H_ZIP.format(sym=sym, ym=ym), timeout=60))
                rows.update(got)
                n += len(got)
            except Exception:  # noqa: BLE001  (el mes recién cerrado puede tardar en publicarse)
                pass
        m += 1
        if m == 13:
            y, m = y + 1, 1
    d = dt.date(today.year, today.month, 1)  # mes en curso: ficheros diarios
    while d < today and time.time() < deadline:
        if not any(k.startswith(d.isoformat()) for k in rows):
            try:
                got = parse_klines_1h_zip(_raw(BN_1H_DAY_ZIP.format(sym=sym, d=d.isoformat())))
                rows.update(got)
                n += len(got)
            except Exception:  # noqa: BLE001
                pass
        d += dt.timedelta(days=1)
    if not rows:
        raise RuntimeError(f"data.binance.vision sin {sym} 1h")
    _save(path, rows, ["ts", "close"])
    log(f"Binance {sym} 1h: +{n} ({min(rows)} -> {max(rows)})")
    return rows


# 30/12/2026 (laboratorio): velas de 1 h COMPLETAS (apertura, máximo, mínimo, cierre, volumen) de otras cripto
# líquidas que Bitvavo también tiene en EUR, desde data.binance.vision (par USDT; solo como DATO de prueba): ¿la regla
# de ruptura con volumen, elegida con BTC/ETH/XRP/SOL, gana también en mercados que nunca se usaron para elegirla?
# Solo se descargan si se pide (flujo datos-externos con solo=otras): no alargan la ejecución diaria.
OTRAS_SYMS = {"ada": "ADAUSDT", "ltc": "LTCUSDT", "link": "LINKUSDT", "doge": "DOGEUSDT", "trx": "TRXUSDT",
              "xlm": "XLMUSDT", "etc": "ETCUSDT", "dot": "DOTUSDT", "avax": "AVAXUSDT", "atom": "ATOMUSDT"}


def parse_klines_ohlcv_zip(blob):
    out = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            for row in csv.reader(io.StringIO(z.read(name).decode())):
                if len(row) < 6 or not row[0].strip().isdigit():
                    continue
                t = int(row[0])
                t = t / 1e6 if t > 1e14 else t / 1e3
                k = dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
                out[k] = ",".join(repr(float(x)) for x in row[1:6])
    return out


def update_otras_1h(folder, asset, deadline, today, log=print):
    sym = OTRAS_SYMS[asset]
    path = os.path.join(folder, f"otras_{asset}_1h.csv")
    rows = {}
    if os.path.exists(path):
        with open(path) as f:
            next(f, None)
            for line in f:
                k, _, v = line.strip().partition(",")
                if k and v:
                    rows[k] = v
    have = {}
    for k in rows:
        have[k[:7]] = have.get(k[:7], 0) + 1
    y, m, n = PRIMA_DESDE.year, PRIMA_DESDE.month, 0
    while (y, m) < (today.year, today.month) and time.time() < deadline:
        ym = f"{y}-{m:02d}"
        if have.get(ym, 0) < 600 :
            try:
                got = parse_klines_ohlcv_zip(_raw(BN_1H_ZIP.format(sym=sym, ym=ym), timeout=60))
                rows.update(got)
                n += len(got)
            except Exception:  # noqa: BLE001  (antes de que el par existiera no hay fichero)
                pass
        m += 1
        if m == 13:
            y, m = y + 1, 1
    if not rows:
        raise RuntimeError(f"data.binance.vision sin {sym} 1h")
    with open(path, "w") as f:
        f.write("ts,open,high,low,close,volume\n")
        for k in sorted(rows):
            f.write(f"{k},{rows[k]}\n")
    log(f"Binance {sym} 1h OHLCV: +{n} ({min(rows)} -> {max(rows)})")
    return rows


# Noticias: GDELT DOC 2.0 (timelinetone = tono medio; timelinevolraw = número de artículos). GDELT pide no más de
# una petición cada 5 s. Se baja por trozos de 6 meses (para que la resolución sea diaria) y solo lo que falta.
GDELT = ("https://api.gdeltproject.org/api/v2/doc/doc?query={q}&mode={mode}&format=csv"
         "&startdatetime={a}000000&enddatetime={b}235959")
GDELT_TEMAS = {"bitcoin": "bitcoin", "cripto": "(cryptocurrency OR crypto)", "ethereum": "ethereum",
               "xrp": "(xrp OR ripple)", "solana": "solana"}
GDELT_DIAS = 366  # trozos de un año (si GDELT devolviera menos resolución que diaria, se parte en trozos de 6 meses)
GDELT_MODOS = {"tono": "timelinetone", "vol": "timelinevolraw"}
GDELT_TONO_MARGEN = 7  # días de retraso que se toleran en el tono antes de volver a pedirlo


def parse_gdelt(text, modo):
    """CSV de GDELT -> {AAAA-MM-DD: valor diario}. Tono: media del día; volumen: suma del día."""
    acc = {}
    for row in csv.reader(io.StringIO(text.lstrip("\ufeff"))):
        if len(row) < 3:
            continue
        d = row[0].strip().replace("/", "-")
        if len(d) >= 8 and d[:8].isdigit():
            d = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
        d = d[:10]
        if len(d) != 10 or not d[:4].isdigit():
            continue
        if "total" in row[1].lower():  # volraw trae también "Total Monitored Articles" (todas las noticias del día)
            continue
        try:
            v = float(row[2])
        except ValueError:
            continue
        a = acc.setdefault(d, [0.0, 0])
        a[0] += v
        a[1] += 1
    if modo == "tono":
        return {d: f"{s / n:.4f}" for d, (s, n) in acc.items() if n}
    return {d: f"{s:.0f}" for d, (s, n) in acc.items()}


_GDELT_429 = [0]  # si GDELT sigue diciendo 429 tras los reintentos 4 veces, se deja para la próxima ejecución
GDELT_ESPERAS = (0, 30, 60, 120, 240, 300, 300)  # 11/12/2026: con 30/60/120 s solo salía ~1 trozo por ejecución


def update_gdelt(folder, tema, modo, deadline, today, log=print):
    if _GDELT_429[0] >= 4:
        raise RuntimeError("GDELT 429: se deja para la próxima ejecución")
    path = os.path.join(folder, f"gdelt_{modo}_{tema}.csv")
    rows = _load(path)
    if modo == "tono" and rows and dt.date.fromisoformat(max(rows)) >= today - dt.timedelta(days=GDELT_TONO_MARGEN):
        return rows  # 20/12/2026: el tono ya está completo (y sin uso); no gastar los reintentos del 429 en él
    ini = (dt.date.fromisoformat(max(rows)) - dt.timedelta(days=3)) if rows else dt.date(2017, 1, 1)
    q = urllib.parse.quote(GDELT_TEMAS[tema])
    n0 = len(rows)
    dias = GDELT_DIAS
    while ini < today and time.time() < deadline:
        fin = min(today - dt.timedelta(days=1), ini + dt.timedelta(days=dias - 1))
        url = GDELT.format(q=q, mode=GDELT_MODOS[modo], a=ini.strftime("%Y%m%d"), b=fin.strftime("%Y%m%d"))
        txt = None
        for espera in GDELT_ESPERAS:  # GDELT da 429 desde GitHub si se pregunta seguido (09/12/2026)
            if espera:
                if time.time() + espera > deadline:
                    break
                time.sleep(espera)
            try:
                txt = _raw_nav(url, timeout=60, intentos=1).decode("utf-8", "replace")
                break
            except urllib.error.HTTPError as e:
                if e.code != 429:
                    raise
        if txt is None:
            _GDELT_429[0] += 1
            raise RuntimeError("GDELT 429 (demasiadas peticiones)")
        got = parse_gdelt(txt, modo)
        if got and len(got) < 0.8 * ((fin - ini).days + 1) and dias > 60:
            dias = dias // 2  # resolución más gruesa que diaria: trozos más cortos
            time.sleep(6)
            continue
        if not got and "<" in txt[:200]:
            raise RuntimeError(txt[:120].replace("\n", " "))
        rows.update(got)
        _save(path, rows, ["date", "value"])
        ini = fin + dt.timedelta(days=1)
        time.sleep(5.5)
    if rows:
        log(f"GDELT {modo} {tema}: {len(rows)} días (+{len(rows) - n0}; {min(rows)} -> {max(rows)})")
    return rows


# Datos de la cadena (10/12/2026): Coin Metrics Community (gratis, sin clave; 10 peticiones cada 6 s) y DefiLlama.
CM = ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets={a}&metrics={m}&frequency=1d"
      "&start_time={ini}&page_size=10000")
# Solo las métricas que la versión gratuita da (comprobado el 10/12/2026; SOL no tiene ninguna, el resto da 403/400).
_CM_BASE = ("AdrActCnt", "TxCnt", "CapMVRVCur", "CapMrktCurUSD")
_CM_EXCH = ("FlowInExNtv", "FlowOutExNtv", "SplyExNtv")
CM_METRICAS = {"btc": _CM_BASE + _CM_EXCH + ("HashRate",), "eth": _CM_BASE + _CM_EXCH, "xrp": _CM_BASE}
# 20/12/2026: liquidaciones de futuros e interés abierto (liquidations_reported_future_buy/sell_usd_1d,
# open_interest_reported_future_usd) dan 403 en la versión gratuita para BTC, ETH, SOL y XRP: no se piden.
LLAMA_STABLES = "https://stablecoins.llama.fi/stablecoincharts/all"


def parse_cm(payload, metrica):
    out = {}
    for r in payload.get("data", []):
        v = r.get(metrica)
        if v not in (None, ""):
            out[r["time"][:10]] = v
    return out


def update_cm(folder, activo, metrica, today, log=print):
    path = os.path.join(folder, f"cm_{activo}_{metrica}.csv")
    rows = _load(path)
    ini = (dt.date.fromisoformat(max(rows)) - dt.timedelta(days=3)) if rows else dt.date(2017, 1, 1)
    if rows and ini >= today - dt.timedelta(days=4):
        return rows
    url = CM.format(a=activo, m=metrica, ini=ini.isoformat())
    n0 = len(rows)
    for _ in range(10):
        try:
            payload = json.loads(_raw(url, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404):  # métrica no disponible en la versión gratuita: se apunta y se sigue
                raise RuntimeError(f"no disponible ({e.code})")
            raise
        rows.update(parse_cm(payload, metrica))
        url = payload.get("next_page_url")
        time.sleep(0.7)
        if not url:
            break
    if rows:
        _save(path, rows, ["date", "value"])
        log(f"Coin Metrics {activo} {metrica}: {len(rows)} días (+{len(rows) - n0}; {min(rows)} -> {max(rows)})")
    return rows


def parse_llama(payload):
    out = {}
    for r in payload:
        try:
            d = dt.datetime.fromtimestamp(int(r["date"]), dt.timezone.utc).date().isoformat()
            v = r.get("totalCirculatingUSD") or r.get("totalCirculating") or {}
            out[d] = f"{sum(float(x) for x in v.values()):.0f}"
        except (KeyError, TypeError, ValueError):
            continue
    return out


def update_llama(folder, log=print):
    path = os.path.join(folder, "llama_stables.csv")
    rows = _load(path)
    got = parse_llama(json.loads(_raw(LLAMA_STABLES, timeout=60)))
    rows.update(got)
    if rows:
        _save(path, rows, ["date", "value"])
        log(f"DefiLlama stablecoins: {len(rows)} días ({min(rows)} -> {max(rows)})")
    return rows


# Atención (11/12/2026): visitas a Wikipedia. Wikimedia pide un User-Agent con contacto.
WIKI = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{p}.wikipedia/all-access/user/"
        "{art}/daily/{a}00/{b}00")
WIKI_ARTS = {"bitcoin": ("Bitcoin",), "ethereum": ("Ethereum",), "cripto": ("Cryptocurrency",),
             "xrp": ("XRP_Ledger", "Ripple_(payment_protocol)"), "solana": ("Solana_(blockchain_platform)",)}
WIKI_UA = {"User-Agent": "academia-agentes/1.0 (https://github.com/abrilcalle/academia-agentes; laboratorio)"}


def parse_wiki(payload):
    out = {}
    for r in payload.get("items", []):
        t = str(r.get("timestamp", ""))
        if len(t) >= 8 and t[:8].isdigit():
            out[f"{t[:4]}-{t[4:6]}-{t[6:8]}"] = int(r.get("views", 0))
    return out


def update_wiki(folder, tema, today, log=print, proyecto="en"):
    """Visitas diarias (suma de los títulos del tema; un artículo renombrado guarda las visitas viejas en el título antiguo)."""
    path = os.path.join(folder, f"wiki_{tema}.csv")
    rows = _load(path)
    if rows and dt.date.fromisoformat(max(rows)) >= today - dt.timedelta(days=2):
        return rows
    tot = {}
    for art in WIKI_ARTS[tema]:
        url = WIKI.format(p=proyecto, art=urllib.parse.quote(art, safe="_()"), a="20150701", b=today.strftime("%Y%m%d"))
        try:
            req = urllib.request.Request(url, headers=WIKI_UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                got = parse_wiki(json.loads(r.read()))
        except urllib.error.HTTPError as e:
            if e.code == 404:  # título sin datos (p. ej. aún no existía)
                continue
            raise
        for d, v in got.items():
            tot[d] = tot.get(d, 0) + v
        time.sleep(1)
    if tot:
        rows = {d: str(v) for d, v in tot.items()}
        _save(path, rows, ["date", "value"])
        log(f"Wikipedia {tema}: {len(rows)} días ({min(rows)} -> {max(rows)})")
    return rows


# 31/12/2026 (laboratorio): POSICIONAMIENTO de los futuros de Binance (USDⓈ-M) desde data.binance.vision «metrics»
# (ficheros diarios, una fila cada 5 min): interés abierto (contratos y USD), ratio largos/cortos de las mejores cuentas
# (por cuentas y por posición), ratio largos/cortos de todas las cuentas y ratio compras/ventas del tomador. Es el único
# dato de posicionamiento con historial gratis (Coin Metrics 403, Binance API 30 días, Bybit bloqueado). Se guarda una
# fila por hora (la de las HH:00). Solo a petición (flujo datos-externos con solo=bnmetrics): no alarga la diaria.
BNM_SYMS = {"btc": "BTCUSDT", "eth": "ETHUSDT", "sol": "SOLUSDT", "xrp": "XRPUSDT"}
BNM_ZIP = "https://data.binance.vision/data/futures/um/daily/metrics/{sym}/{sym}-metrics-{d}.zip"
BNM_DESDE = dt.date(2020, 9, 1)


def _bnm_day(sym, d):
    try:
        blob = _raw(BNM_ZIP.format(sym=sym, d=d.isoformat()), timeout=40)
    except Exception:  # noqa: BLE001  (404 antes de que exista)
        return d, None
    out = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            for row in csv.reader(io.StringIO(z.read(name).decode())):
                if len(row) < 8 or not row[0][:2].isdigit():
                    continue
                t = row[0].strip()
                if t.isdigit():
                    t = dt.datetime.fromtimestamp(int(t) / 1e3, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                if t[14:16] != "00":
                    continue
                out[t[:10] + "T" + t[11:13] + ":00"] = ",".join(x.strip() for x in row[2:8])
    return d, out


def update_bn_metrics(folder, asset, deadline, today, log=print):
    from concurrent.futures import ThreadPoolExecutor
    sym = BNM_SYMS[asset]
    path = os.path.join(folder, f"bnm_{asset}_1h.csv")
    rows = {}
    if os.path.exists(path):
        with open(path) as f:
            next(f, None)
            for line in f:
                k, _, v = line.strip().partition(",")
                if k and v:
                    rows[k] = v
    have = {k[:10] for k in rows}
    dias = []
    d = BNM_DESDE
    while d < today:
        if d.isoformat() not in have:
            dias.append(d)
        d += dt.timedelta(days=1)
    n = 0
    with ThreadPoolExecutor(8) as ex:
        for i in range(0, len(dias), 64):
            if time.time() > deadline:
                break
            for d, got in ex.map(lambda x: _bnm_day(sym, x), dias[i:i + 64]):
                if got:
                    rows.update(got)
                    n += len(got)
    if not rows:
        raise RuntimeError(f"data.binance.vision sin metrics de {sym}")
    with open(path, "w") as f:
        f.write("ts,oi,oi_usd,top_cuentas,top_posicion,todas_cuentas,tomador\n")
        for k in sorted(rows):
            f.write(f"{k},{rows[k]}\n")
    log(f"Binance {sym} metrics: +{n} horas ({min(rows)} -> {max(rows)})")
    return rows


def update_all(root, today=None, budget_s=600, log=print, solo=None):
    """Descarga lo que falte. Nunca lanza excepción: devuelve la lista de fuentes que fallaron.
    solo="gdelt": solo las noticias (el flujo datos-externos lo lanza cada 4 h hasta tener todo el historial)."""
    folder = os.path.join(root, "data", "externo")
    today = today or dt.datetime.now(dt.timezone.utc).date()
    deadline = time.time() + budget_s
    fallos = []
    tareas = [("fng", lambda: update_fng(folder, log))]
    for a in BITMEX_SYMS:
        tareas.append((f"bitmex_{a}", lambda a=a: update_bitmex(folder, a, deadline, log)))
    for a in DERIBIT_SYMS:
        tareas.append((f"deribit_{a}", lambda a=a: update_deribit(folder, a, deadline, today, log)))
    for a in ("btc", "eth"):
        tareas.append((f"dvol_{a}", lambda a=a: update_dvol(folder, a, deadline, today, log)))
    for a in BINANCE_SYMS:
        tareas.append((f"binance_{a}", lambda a=a: update_binance(folder, a, deadline, today, log)))
    tareas.append(("oro_paxg", lambda: update_paxg(folder, deadline, today, log)))
    for a in CB_SYMS:
        tareas.append((f"prima_cb_{a}", lambda a=a: update_coinbase(folder, a, deadline, today, log)))
        tareas.append((f"prima_bn_{a}", lambda a=a: update_binance_1h(folder, a, deadline, today, log)))
    for sid in FRED_SERIES:
        tareas.append((f"fred_{sid}", lambda sid=sid: update_fred(folder, sid, log)))
    tareas.append(("cboe_vix", lambda: update_cboe_vix(folder, log)))
    tareas.append(("macro_eurusd", lambda: update_ecb(folder, log)))
    tareas.append(("macro_tesoro", lambda: update_tesoro(folder, today, log)))
    for name in NASDAQ_SYMS:
        tareas.append((f"macro_{name}", lambda name=name: update_nasdaq_api(folder, name, today, log)))
    tareas.append(("macro_vxn", lambda: update_cboe_vxn(folder, log)))
    tareas.append(("cadena_llama", lambda: update_llama(folder, log)))
    for a, metricas in CM_METRICAS.items():
        for m in metricas:
            tareas.append((f"cadena_cm_{a}_{m}", lambda a=a, m=m: update_cm(folder, a, m, today, log)))
    for tema in WIKI_ARTS:
        tareas.append((f"wiki_{tema}", lambda t=tema: update_wiki(folder, t, today, log)))
    for name in STOOQ_SYMS:
        tareas.append((f"stooq_{name}", lambda name=name: update_stooq(folder, name, log)))
    for name in YAHOO_SYMS:
        tareas.append((f"yahoo_{name}", lambda name=name: update_yahoo(folder, name, today, log)))
    # 28/12/2026 15:05: Bitfinex ANTES que GDELT (GDELT descartado el 20/12 se comía los 30 min y ETH no bajaba nunca),
    # repartiendo el tiempo que queda entre las series pendientes para que avancen las cuatro.
    bfx = [(a, lado) for a in BFX_SYMS for lado in ("long", "short")]
    for i, (a, lado) in enumerate(bfx):
        tareas.append((f"bitfinex_{a}_{lado}",
                       lambda a=a, lado=lado, k=len(bfx) - i: update_bitfinex(
                           folder, a, lado, min(deadline, time.time() + (deadline - time.time()) / k), today, log)))
    for modo in ("vol", "tono"):  # 20/12/2026: primero el número de artículos (historial a medias), luego el tono
        for tema in GDELT_TEMAS:
            tareas.append((f"gdelt_{modo}_{tema}",
                           lambda t=tema, m=modo: update_gdelt(folder, t, m, deadline, today, log)))
    if solo and any(str(x).startswith("otras") for x in (solo if isinstance(solo, tuple) else (solo,))):
        for a in OTRAS_SYMS:  # 30/12/2026: solo a petición (no en la ejecución diaria)
            tareas.append((f"otras_{a}", lambda a=a: update_otras_1h(folder, a, deadline, today, log)))
    if solo and any(str(x).startswith("bnm") for x in (solo if isinstance(solo, tuple) else (solo,))):
        for a in BNM_SYMS:  # 31/12/2026: solo a petición (no en la ejecución diaria)
            tareas.append((f"bnmetrics_{a}", lambda a=a: update_bn_metrics(folder, a, deadline, today, log)))
    if solo:
        tareas = [t for t in tareas if t[0].startswith(solo)]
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
