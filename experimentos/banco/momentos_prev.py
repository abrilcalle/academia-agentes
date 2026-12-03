"""Fase 5 (idea de internet, 03/12/2026): ¿los "momentos realizados" de las velas de 1 h
(volatilidad, asimetría, curtosis, varianza buena/mala; Jia et al. 2021, Lee-Wang JFQA 2024)
dan ventaja de dirección a 1-4 días, en alza o en corto, en el entreno 2018-21 Y en 2022 Y en 2023?
Con la hora REAL de entrada: la señal se calcula con las velas de 1 h hasta la hora T (UTC) y se entra
al precio de esa hora (T = 0 = cierre, T = 10 = hora típica de la ejecución diaria), salida a T + 24 h * h.
Coste 0,10 % ida y vuelta (USDC) + interés de corto. Operaciones sin solaparse.
Control de azar: señales barajadas por bloques de 20 días (10 veces).
Solo datos hasta el 31/12/2023 (2026 no se mira).
Uso: python3 momentos_prev.py <carpeta data (nombres cortos)> [T]
"""
import sys, os, numpy as np, pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else 'data'
T = int(sys.argv[2]) if len(sys.argv) > 2 else 10
COST = 0.0010
SHORT_INT = 0.000023 * 24
ACT = ['btc', 'eth', 'xrp', 'sol']
H = [1, 2, 3, 4]
FIN = '2024-01-01'
PER = {'ent': ('2018-01-01', '2021-12-31'), '22': ('2022-01-01', '2022-12-31'), '23': ('2023-01-01', '2023-12-31')}

usdc = pd.read_csv(f'{D}/usdc_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']

def load1h(a):
    fs = sorted(os.listdir(f'{D}/{a}_eur_1h'))
    df = pd.concat([pd.read_csv(f'{D}/{a}_eur_1h/{f}', parse_dates=['ts']) for f in fs]).drop_duplicates('ts')
    df = df.set_index('ts').sort_index()
    df = df[df.index < FIN]
    full = pd.date_range(df.index[0].floor('D'), df.index[-1], freq='1h')
    c = df['close'].reindex(full).ffill(limit=3)
    u = usdc.reindex(full.floor('D')).ffill().values
    return c / u

def features(c):
    """momentos realizados en ventanas de 24/72/168 h que terminan en cada hora"""
    r = np.log(c).diff()
    F = {}
    for n in (24, 72, 168):
        mp = n // 2
        rv = (r ** 2).rolling(n, min_periods=mp).sum()
        rs = (r ** 3).rolling(n, min_periods=mp).sum() * np.sqrt(n) / rv ** 1.5
        rk = (r ** 4).rolling(n, min_periods=mp).sum() * n / rv ** 2
        up = (r.clip(lower=0) ** 2).rolling(n, min_periods=mp).sum()
        F[f'rv{n}'] = rv
        F[f'rskew{n}'] = rs
        F[f'rkurt{n}'] = rk
        F[f'buena{n}'] = up / rv                   # parte de la varianza que es de subidas
        F[f'salto{n}'] = (2 * up - rv)              # varianza con signo (buena - mala)
        F[f'rv{n}_rel'] = rv / rv.rolling(24 * 90, min_periods=24 * 30).mean()
    return F

def run_asset(a, shuffle_rng=None):
    c = load1h(a)
    F = features(c)
    # puntos de entrada: cada día a la hora T
    ent = c.index[(c.index.hour == T)]
    px = c.reindex(ent)
    out = {}
    # cuantiles frente al último año (sin mirar el futuro): rango en ventana móvil de 365 días
    for k, s in F.items():
        v = s.reindex(ent)
        q = v.rolling(365, min_periods=120).rank(pct=True)
        out[f'{k}_q>0.8'] = q > .8
        out[f'{k}_q<0.2'] = q < .2
    sig = {k: v.fillna(False).astype(bool) & px.notna() for k, v in out.items()}
    rows = []
    for h in H:
        f = px.shift(-h) / px - 1
        for k, s in sig.items():
            if shuffle_rng is not None:
                v = s.values.copy(); n = len(v); B = 20
                blocks = [v[i:i + B] for i in range(0, n, B)]
                shuffle_rng.shuffle(blocks); s = pd.Series(np.concatenate(blocks)[:n], index=s.index)
            for side in 'LC':
                r = {'act': a, 'h': h, 'senal': k, 'lado': side}
                for pn, (d0, d1) in PER.items():
                    sel = (s.index >= d0) & (s.index <= pd.Timestamp(d1) + pd.Timedelta(hours=23))
                    n, hit, mu = stats(s & sel, f, side, h)
                    r[f'n_{pn}'] = n; r[f'acierto_{pn}'] = hit; r[f'media_{pn}'] = mu
                    _, _, bm = stats(pd.Series(sel, index=s.index), f, side, h)
                    r[f'base_{pn}'] = bm
                rows.append(r)
    return rows

def stats(mask, f, side, h):
    m = mask & f.notna()
    if m.sum() == 0:
        return 0, np.nan, np.nan
    pos = np.flatnonzero(m.values); keep = []; nxt = -1
    for p in pos:
        if p >= nxt:
            keep.append(p); nxt = p + h
    x = f.values[keep]
    net = (x if side == 'L' else -x - SHORT_INT * h) - COST
    return len(net), (net > 0).mean(), net.mean()

def run(seed=None):
    rng = np.random.default_rng(seed) if seed is not None else None
    rows = []
    for a in ACT:
        rows += run_asset(a, rng)
    R = pd.DataFrame(rows)
    R['datos'] = (R.n_ent >= 30) & (R.n_22 >= 8) & (R.n_23 >= 8)
    R['pasa'] = R.datos & (R.acierto_ent > .5) & (R.acierto_22 > .5) & (R.acierto_23 > .5) & \
        (R.media_ent > 0) & (R.media_22 > 0) & (R.media_23 > 0)
    R['bate'] = R.pasa & (R.media_ent > R.base_ent) & (R.media_22 > R.base_22) & (R.media_23 > R.base_23)
    return R

if __name__ == '__main__':
    R = run()
    R.to_csv(os.environ.get('OUT', f'momentos_T{T}.csv'), index=False)
    print(f'T={T} combinaciones', len(R), 'con datos', int(R.datos.sum()), 'pasan', int(R.pasa.sum()), 'baten base', int(R.bate.sum()))
    az = []
    for s in range(10):
        Rs = run(seed=s)
        az.append((int(Rs.pasa.sum()), int(Rs.bate.sum())))
    print('azar (pasan, baten):', az, 'media', np.mean(az, axis=0).round(1))
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
    cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'bate']
    print(R[R.pasa].sort_values('media_22', ascending=False)[cols].round(4).to_string())
