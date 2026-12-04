#!/bin/bash
set -euo pipefail
a="$PWD/temp/m6-a3-20261204"
wt="$PWD/temp/m6-p1-verification-report-20261202"
export TMPDIR="$PWD/temp/tmp"
doc=docs/workflow/m6/32_a3_results_after_resume.md
dst=docs/workflow/m6/evidence/a3-20261204/resumed-results
exec 9>"$PWD/temp/local-reports-20261202.lock"
flock -w 120 9
git -C "$wt" pull --rebase origin main
test -z "$(git -C "$wt" status --porcelain)"
test ! -e "$wt/$doc"
mkdir -p "$wt/$dst"
cp "$a/result-publication/32_a3_results_after_resume.md" "$wt/$doc"
cp "$a/result-publication/"*.json "$a/result-publication/"*.txt "$wt/$dst/"
git -C "$wt" add -- "$doc" "$dst"
git -C "$wt" diff --cached --check -- "$doc"
git -C "$wt" diff --cached --numstat | awk '$1=="-" || $2=="-"{exit 1}'
git -C "$wt" -c user.name="Hao Lin" -c user.email=hao.lin@samsung.com commit -qm "Report A3 AutoFDO layout and cutoff-bounded timing"
for attempt in 1 2 3; do
    git -C "$wt" pull --rebase origin main
    if git -C "$wt" push origin HEAD:refs/heads/main; then break; fi
    test "$attempt" != 3
    sleep 5
done
tip=$(git -C "$wt" rev-parse HEAD)
git -C "$wt" fetch --no-tags origin refs/heads/main
git -C "$wt" merge-base --is-ancestor "$tip" FETCH_HEAD
git -C "$wt" show "FETCH_HEAD:$doc" | cmp - "$wt/$doc"
git -C "$wt" show "FETCH_HEAD:$dst/final-analysis.json" | cmp - "$a/evidence/final-analysis.json"
printf '%s\n' "$tip" > "$a/evidence/results-readback.txt"
