#!/bin/bash
set -eu
D=$(cd "$(dirname "$0")/.." && pwd); W=$(cd "$D/../.." && pwd)
cd "$D"
while ! test -s build-accepted.json; do sleep 10; done
exec 8<"$W/temp/host-gbs.lock"
flock -x 8
echo '{"stage":"BP lit suite"}' > progress.json
p=$(sha256sum evidence/*patch | cut -c1-12)
dest=$W/temp/tools/lld-bp-mapsym-$p
mkdir -p "$dest"
if test -f "$dest/ld.lld"; then cmp "$dest/ld.lld" build/bin/lld; else install -m 755 build/bin/lld "$dest/ld.lld"; fi
if ! python3 -B code/lit-run.py old >old.log 2>&1 && grep -q 'Failed Tests (1)' evidence/lit-old.txt && grep -q 'Functions for startup: 1 (2 bytes)' evidence/lit-old.txt && python3 -B code/lit-run.py new >new.log 2>&1; then
 echo '{"stage":"FFmpeg and EFL relink regression"}' >progress.json
 if ! python3 -B code/gates.py >gate.log 2>&1; then tail -5 gate.log >stage-error.txt; fi
else
 echo 'Lit verification requires review' >stage-error.txt
fi
flock -u 8
if test -f stage-error.txt; then exit 1; fi
python3 -B code/report.py
python3 -B code/publish.py
