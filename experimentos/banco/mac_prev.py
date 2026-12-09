"""Plan (09/12/2026), paso 1 del orden de Abril: ¿la bolsa de EE. UU. (Nasdaq, S&P 500), el VIX, el dólar, el bono a
10 años y el oro avisan de la dirección de las cripto a 1-7 días (sobre todo de las caídas, para los cortos)?
Mismo método que mapa_prev.py / ext_prev.py: entrar al cierre de t (USDC), salir al cierre de t+h, 0,10 % ida y vuelta +
interés de corto, operaciones sin solapar; pasa si acierta > 50 % y gana de media en 2018-21 Y en 2022 Y en 2023; bate si
además gana más que estar siempre de ese lado. Control: señales barajadas por bloques de 20 días (10 veces).
El dato de EE. UU. del día d se conoce al cierre de la vela cripto de d (la bolsa cierra a las 21-22 h UTC); con RETRASO=1
se usa el del día anterior (prueba de robustez). Solo datos hasta el 31/12/2023 (2026 no se mira).
Uso: python3 mac_prev.py <carpeta data (nombres cortos)> <carpeta data/externo>
"""
import sys, os, numpy as np, pandas as pd
EXT = sys.argv[2] if len(sys.argv) > 2 else 'data/externo'
sys.argv = sys.argv[:2]
import mapa_prev as M
M.H = [1, 2, 3, 4, 7]
idx = M.idx
LAG = int(os.environ.get('RETRASO', '0'))

def serie(*names):
    for n in names:
        p = f'{EXT}/{n}.csv'
        if os.path.exists(p):
            f = pd.read_csv(p)
            f.columns = ['date', 'v']
            s = f.assign(date=pd.to_datetime(f['date'])).set_index('date')['v'].astype(float).sort_index()
            s = s[~s.index.duplicated()]
            return s.reindex(s.index.union(idx)).ffill().reindex(idx).shift(LAG), s
    return None, None

NAS, NASr = serie('fred_nasdaqcom', 'yahoo_nasdaq')
SPX, _ = serie('yahoo_sp500', 'fred_sp500')
VIX, _ = serie('cboe_vix', 'fred_vixcls', 'yahoo_vix')
USD, _ = serie('yahoo_dolar', 'fred_dtwexbgs')
B10, _ = serie('fred_dgs10', 'yahoo_bono10')
ORO, _ = serie('yahoo_oro', 'paxg_1d')

def zs(s, n):
    return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()

def ret(s, n):
    return s / s.shift(n) - 1

