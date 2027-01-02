# the lists of trains anew, beside the ones in use: sh work/names_try.sh
cp work/names.json work/names_was2.json; PYTHONUTF8=1 work/venv/Scripts/python tools/names.py 2>&1 | grep -v "^\[" | tail -4 | cut -c1-300; mv work/names.json work/names_try.json; mv work/names_was2.json work/names.json; PYTHONUTF8=1 work/venv/Scripts/python work/names_cmp.py
