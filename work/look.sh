#!/bin/sh
# verify pages and show their doubtful places, in parallel: sh work/look.sh bus_0599 ...
export PYTHONUTF8=1
(timeout 110 sh work/verify.sh "$@" > work/look_v.txt 2>&1 &
for p in "$@"; do timeout 60 work/venv/Scripts/python tools/transcript.py check $p > work/c_$p.txt 2>&1 & done; wait)
cut -c1-220 work/look_v.txt
for p in "$@"; do echo "== $p"; grep -v "at y=" work/c_$p.txt | cut -c1-180 | tail -n +2 | head -${N:-28}; done
