"""AdaptiveTrend (arxiv 2602.11708) adaptado: velas de 6 h, impulso ROC con alza y corto,
stop móvil de ATR, y re-elección mensual de parámetros (walk-forward) con los meses anteriores.
Uso: python adaptivetrend.py  (lee data/*_eur_1h y data/usdc_eur_1d.csv; corta en 2024-01-01)."""
import numpy as np, pandas as pd, glob, itertools, sys, os
D = os.environ.get('DATA', 'data')
COST = 0.0008            # comisión USDC 0,05 % + deslizamiento 0,03 % por lado
SHORT_H = 0.000023 * 6   # interés de corto por vela de 6 h
CORTE = '2024-01-01'
usdc = pd.read_csv(f'{D}/usdc_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']

def carga(a):
    fs = sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))
    df = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in fs).drop_duplicates('ts').set_index('ts').sort_index()
    df = df[df.index < CORTE]
    fx = usdc.reindex(df.index.floor('D')).ffill().values  # EUR por USDC
    for c in ['open', 'high', 'low', 'close']: df[c] = df[c] / fx  # precio en USDC
    b = df.resample('6h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna()
    return b

Ls = [4, 8, 12, 20, 28, 40]; THs = [0.02, 0.04, 0.06, 0.10]; ALs = [1.5, 2.0, 2.5, 3.0, 4.0]
GRID = list(itertools.product(Ls, THs, ALs))

def sim(b, L, th, al, cortos=True):
    c = b.close.values; h = b.high.values; l = b.low.values
    tr = np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]])))
    atr = pd.Series(tr).rolling(14).mean().values
    roc = np.full(len(c), np.nan); roc[L:] = c[L:] / c[:-L] - 1
    pos = np.zeros(len(c)); p = 0; st = 0.0; blk = 0
    for i in range(len(c)):
        r = roc[i]; a = atr[i]
        if np.isnan(r) or np.isnan(a): pos[i] = 0; continue
        if blk == 1 and r <= th: blk = 0
        if blk == -1 and r >= -th: blk = 0
        if p == 1:
            st = max(st, c[i] - al * a)
            if c[i] < st: p = 0; blk = 1
            elif cortos and r < -th: p = -1; st = c[i] + al * a
        elif p == -1:
            st = min(st, c[i] + al * a)
            if c[i] > st: p = 0; blk = -1
            elif r > th: p = 1; st = c[i] - al * a
        if p == 0:
            if r > th and blk != 1: p = 1; st = c[i] - al * a
            elif cortos and r < -th and blk != -1: p = -1; st = c[i] + al * a
        pos[i] = p
    ret = np.r_[0, c[1:] / c[:-1] - 1]
    pp = np.r_[0, pos[:-1]]
    g = pp * ret - COST * np.abs(np.diff(np.r_[0, pos]))  # coste en la vela del cambio
    g = g - SHORT_H * (pp < 0)
    return pd.Series(g, index=b.index), pd.Series(pos, index=b.index)

def main():
    activos = ['btc', 'eth', 'xrp', 'sol']
    R = {}; P = {}
    for a in activos:
        b = carga(a)
        for cortos in (True, False):
            for k in GRID:
                g, p = sim(b, *k, cortos=cortos)
                R[(a, cortos, k)] = g; P[(a, cortos, k)] = p
        R[(a, 'bh')] = pd.Series(np.r_[0, b.close.values[1:] / b.close.values[:-1] - 1], index=b.index)
        print('ok', a, len(b), file=sys.stderr)
    pd.to_pickle((R, P), '/home/claude/lab/at_series.pkl')

if __name__ == '__main__':
    main()
