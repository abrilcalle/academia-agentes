import re,sys
for t in sys.argv[1:]:
    L=[l for l in open(f'runx_{t}.log') if l.startswith('K=')]
    cum=[int(re.search(r'cumplen (\d+)/',l).group(1)) for l in L]
    out=[f"{t}: cumplen {sum(cum)}/{15*len(L)}"]
    for y in range(2019,2024):
        v=[re.search(rf'{y}:(\d) ([+-]\d+)% v(\d+) m([\d.]+) dd(\d+)',l).groups() for l in L]
        a=lambda i: sum(float(x[i]) for x in v)/len(v)
        out.append(f"{y} c{a(0)*1:.1f}/3 {a(1):+.0f}% v{a(2):.1f} m{a(3):.1f} dd{a(4):.0f}")
    print(' | '.join(out))
