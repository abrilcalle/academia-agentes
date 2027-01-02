"""Grabador del libro de órdenes de Bitvavo (02/01/2027, laboratorio; paso 3 de la línea del 31/12 en direccion.md).

No hay historial gratis del libro de órdenes, así que se empieza a guardar hoy para poder probarlo dentro de unos meses
(¿predice el desequilibrio entre compras y ventas esperando en el libro el movimiento de las horas siguientes?).
Cada mirada de la vigía (cada hora, scripts/vigia_bucle.py) guarda una fila por mercado en data/libro/libro_AAAA-MM.csv:
  hora UTC, mercado, precio medio, diferencia compra-venta (pb), y para ±0,5 %, ±1 %, ±2 % y ±5 % alrededor del precio:
  euros esperando para comprar, euros esperando para vender y desequilibrio (compras − ventas) / (compras + ventas).
Solo lee la API pública (GET /v2/{market}/book); no necesita claves. Un fallo de un mercado no para a los demás.
"""
import csv
import datetime as dt
import os

import data as datamod

MERCADOS = ["BTC", "ETH", "SOL", "XRP", "ADA", "ATOM", "AVAX", "DOGE", "DOT", "ETC", "LINK", "LTC", "TRX", "XLM"]
BANDAS = (0.005, 0.01, 0.02, 0.05)
URL = "https://api.bitvavo.com/v2/{market}/book?depth=1000"
CAMPOS = ["hora", "mercado", "medio", "spread_pb"] + [f"{k}_{int(b * 1000)}" for b in BANDAS for k in ("compra", "venta", "deseq")]


def resumen(book):
    bids = [(float(p), float(q)) for p, q in book.get("bids", [])]
    asks = [(float(p), float(q)) for p, q in book.get("asks", [])]
    if not bids or not asks:
        return None
    mid = (bids[0][0] + asks[0][0]) / 2
    fila = {"medio": round(mid, 8), "spread_pb": round(1e4 * (asks[0][0] - bids[0][0]) / mid, 2)}
    for b in BANDAS:
        c = sum(p * q for p, q in bids if p >= mid * (1 - b))
        v = sum(p * q for p, q in asks if p <= mid * (1 + b))
        k = int(b * 1000)
        fila[f"compra_{k}"], fila[f"venta_{k}"] = round(c), round(v)
        fila[f"deseq_{k}"] = round((c - v) / (c + v), 4) if c + v > 0 else 0.0
    return fila


def grabar(root, ahora=None, log=print, fetch=None):
    fetch = fetch or (lambda m: datamod._get(URL.format(market=m), tries=2))
    ahora = ahora or dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    carpeta = os.path.join(root, "data", "libro")
    os.makedirs(carpeta, exist_ok=True)
    path = os.path.join(carpeta, f"libro_{ahora:%Y-%m}.csv")
    filas, fallos = [], []
    for b in MERCADOS:
        mk = f"{b}-EUR"
        try:
            r = resumen(fetch(mk))
        except Exception as ex:  # noqa: BLE001
            fallos.append(f"{b} ({str(ex)[:40]})")
            continue
        if r:
            filas.append(dict(r, hora=ahora.strftime("%Y-%m-%d %H:%M"), mercado=mk))
    nuevo = not os.path.exists(path)
    if filas:
        with open(path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=CAMPOS)
            if nuevo:
                w.writeheader()
            w.writerows(filas)
    log(f"Libro de órdenes: {len(filas)} mercados guardados" + (f"; sin datos: {', '.join(fallos)}" if fallos else ""))
    return path if filas else None
