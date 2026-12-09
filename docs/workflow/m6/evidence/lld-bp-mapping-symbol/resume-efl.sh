#!/bin/bash
set -eu
D=$(cd "$(dirname "$0")/.." && pwd)
cd "$D"
exec 8<../host-gbs.lock
flock -x 8
python3 -B -c 'import sys;sys.path.insert(0,"code");from gates import efl;efl()' >gate-retry.log 2>&1
flock -u 8
python3 -B code/report.py
python3 -B code/publish.py
