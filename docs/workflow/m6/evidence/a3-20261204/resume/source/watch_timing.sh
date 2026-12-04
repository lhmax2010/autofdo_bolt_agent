#!/bin/bash
set -euo pipefail
a="$PWD/temp/m6-a3-20261204"
export PYTHONPATH="$PWD/temp/m6-pm-poc-20261203/m2b/workflow:$a/code" PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/temp/tmp"
cd "$PWD"
controller="$PWD/temp/m6-p-reference-20261203/evidence/controller.py"
cutoff=$(date -d '2026-12-04 03:00:00 -0800' +%s)
record_stop() {
    jq -n --arg stage "$1" --arg reason "$2" '{stage:$stage,reason:$reason}' > "$a/evidence/pipeline-stop.json"
}
attempt=${1:-1}
if test -f "$a/evidence/registration-readback.json" && test "$(date +%s)" -lt "$cutoff"; then
    while :; do
        dst="$a/timing-service-$attempt"
        unit="m6-a3-timing-$attempt-20261204"
        if ! python3 -B "$controller" start "$dst" "$a/board-progress.json" "$unit" /usr/bin/python3 -B -u "$a/code/board.py" measure "$attempt"; then
            record_stop timing-launch "Could not start $unit."
            break
        fi
        until test -s "$dst/terminal.json" && ! systemctl --user is-active --quiet "$unit.service"; do sleep 12; done
        code=$(jq -r 'if .signal != null or .systemd.exit_code == "killed" or .systemd.exit_code == "dumped" then "signal" else .exit_code // "signal" end' "$dst/terminal.json")
        if test "$code" = 0; then
            break
        fi
        if test "$attempt" -ge 2 || test "$(date +%s)" -ge "$cutoff"; then
            record_stop timing-exit "Controller $unit ended with $code. See its terminal receipt."
            break
        fi
        if test "$code" != 75 && test "$code" != signal && test "$code" -lt 128; then
            record_stop timing-gate "Controller $unit stopped at a gate with exit $code."
            break
        fi
        if ! python3 -B "$a/code/recover.py" "$attempt"; then
            record_stop timing-recovery "Ownership or platform verification failed after $unit."
            break
        fi
        attempt=$((attempt+1))
    done
fi
if ! python3 -B "$a/code/analyze.py" 2> "$a/evidence/analysis-error.txt"; then
    cat "$a/evidence/analysis-error.txt" >&2
    record_stop analysis 'The post-run verification or model failed. The controller evidence is preserved.'
    jq -n '{analysis_verified:false, complete_cycles:null, complete_blocks:null, used_blocks:null}' > "$a/evidence/final-analysis.json"
fi
python3 -B "$a/code/report.py"
bash "$a/code/publish_results.sh"
