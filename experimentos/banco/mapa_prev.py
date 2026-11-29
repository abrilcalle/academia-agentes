"""Fase 1 del plan (direccion.md): mapa de previsibilidad de corto plazo.
Para cada activo (BTC, ETH, XRP, SOL), señal, horizonte (1-4 días) y lado (alza/corto):
¿la operación "entrar al cierre de t, salir al cierre de t+h" gana más veces de las que pierde,
tras comisiones (0,10 % ida y vuelta en USDC + interés de corto), en el entreno 2018-21 Y en 2022 Y en 2023?
Precios en USDC (precio EUR / USDC-EUR). Solo datos hasta el 31/12/2023.
Control de casualidad: las mismas cuentas con señales barajadas (bloques) -> cuántas pasan por azar.
Uso: python3 mapa_prev.py <carpeta data>
"""
import sys, os, numpy as np, pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else 'data'
COST = 0.0010          # ida y vuelta USDC (0,05 % x 2)
SHORT_INT = 0.000023 * 24  # interés de corto por día
ACT = ['btc', 'eth', 'xrp', 'sol']
H = [1, 2, 3, 4]
FIN = '2024-01-01'

def load(a):
    df = pd.read_csv(f'{D}/{a}_eur_1d.csv', parse_dates=['ts']).set_index('ts')
    return df

usdc = load('usdc')['close']
px = {}
for a in ACT:
    df = load(a)
    df = df[df.index < FIN]
    u = usdc.reindex(df.index).ffill()
    px[a] = df[['open', 'high', 'low', 'close', 'volume']].div(u, axis=0).assign(volume=df['volume'])
idx = px['btc'].index
ret1 = pd.DataFrame({a: px[a]['close'].pct_change() for a in ACT}).reindex(idx)

# flujo diario BTC (compras agresivas / volumen)
fl = []
fd = f'{D}/btc_eur_flujo_1h'
if os.path.isdir(fd):
    for f in sorted(os.listdir(fd)):
        fl.append(pd.read_csv(f'{fd}/{f}', parse_dates=['ts']))
if fl:
    fl = pd.concat(fl).set_index('ts')
    fday = fl.resample('1D').sum()
    flujo = (fday['taker_buy'] / fday['volume']).reindex(idx)
else:
    flujo = pd.Series(np.nan, index=idx)

def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/n).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/n).mean()
    return 100 - 100 / (1 + up / dn)

def signals(a):
    p = px[a]; c = p['close']; h = p['high']; l = p['low']
    r = c.pct_change()
    vol = r.rolling(20).std()
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr7 = tr.rolling(7).mean(); atr28 = tr.rolling(28).mean()
    sma50 = c.rolling(50).mean(); sma200 = c.rolling(200).mean()
    S = {}
    S['tend50'] = (c > sma50) & (sma50 > sma50.shift(10))      # filtro del equipo
    S['bajista50'] = (c < sma50) & (sma50 < sma50.shift(10))
    S['sobre200'] = c > sma200
    S['bajo200'] = c < sma200
    S['ema20>50'] = c.ewm(span=20).mean() > c.ewm(span=50).mean()
    S['ema20<50'] = c.ewm(span=20).mean() < c.ewm(span=50).mean()
    for n in [1, 3, 7, 14, 28]:
        rn = c.pct_change(n)
        S[f'sube{n}d'] = rn > 0
        S[f'baja{n}d'] = rn < 0
    S['subidón'] = r > 2 * vol
    S['desplome'] = r < -2 * vol
    S['sube>1z'] = r > vol
    S['baja>1z'] = r < -vol
    S['rsi2<10'] = rsi(c, 2) < 10
    S['rsi2>90'] = rsi(c, 2) > 90
    S['rsi14<30'] = rsi(c, 14) < 30
    S['rsi14>70'] = rsi(c, 14) > 70
    S['max20'] = c >= c.rolling(20).max()
    S['min20'] = c <= c.rolling(20).min()
    S['lejos_max20'] = c < 0.85 * c.rolling(20).max()
    comp = atr7 / atr28 < 0.7
    S['compr'] = comp
    S['compr_sube'] = comp & (r > 0)
    S['compr_baja'] = comp & (r < 0)
    S['vol_alta'] = vol > vol.rolling(250).median() * 1.5
    S['vol_baja'] = vol < vol.rolling(250).median() * 0.7
    volu = p['volume']; vz = volu / volu.rolling(20).mean()
    S['volumen_alto_sube'] = (vz > 2) & (r > 0)
    S['volumen_alto_baja'] = (vz > 2) & (r < 0)
    cr = (c - l) / (h - l)
    S['cierre_alto'] = cr > 0.8
    S['cierre_bajo'] = cr < 0.2
    dow = c.index.dayofweek
    for i, dn in enumerate(['lun', 'mar', 'mie', 'jue', 'vie', 'sab', 'dom']):
        S[f'dia_{dn}'] = pd.Series(dow == i, index=c.index)
    S['fin_mes'] = pd.Series(c.index.day >= 27, index=c.index)
    # relación entre las 4: rezagada / líder (sobre las que tengan dato)
    m = ret1.mean(axis=1, skipna=True)
    rel = r - m
    S['rezagada'] = rel < -0.02
    S['lider'] = rel > 0.02
    if a != 'btc':
        b = ret1['btc']
        S['btc_sube_yo_no'] = (b > 0.02) & (r < 0.005)
        S['btc_baja_yo_no'] = (b < -0.02) & (r > -0.005)
        S['btc_tend'] = (px['btc']['close'] > px['btc']['close'].rolling(50).mean())
    # flujo BTC
    fz = (flujo - flujo.rolling(30).mean()) / flujo.rolling(30).std()
    S['flujo_compra'] = fz > 1
    S['flujo_venta'] = fz < -1
    # combinaciones de régimen + retroceso / rebote
    S['tend50_y_baja3d'] = S['tend50'] & (c.pct_change(3) < 0)
    S['bajista50_y_sube3d'] = S['bajista50'] & (c.pct_change(3) > 0)
    S['tend50_y_max20'] = S['tend50'] & S['max20']
    S['bajista50_y_min20'] = S['bajista50'] & S['min20']
    out = {k: v.reindex(idx).fillna(False).astype(bool) & c.reindex(idx).notna() for k, v in S.items()}
    return out

