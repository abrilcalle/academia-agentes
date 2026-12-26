import sys; sys.argv=['x','none']
exec(open('leadlag.py').read().split("if sys.argv[1]=='real'")[0])
for alt in ['eth','sol','xrp']:
  for k in [1.5,2,3]:
    for H in [2,4,8,16,24]:
      for d in [1,2,3]:
        r=run(alt,1,k,H,1,d)
        print(alt,k,H,'d',d,' | '.join(f"{kk} n{v[0]} m{v[1]*100:+.2f}" for kk,v in r.items()))
# baseline: unconditional long H-hour mean per year
import numpy as np
for alt in ['eth','sol','xrp']:
  for H in [8]:
    a=L[alt].values; r=np.exp(a[H:]-a[:-H])-1; y=yr[:-H]
    print('base',alt,H,{kk:round(float(np.nanmean(r[(y>=y0)&(y<=y1)]))*100,3) for kk,(y0,y1) in YRS.items()})
