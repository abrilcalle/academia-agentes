"""Fase 2b, segunda parte (30/11/2026 15:00): agente de corto plazo en HORAS con velas de 1 h y flujo de órdenes.
Pregunta: con señales de 1 h (impulso a 1-168 h, volatilidad, compresión, máximos/mínimos, volumen, hora y día,
relación con BTC, tendencia diaria y flujo de órdenes de BTC), ¿un modelo de árboles acierta la dirección de las
próximas H horas (4 / 8 / 24 / 48) lo bastante para ganar tras comisiones fuera del entreno (2022 y 2023)?
- Coste: 0,16 % ida y vuelta (USDC 0,05 % + deslizamiento 0,03 % por lado) + interés de corto 0,0023 %/h.
- Precios en USDC (EUR / USDC-EUR del día). Datos hasta el 31/12/2023.
- Elección de (H, lado, umbral) SOLO con validación cruzada por años 2019/2020/2021 dentro de 2018-21,
  purga de 7 días antes y después del bloque de prueba.
- Modelo final: entrenado con 2018-21 (hasta 7 días antes de 2022). Medido en 2022 y 2023 como cartera:
  100 €, una ranura por activo (E/n del saldo), sin solapar dentro de un activo, valor cada hora.
- Control de azar: mismo proceso con etiquetas desplazadas (SHIFT horas) -> lo que da la casualidad.
Uso: python3 f2h_cp.py <data> [SHIFT]  (SHIFT negativo = etiqueta de un futuro lejano; positivo filtraría el pasado)
"""
import sys, os, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

D = sys.argv[1]; SHIFT = int(sys.argv[2]) if len(sys.argv) > 2 else 0
COST = 0.0016; SINT = 0.000023
FIN = '2024-01-01'
ACT = os.environ.get('ACT', 'btc,eth,xrp').split(',')
HS = [4, 8, 24, 48]
THR = [0.50, 0.55, 0.60, 0.65]
EMB = 24 * 7
LADOS = os.environ.get('LADOS', 'L,S').split(',')

def load_dir(d):
    return pd.concat([pd.read_csv(f'{d}/{f}', parse_dates=['ts']) for f in sorted(os.listdir(d))]).drop_duplicates('ts').set_index('ts').sort_index()

usdc = pd.read_csv(f'{D}/usdc_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']
px = {}
for a in ACT + (['btc'] if 'btc' not in ACT else []):
    df = load_dir(f'{D}/{a}_eur_1h'); df = df[(df.index < FIN) & (df.index >= '2017-12-01')]
    u = usdc.reindex(df.index.floor('D')).ffill().values
    df[['open', 'high', 'low', 'close']] = df[['open', 'high', 'low', 'close']].div(u, axis=0)
    px[a] = df
idx = pd.date_range('2017-12-01', '2023-12-31 23:00', freq='h')
for a in px:
    px[a] = px[a].reindex(idx); px[a]['close'] = px[a]['close'].ffill()
fl = load_dir(f'{D}/btc_eur_flujo_1h').reindex(idx)
dfl = (fl['taker_buy'] / fl['volume'] - 0.5)

