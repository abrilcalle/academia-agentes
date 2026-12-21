"""21/12/2026 15:05: ¿la SOBREEXTENSIÓN avisa de la dirección? Generaliza la única pista del detector de régimen de las
10:05 (XRP en «subida fuerte» -> corto 2-3 días) a los 4 mercados y a una familia de reglas de reversión:
  corto tras subidón: distancia a la media de 50 > X, subida de 20 días > Y, subida de 5 días > Z, RSI14 > R,
  cierre sobre la banda de Bollinger (20, k), y las mismas «con primer día de giro» (cierre < cierre anterior);
  espejo para el alza (rebote tras desplome).
Mismo método que mapa_prev/mac_prev (pasa: acierta > 50 % y gana de media en 2018-21, 2022 y 2023, comisión 0,10 %
+ interés de corto; control: señales barajadas por bloques de 20 días). Además, robustez con ENTRADA REAL: entrar
10 h después del cierre (como el sistema, que decide con GitHub a las 08-12 h) con velas de 1 h.
Solo datos hasta el 31/12/2023 (2026 no se mira).
Uso: python3 sobreext_prev.py <carpeta data>"""
import sys, os, numpy as np, pandas as pd
import mapa_prev as M
M.H = [1, 2, 3, 4, 7]; idx = M.idx
D = M.D

def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n).mean(); v = (-d.clip(upper=0)).ewm(alpha=1 / n).mean()
    return 100 - 100 / (1 + u / v)

def sig(a):
    c = M.px[a]['close'].reindex(idx); S = {}
    d50 = c / c.rolling(50).mean() - 1; r20 = c / c.shift(20) - 1; r5 = c / c.shift(5) - 1; R = rsi(c)
    m20 = c.rolling(20).mean(); s20 = c.rolling(20).std(); giro_b = c < c.shift(1); giro_a = c > c.shift(1)
    base = {}
    for x in (0.10, 0.15, 0.20, 0.30):
        base[f'd50>{x}'] = d50 > x; base[f'd50<-{x}'] = d50 < -x
    for y in (0.15, 0.25, 0.40):
        base[f'r20>{y}'] = r20 > y; base[f'r20<-{y}'] = r20 < -y
    for z in (0.10, 0.20):
        base[f'r5>{z}'] = r5 > z; base[f'r5<-{z}'] = r5 < -z
    for r in (75, 80, 85):
        base[f'rsi>{r}'] = R > r; base[f'rsi<{100 - r}'] = R < 100 - r
    for k in (2.0, 2.5, 3.0):
        base[f'bb+{k}'] = c > m20 + k * s20; base[f'bb-{k}'] = c < m20 - k * s20
    for nm, s in base.items():
        S[nm] = s
        arriba = ('>' in nm) or ('+' in nm)
        # primer día de giro tras la sobreextensión (ayer extendido, hoy gira)
        S[nm + '_giro'] = s.shift(1).fillna(False).astype(bool) & (giro_b if arriba else giro_a)
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}

# --- entrada real: 10 h después del cierre diario, con velas de 1 h (USDC) ---
def load1h(a):
    fd = f'{D}/{a}_eur_1h'; fl = [pd.read_csv(f'{fd}/{f}', parse_dates=['ts']) for f in sorted(os.listdir(fd))]
    h = pd.concat(fl).drop_duplicates('ts').set_index('ts')['close']
    u = M.usdc.reindex(h.index.floor('1D')).ffill().values
    return pd.Series(h.values / u, index=h.index)

H1 = {}
def fwd_tarde(a, h, lag=10):
    if a not in H1: H1[a] = load1h(a)
    c = H1[a]
    t0 = idx + pd.Timedelta(days=1) + pd.Timedelta(hours=lag - 1)   # vela de 1 h que cierra a las lag:00 del día siguiente
    e = c.reindex(t0).values; x = c.reindex(t0 + pd.Timedelta(days=h)).values
    return pd.Series(x / e - 1, index=idx)

def run(shuffle_seed=None, tarde=False):
    rows = []; rng = np.random.default_rng(shuffle_seed) if shuffle_seed is not None else None
    for a in M.ACT:
        S = sig(a)
        for h in M.H:
            f = fwd_tarde(a, h) if tarde else M.fwd(a, h)
            for k, s in S.items():
                if rng is not None:
                    v = s.values.copy(); n = len(v); B = 20
                    bl = [v[i:i + B] for i in range(0, n, B)]; rng.shuffle(bl); s = pd.Series(np.concatenate(bl)[:n], index=idx)
                for side in 'LC':
                    r = {'act': a, 'h': h, 'senal': k, 'lado': side}
                    for pn, (d0, d1) in M.PER.items():
                        sel = (idx >= d0) & (idx <= d1)
                        n, hit, mu = M.stats(s & sel, f, side, h)
                        r[f'n_{pn}'] = n; r[f'acierto_{pn}'] = hit; r[f'media_{pn}'] = mu
                        _, _, bm = M.stats(pd.Series(sel, index=idx), f, side, h); r[f'base_{pn}'] = bm
                    rows.append(r)
    R = pd.DataFrame(rows)
    R['datos'] = (R.n_ent >= 30) & (R.n_22 >= 8) & (R.n_23 >= 8)
    R['pasa'] = R.datos & (R.acierto_ent > .5) & (R.acierto_22 > .5) & (R.acierto_23 > .5) & \
        (R.media_ent > 0) & (R.media_22 > 0) & (R.media_23 > 0)
    R['bate'] = R.pasa & (R.media_ent > R.base_ent) & (R.media_22 > R.base_22) & (R.media_23 > R.base_23)
    return R

if __name__ == '__main__':
    cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'bate']
    pd.set_option('display.width', 250)
    for tarde in (False, True):
        R = run(tarde=tarde)
        print('\n### entrada', 'REAL (+10 h)' if tarde else 'al cierre', '| combinaciones', len(R), 'con datos', int(R.datos.sum()),
              'pasan', int(R.pasa.sum()), 'baten', int(R.bate.sum()), {s: (int(R[R.lado == s].pasa.sum()), int(R[R.lado == s].bate.sum())) for s in 'LC'})
        az = []
        for s in range(20):
            Rs = run(shuffle_seed=s, tarde=tarde)
            az.append((int(Rs.pasa.sum()), int(Rs.bate.sum()), int(Rs[Rs.lado == 'C'].pasa.sum()), int(Rs[Rs.lado == 'C'].bate.sum())))
        az = np.array(az)
        print('azar media (pasan, baten, pasan C, baten C)', az.mean(0).round(1), 'p(pasan>=real)', np.mean(az[:, 0] >= R.pasa.sum()),
              'p(pasanC>=real)', np.mean(az[:, 2] >= R[R.lado == 'C'].pasa.sum()))
        print(R[R.pasa][cols].round(4).to_string())
        R.to_csv(f'/tmp/sobreext_{int(tarde)}.csv', index=False)
