# sh work/verify.sh PAGES: digits against the software reading, AM/PM against the print weight, scripts that may have computed times
export PYTHONUTF8=1; for p in "$@"; do (work/venv/Scripts/python tools/transcript.py check $p 2>&1 | grep "tables,\|missing" | sed "s|^ |$p |" | cut -c1-190) & done; wait
work/venv/Scripts/python work/halfday.py "$@" | cut -c1-230
# towns that the software read beside times and the transcript lacks (many = a table on the wrong station list), sideways tables
work/venv/Scripts/python work/names_lost.py "$@" | awk '$2>7' | cut -c1-230 & work/venv/Scripts/python work/across_check.py "$@" | tail -12 | cut -c1-200 & wait
# is each row beside the town printed on its line? (few "ok" and many shifted or foreign = towns of another table)
work/venv/Scripts/python work/town_rows.py "$@" | cut -c1-260
# does every time stand in the row it is printed in? (stretches of a column one row off, above all after long arrows)
work/venv/Scripts/python work/cell_rows.py "$@" | cut -c1-230
work/venv/Scripts/python work/flips.py "$@" | cut -c1-200
