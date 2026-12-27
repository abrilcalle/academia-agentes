import prima_prev as P, numpy as np
rng=np.random.default_rng(3)
def stats(th, H, lag, shift=0, assets=('btc','eth')):
    out={y:[] for y in P.YRS}
    for a in assets:
        d,c,p=P.serie(a); pp=P.pct(p); sg=np.nan_to_num(pp<th)  if True else None
        sg=(pp<th)&~np.isnan(pp)
        if shift: sg=np.roll(sg,shift)
        for i,r in P.trades(sg,c,H,lag,-1):
            y=d[i].year; y="24-25" if y>=2024 else ("18-21" if y<=2021 else str(y)); out[y].append(r)
    return {y:(100*np.mean(v) if v else np.nan,len(v)) for y,v in out.items()}
for th in (0.05,0.1,0.15,0.2):
  for H in (2,3,4,5):
    for lag in (0,1):
      s=stats(th,H,lag); print(th,H,lag,' '.join('%s:%+.2f(%d)'%(y,*s[y]) for y in P.YRS))
# control para th .1 H3 lag1: media de 2022+2023 y entreno
real=stats(0.1,3,1); f=lambda s: min(s['18-21'][0],s['2022'][0],s['2023'][0])
r=[f(stats(0.1,3,1,int(rng.integers(120,900)))) for _ in range(60)]
print('min(entreno,22,23) real %.2f azar media %.2f p %.2f'%(f(real),np.mean(r),np.mean(np.array(r)>=f(real))))
