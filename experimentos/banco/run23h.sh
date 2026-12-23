# Banco 23/12/2026 15:05: ¿cuánto ganan los equipos porque los agentes de 1 h / 4 h actúan cada hora? DIARIA=1: solo una vez al día (0 h UTC)
set -e
mk(){ tag=$1; shift; env "$@" OUTM=m_${tag}s.pkl python3 m1side.py > m1s_$tag.log 2>&1; env "$@" MAT=m_${tag}s.pkl OUTM=m_${tag}r.pkl python3 m1rup.py > m1r_$tag.log 2>&1; env "$@" MAT=m_${tag}r.pkl OUTM=mat_$tag.pkl python3 m1rup1h.py > m1h_$tag.log 2>&1; echo FIN >> m1h_$tag.log; }
mk h X=0 & mk d DIARIA=1 & wait
echo mat $(date)
for t in h d; do
  for p in 0 1; do MAT=mat_$t.pkl WIN=1095 CADA=4 MAXD=4 PART=$p/2 OUT=wf_x${t}_$p.pkl python3 wf_form.py > formx_${t}_$p.log 2>&1 & done; wait
  MAT=mat_$t.pkl MAXD=4 python3 wf_run.py x$t > runx_$t.log 2>&1
  echo done $t $(date)
done
