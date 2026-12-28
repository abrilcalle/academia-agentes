# 28/12/2026: ¿las posiciones con margen de Bitfinex (largos y cortos abiertos, BTC y ETH) avisan de la dirección a 1-7 días?
# Mismo método que prima_prev.py (27/12). Entreno 2018-21, validación 2022 y 2023, 24-25 informativo. 2026 no se usa.
import csv, datetime as dt, numpy as np, sys
R = "/home/claude/academia-agentes/data/"
def load_h(p):
    out = {}
    for r in csv.reader(open(p)):
        if r and r[0][:1].isdigit(): out[r[0][:13]] = float(r[1])
    return out
def load_d(p, col=4):
    out = {}
    for r in csv.reader(open(p)):
        if r and r[0][:1].isdigit(): out[dt.date.fromisoformat(r[0][:10])] = float(r[col])
    return out
def prima(a):
    cb, bn = load_h(R + f"externo/cb_{a}_1h.csv"), load_h(R + f"externo/bn_{a}_1h.csv")
    D = {}
    for k in set(cb) & set(bn):
        D.setdefault(dt.date.fromisoformat(k[:10]), []).append(cb[k] / bn[k] - 1)
    return {d: 100 * float(np.median(v)) for d, v in D.items() if len(v) >= 12}
def bfx(a):
    L, S = load_h(R + f"externo/bfx_{a}_long_1h.csv"), load_h(R + f"externo/bfx_{a}_short_1h.csv")
    D = {}
    for k in sorted(set(L) & set(S)):
        D[dt.date.fromisoformat(k[:10])] = (L[k], S[k])  # el último de cada día (hasta las 23 h UTC)
    return D
PR = {a: bfx(a) for a in ("btc", "eth")}
px = {a: load_d(R + f"{a}_eur_1d.csv") for a in ("btc", "eth", "sol", "xrp")}
def serie(a):
    src = PR["eth" if a == "eth" else "btc"]
    d = sorted(x for x in set(px[a]) & set(src) if x <= dt.date(2025, 12, 31))
    return d, np.array([px[a][x] for x in d]), np.array([src[x] for x in d])
def z(x, n=90):
    o = np.full(len(x), np.nan)
    for i in range(n, len(x)):
        w = x[i-n:i]; o[i] = (x[i] - w.mean()) / (w.std() + 1e-9)
    return o
def pct(x, n=365):
    o = np.full(len(x), np.nan)
    for i in range(60, len(x)): w = x[max(0, i-n):i]; o[i] = (w < x[i]).mean()
    return o
def senales(p):
    Lg, Sh = p[:, 0], p[:, 1]; rt = Lg / (Lg + Sh + 1e-9)
    zr = z(rt); pr = pct(rt)
    ch = lambda x: np.r_[np.full(7, np.nan), np.log(x[7:] + 1e-9) - np.log(x[:-7] + 1e-9)]
    cs, cl = pct(ch(Sh)), pct(ch(Lg))
    return {
        "z90 ratio largos>1.5": zr > 1.5, "z90 ratio largos<-1.5": zr < -1.5,
        "p365 ratio largos>0.9": pr > 0.9, "p365 ratio largos<0.1": pr < 0.1,
        "cortos suben 7d (10% alto)": cs > 0.9, "cortos bajan 7d (10% bajo)": cs < 0.1,
        "largos suben 7d (10% alto)": cl > 0.9, "largos bajan 7d (10% bajo)": cl < 0.1,
        "cortos p365>0.9": pct(Sh) > 0.9, "largos p365>0.9": pct(Lg) > 0.9,
    }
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
        y = d[i].year; y = "24-25" if y >= 2024 else ("18-21" if y <= 2021 else str(y)); Y.setdefault(y, []).append(r)
    return Y
YRS = ["18-21", "2022", "2023", "24-25"]
def evalua(shift=0, verbose=False):
    n = 0
    for a in ("btc", "eth", "sol", "xrp"):
        d, c, p = serie(a); S = senales(p)
        for H in (1, 3, 7):
            base = {l: per_year(d, trades(np.ones(len(c), bool), c, H, 0, l)) for l in (1, -1)}
            for nm, sg in S.items():
                sg = np.nan_to_num(sg.astype(float)).astype(bool)
                if shift: sg = np.roll(sg, shift)
                for l in (1, -1):
                    ex = {}
                    for lag in (0, 1):
                        tr = per_year(d, trades(sg, c, H, lag, l))
                        ex[lag] = [(100*(np.mean(tr[y]) - np.mean(base[l].get(y, [0]))) if len(tr.get(y, [])) else np.nan, len(tr.get(y, []))) for y in YRS]
                    ok = all(e == e and e > 0 and k >= 5 for e, k in ex[0][:3]) and all(e == e and e > 0 for e, k in ex[1][:3])
                    n += ok
                    if verbose and (ok or a == "btc" and H == 3):
                        print(f"{a} H{H} {'alza ' if l > 0 else 'corto'} {nm[:32]:32s} " + " ".join(f"{y}:{e:+5.2f}({k})" for y, (e, k) in zip(YRS, ex[0])) + " | +1d: " + " ".join(f"{e:+5.2f}" for e, k in ex[1][:3]) + (" <== pasa" if ok else ""))
    return n
if __name__ == "__main__":
    for a in ("btc", "eth"):
        v = PR[a]; ks = sorted(v)
        print(a, ks[0], ks[-1], len(ks), {y: round(float(np.mean([v[k][0]/(v[k][0]+v[k][1]) for k in ks if k.year == y])), 3) for y in range(2018, 2027)})
    real = evalua(0, True); print("PASAN", real, "de", 4*3*10*2)
    rng = np.random.default_rng(11); r = [evalua(int(rng.integers(120, 900))) for _ in range(40)]
    print("azar media %.1f p90 %.0f max %d P(>=real) %.2f" % (np.mean(r), np.percentile(r, 90), max(r), np.mean(np.array(r) >= real)))
