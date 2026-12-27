#!/bin/bash
# Phase C: the same eight cameras, size and settings as shots_before/, then the same measurements as eye_before/
# usage: tools/phase_c.sh [outroot]   (default: repository root)
set -e; O=${1:-.}; V=(hero front side back high low inside princess)
mkdir -p $O/shots_after $O/depth_after $O/eye_after
node tools/shoot.mjs $O/shots_after hero,front,side,back 1920 1080 & A=$!
node tools/shoot.mjs $O/shots_after high,low,inside,princess 1920 1080 & B=$!
wait $A; wait $B
node tools/shoot.mjs $O/depth_after hero 1920 1080 --depth --range=depth_before/depth_range.json; rm -f $O/depth_after/hero.png
python3 eye.py $O/shots_after/hero.png --depth $O/depth_after/hero_depth.png --out $O/eye_after > /dev/null
python3 eye.py $O/shots_after/hero.png --out $O/eye_after/regions --regions eye_regions.json > /dev/null & 
for v in "${V[@]:1}"; do python3 eye.py $O/shots_after/$v.png --out $O/eye_after/views/$v > /dev/null; done; wait
find $O/eye_after/views $O/eye_after/regions -name '*.png' -delete
python3 tools/eye_extra.py $O/shots_after $O/eye_after/extra.json > /dev/null
python3 - "$O" <<'PY'
import json,sys,glob; o=sys.argv[1]; r=json.load(open(o+'/eye_after/report.json')); print('shots',len(glob.glob(o+'/shots_after/*.png')),'depth',r['depth']['reliable'],r['depth'].get('note'))
PY