def feats(a):
    p = px[a]; c = p['close']; r = np.log(c).diff()
    v24 = r.rolling(24).std(); v168 = r.rolling(168).std()
    X = pd.DataFrame(index=idx)
    for n in [1, 2, 4, 8, 24, 72, 168]:
        X[f'r{n}'] = np.log(c / c.shift(n)) / (v168 * np.sqrt(n))
    X['volr'] = v24 / v168; X['vol168'] = v168
    X['volm'] = v168 / r.rolling(24 * 90).std()
    hi24 = p['high'].rolling(24).max(); lo24 = p['low'].rolling(24).min()
    hi168 = p['high'].rolling(168).max(); lo168 = p['low'].rolling(168).min()
    X['pos24'] = (c - lo24) / (hi24 - lo24); X['pos168'] = (c - lo168) / (hi168 - lo168)
    X['rng24'] = np.log(hi24 / lo24) / (v168 * np.sqrt(24))
    X['clv'] = (c - p['low']) / (p['high'] - p['low'])
    vol = p['volume']; X['volz'] = np.log1p(vol) - np.log1p(vol).rolling(168).mean()
    X['hora'] = idx.hour; X['dia'] = idx.dayofweek
    sma50d = c.rolling(24 * 50).mean(); X['d50d'] = c / sma50d - 1; X['pend50'] = sma50d / sma50d.shift(240) - 1
    X['d200d'] = c / c.rolling(24 * 200).mean() - 1
    cb = px['btc']['close']
    for n in [4, 24, 168]:
        X[f'btc{n}'] = np.log(cb / cb.shift(n)) / (v168 * np.sqrt(n))
        X[f'rel{n}'] = X[f'r{n}'] - X[f'btc{n}']
    for n in [1, 4, 24]:
        X[f'flujo{n}'] = dfl.rolling(n).mean()
    X['flujoz'] = X['flujo24'] - dfl.rolling(168).mean()
    return X, c

FX = {}; RET = {}
for a in ACT:
    X, c = feats(a)
    FX[a] = X
    lc = np.log(c)
    RET[a] = {H: (lc.shift(-H) - lc) for H in HS}

def label(a, H, lado):
    g = RET[a][H]
    net = (np.exp(g) - 1 - COST) if lado == 'L' else (np.exp(-g) - 1 - COST - SINT * H)
    if SHIFT:
        net = net.shift(SHIFT)
    return net

def stack(H, lado, mask_fn):
    Xs, ys, rs = [], [], []
    for a in ACT:
        net = label(a, H, lado); m = mask_fn(idx) & net.notna().values & FX[a]['r168'].notna().values
        Xs.append(FX[a][m]); ys.append((net[m] > 0).values); rs.append(net[m].values)
    return pd.concat(Xs), np.concatenate(ys), np.concatenate(rs)

def model():
    return HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.05, min_samples_leaf=200, random_state=0)

def sim_trades(prob, net, H, thr):
    """operaciones sin solapar dentro de un activo: entra si prob>thr y está libre"""
    out = []; t = 0; n = len(prob)
    p = prob; r = net
    while t < n:
        if p[t] > thr and np.isfinite(r[t]):
            out.append((t, r[t])); t += H
        else:
            t += 1
    return out

# ---------- validación cruzada dentro de 2018-21 ----------
yrs = np.array(idx.year)
res = []
for H in HS:
    for lado in LADOS:
        acc = {thr: [] for thr in THR}
        for yv in [2019, 2020, 2021]:
            ini = pd.Timestamp(f'{yv}-01-01'); fin = pd.Timestamp(f'{yv + 1}-01-01')
            tr = lambda ix: ((ix < ini - pd.Timedelta(hours=EMB + H)) | (ix >= fin + pd.Timedelta(hours=EMB))) & (ix >= '2018-01-01') & (ix < '2022-01-01')
            Xt, yt, _ = stack(H, lado, tr)
            m = model().fit(Xt, yt)
            for a in ACT:
                te = (idx >= ini) & (idx < fin)
                X = FX[a][te]; net = label(a, H, lado)[te].values
                ok = X['r168'].notna().values
                pr = np.full(len(X), 0.0); pr[ok] = m.predict_proba(X[ok])[:, 1]
                for thr in THR:
                    acc[thr] += [r for _, r in sim_trades(pr, net, H, thr)]
        for thr in THR:
            r = np.array(acc[thr])
            if len(r) >= 60:
                res.append(dict(H=H, lado=lado, thr=thr, n=len(r), hit=(r > 0).mean(), med=r.mean(), tot=r.sum()))
cv = pd.DataFrame(res)
print(f'== CV 2019-21 (SHIFT={SHIFT}) ==')
print(cv.sort_values('tot', ascending=False).head(12).to_string(index=False, float_format=lambda x: f'{x:.4f}'))

