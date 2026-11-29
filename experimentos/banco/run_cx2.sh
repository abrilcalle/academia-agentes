# Segunda tanda de semillas (solo 1 d, 120 agentes) para ver si el efecto se mantiene.
while [ ! -f r_c02_1h.pkl ]; do sleep 20; done
for a in base:0 c02:0.02; do IFS=: read n l <<< "$a"; TF=1d N=120 SEED=21 LAM=$l OUT=s2_${n}_1d.pkl python3 cx_inv.py > s2_${n}_1d.log 2>&1; done
echo FIN > fin2.txt
