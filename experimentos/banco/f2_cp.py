"""Fase 2 (30/11/2026 10:00): agente de corto plazo de ALZA con modelo de árboles y etiquetas de triple barrera.
- Señales: las del mapa de la fase 1 (mapa_prev.signals) + subidas normalizadas por volatilidad.
- Etiqueta triple barrera: entrar al cierre de t; objetivo = +k*vol*sqrt(h), stop = -k*vol*sqrt(h), tiempo = h días.
  Si en el mismo día se tocan las dos, cuenta el stop (prudente). y = 1 si la operación gana tras comisiones.
- Elección de (h, k, umbral) SOLO con validación cruzada con huecos dentro de 2018-21 (pliegos = años, purga de 10 días).
- Modelo final entrenado en 2018-21 (hasta 10 días antes de 2022), medido en 2022 y 2023 como cartera:
  100 €, máximo en juego E (30/50/70 %), una ranura por activo (E/4 del saldo), sin solapar dentro de un activo.
- Control: el mismo proceso con las etiquetas desplazadas en el tiempo (señales que no corresponden) -> lo que da el azar.
Uso: python3 f2_cp.py <data> [pooled|activo] [SHIFT]
"""
import sys, os, numpy as np, pandas as pd
D = sys.argv[1]; MODO = sys.argv[2] if len(sys.argv) > 2 else 'pooled'; SHIFT = int(sys.argv[3]) if len(sys.argv) > 3 else 0
sys.argv = sys.argv[:2]
import mapa_prev as M
from sklearn.ensemble import HistGradientBoostingClassifier

COST = M.COST
ACT = M.ACT
idx = M.idx

def feats(a):
    S = M.signals(a)
    X = pd.DataFrame(S).astype(float)
    c = M.px[a]['close'].reindex(idx); r = c.pct_change()
    v = r.rolling(20).std()
    for n in [1, 3, 7, 14, 28]:
        X[f'r{n}'] = c.pct_change(n) / (v * np.sqrt(n))
    X['vol20'] = v / r.rolling(250).std()
    X['d_sma50'] = c / c.rolling(50).mean() - 1
    X['d_sma200'] = c / c.rolling(200).mean() - 1
    return X, v

def barrier(a, h, k, vol):
    """devuelve (ret neto, días que dura) de la operación de alza con triple barrera, entrando al cierre de cada día"""
    p = M.px[a].reindex(idx); c = p['close'].values; hi = p['high'].values; lo = p['low'].values
    n = len(c); ret = np.full(n, np.nan); dur = np.full(n, np.nan)
    w = (k * vol.values * np.sqrt(h))
    for t in range(n - h):
        if not np.isfinite(c[t]) or not np.isfinite(w[t]):
            continue
        tp = c[t] * (1 + w[t]); sl = c[t] * (1 - w[t]); res = None
        for j in range(1, h + 1):
            if not np.isfinite(lo[t + j]):
                break
            if lo[t + j] <= sl:
                res = (sl / c[t] - 1, j); break
            if hi[t + j] >= tp:
                res = (tp / c[t] - 1, j); break
        if res is None:
            if not np.isfinite(c[t + h]):
                continue
            res = (c[t + h] / c[t] - 1, h)
        ret[t] = res[0] - COST; dur[t] = res[1]
    return pd.Series(ret, index=idx), pd.Series(dur, index=idx)

class mk:
    def fit(self, X, y):
        self.c = [c for c in X.columns if X[c].nunique() > 1]
        self.m = HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=0.05, min_samples_leaf=40, random_state=0).fit(X[self.c], y)
        return self
    def predict_proba(self, X):
        return self.m.predict_proba(X[self.c])

F = {a: feats(a) for a in ACT}
HS = [2, 3, 4]; KS = [float(x) for x in os.environ.get('KS', '1.0,1.5,2.0').split(',')]; THS = [0.5, 0.55, 0.6, 0.65]
TR_END = pd.Timestamp('2021-12-31') - pd.Timedelta(days=10)