def fwd(a, h):
    c = px[a]['close'].reindex(idx)
    return c.shift(-h) / c - 1

PER = {'ent': ('2018-01-01', '2021-12-31'), '22': ('2022-01-01', '2022-12-31'), '23': ('2023-01-01', '2023-12-31')}
YRS = [str(y) for y in range(2018, 2024)]

def stats(mask, f, side, h):
    """devuelve (n, acierto, media neta) usando operaciones sin solaparse (cada h días)"""
    m = mask & f.notna()
    if m.sum() == 0:
        return 0, np.nan, np.nan
    # sin solaparse: tomar una entrada y saltar h días
    pos = np.flatnonzero(m.values)
    keep = []; nxt = -1
    for p in pos:
        if p >= nxt:
            keep.append(p); nxt = p + h
    x = f.values[keep]
    net = (x if side == 'L' else -x - SHORT_INT * h) - COST
    return len(net), (net > 0).mean(), net.mean()

def run(shuffle_seed=None):
    rows = []
    rng = np.random.default_rng(shuffle_seed) if shuffle_seed is not None else None
    for a in ACT:
        S = signals(a)
        for h in H:
            f = fwd(a, h)
            for k, s in S.items():
                if rng is not None:
                    # barajar por bloques de 20 días dentro de cada año (mantiene frecuencia y racimos)
                    v = s.values.copy(); n = len(v); B = 20
                    blocks = [v[i:i + B] for i in range(0, n, B)]
                    rng.shuffle(blocks); s = pd.Series(np.concatenate(blocks)[:n], index=s.index)
                for side in 'LC':
                    r = {'act': a, 'h': h, 'senal': k, 'lado': side}
                    ok = True
                    for pn, (d0, d1) in PER.items():
                        sel = (idx >= d0) & (idx <= d1)
                        n, hit, mu = stats(s & sel, f, side, h)
                        r[f'n_{pn}'] = n; r[f'acierto_{pn}'] = hit; r[f'media_{pn}'] = mu
                    yrs_pos = 0
                    for y in YRS:
                        sel = idx.year == int(y)
                        n, hit, mu = stats(s & sel, f, side, h)
                        r[f'm{y}'] = mu
                        yrs_pos += int(n >= 5 and mu > 0)
                    r['años_pos'] = yrs_pos
                    # base: mismo lado sin señal (todos los días)
                    for pn, (d0, d1) in PER.items():
                        sel = pd.Series((idx >= d0) & (idx <= d1), index=idx)
                        _, bh, bm = stats(sel, f, side, h)
                        r[f'base_{pn}'] = bm
                    rows.append(r)
    R = pd.DataFrame(rows)
    nmin = (R.n_ent >= 30) & (R.n_22 >= 8) & (R.n_23 >= 8)
    R['pasa'] = nmin & (R.acierto_ent > .5) & (R.acierto_22 > .5) & (R.acierto_23 > .5) & \
        (R.media_ent > 0) & (R.media_22 > 0) & (R.media_23 > 0)
    R['pasa_y_bate_base'] = R.pasa & (R.media_ent > R.base_ent) & (R.media_22 > R.base_22) & (R.media_23 > R.base_23)
    return R

if __name__ == '__main__':
    R = run()
    R.to_csv(os.environ.get('OUT', 'mapa_prev.csv'), index=False)
    print('combinaciones', len(R), 'con datos suficientes', ((R.n_ent >= 30) & (R.n_22 >= 8) & (R.n_23 >= 8)).sum())
    print('pasan (acierto>50 % y media>0 en ent, 2022 y 2023):', R.pasa.sum(), '| además baten al "siempre igual":', R.pasa_y_bate_base.sum())
    for s in range(5):
        Rs = run(shuffle_seed=s)
        print(f'  azar {s}: pasan', Rs.pasa.sum(), 'baten base', Rs.pasa_y_bate_base.sum())
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
    cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'años_pos', 'pasa_y_bate_base']
    P = R[R.pasa].sort_values(['años_pos', 'media_22'], ascending=False)
    print(P[cols].round(3).to_string())
