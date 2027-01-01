"""Comprobación de la pista «amplitud» (solo lo que añade a la vigía): z frente al azar, días distintos (eventos),
retraso de 2-3 h y reparto por mercado. Elegida DESPUÉS de ver 2022-23 (la elegida antes, amplitud 10, falló):
2024-25 hace de confirmación."""
exec(open('rebote1h.py').read().split("fmt = lambda")[0])
for kk in (4, 7):
    for dl in (1, 2, 3):
        per = {a: trades(a, SG[a][('amplitud', kk, .10)] & ~VIG[a], 24, delay=dl) for a in MK}
        f = dict(per=per, hold=24)
        lin = []
        for nm, (y0, y1) in (('18-21', (2018, 2021)), ('22', (2022, 2022)), ('23', (2023, 2023)), ('24-25', (2024, 2025))):
            r = [(DATA[a].index[j].floor('1D'), x) for a in MK for (j, y, x) in per[a] if y0 <= y <= y1]
            if not r: continue
            dias = pd.Series([x for _, x in r], index=[d for d, _ in r]).groupby(level=0).mean()
            z = azar(f, y0, y1) if dl == 1 else np.nan
            lin.append(f"{nm}: {len(r)} op en {len(dias)} días, {100*np.mean([x for _, x in r]):+.2f} %/op, días en verde {100*(dias>0).mean():.0f} %, z {z:+.1f}")
        print(f'amplitud >= {kk} retraso {dl} h: ' + ' | '.join(lin))
    per = {a: trades(a, SG[a][('amplitud', kk, .10)] & ~VIG[a], 24) for a in MK}
    print('   por mercado 2018-25:', ' '.join(f"{a} {100*np.mean([x for *_, x in per[a]]):+.1f}" for a in MK if per[a]))
