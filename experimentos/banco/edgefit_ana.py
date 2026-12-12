import json,glob,numpy as np
arms={f:json.load(open(f)) for f in sorted(glob.glob('edge_*.json'))}
base=arms.get('edge_0.0_total.json')
for f,R in arms.items():
    print(f'\n{f}: {len(R)} agentes')
    for k in ('tr','y22','y23'):
        z=np.array([r[k]['z'] for r in R]); ret=np.array([r[k]['ret'] for r in R])
        hr=np.array([r[k]['wins']/r[k]['closed'] for r in R if r[k]['closed']>=3])
        print(f"  {k}: z medio {z.mean():5.2f} | ganan al azar (z>1,65) {np.mean(z>1.65)*100:4.0f}% | rent mediana {np.median(ret)*100:6.1f}% | acierto mediano {np.median(hr)*100:4.1f}%")
    both=np.array([(r['y22']['z']>1.0) and (r['y23']['z']>1.0) for r in R]); print('  z>1 en 2022 Y 2023:', both.sum())
    if base and f!='edge_0.0_total.json':
        bm={(r['activo'],r['tf'],r['sd']):r for r in base}
        d=[(r['y22']['z']-bm[(r['activo'],r['tf'],r['sd'])]['y22']['z'], r['y23']['z']-bm[(r['activo'],r['tf'],r['sd'])]['y23']['z']) for r in R if (r['activo'],r['tf'],r['sd']) in bm]
        d=np.array(d); print('  frente a base, cambio medio de z: 2022 %.2f, 2023 %.2f (n=%d)'%(d[:,0].mean(),d[:,1].mean(),len(d)))
