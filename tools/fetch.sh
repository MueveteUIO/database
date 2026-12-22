#!/bin/bash
# usage: fetch.sh outdir server id...
out="$1"; srv="$2"; shift 2
cd "$out"
for id in "$@"; do
  [ -s "r$id.json" ] && python -I -c "import json,sys;d=json.load(open('r$id.json',encoding='utf-8'));sys.exit(0 if d['elements'] else 1)" 2>/dev/null && { echo "r$id cached"; continue; }
  Q="[out:json][timeout:80];relation($id)->.r;.r out body;way(r.r);out skel geom;node(r.r);out body;"
  for attempt in 1 2 3 4; do
    curl -s -m 90 -A "student-transit-prototype/0.1" --data-urlencode "data=$Q" "$srv" -o "r$id.json"
    if python -I -c "import json,sys;d=json.load(open('r$id.json',encoding='utf-8'));sys.exit(0 if d['elements'] else 1)" 2>/dev/null; then echo "r$id ok $(wc -c < r$id.json)"; break; else echo "r$id fail $attempt"; sleep $((attempt*10)); fi
  done
done
echo DONE
