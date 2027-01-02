"""(02/01/2027 15:05) IMPULSO / REVERSIÓN DE CORTE TRANSVERSAL ENTRE 14 CRIPTO.
Lo que más citan los trabajos de factores en cripto (Liu, Tsyvinski y Wu 2022; «momentum» de 1-4 semanas y
«reversión» de 1 día/1 semana) es comparar MUCHAS cripto entre sí, no mirar una sola. Con 3-4 mercados ya se probó
(fuerza relativa 31/10, rotación 24/11): nunca con 14.
- Precios diarios en EUR (cierre 00:00 UTC): BTC/ETH/XRP/SOL de Bitvavo; las 10 de Binance (USDT) × USDC/EUR.
- Cada R días se ordenan por su rentabilidad de L días (saltando S días); cartera:
  LS = mitad del dinero comprada en las k primeras y mitad en corto en las k últimas (sin apalancamiento);
  L  = todo comprado en las k primeras; C = todo en corto en las k últimas.
  Sentido +1 = impulso (comprar las que más subieron), -1 = reversión (comprar las que más cayeron).
- Coste 0,08 % por lado sobre lo que rota + interés del corto 0,0023 %/h. Entrada 1 h después del cierre (y 1 día tarde).
- ELECCIÓN SOLO CON 2018-21: nota = peor año (2018-21) de la rentabilidad anual. VALIDACIÓN fijada antes de mirar,
  para la mejor de cada tipo (LS, L, C): en 2022 y en 2023 por separado rentabilidad > 0, z > 1 frente a 200 carteras
  con el orden barajado al azar, y > 0 entrando un día tarde. 2024-25 solo informa. 2026 no se usa."""
import sys, glob, os, itertools, numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/academia-agentes/data'
COST, SHORT_D = 0.0008, 0.000023 * 24
rng = np.random.default_rng(7)

def carga():
    fx = pd.read_csv(f'{D}/usdc_eur_1d.csv', parse_dates=['ts']).set_index('ts').close
    pr, pr1 = {}, {}
    def put(a, df, conv):
        df = df[~df.index.duplicated()].sort_index().close
        d0 = df[df.index.hour == 0]; d1 = df[df.index.hour == 1]
        d0.index = d0.index.floor('1D'); d1.index = d1.index.floor('1D')
        if conv: d0 = d0 * fx.reindex(d0.index).ffill(); d1 = d1 * fx.reindex(d1.index).ffill()
        pr[a], pr1[a] = d0, d1
    for a in ('btc', 'eth', 'xrp', 'sol'):
        df = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
        put(a, df, False)
    for f in sorted(glob.glob(f'{D}/externo/otras_*_1h.csv')):
        put(os.path.basename(f)[6:-7], pd.read_csv(f, parse_dates=['ts']).set_index('ts'), True)
    P = pd.DataFrame(pr).loc['2018-01-01':'2025-12-31']; P1 = pd.DataFrame(pr1).reindex(P.index)
    return P, P1

def cartera(P, Pe, L, S, R, k, tipo, sentido, azar=False, lag=0):
    """Rentabilidad diaria. Señal con cierres de 00:00 del día t; se entra al precio Pe (01:00 del día t, o lag días después)."""
    past = P.shift(S) / P.shift(S + L) - 1
    ret = Pe.shift(-1) / Pe - 1                         # de la entrada de t a la de t+1
    n = len(P); w = np.zeros(P.shape); cur = np.zeros(P.shape[1])
    pv = past.values
    for i in range(n):
        if i % R == 0:
            x = pv[i] * sentido; ok = np.isfinite(x) & np.isfinite(ret.values[i])
            cur = np.zeros(P.shape[1])
            if ok.sum() >= 2 * k + 2:
                idx = np.where(ok)[0]
                xs = x[idx].copy()
                if azar: rng.shuffle(xs)
                o = idx[np.argsort(xs)]
                top, bot = o[-k:], o[:k]
                if tipo == 'LS': cur[top] = 0.5 / k; cur[bot] = -0.5 / k
                elif tipo == 'L': cur[top] = 1 / k
                else: cur[bot] = -1 / k
        w[i] = cur
    W = pd.DataFrame(w, index=P.index).shift(lag).fillna(0).values
    r = np.nan_to_num(ret.values)
    turn = np.abs(np.diff(np.vstack([np.zeros(W.shape[1]), W]), axis=0)).sum(1)
    daily = (W * r).sum(1) - COST * turn - SHORT_D * np.clip(-W, 0, None).sum(1)
    return pd.Series(daily, index=P.index)

def anual(s, y0, y1=None):
    y1 = y1 or y0; x = s[str(y0):str(y1)]
    return (np.prod(1 + x) ** (1 / (y1 - y0 + 1)) - 1) * 100

def stats(s, y):
    x = s[str(y)]; c = np.cumprod(1 + x); dd = (1 - c / np.maximum.accumulate(c)).max() * 100
    wk = (1 + x).resample('W-SUN').prod() - 1; mo = (1 + x).resample('ME').prod() - 1
    return f"{anual(s, y):+6.1f} % (sem. verdes {100 * (wk > 0).mean():.0f} %, meses verdes {(mo > 0).sum()}/12, caída {dd:.1f} %)"

if __name__ == '__main__':
    P, P1 = carga()
    print('mercados', list(P.columns), P.notna().sum().to_dict())
    rows = []
    grid = list(itertools.product((1, 3, 7, 14, 21, 28, 60), (0, 1), (1, 3, 7), (2, 3), ('LS', 'L', 'C'), (1, -1)))
    for L, S, R, k, tipo, sg in grid:
        s = cartera(P, P1, L, S, R, k, tipo, sg)
        ys = [anual(s, y) for y in (2018, 2019, 2020, 2021)]
        rows.append((min(ys), L, S, R, k, tipo, sg, ys))
    rows.sort(key=lambda r: -r[0])
    for tipo in ('LS', 'L', 'C'):
        sel = [r for r in rows if r[5] == tipo][:5]
        print(f'\n=== {tipo}: 5 mejores por peor año de 2018-21 ===')
        for nota, L, S, R, k, t, sg, ys in sel:
            print(f"L{L} S{S} R{R} k{k} {'impulso' if sg > 0 else 'reversión'}: 2018-21 {[round(y, 1) for y in ys]}")
        nota, L, S, R, k, t, sg, ys = sel[0]
        s = cartera(P, P1, L, S, R, k, t, sg); s1 = cartera(P, P1, L, S, R, k, t, sg, lag=1)
        az = {y: [] for y in ('2022', '2023', '2024-25')}
        for _ in range(200):
            sa = cartera(P, P1, L, S, R, k, t, sg, azar=True)
            az['2022'].append(anual(sa, 2022)); az['2023'].append(anual(sa, 2023)); az['2024-25'].append(anual(sa, 2024, 2025))
        print(f'-- elegida {tipo} L{L} S{S} R{R} k{k} sentido {sg}:')
        ok = True
        for lab, (a, b) in (('2022', (2022, 2022)), ('2023', (2023, 2023)), ('2024-25', (2024, 2025))):
            v = anual(s, a, b); v1 = anual(s1, a, b); z = (v - np.mean(az[lab])) / (np.std(az[lab]) + 1e-9)
            print(f'   {lab}: {v:+.1f} %/año (azar {np.mean(az[lab]):+.1f}, z {z:+.1f}); un día tarde {v1:+.1f} %')
            if lab != '2024-25': ok &= v > 0 and z > 1 and v1 > 0
        for y in range(2018, 2026): print(f'   {y}: {stats(s, y)}')
        print('   PASA' if ok else '   NO PASA')
