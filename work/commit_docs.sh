# commits scripts of the site with the stamps that are in git, for the stamped files themselves wait for a good build: sh work/commit_docs.sh "message" [files that are not in docs/]
msg=$1; shift; old=$(git show HEAD:docs/diagram.js | grep -o "v=[0-9a-f]\{8\}" | head -1); new=$(grep -o "v=[0-9a-f]\{8\}" docs/diagram.js | head -1)
sed -i "s/$new/$old/g" docs/*.js; git add docs/*.js docs/style.css "$@" && git commit -qm "$msg

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>" && git push -q; node tools/stamp.mjs | tail -1; git log --oneline origin/main | head -1
