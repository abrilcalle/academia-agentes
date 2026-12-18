# 18/12/2026 21:05: matriz mat18f.pkl con los cortos bloqueados cuando la financiación (Binance) del día de la decisión es < UMB; luego wf_form.py + wf_run.py (MAT=mat18f.pkl WIN=1095 CADA=4 MAXD=4)
import os
exec(open('corto_funding.py').read().split("YS = range")[0].replace("print(","(lambda *a,**k:None)("))
U = float(os.environ.get('UMB', '0'))
M2 = dict(M); R2 = M['R'].copy(); E2 = M['E'].copy(); n = 0
for j, t, a in zip(J, T0, ACTJ):
    f = F1[a][t]
    if np.isnan(f) or f >= U: continue
    e = np.abs(E2[j]) > 0.05; s1 = t
    while s1 + 1 < len(days) and e[s1 + 1]: s1 += 1
    E2[j, t:s1 + 1] = 0; R2[j, t + 1:s1 + 2] = 0; n += 1
M2['R'], M2['E'] = R2, E2
pickle.dump(M2, open(os.environ.get('OUTM', 'mat18f.pkl'), 'wb')); print('bloqueadas', n)
