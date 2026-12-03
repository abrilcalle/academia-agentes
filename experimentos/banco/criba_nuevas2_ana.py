import pickle, numpy as np, collections
FX={2018:.0544,2019:.0233,2020:-.0719,2021:.0649,2022:.0592,2023:-.0279}
rows=[]
for f in ('s1_1d_4h.pkl','s1_1h.pkl'):
    out,NEW=pickle.load(open(f,'rb'))
    for (act,tf,nm),r in out.items():
        tr,va=r['tr'],r['va']; yrs={**tr['yrs'],**va['yrs']}
        ex={y:(yrs[y][0]-FX[y]) for y in yrs}
        rows.append(dict(act=act,tf=tf,nm=nm,new=nm in NEW,trret=tr['ret'],ex=ex,n_tr=tr['n'],n_va=va['n'],hold=va['hold'],cs=va['frac_corto'],ej=va['en_juego'],y22=yrs.get(2022,(np.nan,))[0],y23=yrs.get(2023,(np.nan,))[0],dd=va['dd']))
def ok(r):
    ex=r['ex']; trys=[y for y in ex if y<=2021]
    return r['n_tr']>=8 and r['n_va']>=8 and r['trret']>0 and ex.get(2022,-1)>0 and ex.get(2023,-1)>0
def okall(r):
    return r['n_va']>=8 and all(v>0 for v in r['ex'].values())
for grp in ('todas','corto_plazo(hold<=4d)'):
  for new in (True,False):
    for tf in ('1d','4h','1h'):
        R=[r for r in rows if r['new']==new and r['tf']==tf and (grp=='todas' or r['hold']<=4)]
        if not R: continue
        p=[r for r in R if ok(r)]; pa=[r for r in R if okall(r)]
        print(grp,'NUEVAS' if new else 'viejas',tf,len(R),'pasan',len(p),f'{len(p)/len(R):.0%}','6años',len(pa),'med22',f"{np.nanmedian([r['y22'] for r in R]):+.1%}",'med23',f"{np.nanmedian([r['y23'] for r in R]):+.1%}",'hold_med',f"{np.median([r['hold'] for r in R]):.1f}")
print('--- nuevas que pasan los 6 años (exceso sobre USDC):')
for r in sorted([r for r in rows if r['new'] and okall(r)],key=lambda r:-min(r['ex'].values())):
    print(r['act'],r['tf'],r['nm'][:60],'hold',round(r['hold'],1),'corto',round(r['cs'],2),'enjuego',round(r['ej'],2),'dd',round(r['dd'],2),{y:round(v*100) for y,v in sorted(r['ex'].items())})
print('--- nuevas corto plazo (hold<=4) que pasan entreno+22+23:')
for r in [r for r in rows if r['new'] and ok(r) and r['hold']<=4]:
    print(r['act'],r['tf'],r['nm'][:60],'hold',round(r['hold'],1),'corto',round(r['cs'],2),{y:round(v*100) for y,v in sorted(r['ex'].items())})
pickle.dump(rows,open('rows.pkl','wb'))
