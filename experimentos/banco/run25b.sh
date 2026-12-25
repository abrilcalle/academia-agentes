# Banco 25/12/2026 15:05 (b): matriz m1side (ya incluye los 12 agentes de ruptura reales) con RUPF = base | libre | alza | laxo
set -e
for t in "$@"; do
  if [ $t != base ]; then RUPF=$t OUTM=mat_$t.pkl python3 m1side.py > m1s_$t.log 2>&1; else cp m_s.pkl mat_base.pkl; fi
  for p in 0 1; do MAT=mat_$t.pkl WIN=1095 CADA=4 MAXD=4 PART=$p/2 OUT=wf_x${t}_$p.pkl python3 wf_form.py > formx_${t}_$p.log 2>&1 & done; wait
  MAT=mat_$t.pkl MAXD=4 python3 wf_run.py x$t > runx_$t.log 2>&1
  echo done $t $(date)
done
