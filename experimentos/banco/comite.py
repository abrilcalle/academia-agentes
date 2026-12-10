"""Plan (10/12/2026 15:05), paso 4 del orden de Abril: el COMITÉ POR MERCADO.
Un solo modelo por mercado y plazo que junta (a) los patrones del mapa (mapa_prev.signals + rentabilidades normalizadas),
(b) el voto de los agentes examinados de ese mercado y de todo el mercado (exposición al cierre con su signo: alza +, corto -,
cuántos están dentro, probabilidad media de sus operaciones abiertas) y (c) los datos externos ya descargados
(VIX, oro/PAXG, miedo/codicia, financiación de futuros, cadena Coin Metrics, stablecoins), con el dato del DÍA ANTERIOR
para los externos (sin mirar el futuro).
Entrena con 2018-03 -> 2021-12 (hueco de 7 días), mide en 2022 y 2023 por separado. Alza y corto, plazos 1/2/3/4/7 días,
entrada al cierre de t, salida al cierre de t+h, 0,10 % ida y vuelta + interés de corto, operaciones sin solapar.
Controles: (1) solo patrones (lo que ya se probó en la fase 1), (2) "azar": los bloques de agentes y externos desplazados
365 días (misma forma, sin relación con ese día), (3) estar siempre de ese lado.
Aviso: los agentes de mat18.pkl son los examinados hoy; parte de su examen usa 2022-23, así que su voto en 2022-23 puede
estar favorecido (si el comité gana solo con agentes, hay que desconfiar).
Uso: python3 comite.py <carpeta data> <carpeta data/externo> <mat18.pkl>
"""
import sys, os, pickle, numpy as np, pandas as pd
EXT = sys.argv[2]; MAT = sys.argv[3]
sys.argv = sys.argv[:2]
import mapa_prev as M
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
idx = M.idx
HS = [1, 2, 3, 4, 7]
mat = pickle.load(open(MAT, 'rb'))
mdays = pd.DatetimeIndex(pd.to_datetime(mat['days']))
info = mat['info']; E = mat['E']; P = mat['P']
SIG = np.array([(-1 if i['short'] else i['side']) for i in info], float)
ACTN = {'btc': 'BTC-EUR', 'eth': 'ETH-EUR', 'xrp': 'XRP-EUR', 'sol': 'SOL-EUR'}

def votos(a=None):
    sel = np.array([a is None or i['activo'] == ACTN[a] for i in info])
    e = E[sel]; s = SIG[sel][:, None]; p = P[sel]
    act = e > 0.05
    X = pd.DataFrame(index=mdays)
    tag = 'mk' if a else 'all'
    X[f'{tag}_voto'] = (e * s).mean(0)
    X[f'{tag}_alza_dentro'] = (act & (s > 0)).sum(0) / max(1, (s[:, 0] > 0).sum())
    X[f'{tag}_corto_dentro'] = (act & (s < 0)).sum(0) / max(1, (s[:, 0] < 0).sum())
    X[f'{tag}_dentro'] = act.mean(0)
    pp = np.where(act & (p > 0), p, np.nan)
    with np.errstate(all='ignore'):
        X[f'{tag}_p_media'] = np.nanmean(pp, 0)
        X[f'{tag}_p_alza'] = np.nanmean(np.where(s > 0, pp, np.nan), 0)
        X[f'{tag}_p_corto'] = np.nanmean(np.where(s < 0, pp, np.nan), 0)
    X[f'{tag}_voto_d3'] = X[f'{tag}_voto'] - X[f'{tag}_voto'].shift(3)
    X.index = X.index.normalize()
    return X.reindex(idx.normalize()).set_axis(idx)

def serie(n):
    p = f'{EXT}/{n}.csv'
    if not os.path.exists(p): return None
    f = pd.read_csv(p); f.columns = ['date', 'v'][:len(f.columns)] if len(f.columns) == 2 else f.columns
    t = pd.to_datetime(f.iloc[:, 0]); v = f.iloc[:, 1].astype(float)
    s = pd.Series(v.values, index=t).sort_index()
    s = s.groupby(s.index.normalize()).mean()  # financiación horaria -> media del día
    return s.reindex(s.index.union(idx)).ffill(limit=3).reindex(idx).shift(1)  # dato del día anterior

