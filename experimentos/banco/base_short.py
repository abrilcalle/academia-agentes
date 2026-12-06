# Banco (06/12/2026 15:00): corto "tonto" (vende en corto siempre que el precio está bajo su media de N días) frente a los gemelos.
import datetime as dt, json, os, sys, pickle
S = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(S, "lab")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np, run_daily as rd, data as datamod
from academia import Academia
from backtest import run
cfg = json.load(open(os.path.join(LAB, "config.json"))); today = dt.date(2024, 1, 1); loc = os.path.join(S, "loc")
mk = rd.load_markets(cfg, loc, today, True); otros = rd.load_other_assets(cfg, loc, today, True)
fx = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(loc, "usdc_eur_1d.csv")).items()}
for g in [mk] + list(otros.values()):
    for m in g.values(): m.set_fx(fx)
ac = Academia(LAB, mk, kronos={}, today=today, otros=otros, log=lambda *a: None); ac.cfg["cotizar_en_usdc"] = True; rc = ac.run_cfg()
Y = [str(y) for y in range(2018, 2024)]
for act in ["BTC-EUR", "ETH-EUR", "XRP-EUR", "SOL-EUR"]:
    m = ac.m(dict(activo=act, tf="1d"))
    for N in (50, 100, 200):
        with np.errstate(invalid="ignore"):
            w = -np.nan_to_num(m.I.c < m.I.sma(N)).astype(float)
        row = []
        for y in Y:
            ia, ib = m.idx(y + "-01-01"), min(m.end_idx(y + "-12-31"), m.n - 1)
            if ia >= ib - 10: row.append("   --   "); continue
            x = run(m.I, w, ia, ib, rc); row.append(f"{x.ret*100:+5.0f}/{x.maxdd*100:3.0f}")
        print(act, "SMA", N, " ".join(row))
