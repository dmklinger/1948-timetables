# verify and commit finished pages: sh work/commit_pages.sh rail_0785 rail_0786 ...
export PYTHONUTF8=1; work/venv/Scripts/python tools/baseline.py "$@" 2>&1 | grep -v "nothing lost$" | tail -6
for p in "$@"; do git add transcripts/pages/$p.txt baseline/pages/$p.json || exit 1; done
git commit -qm "Transcribed: $*

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>" && git log --oneline | head -1
