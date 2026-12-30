for p in 0 1; do MAT=mat_sinavax.pkl WIN=1095 CADA=4 MAXD=4 PART=$p/2 OUT=wf_xsinavax_$p.pkl python3 wf_form.py > formx_sinavax_$p.log 2>&1 & done; wait
MAT=mat_sinavax.pkl MAXD=4 python3 wf_run.py xsinavax > runx_sinavax.log 2>&1
echo fin $(date)
