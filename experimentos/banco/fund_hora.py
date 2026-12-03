"""Fase 4b(1): señal de financiación medida a la HORA REAL de entrada.
Para cada hora de entrada T (0, 8, 10, 14 h UTC): señal = financiación de las 24 h anteriores a T
(Deribit horaria sumada + Binance 8 h sumada, media de fuentes) < 0 -> comprar al precio de T, mantener H días
(salir a T + H*24 h; se renueva si la señal sigue). Comparado con la señal del 'día natural' (00-24 UTC del día anterior)
entrando a la misma hora T. BTC+ETH al 50 %. Coste 0,16 % ida y vuelta. Control: señal barajada por bloques de 20 días (300x).
Elección (T, H) no hace falta: H=1-2 viene del entreno del 02/12; se miran todas las T. Datos 2019-05..2023; 2026 no se mira.
Uso: [TS=0,1,2,3,4,6] [NSH=200] python fund_hora.py <dir datos con *_eur_1h, usdc_eur_1d.csv, externo/>  (03/12 15:05: TS elige las horas de entrada)
"""
import sys, os, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
D = sys.argv[1] if len(sys.argv) > 1 else 'd'
EXT = f'{D}/externo'
COST = 0.0016
PER = {'ent': ('2019-05-01', '2021-12-31'), '22': ('2022-01-01', '2022-12-31'), '23': ('2023-01-01', '2023-12-31')}
ASSETS = ['btc', 'eth']

def hourly(a):
    fs = sorted(os.listdir(f'{D}/{a}_eur_1h'))
    h = pd.concat([pd.read_csv(f'{D}/{a}_eur_1h/{f}', parse_dates=['ts']) for f in fs]).drop_duplicates('ts').set_index('ts')['close']
    h.index = h.index + pd.Timedelta(hours=1)          # índice = hora de cierre de la vela
    u = pd.read_csv(f'{D}/usdc_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']
    uu = u.reindex(h.index.normalize()).ffill().values
    return (h / uu).sort_index()

def funding_hourly(a):
    """serie horaria de financiación (por fuente, en la hora en que se cobra)"""
    out = []
    for src in ('binance', 'deribit'):
        p = f'{EXT}/funding_{src}_{a}.csv'
        if os.path.exists(p):
            f = pd.read_csv(p)
            f['ts'] = pd.to_datetime(f['ts'], utc=True, errors='coerce').dt.tz_localize(None)
            s = f.dropna().set_index('ts')['rate'].astype(float).resample('1h').sum(min_count=1)
            out.append(s.rename(src))
    return pd.concat(out, axis=1)

def signal(a, T, modo):
    """señal en el día d (entrada a d + T h). modo 'hora': 24 h anteriores a d+T; 'dia': día natural d-1 (00-24 UTC)."""
    fh = funding_hourly(a)
    days = pd.date_range('2019-05-02', '2024-01-05', freq='D')
    rows = {}
    for src in fh.columns:
        s = fh[src]
        # suma 24 h que termina (excluida) en t: rolling sobre horas [t-24h, t)
        r = s.rolling('24h', min_periods=1).sum()        # incluye t; usamos t-1h como último punto conocido
        cnt = s.notna().rolling('24h').sum()
        r[cnt < 2] = np.nan
        if modo == 'hora':
            t = days + pd.Timedelta(hours=T) - pd.Timedelta(hours=1)
        else:
            t = days - pd.Timedelta(hours=1)               # 23:00 del día anterior -> día natural completo
        rows[src] = r.reindex(t).values
    f = pd.DataFrame(rows, index=days).mean(axis=1)
    return (f < 0).fillna(False)

def sim(S, T, H, P):
    days = S[ASSETS[0]].index
    ret = pd.Series(0.0, index=days)
    for a in ASSETS:
        px = P[a].reindex(days + pd.Timedelta(hours=T)).ffill().values
        r = np.r_[np.nan, px[1:] / px[:-1] - 1]      # de d-1+T a d+T
        s = S[a].values; pos = np.zeros(len(s)); left = 0
        for i in range(len(s)):
            pos[i] = 1.0 if left > 0 else 0.0
            left = max(left - 1, 0)
            if s[i]: left = H
        w = pos / len(ASSETS)
        turn = np.abs(np.diff(np.r_[0, w]))
        ret += np.nan_to_num(w * r) - turn * COST / 2
    return ret

def stats(ret, d0, d1):
    x = ret[(ret.index >= d0) & (ret.index <= d1)]
    eq = (1 + x).cumprod(); yrs = len(x) / 365
    return dict(ret=eq.iloc[-1] ** (1 / yrs) - 1, dd=(1 - eq / eq.cummax()).max(), enj=None)

def shuffle(s, rng, B=20):
    v = s.values.copy(); bl = [v[i:i + B] for i in range(0, len(v), B)]; rng.shuffle(bl)
    return pd.Series(np.concatenate(bl)[:len(v)], index=s.index)

if __name__ == '__main__':
    P = {a: hourly(a) for a in ASSETS}
    NSH = int(os.environ.get('NSH', '300'))
    for modo in ('dia', 'hora'):
        for T in [int(x) for x in os.environ.get('TS','0,8,10,14').split(',')]:
            S = {a: signal(a, T, modo) for a in ASSETS}
            for H in (1, 2):
                ret = sim(S, T, H, P)
                real = {p: stats(ret, *PER[p]) for p in PER}
                rng = np.random.default_rng(0); az = []
                for _ in range(NSH):
                    Ss = {a: shuffle(S[a], rng) for a in ASSETS}
                    rr = sim(Ss, T, H, P); az.append([stats(rr, *PER[p])['ret'] for p in PER])
                az = np.array(az)
                txt = ' | '.join(f"{p} {real[p]['ret']*100:+.0f}% dd{real[p]['dd']*100:.0f} p{np.mean(az[:, j] >= real[p]['ret']):.2f}" for j, p in enumerate(PER))
                frac = np.mean([S[a].loc['2019-05-01':'2023-12-31'].mean() for a in ASSETS])
                print(f'{modo:4s} T={T:2d}h H={H} señal {frac*100:.0f}% días | {txt}', flush=True)
    ret = sim({a: pd.Series(True, index=S[ASSETS[0]].index) for a in ASSETS}, 8, 1, P)
    print('comprar siempre (T=8):', {p: round(stats(ret, *PER[p])['ret'], 3) for p in PER})
