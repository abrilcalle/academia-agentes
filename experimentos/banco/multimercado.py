"""(31/12/2026 15:05) ENTRENAR CON MUCHOS MERCADOS A LA VEZ (direccion.md, línea del 31/12, paso 1).
Cortos y rebotes (alza con el precio bajo la media de 50 días) elegidos con las 14 cripto de 1 h a la vez:
BTC, ETH, XRP, SOL (velas EUR de Bitvavo) + ADA, LTC, LINK, DOGE, TRX, XLM, ETC, DOT, AVAX, ATOM (USDT de Binance).
- Familias de reglas sencillas en velas de 4 h, rejilla de parámetros, una operación a la vez por mercado,
  coste 0,16 % por operación + interés del corto 0,0023 %/h.
- ELECCIÓN SOLO CON 2018-21: nota = peor año (2018, 2019, 2020, 2021) de la media por operación juntando mercados,
  exigiendo que >= 60 % de los mercados ganen en 2018-21 y >= 150 operaciones. Se quedan las 5 mejores por grupo.
- VALIDACIÓN (fijada antes de mirar): 2022 y 2023 por separado: media > 0, >= 60 % de mercados en positivo,
  z frente a 200 juegos de entradas al azar > 1, y con una vela de retraso media > 0. 2024-25 solo para informar.
2026 no se usa. Uso: python3 multimercado.py [carpeta data]"""
import sys, glob, os, itertools, numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/academia-agentes/data'
COST, SIH, BPD = 0.0016, 0.000023, 6
YRS = (2018, 2019, 2020, 2021)
VAL = {'2022': (2022, 2022), '2023': (2023, 2023), '2024-25': (2024, 2025)}

def agg4(df):
    return df.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()

def carga():
    out = {}
    for a in ('btc', 'eth', 'xrp', 'sol'):
        df = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
        out[a] = df
    for f in sorted(glob.glob(f'{D}/externo/otras_*_1h.csv')):
        out[os.path.basename(f)[6:-7]] = pd.read_csv(f, parse_dates=['ts']).set_index('ts')
    res = {}
    for a, df in out.items():
        df = df[~df.index.duplicated()].sort_index(); df = df[df.index < '2026-01-01']
        d4 = agg4(df)
        dd = df.close.resample('1D').last().dropna()
        ma50 = dd.rolling(50).mean()
        bajo = (dd < ma50).shift(1)            # cierre diario de AYER bajo su media de 50 (como el filtro de los equipos)
        d4['bajo50'] = bajo.reindex(d4.index.floor('1D')).values
        d4['ma50ok'] = ma50.shift(1).reindex(d4.index.floor('1D')).notna().values
        res[a] = d4
    return res

def rsi(c, k):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / k).mean().values
    dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / k).mean().values
    return 100 - 100 / (1 + up / (dn + 1e-12))

