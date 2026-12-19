for n in 3; do tag=o$n
  for p in 0 1; do ORO=$n MAT=mat19g.pkl WIN=1095 CADA=4 MAXD=4 PART=$p/2 OUT=wf_${tag}1095_$p.pkl python3 wf_form_oro.py > form_${tag}_$p.log 2>&1 & done; wait
  MAT=mat19g.pkl MAXD=4 python3 wf_run.py ${tag}1095 > run_$tag.log 2>&1
  echo done $tag $(date)
done
