"""(30/12/2026 10:05) ¿La regla de RUPTURA CON VOLUMEN (elegida el 12/12 solo con BTC/ETH/XRP/SOL 2018-21) gana también
en otras 10 cripto líquidas que Bitvavo tiene en EUR y que NUNCA se usaron para elegirla? Prueba fuera de muestra "por
mercado": reglas fijas (sin tocar parámetros), velas de 1 h de Binance (par USDT, data/externo/otras_<x>_1h.csv),
mismo método que ruptura_agente.py: una operación a la vez, coste 0,16 % + interés del corto, contra 300 entradas al
azar del mismo año (z), al cierre de la vela y una vela tarde. Periodos: 2018-21, 2022, 2023, 2024-25 (2026 no se usa).
Uso: python3 ruptura_otras.py [carpeta data]"""
import sys, glob, os, numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/academia-agentes/data'
COST, SIH = 0.0016, 0.000023
PER = {'2018-21': (2018, 2021), '2022': (2022, 2022), '2023': (2023, 2023), '2024-25': (2024, 2025)}
REGLAS = {'alza 4h': dict(tf='4h', n=20, v=1.5, d=3, stop=0.05, lado=1),
          'corto 4h': dict(tf='4h', n=20, v=2.5, d=3, stop=0.05, lado=-1),
          'alza 1h': dict(tf='1h', n=168, v=3.0, d=3, stop=0.0, lado=1)}
def load_otra(a, tf):
    df = pd.read_csv(f'{D}/externo/otras_{a}_1h.csv', parse_dates=['ts']).set_index('ts').sort_index()
    df = df[~df.index.duplicated()]
    df = df[df.index < '2026-01-01']
    if tf == '4h':
        df = df.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()
    return df
def load_base(a, tf):
    df = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
    df = df[~df.index.duplicated()].sort_index(); df = df[(df.index >= '2017-12-01') & (df.index < '2026-01-01')]
    if tf == '4h':
        df = df.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()
    return df
def signal(df, n, v, lado):
    h, l, c, vol = df.high.values, df.low.values, df.close.values, df.volume.values
    hh = pd.Series(h).rolling(n).max().shift(1).values; ll = pd.Series(l).rolling(n).min().shift(1).values
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        return ((c > hh) if lado == 1 else (c < ll)) & (vol / vm > v)
def trades(c, ent, hb, stop, lado, delay, hpb):
    out, busy, N = [], -1, len(c)
    for i in ent:
        j0 = i + delay
        if j0 <= busy or j0 + 1 >= N: continue
        p0 = c[j0]; end = min(j0 + hb, N - 1); k = end
        if stop:
            hit = np.where(lado * (c[j0 + 1:end + 1] / p0 - 1) <= -stop)[0]
            if len(hit): k = j0 + 1 + hit[0]
        out.append(lado * (c[k] / p0 - 1) - COST - (SIH * hpb * (k - j0) if lado == -1 else 0)); busy = k
    return np.array(out)
def mide(DATA, R, rng, delay, NS=300):
    bpd = 6 if R['tf'] == '4h' else 24; hpb = 24 // bpd
    res = {}
    for pn, (y0, y1) in PER.items():
        allr, rnd, por = [], [], {}
        for a, df in DATA.items():
            yr = df.index.year.values; m = (yr >= y0) & (yr <= y1)
            if m.sum() < 300 * (bpd // 6 or 1): continue
            c = df.close.values
            r = trades(c, np.where(signal(df, R['n'], R['v'], R['lado']) & m)[0], R['d'] * bpd, R['stop'], R['lado'], delay, hpb)
            if not len(r): continue
            allr.append(r); por[a] = r.mean()
            pool = np.where(m)[0]; k = len(r)
            rnd.append([trades(c, np.sort(rng.choice(pool, k, replace=False)), R['d'] * bpd, R['stop'], R['lado'], delay, hpb)[:k].mean() for _ in range(NS)])
        if not allr: continue
        r = np.concatenate(allr); w = np.array([len(x) for x in allr], float)
        rb = (np.array(rnd) * w[:, None]).sum(0) / w.sum()
        res[pn] = dict(n=len(r), hit=(r > 0).mean(), media=r.mean(), azar=rb.mean(), z=(r.mean() - rb.mean()) / (rb.std() + 1e-12),
                       pos=sum(1 for x in por.values() if x > 0), nm=len(por), por=por)
    return res
if __name__ == '__main__':
    otras = sorted(os.path.basename(f)[6:-7] for f in glob.glob(f'{D}/externo/otras_*_1h.csv'))
    print('otras:', otras)
    for nombre, R in REGLAS.items():
        for grupo, loader, assets in (('BASE (btc eth xrp sol, EUR)', load_base, ('btc', 'eth', 'xrp', 'sol')), ('OTRAS 10 (USDT)', load_otra, otras)):
            DATA = {a: loader(a, R['tf']) for a in assets}
            for delay in (0, 1):
                e = mide(DATA, R, np.random.default_rng(0), delay)
                print(f'== {nombre} | {grupo} | retraso {delay} vela:')
                for p, x in e.items():
                    print(f"   {p}: {x['n']} op, acierto {100*x['hit']:.0f} %, media {100*x['media']:+.2f} % (azar {100*x['azar']:+.2f} %, z {x['z']:+.2f}); mercados en positivo {x['pos']}/{x['nm']}"
                          + ('' if grupo.startswith('BASE') or delay else '  [' + ' '.join(f"{a} {100*v:+.1f}" for a, v in x['por'].items()) + ']'))
