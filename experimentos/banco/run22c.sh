# Banco 22/12/2026 21:05: plazo máximo de las operaciones (MAXD 3 / 4 / 5 / 7) con el sistema actual (ventana 3 años, cada 4 lunes)
set -e
[ -f mat22b.pkl ] || { OUTM=m22s.pkl python3 m1side.py > m1s.log 2>&1; MAT=m22s.pkl OUTM=m22r.pkl python3 m1rup.py > m1r.log 2>&1; MAT=m22r.pkl OUTM=mat22b.pkl python3 m1rup1h.py > m1h.log 2>&1; }
echo mat $(date)
for d in 4 3 7 5; do
  for p in 0 1; do MAT=mat22b.pkl WIN=1095 CADA=4 MAXD=$d PART=$p/2 OUT=wf_pz${d}_$p.pkl python3 wf_form.py > formpz_${d}_$p.log 2>&1 & done; wait
  MAT=mat22b.pkl MAXD=$d python3 wf_run.py pz$d > runpz_$d.log 2>&1
  echo done $d $(date)
done
