#!/bin/bash
source /opt/afdo_agent/work/m6-l3-20261202/startup-common.sh
set -o pipefail
out=/tmp/afdo_probe/m6-l3-20261202/collect-l3
mkdir -m 700 "$out"
platform 128
restore() {
    status=$?
    trap - EXIT HUP INT TERM
    if test "$(cat "$queue")" != 128; then printf '128\n' > "$queue" || status=90; fi
    platform 128 || status=90
    exit "$status"
}
trap restore EXIT
trap 'exit 130' HUP INT TERM
perf=/opt/afdo_agent/tools/perf
printf '%s  %s\n' 41b9b9a0d41da1b2a600c84ffa482ea05c52af54af094f5c6a2bf52d6aa13138 "$perf" 49fcc90da72ac2eabd7bbdb0a71566ea2284a532f98730ca46496782f30fb69e /opt/afdo_agent/lib/libLLVM.so.22.1 | sha256sum -c
export HOME="$out" TMPDIR="$out" XDG_CACHE_HOME="$out" XDG_STATE_HOME="$out"
for i in {1..10}; do
    j=$(printf '%02d' "$i")
    platform 128
    cool
    init_round C_A "$inputs/train.mp4"
    run_ffmpeg C_A "$inputs/train.mp4" 60 "AFDO_M6_ENTRY_LOG=$out/C_A-$j.entry"
    test -s "$out/C_A-$j.entry"
    platform 128
    cool
    init_round P1_PGOGEN "$inputs/train.mp4"
    run_ffmpeg P1_PGOGEN "$inputs/train.mp4" 60 "LLVM_PROFILE_FILE=$out/P1_PGOGEN-$j.%m-%p.profraw"
    for file in "$out"/P1_PGOGEN-"$j".*.profraw; do test -s "$file"; done
    platform 128
    cool
    printf '0\n' > "$queue"
    platform 0
    init_round A_DEF "$inputs/train.mp4"
    name="$out/A_DEF-F-$j"
    LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" record -e major-faults,page-faults -c 1 -d -o "$name.data" -- \
        taskset -c 3 env LD_LIBRARY_PATH="$root/A_DEF" "$root/A_DEF/ffmpeg" -hide_banner -nostdin -v error -threads 1 -i "$inputs/train.mp4" -map 0:v:0 -frames:v 60 -f null -
    for soname in "${target_names[@]}"; do
        printf '@@ residency=%s/%s\n' "$j" "$soname"
        "$cache" state "$root/A_DEF/$soname"
    done
    LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" script -i "$name.data" --show-mmap-events --show-lost-events -F time,pid,tid,event,ip,addr,dso > "$name.script"
    LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" buildid-list -i "$name.data" > "$name.buildids"
    printf '128\n' > "$queue"
    platform 128
done