def build(h, k):
    rows = []
    for ai, a in enumerate(ACT):
        X, v = F[a]
        ret, dur = barrier(a, h, k, v)
        X = X.copy()
        if MODO == 'pooled':
            for b in ACT: X[f'es_{b}'] = float(a == b)
        y = (ret > 0).astype(float)
        if SHIFT:  # control: etiquetas desplazadas SHIFT*37 días (señales que no les corresponden)
            y = y.shift(SHIFT * 37); ret_l = ret.shift(SHIFT * 37)
        else:
            ret_l = ret
        if os.environ.get('PUERTA') == 'tend50':
            ret = ret.where(X['tend50'] > 0); ret_l = ret_l.where(X['tend50'] > 0); y = y.where(X['tend50'] > 0)
        df = X.assign(y=y, ret=ret, ret_l=ret_l, dur=dur, act=a, t=idx)
        df = df[X.notna().all(axis=1) & ret.notna() & ret_l.notna()]
        rows.append(df)
    return pd.concat(rows)

def cv_score(df, h):
    """validación cruzada con huecos dentro de 2018-21: pliego = año, purga 10 días a cada lado"""
    tr = df[(df.t >= '2018-03-01') & (df.t <= TR_END)]
    fc = [c for c in df.columns if c not in ('y', 'ret', 'ret_l', 'dur', 'act', 't')]
    out = {th: [] for th in THS}
    for y in [2019, 2020, 2021]:   # 2018 solo como entreno (el primer año tiene pocas filas con sma200)
        te = tr[tr.t.dt.year == y]
        lo_, hi_ = pd.Timestamp(f'{y}-01-01') - pd.Timedelta(days=10), pd.Timestamp(f'{y}-12-31') + pd.Timedelta(days=10)
        fi = tr[(tr.t < lo_) | (tr.t > hi_)]
        groups = [('all', fi, te)] if MODO == 'pooled' else [(a, fi[fi.act == a], te[te.act == a]) for a in ACT]
        for g, fi_g, te_g in groups:
            if len(fi_g) < 200 or len(te_g) < 30:
                continue
            m = mk().fit(fi_g[fc], fi_g.y)
            p = m.predict_proba(te_g[fc])[:, 1]
            for th in THS:
                sel = te_g[p > th]
                out[th].append(nonoverlap(sel, h).ret.values)
    return {th: np.concatenate(v) if v else np.array([]) for th, v in out.items()}

def nonoverlap(sel, h):
    keep = []
    for a, g in sel.groupby('act'):
        nxt = pd.Timestamp('1900-01-01')
        for i, r in g.sort_values('t').iterrows():
            if r.t >= nxt:
                keep.append(r); nxt = r.t + pd.Timedelta(days=int(r.dur))
    return pd.DataFrame(keep) if keep else sel.iloc[:0]

def fit_predict(df):
    fc = [c for c in df.columns if c not in ('y', 'ret', 'ret_l', 'dur', 'act', 't')]
    tr = df[(df.t >= '2018-03-01') & (df.t <= TR_END)]
    te = df[df.t >= '2022-01-01'].copy()
    if MODO == 'pooled':
        te['p'] = mk().fit(tr[fc], tr.y).predict_proba(te[fc])[:, 1]
    else:
        te['p'] = np.nan
        for a in ACT:
            ta = tr[tr.act == a]
            if len(ta) < 200: continue
            te.loc[te.act == a, 'p'] = mk().fit(ta[fc], ta.y).predict_proba(te.loc[te.act == a, fc])[:, 1]
    return te

CL = {a: M.px[a]['close'].reindex(idx) for a in ACT}

