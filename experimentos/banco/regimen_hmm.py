"""21/12/2026 10:05: ¿un detector de RÉGIMEN (mezcla gaussiana + filtro de Markov tipo HMM, la idea de los
"Markov switching" de la literatura) avisa de la dirección de BTC/ETH/SOL/XRP a 1-7 días, sobre todo de las caídas?
Nunca probado (el registro no tiene HMM ni regímenes ocultos). Rasgos por mercado (USDC): rentabilidad de 1, 5 y 20 días,
volatilidad de 10 y 30 días (log), distancia a la media de 50; tipificados con la media/desviación de 2018-21.
Se ajusta SOLO con 2018-21 (mezcla de K = 3, 4, 5 estados; matriz de transición contada en 2018-21) y después se
FILTRA hacia delante día a día (probabilidad del estado con lo sabido hasta el cierre de t, sin mirar el futuro).
Señales: «estado k con prob > 0,6», «entra en el estado k» (ayer < 0,5, hoy > 0,6). También régimen de BTC para todos.
Mismo método que gdelt_vol.py / mac_prev.py (pasa: acierta > 50 % y gana de media en 2018-21, 2022 y 2023; control:
señales barajadas por bloques de 20 días, 20 veces). Solo datos hasta el 31/12/2023 (2026 no se mira).
Uso: python3 regimen_hmm.py <carpeta data> <carpeta externo>"""
import sys, os, numpy as np, pandas as pd
sys.argv = sys.argv[:2]
import mapa_prev as M, mac_prev as MP
from sklearn.mixture import GaussianMixture
M.H = [1, 2, 3, 4, 7]; idx = M.idx
ENT = (idx >= '2018-01-01') & (idx <= '2021-12-31')

def feats(a):
    c = M.px[a]['close'].reindex(idx); lr = np.log(c).diff()
    F = pd.DataFrame({'r1': lr, 'r5': np.log(c / c.shift(5)), 'r20': np.log(c / c.shift(20)),
                      'v10': np.log(lr.rolling(10).std()), 'v30': np.log(lr.rolling(30).std()),
                      'd50': np.log(c / c.rolling(50).mean())}, index=idx)
    return F

def regimes(a, K, seed=0):
    F = feats(a); ok = F.notna().all(1).values
    tr = ok & ENT
    mu, sd = F[tr].mean(), F[tr].std()
    Z = ((F - mu) / sd).values
    g = GaussianMixture(K, covariance_type='full', random_state=seed, n_init=3).fit(Z[tr])
    lab = g.predict(Z[tr])
    T = np.ones((K, K))
    for i, j in zip(lab[:-1], lab[1:]): T[i, j] += 1
    T /= T.sum(1, keepdims=True)
    # verosimilitud de cada estado (sin el peso de la mezcla) y filtro hacia delante (causal)
    from scipy.stats import multivariate_normal as mvn
    L = np.zeros((len(idx), K))
    for k in range(K):
        L[ok, k] = mvn(g.means_[k], g.covariances_[k], allow_singular=True).pdf(Z[ok])
    P = np.full((len(idx), K), np.nan); p = g.weights_.copy()
    for t in range(len(idx)):
        if not ok[t]:
            continue
        p = (p @ T) * L[t]; s = p.sum()
        p = p / s if s > 0 and np.isfinite(s) else g.weights_.copy()
        P[t] = p
    # ordena los estados por la rentabilidad de 20 días media (0 = el más bajista) para poder leerlos
    order = np.argsort(g.means_[:, 2])
    return pd.DataFrame(P[:, order], index=idx)

CACHE = {}
def reg(a, K):
    if (a, K) not in CACHE: CACHE[(a, K)] = regimes(a, K)
    return CACHE[(a, K)]

def sig(a):
    c = M.px[a]['close'].reindex(idx); S = {}
    for K in (3, 4, 5):
        for src in ([a, 'btc'] if a != 'btc' else [a]):
            P = reg(src, K); tag = 'btc' if src == 'btc' and a != 'btc' else 'yo'
            for k in range(K):
                p = P[k]
                S[f'{tag}_K{K}_e{k}'] = p > 0.6
                S[f'{tag}_K{K}_entra{k}'] = (p > 0.6) & (p.shift(1) < 0.5)
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}

if __name__ == '__main__':
    MP.mac_signals = sig
    R = MP.run()
    print('combinaciones', len(R), 'con datos', int(R.datos.sum()), 'pasan', int(R.pasa.sum()), 'baten', int(R.bate.sum()),
          {s: (int(R[R.lado == s].pasa.sum()), int(R[R.lado == s].bate.sum())) for s in 'LC'})
    az = []
    for s in range(20):
        Rs = MP.run(shuffle_seed=s)
        az.append((int(Rs.pasa.sum()), int(Rs.bate.sum()), int(Rs[Rs.lado == 'C'].pasa.sum()), int(Rs[Rs.lado == 'C'].bate.sum())))
    az = np.array(az)
    print('azar media (pasan, baten, pasan C, baten C)', az.mean(0).round(1),
          'p(pasan>=real)', np.mean(az[:, 0] >= R.pasa.sum()), 'p(pasanC>=real)', np.mean(az[:, 2] >= R[R.lado == 'C'].pasa.sum()),
          'p(baten>=real)', np.mean(az[:, 1] >= R.bate.sum()))
    cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'bate']
    pd.set_option('display.width', 250); print(R[R.pasa][cols].round(4).to_string())
    # descripción de los estados (K=4) en el entreno, para leerlos
    for a in M.ACT:
        P = reg(a, 4); st = P.idxmax(1)
        f5 = M.fwd(a, 5)
        print(a, {int(k): (int(((st == k) & ENT).sum()), round(float(f5[(st == k) & ENT].mean()) * 100, 2),
                           round(float(f5[(st == k) & (idx.year == 2022)].mean()) * 100, 2),
                           round(float(f5[(st == k) & (idx.year == 2023)].mean()) * 100, 2)) for k in range(4)})