def señales(df):
    """Devuelve {(familia, params): (lado, máscara)}."""
    o, h, l, c, v = (df[x].values for x in ('open', 'high', 'low', 'close', 'volume'))
    S = lambda x: pd.Series(x)
    bajo = df.bajo50.values == True; sobre = df.bajo50.values == False; ok = df.ma50ok.values
    out = {}
    with np.errstate(invalid='ignore', divide='ignore'):
        vm = {n: S(v).rolling(n).mean().shift(1).values for n in (20, 60)}
        for k in (6, 14):
            r = rsi(c, k)
            for t in (20, 25, 30):
                out[('L rsi<', k, t)] = (1, (r < t) & bajo)
            for t in (70, 75, 80):
                out[('C rsi>', k, t)] = (-1, (r > t) & ok)
                out[('C rsi> bajo50', k, t)] = (-1, (r > t) & bajo)
        for n in (6, 18, 42):                       # caída de n velas (1, 3, 7 días)
            rn = c / S(c).shift(n).values - 1
            for t in (0.06, 0.10, 0.15, 0.25):
                for vv in (0, 2.0):
                    m = (rn < -t) & bajo & ((v / vm[20] > vv) if vv else True)
                    out[('L caida+vol', n, t, vv)] = (1, m)
                    out[('C subida', n, t, vv)] = (-1, (rn > t) & ok & ((v / vm[20] > vv) if vv else True))
                    out[('C subida bajo50', n, t, vv)] = (-1, (rn > t) & bajo & ((v / vm[20] > vv) if vv else True))
        rng_ = h - l
        for t in (0.5, 0.65):
            for vv in (1.5, 2.5):
                lw = (np.minimum(o, c) - l) / (rng_ + 1e-12); uw = (h - np.maximum(o, c)) / (rng_ + 1e-12)
                big = rng_ / c > S(rng_ / c).rolling(60).mean().shift(1).values
                out[('L mecha baja', t, vv)] = (1, (lw > t) & (v / vm[20] > vv) & big & bajo)
                out[('C mecha alta', t, vv)] = (-1, (uw > t) & (v / vm[20] > vv) & big & ok)
        for n in (20, 60):
            ma = S(c).rolling(n).mean().values; sd = S(c).rolling(n).std().values; z = (c - ma) / (sd + 1e-12)
            for t in (2.0, 2.5, 3.0):
                out[('L z<', n, t)] = (1, (z < -t) & bajo)
                out[('C z>', n, t)] = (-1, (z > t) & ok)
                out[('C z> bajo50', n, t)] = (-1, (z > t) & bajo)
            cruza_up = (c > ma) & (S(c).shift(1).values <= S(ma).shift(1).values)
            cruza_dn = (c < ma) & (S(c).shift(1).values >= S(ma).shift(1).values)
            out[('L cruza media', n)] = (1, cruza_up & bajo)
            out[('C cruza media bajo50', n)] = (-1, cruza_dn & bajo)
        for n in (20, 42, 120):                      # ruptura de máximos / mínimos
            hh = S(h).rolling(n).max().shift(1).values; ll = S(l).rolling(n).min().shift(1).values
            for vv in (0, 1.5, 2.5):
                vf = (v / vm[20] > vv) if vv else True
                out[('L ruptura bajo50', n, vv)] = (1, (c > hh) & vf & bajo)
                out[('C ruptura baja', n, vv)] = (-1, (c < ll) & vf & ok)
            # ruptura fallida: ayer superó máximos y hoy cierra por debajo del máximo anterior
            fall = (S(h).shift(1).values > S(hh).shift(1).values) & (c < S(hh).shift(1).values)
            out[('C ruptura fallida', n)] = (-1, fall & ok)
            fall2 = (S(l).shift(1).values < S(ll).shift(1).values) & (c > S(ll).shift(1).values)
            out[('L ruptura fallida bajo50', n)] = (1, fall2 & bajo)
    return out

def trades(c, ent, hb, stop, lado, delay):
    out, busy, N = [], -1, len(c)
    for i in ent:
        j0 = i + delay
        if j0 <= busy or j0 + 1 >= N: continue
        p0 = c[j0]; end = min(j0 + hb, N - 1); k = end
        if stop:
            hit = np.where(lado * (c[j0 + 1:end + 1] / p0 - 1) <= -stop)[0]
            if len(hit): k = j0 + 1 + hit[0]
        out.append((j0, lado * (c[k] / p0 - 1) - COST - (SIH * 4 * (k - j0) if lado == -1 else 0))); busy = k
    return out

