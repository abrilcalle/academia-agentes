"""Resume por día el historial de noticias de CryptoPanic (github.com/soheilrahsaz/cryptoNewsDataset, CC0, 2017–12/2025).

Laboratorio 17/12/2026 (paso 2 del orden de Abril: noticias). El dataset viene en .rar (no se puede abrir en el
laboratorio); lo abre el flujo de GitHub `cryptopanic-historico.yml` y este script lo reduce a un CSV pequeño:
data/externo/cryptopanic_diario.csv con una fila por día y moneda (BTC, ETH, SOL, XRP y ALL = todas las noticias,
sin repetir) y, por columna numérica del dataset (votos positivos, negativos, importantes...), la suma del día.

Uso: python scripts/cryptopanic_diario.py <csv del dataset> <csv de salida>
"""
import csv
import collections
import sys

csv.field_size_limit(10 ** 9)
MONEDAS = ("BTC", "ETH", "SOL", "XRP")


def main(src, out):
    f = open(src, newline="", encoding="utf-8-sig", errors="replace")
    sample = f.read(200000)
    f.seek(0)
    try:
        dialect = csv.Sniffer().sniff(sample.split("\n", 1)[0] + "\n", delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rd = csv.reader(f, dialect)
    head = [h.strip() for h in next(rd)]
    print("Columnas:", head)
    low = [h.lower() for h in head]
    i_date = next(i for i, h in enumerate(low) if "datetime" in h or h in ("date", "newsdate", "created_at", "published_at"))
    i_id = next((i for i, h in enumerate(low) if h in ("id", "newsid", "news_id")), None)
    i_code = next((i for i, h in enumerate(low) if h in ("code", "currencycode", "currency_code", "symbol", "currencies")), None)
    print("Fecha:", head[i_date], "| id:", head[i_id] if i_id is not None else None, "| moneda:", head[i_code] if i_code is not None else None)
    rows = []
    numeric = None
    for k, r in enumerate(rd):
        if len(r) < len(head):
            continue
        if k < 3:
            print("Ejemplo:", [x[:60] for x in r])
        rows.append(r)
        if numeric is None and k >= 50:
            numeric = []
            for i, h in enumerate(low):
                if i in (i_date, i_id, i_code) or h.endswith("id"):
                    continue
                vals = [x[i].strip() for x in rows[:50] if x[i].strip() not in ("", "NULL", "\\N")]
                if vals and all(v.lstrip("-").isdigit() for v in vals):
                    numeric.append(i)
            print("Columnas numéricas:", [head[i] for i in numeric])
    numeric = numeric or []
    agg = collections.defaultdict(lambda: [0] * (1 + len(numeric)))
    seen = set()
    for r in rows:
        d = r[i_date].strip()[:10]
        if len(d) != 10 or d[4] != "-":
            continue
        v = []
        for i in numeric:
            x = r[i].strip()
            v.append(int(x) if x.lstrip("-").isdigit() else 0)
        keys = []
        codes = {c.strip().upper() for c in r[i_code].split(",")} if i_code is not None else set()  # "ETH,APE"
        keys += [(d, c) for c in MONEDAS if c in codes]
        nid = r[i_id] if i_id is not None else None
        if nid is None or nid not in seen:
            if nid is not None:
                seen.add(nid)
            keys.append((d, "ALL"))
        for key in keys:
            a = agg[key]
            a[0] += 1
            for j, x in enumerate(v):
                a[1 + j] += x
    with open(out, "w", newline="") as g:
        w = csv.writer(g)
        w.writerow(["fecha", "moneda", "n"] + [head[i] for i in numeric])
        for (d, c) in sorted(agg):
            w.writerow([d, c] + agg[(d, c)])
    print("Filas:", len(agg), "días:", len({d for d, _ in agg}), "de", min(agg)[0], "a", max(agg)[0])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
