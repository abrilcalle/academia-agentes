# Banco (29/11/2026 15:00): inventor que premia la sencillez (LAM por pieza). Mismas semillas por brazo.
arm() { for tf in 1d:120:11 4h:60:12 1h:20:13; do IFS=: read t n s <<< "$tf"; TF=$t N=$n SEED=$s LAM=$2 OUT=r_$1_$t.pkl python3 cx_inv.py > r_$1_$t.log 2>&1; done; }
(arm base 0; arm c05 0.05) &
(arm c02 0.02) &
wait
echo FIN > fin.txt
