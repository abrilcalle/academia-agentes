# 26/12/2026: ¿la volatilidad implícita DVOL de Deribit avisa de la dirección a 3-14 días? Reglas fijas, sin ajuste.
import csv, datetime as dt, numpy as np, sys
R = "/home/claude/academia-agentes/data/"
def load(p, col=4):
    out = {}
    for r in csv.reader(open(p)):
        if not r or not r[0][:1].isdigit(): continue
        out[dt.date.fromisoformat(r[0][:10])] = float(r[col])
    return out
dv = {a: load(R + f"externo/dvol_{a}.csv", 1) for a in ("btc", "eth")}
px = {a: load(R + f"{a}_eur_1d.csv") for a in ("btc", "eth", "sol", "xrp")}
rng = np.random.default_rng(7)
def serie(a, src):
    d = sorted(set(px[a]) & set(dv[src])); d = [x for x in d if x <= dt.date(2025, 12, 31)]
    c = np.array([px[a][x] for x in d]); v = np.array([dv[src][x] for x in d])
    lr = np.diff(np.log(c), prepend=np.nan)
    rv30 = np.array([np.nan if i < 30 else np.std(lr[i-29:i+1]) * np.sqrt(365) * 100 for i in range(len(c))])
    return d, c, v, rv30
def z(x, n=90):
    o = np.full(len(x), np.nan)
    for i in range(n, len(x)):
        w = x[i-n:i]; o[i] = (x[i] - w.mean()) / (w.std() + 1e-9)
    return o
def pct(x, n=180):
    o = np.full(len(x), np.nan)
    for i in range(n, len(x)): o[i] = (x[i-n:i] < x[i]).mean()
    return o
def senales(d, c, v, rv):
    zv = z(v); pv = pct(v); vrp = v - rv; pvrp = pct(vrp); ch5 = np.r_[np.full(5, np.nan), v[5:] / v[:-5] - 1]
    r7 = np.r_[np.full(7, np.nan), c[7:] / c[:-7] - 1]
    S = {
      "pico_z2 (DVOL z90>2)": zv > 2,
      "pico_p90 (DVOL en su 10% alto de 180 d)": pv > 0.9,
      "salto5d (DVOL +20% en 5 d)": ch5 > 0.2,
      "panico (DVOL z>1.5 y precio -10% en 7 d)": (zv > 1.5) & (r7 < -0.10),
      "vrp_alta (DVOL-realizada en su 20% alto)": pvrp > 0.8,
      "vrp_baja (en su 20% bajo)": pvrp < 0.2,
      "calma (DVOL en su 10% bajo)": pv < 0.1,
    }
    return S
def trades(sig, c, H, lag, lado):
    out = []; i = 0; n = len(c)
    while i < n - H - lag - 1:
        if sig[i]:
            e = i + lag; r = c[e + H] / c[e] - 1; r = r if lado > 0 else -r
            out.append((i, r - 0.001)); i = e + H
        else: i += 1
    return out
def per_year(d, tr):
    Y = {}
    for i, r in tr:
        y = d[i].year; y = "24-25" if y >= 2024 else str(y); Y.setdefault(y, []).append(r)
    return Y
YRS = ["2021", "2022", "2023", "24-25"]
print("Entreno 03-12/2021 (corto), validación 2022 y 2023, 24-25 informativo. Media por operación % (n); exceso = frente a operar siempre ese lado con el mismo plazo")
def main():
    for a in ("btc", "eth", "sol", "xrp"):
        src = a if a in dv else "btc"
        d, c, v, rv = serie(a, src)
        S = senales(d, c, v, rv)
        for H in (3, 7, 14):
            base = {lado: per_year(d, trades(np.ones(len(c), bool), c, H, 1, lado)) for lado in (1, -1)}
            for nm, sg in S.items():
                sg = np.nan_to_num(sg.astype(float)).astype(bool)
                for lado in (1, -1):
                    for lag in (1, 2):
                        tr = per_year(d, trades(sg, c, H, lag, lado))
                        if lag == 1: row = []
                        ex = []
                        for y in YRS:
                            t = tr.get(y, []); b = base[lado].get(y, [0])
                            ex.append((100*(np.mean(t)-np.mean(b)) if len(t) else np.nan, len(t)))
                        if lag == 1:
                            ex1 = ex
                        else:
                            ok = all(e == e and e > 0 and k >= 3 for e, k in ex1[:3]) and all(e == e and e > 0 for e, k in ex[1:3])
                            flag = " <== pasa (2021,22,23 y con +1 día en 22/23)" if ok else ""
                            print(f"{a} H{H:2d} {'alza ' if lado>0 else 'corto'} {nm[:44]:44s} " + " ".join(f"{y}:{e:+5.1f}({k})" for y, (e, k) in zip(YRS, ex1)) + " | +1d 22/23: " + " ".join(f"{e:+5.1f}" for e, k in ex[1:3]) + flag)
if __name__ == '__main__': main()