zs = lambda s, n: (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()

def externos(a):
    X = pd.DataFrame(index=idx)
    v = serie('cboe_vix')
    if v is not None: X['vix'] = v; X['vix_z60'] = zs(v, 60); X['vix_r5'] = v / v.shift(5) - 1
    o = serie('paxg_1d')
    if o is not None: X['oro_r7'] = o / o.shift(7) - 1
    g = serie('fng_1d')
    if g is not None: X['fng'] = g; X['fng_d3'] = g - g.shift(3)
    for nm in (f'funding_deribit_{a}', f'funding_binance_{a}'):
        f = serie(nm)
        if f is not None: X[nm[:16]] = f; X[nm[:16] + '_z30'] = zs(f, 30)
    fi, fo = serie(f'cm_{a}_FlowInExNtv'), serie(f'cm_{a}_FlowOutExNtv')
    if fi is not None and fo is not None:
        net = fi - fo; X['exch_neta_z'] = zs(net, 90); X['exch_neta7_z'] = zs(net.rolling(7).sum(), 90)
    sx = serie(f'cm_{a}_SplyExNtv')
    if sx is not None: X['saldo_exch_r7'] = sx / sx.shift(7) - 1
    mv = serie(f'cm_{a}_CapMVRVCur')
    if mv is not None: X['mvrv'] = mv; X['mvrv_z365'] = zs(mv, 365)
    ad = serie(f'cm_{a}_AdrActCnt')
    if ad is not None: X['dir_z60'] = zs(ad, 60)
    st = serie('llama_stables')
    if st is not None: X['stables_r7'] = st / st.shift(7) - 1; X['stables_r30'] = st / st.shift(30) - 1
    return X

def patrones(a):
    X = pd.DataFrame(M.signals(a)).astype(float)
    c = M.px[a]['close'].reindex(idx); r = c.pct_change()
    for n in [1, 3, 7, 14, 28]:
        X[f'r{n}'] = c.pct_change(n) / (r.rolling(20).std() * np.sqrt(n))
    return X

VALL = votos(None)
rows = []
for a in M.ACT:
    X0 = patrones(a); V = pd.concat([votos(a), VALL], axis=1); Z = externos(a)
    var = {'patrones': X0,
           'agentes': pd.concat([X0, V], axis=1),
           'externos': pd.concat([X0, Z], axis=1),
           'comite': pd.concat([X0, V, Z], axis=1),
           'comite_azar': pd.concat([X0, V.shift(365), Z.shift(365)], axis=1)}
    for h in HS:
        f = M.fwd(a, h)
        yL = (f - M.COST > 0).astype(int); yC = (-f - M.COST - M.SHORT_INT * h > 0).astype(int)
        ok = f.notna() & X0.notna().all(axis=1) & V.notna().any(axis=1)
        tr = ok & (idx >= '2018-03-01') & (idx <= pd.Timestamp('2021-12-31') - pd.Timedelta(days=h + 3))
        if tr.sum() < 300: continue
        for vn, X in var.items():
            for side, y in (('L', yL), ('C', yC)):
                m = HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=0.05, min_samples_leaf=40, random_state=0).fit(X[tr], y[tr])
                for yr in (2022, 2023):
                    te = ok & (idx.year == yr)
                    p = m.predict_proba(X[te])[:, 1]; ft = f[te].values
                    net = ft - M.COST if side == 'L' else -ft - M.COST - M.SHORT_INT * h
                    try: auc = roc_auc_score(y[te], p)
                    except ValueError: auc = np.nan
                    for th in (0.5, 0.55, 0.6):
                        pos = np.flatnonzero(p > th); keep = []; nxt = -1
                        for q in pos:
                            if q >= nxt: keep.append(q); nxt = q + h
                        x = net[keep]
                        # siempre de ese lado, sin solapar
                        xs = net[::h]
                        rows.append(dict(var=vn, act=a, h=h, lado=side, año=yr, umbral=th, auc=auc, n=len(x),
                                         acierto=(x > 0).mean() if len(x) else np.nan, media=x.mean() if len(x) else np.nan,
                                         total=x.sum() if len(x) else 0.0, siempre=xs.mean()))
        print(a, h, flush=True)
R = pd.DataFrame(rows); R.to_csv('comite.csv', index=False)
print('\nAUC media (2022 / 2023) por variante y lado:')
print(R[R.umbral == 0.5].pivot_table(index=['var', 'lado'], columns='año', values='auc', aggfunc='mean').round(3))
print('\nPasa = acierto > 50 % y media > 0 en 2022 Y 2023 (n>=8 cada año); bate = además media > siempre de ese lado')
W = R.pivot_table(index=['var', 'act', 'h', 'lado', 'umbral'], columns='año', values=['n', 'acierto', 'media', 'siempre', 'total']).reset_index()
W.columns = ['_'.join(str(c) for c in cc if c != '') for cc in W.columns]
ps = (W.n_2022 >= 8) & (W.n_2023 >= 8) & (W.acierto_2022 > .5) & (W.acierto_2023 > .5) & (W.media_2022 > 0) & (W.media_2023 > 0)
bt = ps & (W.media_2022 > W.siempre_2022) & (W.media_2023 > W.siempre_2023)
W['pasa'] = ps; W['bate'] = bt
print(W.groupby(['var', 'lado'])[['pasa', 'bate']].sum())
print('\nSuma de ganancia (en % por operación sumado, umbral 0,55) por variante:')
print(R[R.umbral == 0.55].pivot_table(index=['var', 'lado'], columns='año', values='total', aggfunc='sum').round(2))
print('\nAcierto medio ponderado (umbral 0,55):')
g = R[(R.umbral == 0.55) & (R.n > 0)].assign(w=lambda d: d.acierto * d.n)
print((g.groupby(['var', 'lado', 'año']).w.sum() / g.groupby(['var', 'lado', 'año']).n.sum()).unstack().round(3))
print(W[W.bate & (W['var'] == 'comite')].to_string())