def main():
    DATA = carga(); mk = list(DATA)
    print('mercados:', mk)
    YR = {a: DATA[a].index.year.values for a in mk}
    SG = {a: señales(DATA[a]) for a in mk}
    keys = list(SG[mk[0]])
    HOLD = (1, 2, 3, 5); STOP = (0, 0.05)
    filas = []
    for key in keys:
        lado = SG[mk[0]][key][0]
        for d, st in itertools.product(HOLD, STOP):
            per = {}
            for a in mk:
                m = SG[a][key][1]; c = DATA[a].close.values
                tr = trades(c, np.where(m & (YR[a] <= 2021))[0], d * BPD, st, lado, 0)
                per[a] = tr
            yr_means, n_tot, pos, nm = [], 0, 0, 0
            for y in YRS:
                r = [x for a in mk for (j, x) in per[a] if YR[a][j] == y]
                yr_means.append(np.mean(r) if len(r) >= 20 else np.nan); n_tot += len(r)
            for a in mk:
                r = [x for (j, x) in per[a]]
                if len(r) >= 5: nm += 1; pos += np.mean(r) > 0
            if n_tot < 150 or nm < 8: continue
            filas.append(dict(key=key, lado=lado, d=d, st=st, n=n_tot, peor=np.nanmin(yr_means), anos=yr_means, fpos=pos / nm))
    print(f'variantes medidas: {len(filas)}')
    rng = np.random.default_rng(0)
    for grupo, cond in (('REBOTE (alza bajo la media de 50)', lambda f: f['lado'] == 1),
                        ('CORTO (cualquier tendencia)', lambda f: f['lado'] == -1 and 'bajo50' not in f['key'][0]),
                        ('CORTO bajo la media de 50', lambda f: f['lado'] == -1 and 'bajo50' in f['key'][0])):
        cand = [f for f in filas if cond(f) and f['fpos'] >= 0.6]
        cand.sort(key=lambda f: -f['peor'])
        print(f'\n===== {grupo}: {sum(1 for f in filas if cond(f))} variantes, {len(cand)} con >=60 % de mercados en positivo en 2018-21')
        vistos = set()
        top = []
        for f in cand:
            if f['key'][0] in vistos: continue      # una por familia, para no repetir la misma idea
            vistos.add(f['key'][0]); top.append(f)
            if len(top) == 5: break
        for f in top:
            print(f"\n-- {f['key']} plazo {f['d']} d stop {f['st']}: entreno 2018-21 años " +
                  ' '.join(f'{100*x:+.2f}' for x in f['anos']) + f" %/op, {f['n']} op, mercados + {100*f['fpos']:.0f} %")
            for pn, (y0, y1) in VAL.items():
                lin = []
                for delay in (0, 1):
                    allr, rb, por = [], [], {}
                    for a in mk:
                        m = SG[a][f['key']][1] & (YR[a] >= y0) & (YR[a] <= y1); c = DATA[a].close.values
                        tr = [x for _, x in trades(c, np.where(m)[0], f['d'] * BPD, f['st'], f['lado'], delay)]
                        if not tr: continue
                        allr += tr; por[a] = np.mean(tr)
                        if delay == 0:
                            pool = np.where((YR[a] >= y0) & (YR[a] <= y1) & DATA[a].ma50ok.values)[0]
                            k = len(tr)
                            if len(pool) > k:
                                rb.append((k, [np.mean([x for _, x in trades(c, np.sort(rng.choice(pool, k, replace=False)), f['d'] * BPD, f['st'], f['lado'], 0)][:k] or [0]) for _ in range(200)]))
                    if not allr: lin.append('sin op'); continue
                    mu = np.mean(allr)
                    if delay == 0:
                        w = np.array([k for k, _ in rb], float); R = np.array([r for _, r in rb])
                        rbm = (R * w[:, None]).sum(0) / w.sum(); z = (mu - rbm.mean()) / (rbm.std() + 1e-12)
                        npos = sum(1 for x in por.values() if x > 0)
                        lin.append(f"{len(allr)} op, acierto {100*np.mean(np.array(allr)>0):.0f} %, {100*mu:+.2f} %/op (azar {100*rbm.mean():+.2f}, z {z:+.1f}), mercados + {npos}/{len(por)}")
                    else:
                        lin.append(f"1 vela tarde {100*mu:+.2f} %/op")
                print(f'   {pn}: ' + ' | '.join(lin))

if __name__ == '__main__':
    main()
