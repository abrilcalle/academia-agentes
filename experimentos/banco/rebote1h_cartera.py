"""Cartera de la vigía (5 % del valor por señal, tope 30 % invertido, 14 mercados, compra 1 h después, venta a las 24 h)
con la regla actual frente a regla actual + «amplitud» (caída > 10 % en 24 h con >= 7 de las 14 cripto cayendo > 10 %).
Rentabilidad por año y caída máxima (valor hora a hora). 2018-2025; 2026 no se usa."""
exec(open('rebote1h.py').read().split("fmt = lambda")[0])
br = {a: (R24.reindex(DATA[a].index) < -.10).sum(axis=1).values for a in MK}
r24 = {a: (DATA[a].close / DATA[a].close.shift(24) - 1).values for a in MK}
CL = pd.DataFrame({a: DATA[a].close for a in MK}).reindex(idx).ffill()
def cartera(sigfn, frac=.05, tope=.30, kk=7):
    ev = []
    for a in MK:
        m = sigfn(a, kk) & DATA[a].bajo50.values
        ts = DATA[a].index
        for i in np.where(m)[0]: ev.append((ts[i] + pd.Timedelta(hours=1), a))
    ev.sort(); ev = pd.DataFrame(ev, columns=['t', 'a'])
    pos = {}; cash = 1.0; vals = {}; out = []
    evg = ev.groupby('t')['a'].apply(list).to_dict()
    C = CL.values; cols = {a: i for i, a in enumerate(MK)}; T = CL.index
    for n, t in enumerate(T):
        if t < pd.Timestamp('2018-03-01'): continue
        px = C[n]
        for a in list(pos):
            q, p0, tout = pos[a]
            if t >= tout:
                cash += q * px[cols[a]] * (1 - COST / 2); out.append((t, px[cols[a]] / p0 - 1 - COST)); del pos[a]
        val = cash + sum(q * px[cols[a]] for a, (q, _, _) in pos.items())
        for a in evg.get(t, []):
            if a in pos: continue
            inv = val - cash
            if inv + frac * val > tope * val + 1e-9: continue
            amt = frac * val; cash -= amt; pos[a] = (amt * (1 - COST / 2) / px[cols[a]], px[cols[a]], t + pd.Timedelta(hours=24))
        vals[t] = val
    v = pd.Series(vals)
    res = []
    for p, (y0, y1) in (('18-21', (2018, 2021)), ('22', (2022, 2022)), ('23', (2023, 2023)), ('24-25', (2024, 2025))):
        s = v[(v.index.year >= y0) & (v.index.year <= y1)]
        yrs = [v[v.index.year == y] for y in range(y0, y1 + 1)]
        ren = np.prod([x.iloc[-1] / x.iloc[0] for x in yrs]) ** (1 / len(yrs)) - 1
        dd = (s / s.cummax() - 1).min()
        mes = s.resample('ME').last().pct_change().dropna()
        res.append(f"{p} {100*ren:+5.1f} %/año caída {100*dd:5.1f} % meses>0 {100*(mes>0).mean():.0f}%")
    return ' | '.join(res)
base = lambda a, kk: r24[a] < -.15
ampl = lambda a, kk: (r24[a] < -.15) | ((r24[a] < -.10) & (br[a] >= kk))
print('vigía actual              :', cartera(base))
for kk in (4, 7, 10):
    print(f'vigía + amplitud >= {kk:2d}    :', cartera(ampl, kk=kk))
print('vigía + amplitud 7, tope 50 %:', cartera(ampl, tope=.5))
