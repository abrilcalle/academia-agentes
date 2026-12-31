# 31/12/2026 10:05 — Posicionamiento de futuros de Binance (data.binance.vision «metrics»): ¿prevé rebotes o caídas?
# REGLAS FIJADAS ANTES DE VER LOS DATOS (sin ajustar nada): todos los periodos son fuera de muestra.
#  A1 lavado de apalancamiento: precio 7 d < -10 % y OI 7 d < -10 %            -> alza
#  A2 cortos amontonados: ratio largos/cortos de todas las cuentas < pct 10     -> alza
#  A3 venta del tomador: ratio compras/ventas del tomador (media 3 d) < pct 10   -> alza
#  A4 grandes en largo: ratio de posición de las mejores cuentas > pct 90       -> alza (siguen a los grandes)
#  C1 largos amontonados: ratio largos/cortos de todas las cuentas > pct 90    -> corto
#  C2 subida apalancada: precio 7 d > +10 % y OI 7 d > +15 %                   -> corto
#  C3 compra del tomador: media 3 d > pct 90                                   -> corto
#  C4 grandes en corto: ratio de posición de las mejores cuentas < pct 10      -> corto
# Percentiles con ventana móvil hacia atrás (mín. 90 días, máx. 365). Señal al cierre diario (00 UTC), entrada al
# cierre y también 1 día tarde; plazo 3 y 7 días; una operación a la vez por mercado; coste 0,16 % ida y vuelta + interés
# del corto (0,0023 %/h). Comparación con 300 juegos de entradas al azar del mismo periodo y nº (z).
import csv, os, sys, datetime as dt, random
import numpy as np
D = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/academia-agentes/data"
random.seed(1)
PER = [("2020-21", "2020-01-01", "2021-12-31"), ("2022", "2022-01-01", "2022-12-31"), ("2023", "2023-01-01", "2023-12-31"), ("2024-25", "2024-01-01", "2025-12-31")]

def daily_close(a):
    out = {}
    for r in csv.DictReader(open(f"{D}/{a}_eur_1d.csv")):
        out[dt.date.fromisoformat(r["ts"][:10])] = float(r["close"])
    return out

def metrics(a):
    p = f"{D}/externo/bnm_{a}_1h.csv"
    if not os.path.exists(p):
        return None
    out = {}
    for r in csv.DictReader(open(p)):
        if r["ts"][11:13] == "00":
            try:
                out[dt.date.fromisoformat(r["ts"][:10])] = [float(r[k]) if r[k] else np.nan for k in ("oi", "top_posicion", "todas_cuentas", "tomador")]
            except ValueError:
                pass
    return out

def pct_rank(x, i, w=365, mn=90):
    h = x[max(0, i - w):i]
    h = h[~np.isnan(h)]
    if len(h) < mn or np.isnan(x[i]):
        return np.nan
    return (h < x[i]).mean()

res = {}
for a in ("btc", "eth", "sol", "xrp"):
    m = metrics(a)
    if not m:
        print(a, "sin datos"); continue
    px = daily_close(a)
    days = sorted(d for d in m if d in px)
    print(a, "metrics", days[0], "->", days[-1], len(days), "días")
    c = np.array([px[d] for d in days]); X = np.array([m[d] for d in days])
    oi, top, acc, tak = X.T
    tak3 = np.array([np.nanmean(tak[max(0, i - 2):i + 1]) for i in range(len(days))])
    n = len(days)
    sig = {k: np.zeros(n, bool) for k in ("A1", "A2", "A3", "A4", "C1", "C2", "C3", "C4")}
    for i in range(7, n):
        r7 = c[i] / c[i - 7] - 1; o7 = oi[i] / oi[i - 7] - 1 if oi[i - 7] > 0 else np.nan
        pa, pt, pp = pct_rank(acc, i), pct_rank(tak3, i), pct_rank(top, i)
        sig["A1"][i] = r7 < -0.10 and o7 < -0.10
        sig["C2"][i] = r7 > 0.10 and o7 > 0.15
        sig["A2"][i] = pa < 0.10; sig["C1"][i] = pa > 0.90
        sig["A3"][i] = pt < 0.10; sig["C3"][i] = pt > 0.90
        sig["A4"][i] = pp > 0.90; sig["C4"][i] = pp < 0.10
    for k, s in sig.items():
        lado = 1 if k[0] == "A" else -1
        for H in (3, 7):
            for tarde in (0, 1):
                tr = []; i = 0
                while i < n - H - tarde:
                    if s[i]:
                        e = i + tarde; r = lado * (c[e + H] / c[e] - 1) - 0.0016 - (0.0023 / 100 * 24 * H if lado < 0 else 0)
                        tr.append((days[i], r)); i = e + H
                    else:
                        i += 1
                res.setdefault((k, H, tarde), []).extend((a, d, r, i) for d, r in tr)
                # azar
                for nm, d0, d1 in PER:
                    idx = [j for j in range(n - H - tarde) if d0 <= days[j].isoformat() <= d1]
                    kk = sum(1 for d, r in tr if d0 <= d.isoformat() <= d1)
                    if kk and idx:
                        mu = []
                        for _ in range(300):
                            js = random.sample(idx, min(kk, len(idx)))
                            mu.append(np.mean([lado * (c[j + tarde + H] / c[j + tarde] - 1) - 0.0016 - (0.0023 / 100 * 24 * H if lado < 0 else 0) for j in js]))
                        res.setdefault(("azar", k, H, tarde, nm), []).append((kk, np.mean(mu), np.std(mu)))
print("\nregla H tarde | periodo: n ops, media %/op, acierto, z frente al azar")
for k in ("A1", "A2", "A3", "A4", "C1", "C2", "C3", "C4"):
    for H in (3, 7):
        for tarde in (0, 1):
            out = []
            for nm, d0, d1 in PER:
                rs = [r for a, d, r, _ in res.get((k, H, tarde), []) if d0 <= d.isoformat() <= d1]
                az = res.get(("azar", k, H, tarde, nm), [])
                if not rs:
                    out.append(f"{nm}: -"); continue
                # z combinando mercados: media real frente a media/var del azar ponderada
                w = np.array([x[0] for x in az]); mu = (w * np.array([x[1] for x in az])).sum() / w.sum()
                sd = np.sqrt((w ** 2 * np.array([x[2] for x in az]) ** 2).sum()) / w.sum()
                z = (np.mean(rs) - mu) / sd if sd > 0 else 0
                out.append(f"{nm}: {len(rs):3d} {100*np.mean(rs):+.2f}% {100*np.mean(np.array(rs)>0):.0f}% z{z:+.1f}")
            print(f"{k} H{H} t{tarde} | " + " | ".join(out))
