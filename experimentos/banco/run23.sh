# Banco 23/12/2026 10:05: ¿un corto DISTINTO en cada equipo (el 1.º, 2.º y 3.º mejor) frente al mismo corto en los tres?
set -e
while ! grep -q FIN m1h23.log 2>/dev/null; do sleep 30; done
echo mat $(date)
for d in 0 1; do
  for p in 0 1; do MAT=mat23.pkl WIN=1095 CADA=4 MAXD=4 DIST=$d PART=$p/2 OUT=wf_ds${d}_$p.pkl python3 wf_form_dist.py > formds_${d}_$p.log 2>&1 & done; wait
  MAT=mat23.pkl MAXD=4 python3 wf_run_dist.py ds$d > runds_$d.log 2>&1
  echo done $d $(date)
done
