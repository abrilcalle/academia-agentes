# Fase 2b, 2ª parte (30/11/2026 15:00): agente de horas con velas de 1 h + flujo de órdenes (árboles, CV con purga en 2018-21).
# loc/ = enlaces a data/: btc_eur_1h, eth_eur_1h, xrp_eur_1h, btc_eur_flujo_1h, usdc_eur_1d.csv. Control: etiquetas de un futuro lejano.
for sh in 0 -1500 -3001; do OMP_NUM_THREADS=1 python3 f2h_cp.py loc $sh > r$sh.log 2>&1 & done; wait