def cartera(te, th, E, y0, y1):
    """simula 100 € con una ranura por activo de E/4 del saldo; devuelve curva diaria"""
    days = idx[(idx >= y0) & (idx <= y1)]
    sig = te[(te.p > th) & (te.t >= y0) & (te.t <= y1)].set_index(['t', 'act'])
    cash = 100.0; pos = {}; curve = []
    for d in days:
        # cerrar las que terminan hoy
        for a in list(pos):
            if pos[a]['fin'] <= d:
                cash += pos[a]['inv'] * (1 + pos[a]['ret']); del pos[a]
        eq = cash + sum(p['inv'] for p in pos.values())  # valor a coste (aprox.)
        # valor de mercado aproximado para la curva: a coste + parte del resultado si acaba hoy (simple)
        for a in ACT:
            if a in pos or (d, a) not in sig.index: continue
            r = sig.loc[(d, a)]
            inv = min(eq * E / 4, cash)
            if inv <= 0: continue
            cash -= inv; pos[a] = dict(inv=inv, ret=float(r.ret), fin=d + pd.Timedelta(days=int(r.dur)), c0=CL[a][d])
        curve.append((d, cash + sum(p['inv'] * CL[a][d] / p['c0'] for a, p in pos.items())))
    s = pd.Series(dict(curve))
    return s

def met(s):
    w = s.resample('W').last(); wr = w.pct_change().dropna()
    dd = (s / s.cummax() - 1).min()
    return dict(ret=s.iloc[-1] / 100 - 1, dd=dd, semanas_verde=(wr > 0).mean(), semanas_rojo=(wr < 0).mean())

if __name__ == '__main__':
    res = []
    best = None
    for h in HS:
        for k in KS:
            df = build(h, k)
            cv = cv_score(df, h)
            for th, x in cv.items():
                sc = (x.sum() if os.environ.get('CRIT','suma') == 'suma' else (x.mean() if len(x) >= 150 else -9)) if len(x) else -9   # ganancia total en CV (suma de operaciones)
                res.append(dict(h=h, k=k, th=th, n=len(x), acierto=(x > 0).mean() if len(x) else np.nan, media=x.mean() if len(x) else np.nan, cv_suma=sc))
                if best is None or sc > best[0]: best = (sc, h, k, th)
    R = pd.DataFrame(res)
    pd.set_option('display.width', 200)
    print(f'MODO={MODO} SHIFT={SHIFT}')
    print(R.round(4).to_string())
    sc, h, k, th = best
    print('elegido en CV 2019-21:', dict(h=h, k=k, th=th, cv_suma=round(sc, 3)))
    df = build(h, k); te = fit_predict(df)
    out = []
    for y in ['2022', '2023']:
        sel = te[(te.t.dt.year == int(y)) & (te.p > th)]
        for th2 in THS:
            x2 = nonoverlap(te[(te.t.dt.year == int(y)) & (te.p > th2)], h).ret.values
            print('  info', y, 'umbral', th2, 'n', len(x2), 'acierto', round((x2 > 0).mean(), 3) if len(x2) else None, 'media', round(x2.mean(), 4) if len(x2) else None)
        x = nonoverlap(sel, h).ret.values
        r = dict(año=y, n=len(x), acierto=(x > 0).mean() if len(x) else np.nan, media=x.mean() if len(x) else np.nan)
        for E in [0.3, 0.5, 0.7, 1.0]:
            m = met(cartera(te, th, E, pd.Timestamp(f'{y}-01-01'), pd.Timestamp(f'{y}-12-31')))
            r.update({f'E{int(E*100)}_ret': m['ret'], f'E{int(E*100)}_dd': m['dd'], f'E{int(E*100)}_semV': m['semanas_verde'], f'E{int(E*100)}_semR': m['semanas_rojo']})
        out.append(r)
    O = pd.DataFrame(out)
    print(O.round(3).to_string())
    O.assign(h=h, k=k, th=th, modo=MODO, shift=SHIFT).to_csv(f"f2_{MODO}_{SHIFT}_{os.environ.get('CRIT','suma')}.csv", index=False)
