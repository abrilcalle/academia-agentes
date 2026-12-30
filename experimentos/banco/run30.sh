set -e
for t in base sinrupc; do for p in 0 1; do MAT=mat_$t.pkl WIN=1095 CADA=4 MAXD=4 PART=$p/2 OUT=wf_x${t}_$p.pkl python3 wf_form.py > formx_${t}_$p.log 2>&1 & done; done; wait
for t in base sinrupc; do MAT=mat_$t.pkl MAXD=4 python3 wf_run.py x$t > runx_$t.log 2>&1 & done; wait
echo fin $(date)
