import re, sys, glob
for f in sys.argv[1:]:
    rows = [l for l in open(f) if l.startswith("K=")]
    agg = {}
    for l in rows:
        for y, c, r, v, m, d in re.findall(r"(\d{4}):(\d+) ([+-]\d+)% v(\d+) m([\d.]+) dd(\d+)", l):
            a = agg.setdefault(y, [0, [], [], [], []]); a[0] += int(c); a[1].append(int(r)); a[2].append(float(m)); a[3].append(int(d)); a[4].append(int(v))
    tot = sum(a[0] for a in agg.values())
    mean = lambda x: sum(x) / len(x)
    print(f.split("_")[1].split(".")[0].ljust(6), f"total {tot}/90 |", " | ".join(f"{y} {a[0]} {mean(a[1]):+.0f}% m{mean(a[2]):.1f} dd{mean(a[3]):.0f} v{mean(a[4]):.0f}" for y, a in sorted(agg.items())))