def mac_signals(a):
    S = {}
    c = M.px[a]['close'].reindex(idx)
    base = M.signals(a)
    for nm, s in (('nas', NAS), ('spx', SPX)):
        if s is None: continue
        r1, r5, r20 = ret(s, 1), ret(s, 5), ret(s, 20)
        S[f'{nm}_cae1d>1.5'] = r1 < -0.015
        S[f'{nm}_sube1d>1.5'] = r1 > 0.015
        S[f'{nm}_cae5d>3'] = r5 < -0.03
        S[f'{nm}_sube5d>3'] = r5 > 0.03
        S[f'{nm}_bajo_m50'] = s < s.rolling(50).mean()
        S[f'{nm}_sobre_m50'] = s > s.rolling(50).mean()
        S[f'{nm}_bajo_m200'] = s < s.rolling(200).mean()
        S[f'{nm}_caida20>10'] = s / s.rolling(20).max() - 1 < -0.10
        # la cripto se ha quedado atrás / adelantado respecto a la bolsa en 5 días
        S[f'{nm}_cripto_rezagada5'] = (ret(c, 5) - r5) < -0.08
        S[f'{nm}_cripto_adelantada5'] = (ret(c, 5) - r5) > 0.08
        S[f'bajista50_y_{nm}_bajo_m50'] = base['bajista50'] & (s < s.rolling(50).mean())
        S[f'tend50_y_{nm}_sobre_m50'] = base['tend50'] & (s > s.rolling(50).mean())
    if VIX is not None:
        v = VIX
        S['vix>25'] = v > 25
        S['vix>30'] = v > 30
        S['vix<15'] = v < 15
        S['vix_sube20%_5d'] = ret(v, 5) > 0.20
        S['vix_cae20%_5d'] = ret(v, 5) < -0.20
        S['vix_z60>2'] = zs(v, 60) > 2
        S['vix_z60<-1'] = zs(v, 60) < -1
        S['bajista50_y_vix>25'] = base['bajista50'] & (v > 25)
        S['bajista50_y_vix_sube'] = base['bajista50'] & (ret(v, 5) > 0.15)
        S['tend50_y_vix<18'] = base['tend50'] & (v < 18)
    if USD is not None:
        S['dolar_sube5d>1'] = ret(USD, 5) > 0.01
        S['dolar_cae5d>1'] = ret(USD, 5) < -0.01
        S['dolar_sube20d>2'] = ret(USD, 20) > 0.02
        S['dolar_cae20d>2'] = ret(USD, 20) < -0.02
        S['bajista50_y_dolar_sube'] = base['bajista50'] & (ret(USD, 20) > 0.01)
    if B10 is not None:
        S['bono_sube20pb_5d'] = (B10 - B10.shift(5)) > 0.20
        S['bono_cae20pb_5d'] = (B10 - B10.shift(5)) < -0.20
        S['bono_sube40pb_20d'] = (B10 - B10.shift(20)) > 0.40
    if ORO is not None:
        S['oro_sube5d>2'] = ret(ORO, 5) > 0.02
        S['oro_cae5d>2'] = ret(ORO, 5) < -0.02
        if NAS is not None:
            S['susto_oro_sube_nas_cae'] = (ret(ORO, 5) > 0.01) & (ret(NAS, 5) < -0.02)
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}

def run(shuffle_seed=None):
    rows = []
    rng = np.random.default_rng(shuffle_seed) if shuffle_seed is not None else None
    for a in M.ACT:
        S = mac_signals(a)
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
                        _, _, bm = M.stats(pd.Series(sel, index=idx), f, side, h)
                        r[f'base_{pn}'] = bm
                    rows.append(r)
    R = pd.DataFrame(rows)
    R['datos'] = (R.n_ent >= 30) & (R.n_22 >= 8) & (R.n_23 >= 8)
    R['pasa'] = R.datos & (R.acierto_ent > .5) & (R.acierto_22 > .5) & (R.acierto_23 > .5) & \
        (R.media_ent > 0) & (R.media_22 > 0) & (R.media_23 > 0)
    R['bate'] = R.pasa & (R.media_ent > R.base_ent) & (R.media_22 > R.base_22) & (R.media_23 > R.base_23)
    return R

if __name__ == '__main__':
    for nm, s in (('nasdaq', NAS), ('sp500', SPX), ('vix', VIX), ('dolar', USD), ('bono10', B10), ('oro', ORO)):
        print(nm, None if s is None else (s.first_valid_index(), int(s.notna().sum())))
    R = run()
    R.to_csv(os.environ.get('OUT', 'mac_prev.csv'), index=False)
    print('combinaciones', len(R), 'con datos', int(R.datos.sum()), 'pasan', int(R.pasa.sum()), 'baten base', int(R.bate.sum()))
    print('por lado (pasan/baten):', {s: (int(R[R.lado == s].pasa.sum()), int(R[R.lado == s].bate.sum())) for s in 'LC'})
    az = []
    for s in range(10):
        Rs = run(shuffle_seed=s)
        az.append((int(Rs.pasa.sum()), int(Rs.bate.sum()), int(Rs[Rs.lado == 'C'].pasa.sum()), int(Rs[Rs.lado == 'C'].bate.sum())))
    print('azar (pasan, baten, pasan C, baten C):', az, 'media', np.mean(az, axis=0).round(1))
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
    cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'bate']
    print(R[R.pasa].sort_values(['lado', 'media_22'], ascending=False)[cols].round(4).to_string())
