"""Control: ¿lo que gana es la amplitud o solo bajar el umbral de la vigía al 10 %? caída 24 h > 10 % SIN amplitud,
y caída 10 % CON amplitud < 4 (solo). Solo lo que añade a la vigía, retraso 1 h, 24 h."""
exec(open('rebote1h.py').read().split("fmt = lambda")[0])
br = {a: (R24.reindex(DATA[a].index) < -.10).sum(axis=1).values for a in MK}
r24 = {a: (DATA[a].close / DATA[a].close.shift(24) - 1).values for a in MK}
for nm, fm in (('caída 24h > 10 % (sin amplitud)', lambda a: r24[a] < -.10),
               ('caída > 10 % con menos de 4 cripto cayendo', lambda a: (r24[a] < -.10) & (br[a] < 4)),
               ('caída > 10 % con 4-6', lambda a: (r24[a] < -.10) & (br[a] >= 4) & (br[a] < 7)),
               ('caída > 10 % con 7 o más', lambda a: (r24[a] < -.10) & (br[a] >= 7))):
    per = {a: trades(a, fm(a) & DATA[a].bajo50.values & ~VIG[a], 24) for a in MK}
    s = []
    for p, (y0, y1) in (('18-21', (2018, 2021)), ('22', (2022, 2022)), ('23', (2023, 2023)), ('24-25', (2024, 2025))):
        r = [x for a in MK for (_, y, x) in per[a] if y0 <= y <= y1]
        s.append(f"{p} {len(r)} {100*np.mean(r):+.2f}%" if r else f'{p} -')
    print(f'{nm}: ' + ' | '.join(s))
