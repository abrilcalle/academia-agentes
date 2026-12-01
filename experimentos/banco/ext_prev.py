"""Fase 4b(1): ¿la financiación de futuros (BitMEX/Binance) o el miedo/codicia (alternative.me)
dan ventaja de dirección a 1-4 días, en alza o en corto, en el entreno 2018-21 Y en 2022 Y en 2023?
Mismo método que mapa_prev.py (fase 1): entrar al cierre de t (precio USDC), salir al cierre de t+h,
0,10 % ida y vuelta + interés de corto, operaciones sin solapar. Control de azar: señales barajadas por
bloques de 20 días (10 veces). Además, el modelo de árboles de la fase 1 con y sin estas señales.
Solo datos hasta el 31/12/2023 (2026 no se mira).
Uso: python3 ext_prev.py <carpeta data (nombres cortos)> <carpeta data/externo>
"""
import sys, os, numpy as np, pandas as pd
sys.argv = [sys.argv[0], sys.argv[1]] + sys.argv[2:]
EXT = sys.argv[2] if len(sys.argv) > 2 else 'data/externo'
sys.argv = sys.argv[:2]
import mapa_prev as M

idx = M.idx

def daily_funding(asset):
    """suma de la financiación de un día (UTC) -> lo que paga un largo en ese día; conocida al cierre"""
    out = []
    for src in ('bitmex', 'binance', 'deribit'):
        p = f'{EXT}/funding_{src}_{asset}.csv'
        if os.path.exists(p):
            f = pd.read_csv(p)
            f['ts'] = pd.to_datetime(f['ts'], utc=True, errors='coerce').dt.tz_localize(None)
            s = f.dropna().set_index('ts')['rate'].astype(float).resample('1D').sum(min_count=1)
            out.append(s.rename(src))
    if not out:
        return None
    df = pd.concat(out, axis=1)
    return df.mean(axis=1).reindex(idx)   # media de las fuentes que haya ese día

def fng():
    p = f'{EXT}/fng_1d.csv'
    if not os.path.exists(p):
        return None
    f = pd.read_csv(p, parse_dates=['date']).set_index('date')['value'].astype(float)
    return f.reindex(idx)

FNG = fng()
_fs = [f for f in (daily_funding(a) for a in M.ACT) if f is not None]
FB = pd.concat(_fs, axis=1).mean(axis=1) if _fs else None   # financiación media del mercado (las que haya)

def zs(s, n):
    return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()

def ext_signals(a):
    S = {}
    fa = daily_funding(a)
    for name, f in (('fa', fa), ('fb', FB)):
        if f is None:
            continue
        f7 = f.rolling(3).mean()
        z30 = zs(f, 30); z90 = zs(f, 90)
        q = f.rolling(365, min_periods=120).rank(pct=True)
        S[f'{name}_neg'] = f < 0
        S[f'{name}_alta'] = f > 0.0003 * 3          # > 0,03 % por 8 h de media
        S[f'{name}_z30_alto'] = z30 > 2
        S[f'{name}_z30_bajo'] = z30 < -2
        S[f'{name}_z90_alto'] = z90 > 2
        S[f'{name}_z90_bajo'] = z90 < -1.5
        S[f'{name}_q_alto'] = q > .9
        S[f'{name}_q_bajo'] = q < .1
        S[f'{name}_sube3'] = f7 > f7.shift(3) * 1.5
        S[f'{name}_cae3'] = f7 < f7.shift(3) * .5
    if FNG is not None:
        g = FNG
        S['fng_<20'] = g < 20
        S['fng_<25'] = g < 25
        S['fng_>75'] = g > 75
        S['fng_>80'] = g > 80
        S['fng_cae15'] = g - g.shift(3) < -15
        S['fng_sube15'] = g - g.shift(3) > 15
        S['fng_z30_alto'] = zs(g, 30) > 1.5
        S['fng_z30_bajo'] = zs(g, 30) < -1.5
        # combinadas con la tendencia (pieza del equipo)
        base = M.signals(a)
        S['tend50_y_fng<25'] = base['tend50'] & (g < 25)
        S['tend50_y_fng>75'] = base['tend50'] & (g > 75)
        S['bajista50_y_fng>60'] = base['bajista50'] & (g > 60)
    c = M.px[a]['close'].reindex(idx)
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}

def run(shuffle_seed=None):
    rows = []
    rng = np.random.default_rng(shuffle_seed) if shuffle_seed is not None else None
    for a in M.ACT:
        S = ext_signals(a)
        for h in M.H:
            f = M.fwd(a, h)
            for k, s in S.items():
                if rng is not None:
                    v = s.values.copy(); n = len(v); B = 20
                    blocks = [v[i:i + B] for i in range(0, n, B)]
                    rng.shuffle(blocks); s = pd.Series(np.concatenate(blocks)[:n], index=s.index)
                for side in 'LC':
                    r = {'act': a, 'h': h, 'senal': k, 'lado': side}
                    for pn, (d0, d1) in M.PER.items():
                        sel = (idx >= d0) & (idx <= d1)
                        n, hit, mu = M.stats(s & sel, f, side, h)
                        r[f'n_{pn}'] = n; r[f'acierto_{pn}'] = hit; r[f'media_{pn}'] = mu
                        sel2 = pd.Series(sel, index=idx)
                        _, _, bm = M.stats(sel2, f, side, h)
                        r[f'base_{pn}'] = bm
                    rows.append(r)
    R = pd.DataFrame(rows)
    R['datos'] = (R.n_ent >= 30) & (R.n_22 >= 8) & (R.n_23 >= 8)
    R['pasa'] = R.datos & (R.acierto_ent > .5) & (R.acierto_22 > .5) & (R.acierto_23 > .5) & \
        (R.media_ent > 0) & (R.media_22 > 0) & (R.media_23 > 0)
    R['bate'] = R.pasa & (R.media_ent > R.base_ent) & (R.media_22 > R.base_22) & (R.media_23 > R.base_23)
    return R

if __name__ == '__main__':
    print('miedo/codicia:', None if FNG is None else (FNG.first_valid_index(), FNG.notna().sum()))
    for a in M.ACT:
        f = daily_funding(a)
        print('financiación', a, None if f is None else (f.first_valid_index(), int(f.notna().sum())))
    R = run()
    R.to_csv(os.environ.get('OUT', 'ext_prev.csv'), index=False)
    print('combinaciones', len(R), 'con datos', int(R.datos.sum()), 'pasan', int(R.pasa.sum()), 'baten base', int(R.bate.sum()))
    az = []
    for s in range(10):
        Rs = run(shuffle_seed=s)
        az.append((int(Rs.pasa.sum()), int(Rs.bate.sum())))
    print('azar (pasan, baten):', az, 'media', np.mean(az, axis=0).round(1))
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
    cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'bate']
    print(R[R.pasa].sort_values('media_22', ascending=False)[cols].round(4).to_string())
