# only the last step of the trips (parallel, meetings) on what trial.sh left, and the checks: sh work/last_step.sh t46 [width]   -> work/data_s
T=C:/Users/DMKli/AppData/Local/Temp/claude/s/250229575205/scratchpad/t; cp tools/*.mjs tools/*.txt $T/tools/; cp docs/*.js $T/docs/; (cd $T && ONLY=1 SAY=$SAY timeout 500 node --max-old-space-size=8000 tools/share_runs.mjs > share2.txt 2>&1 || { grep -A8 Error share2.txt | cut -c1-200; exit 1; }) || exit 1
rm -rf work/data_s; cp -r $T/docs/data work/data_s; sh work/checks.sh work/data_s work/fails_$1.txt ${2:-230} 45