# ---------- elegir por lado la mejor combinación en CV (ganancia total) y medir fuera ----------
def cartera(trades_by_a, E, year):
    """100 €, una ranura por activo de E/n del saldo al entrar; se cuenta al cerrar (aprox. semanal por fecha de cierre)"""
    ev = []
    for a, tr in trades_by_a.items():
        for t, r, H in tr:
            ev.append((t + H, t, r))
    ev.sort()
    eq = 1.0; curve = []
    nA = len(trades_by_a)
    for tc, t0, r in ev:
        eq *= 1 + E / nA * r
        curve.append((idx[min(tc, len(idx) - 1)], eq))
    if not curve:
        return 0, 0, 0, 0
    s = pd.Series([c for _, c in curve], index=[d for d, _ in curve])
    s = s[~s.index.duplicated(keep='last')]
    ends = pd.date_range(f'{year}-01-01', f'{year + 1}-01-01', freq='7D')
    pos = s.index.searchsorted(ends, side='right') - 1
    w = np.array([1.0 if k < 0 else s.iloc[k] for k in pos])
    wr = np.diff(w)
    dd = min(0.0, (s / s.cummax() - 1).min())
    return eq - 1, (wr > 0).mean(), -dd, len(ev)

for lado in LADOS:
    c = cv[cv.lado == lado]
    if c.empty:
        print(lado, 'sin combinaciones'); continue
    best = c.sort_values('tot', ascending=False).iloc[0]
    H, thr = int(best.H), float(best.thr)
    Xt, yt, _ = stack(H, lado, lambda ix: (ix >= '2018-01-01') & (ix < pd.Timestamp('2022-01-01') - pd.Timedelta(hours=EMB + H)))
    m = model().fit(Xt, yt)
    print(f'\n== {lado}: elegido en CV H={H} h, umbral {thr} (CV: n={int(best.n)} acierto {best.hit:.3f} media {best.med * 100:.3f} %) ==')
    for year in [2022, 2023]:
        te = (idx >= f'{year}-01-01') & (idx < f'{year + 1}-01-01')
        tba = {}; allr = []; base = []
        for a in ACT:
            X = FX[a][te]; net = label(a, H, lado)[te].values; ok = X['r168'].notna().values
            pr = np.zeros(len(X)); pr[ok] = m.predict_proba(X[ok])[:, 1]
            tr = sim_trades(pr, net, H, thr); off = int(np.argmax(te)); tba[a] = [(t + off, r, H) for t, r in tr]; allr += [r for _, r in tr]
            base += [r for _, r in sim_trades(np.ones(len(X)), net, H, 0.5)]
        allr = np.array(allr); base = np.array(base)
        line = f'  {year}: n={len(allr)} acierto {np.mean(allr > 0) if len(allr) else 0:.3f} media {allr.mean() * 100 if len(allr) else 0:.3f} % | siempre: acierto {np.mean(base > 0):.3f} media {base.mean() * 100:.3f} %'
        for E in [0.3, 0.5, 1.0]:
            g, wk, dd, nn = cartera(tba, E, year)
            line += f' | E{int(E * 100)}: {g * 100:+.1f} % sem {wk * 100:.0f} % caída {dd * 100:.0f} %'
        print(line)
    # informativo: todos los umbrales en validación (no se usa para elegir)
    for year in [2022, 2023]:
        te = (idx >= f'{year}-01-01') & (idx < f'{year + 1}-01-01'); s = []
        for thr2 in THR:
            rr = []
            for a in ACT:
                X = FX[a][te]; net = label(a, H, lado)[te].values; ok = X['r168'].notna().values
                pr = np.zeros(len(X)); pr[ok] = m.predict_proba(X[ok])[:, 1]
                rr += [r for _, r in sim_trades(pr, net, H, thr2)]
            rr = np.array(rr); s.append(f'{thr2}: n={len(rr)} {np.mean(rr > 0) if len(rr) else 0:.3f} {rr.mean() * 100 if len(rr) else 0:+.3f} %')
        print(f'  (info {year}, mismo H) ' + ' · '.join(s))
