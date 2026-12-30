"""(30/12/2026) Igual que ruptura_otras.py pero solo con las entradas que el filtro de tendencia de los equipos dejaría
pasar (cierre diario anterior > media de 50 días): ¿la ventaja de la ruptura de alza en otros mercados sobrevive al filtro?"""
import numpy as np, pandas as pd, ruptura_otras as ro, glob, os
def con_filtro(df, tf):
    d = df.close.resample('1D').last().dropna(); ok = (d > d.rolling(50).mean()).shift(1)  # dato del día anterior
    return ok.reindex(df.index.normalize()).fillna(False).values.astype(bool)
orig = ro.signal
otras = sorted(os.path.basename(f)[6:-7] for f in glob.glob(f'{ro.D}/externo/otras_*_1h.csv'))
for nombre in ('alza 4h', 'alza 1h'):
    R = ro.REGLAS[nombre]
    for grupo, loader, assets in (('BASE', ro.load_base, ('btc', 'eth', 'xrp', 'sol')), ('OTRAS', ro.load_otra, otras)):
        DATA = {a: loader(a, R['tf']) for a in assets}
        F = {id(df): con_filtro(df, R['tf']) for df in DATA.values()}
        ro.signal = lambda df, n, v, lado: orig(df, n, v, lado) & F[id(df)]
        for delay in (0, 1):
            e = ro.mide(DATA, R, np.random.default_rng(0), delay, NS=200)
            print(f'== {nombre} CON FILTRO 50 d | {grupo} | retraso {delay}: ' + ' | '.join(
                f"{p} {x['n']} op {100*x['media']:+.2f} % (azar {100*x['azar']:+.2f}, z {x['z']:+.2f}, {x['pos']}/{x['nm']})" for p, x in e.items()))
        ro.signal = orig
