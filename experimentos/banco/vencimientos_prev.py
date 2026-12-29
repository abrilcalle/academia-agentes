"""Vencimientos mensuales de opciones de Deribit (último viernes del mes, 08:00 UTC):
¿hay un movimiento antes o después del vencimiento que se repita fuera del entreno?

Reglas: ventana (antes: lunes 00:00 → viernes 08:00; después: viernes 08:00 → +8/24/48/72/168 h),
modo (alza, corto, seguir el movimiento de los 3 días previos, ir en contra), eventos (todos / trimestrales).
Coste 0,2 % ida y vuelta. Pasa si: media neta > 0 y t > 1 en 2018-21, y media neta > 0 en 2022 y en 2023
(4 cripto juntas). Control: los mismos 80 criterios con los demás viernes a las 08:00 (no vencimiento),
eligiendo al azar 12 viernes por año (300 sorteos) -> cuántas reglas pasan por azar.
2026 no se usa.
"""
import glob, os, sys, random
import numpy as np, pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "data"
COSTE = 0.002
MERC = ["btc", "eth", "sol", "xrp"]


def carga(m):
    fs = sorted(glob.glob(os.path.join(D, f"{m}_eur_1h", "*.csv")))
    df = pd.concat([pd.read_csv(f) for f in fs])
    df["ts"] = pd.to_datetime(df["ts"])
    s = df.drop_duplicates("ts").set_index("ts")["close"].sort_index()
    s = s[(s.index >= "2018-01-01") & (s.index < "2024-01-01")]
    return s.resample("1h").last().ffill()


P = {m: carga(m) for m in MERC}

viernes = pd.date_range("2018-01-05 08:00", "2023-12-29 08:00", freq="7D")
ultimos = set()
for (y, mo), g in pd.Series(viernes, index=viernes).groupby([viernes.year, viernes.month]):
    ultimos.add(g.iloc[-1])
VENC = sorted(ultimos)
TRIM = [t for t in VENC if t.month in (3, 6, 9, 12)]
OTROS = [t for t in viernes if t not in ultimos]

VENT = [("antes", None)] + [("despues", h) for h in (8, 24, 48, 72, 168)]
MODOS = ["alza", "corto", "seguir", "contra"]


def precio(s, t):
    try:
        return s.loc[t]
    except KeyError:
        return np.nan


def rets(eventos):
    """dict (ventana, modo) -> lista de (año, ret neto)"""
    out = {}
    for m in MERC:
        s = P[m]
        for t in eventos:
            p0 = precio(s, t)
            p3 = precio(s, t - pd.Timedelta(hours=72))
            lunes = t.normalize() - pd.Timedelta(days=4)
            pl = precio(s, lunes)
            if any(np.isnan(x) for x in (p0, p3, pl)):
                continue
            for (w, h) in VENT:
                if w == "antes":
                    r = p0 / pl - 1
                    previo = precio(s, lunes - pd.Timedelta(hours=72))
                    dirp = np.sign(pl / previo - 1) if not np.isnan(previo) else 0
                else:
                    p1 = precio(s, t + pd.Timedelta(hours=h))
                    if np.isnan(p1):
                        continue
                    r = p1 / p0 - 1
                    dirp = np.sign(p0 / p3 - 1)
                for md in MODOS:
                    sg = {"alza": 1, "corto": -1, "seguir": dirp, "contra": -dirp}[md]
                    if sg == 0:
                        continue
                    out.setdefault((w, h, md), []).append((t.year, sg * r - COSTE))
    return out


def pasa(lst):
    a = np.array([r for y, r in lst if y <= 2021])
    b = np.array([r for y, r in lst if y == 2022])
    c = np.array([r for y, r in lst if y == 2023])
    if len(a) < 10 or len(b) < 3 or len(c) < 3:
        return False, (np.nan,) * 4
    t = a.mean() / (a.std(ddof=1) / np.sqrt(len(a)) + 1e-12)
    return (a.mean() > 0 and t > 1 and b.mean() > 0 and c.mean() > 0), (a.mean(), t, b.mean(), c.mean())


def cuenta(ev_all, ev_trim):
    n = 0
    det = []
    for nombre, ev in (("todos", ev_all), ("trim", ev_trim)):
        R = rets(ev)
        for k, lst in R.items():
            ok, st = pasa(lst)
            det.append((nombre, k, ok, st, len(lst)))
            n += ok
    return n, det


n_real, det = cuenta(VENC, TRIM)
print("REAL: reglas que pasan", n_real, "de", len(det))
for nombre, k, ok, st, nn in det:
    if ok or (not np.isnan(st[0]) and st[1] > 1.5):
        print(("PASA " if ok else "     "), nombre, k, "n", nn,
              "entreno %+.2f%% t %.1f | 2022 %+.2f%% | 2023 %+.2f%%" % (st[0] * 100, st[1], st[2] * 100, st[3] * 100))

rng = random.Random(7)
otros_y = {}
for t in OTROS:
    otros_y.setdefault(t.year, []).append(t)
null = []
for i in range(int(os.environ.get("NSORT", 300))):
    ev = sorted(sum((rng.sample(v, 12) for v in otros_y.values()), []))
    evt = sorted(sum((rng.sample(v, 4) for v in otros_y.values()), []))
    null.append(cuenta(ev, evt)[0])
null = np.array(null)
print("AZAR (viernes sin vencimiento): media %.2f, p95 %.0f, P(azar >= real) = %.2f"
      % (null.mean(), np.percentile(null, 95), (null >= n_real).mean()))
