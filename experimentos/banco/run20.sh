for tag in "$@"; do
  for p in 0 1; do MAT=mat20_$tag.pkl WIN=1095 CADA=4 MAXD=4 PART=$p/2 OUT=wf_f20${tag}_$p.pkl python3 wf_form.py > form20_${tag}_$p.log 2>&1 & done; wait
  MAT=mat20_$tag.pkl MAXD=4 python3 wf_run.py f20$tag > run20_$tag.log 2>&1
  echo done $tag $(date)
done
