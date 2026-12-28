# 28/12/2026: valida SIN TOCAR las reglas de Bitfinex preseleccionadas con 2018-21 (bfx_prereg.json) en 2022, 2023 y 2024-25.
# Control: las mismas reglas con la señal desplazada al azar 120-900 días. 2026 no se usa.
import sys, json, numpy as np, datetime as dt
sys.path.insert(0, "/home/claude/academia-agentes/experimentos/banco")
import bfx_prev as B
P = json.load(open("/home/claude/academia-agentes/experimentos/banco/bfx_prereg.json"))["reglas"]
YRS = ["2022", "2023", "24-25"]
cache = {}
def datos(a):
    if a not in cache:
        d, c, p = B.serie(a); cache[a] = (d, c, B.senales(p))
    return cache[a]
def mide(shift=0, verbose=False):
    res = {y: [] for y in YRS}; res1 = {y: [] for y in YRS}; npos = {y: 0 for y in YRS}; nval = {y: 0 for y in YRS}
    for r in P:
        d, c, S = datos(r["activo"]); l = 1 if r["lado"] == "alza" else -1; H = r["H"]
        sg = np.nan_to_num(S[r["regla"]].astype(float)).astype(bool)
        if shift: sg = np.roll(sg, shift)
        base = B.per_year(d, B.trades(np.ones(len(c), bool), c, H, 0, l))
        line = []
        for lag, dst in ((0, res), (1, res1)):
            tr = B.per_year(d, B.trades(sg, c, H, lag, l))
            for y in YRS:
                if len(tr.get(y, [])) >= 3 and y in base:
                    e = 100 * (np.mean(tr[y]) - np.mean(base[y])); dst[y].append(e)
                    if lag == 0: nval[y] += 1; npos[y] += e > 0; line.append(f"{y}:{e:+5.2f}({len(tr[y])})")
        if verbose: print(f"{r['activo']} H{H} {r['lado']:5s} {r['regla']:28s} " + " ".join(line))
    return {y: (np.mean(res[y]) if res[y] else np.nan, np.mean(res1[y]) if res1[y] else np.nan, npos[y], nval[y]) for y in YRS}
if __name__ == "__main__":
    for a in ("btc", "eth"):
        d, c, S = datos(a); print(a, "datos hasta", d[-1])
    real = mide(0, True)
    for y, (m0, m1, k, n) in real.items(): print(f"{y}: exceso medio {m0:+.2f} (un día tarde {m1:+.2f}), reglas en positivo {k}/{n}")
    rng = np.random.default_rng(3); ctl = [mide(int(rng.integers(120, 900))) for _ in range(30)]
    for y in YRS:
        v = np.array([c[y][0] for c in ctl]); v = v[v == v]
        if len(v) and real[y][0] == real[y][0]: print(f"control {y}: media {v.mean():+.2f} p90 {np.percentile(v, 90):+.2f} P(azar>=real) {np.mean(v >= real[y][0]):.2f}")
