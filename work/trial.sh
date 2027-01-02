# the trips step with the tools as they are, on a saved rebuild, and the checks after it: sh work/trial.sh t40 [width]   -> work/data_s
T=${1:-t40}; S=C:/Users/DMKli/AppData/Local/Temp/claude/s/250229575205/scratchpad/t
cp work/data_$T/*.json $S/docs/data/; cp work/runs0_$T.json $S/work/runs0.json; cp work/trains_$T.json $S/work/trains.json; cp work/cars.json work/names.json $S/work/; cp tools/*.mjs tools/*.txt $S/tools/; cp docs/*.js $S/docs/
(cd $S && LOOK=1 KEEP=1 timeout 500 node --max-semi-space-size=128 tools/share_runs.mjs > share.txt 2>&1; echo exit $?; grep "GOES ON\|Error" share.txt | sort -u | cut -c1-170 | head -30; node tools/sections.mjs > /dev/null 2>&1)
rm -rf work/data_s; cp -r $S/docs/data work/data_s; timeout 120 sh work/checks.sh work/data_s work/fails_$T.txt ${2:-230} 45 2>&1 | head -70
