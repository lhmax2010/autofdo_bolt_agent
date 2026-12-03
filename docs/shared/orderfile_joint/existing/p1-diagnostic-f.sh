#!/bin/bash
source /opt/afdo_agent/work/m6-l3-resume-20261202/startup-common.sh
set -o pipefail
v=$1
[[ "$v" =~ ^(A-OF|P1-(BP|TL))$ ]]
out=/tmp/afdo_probe/m6-l3-resume-20261202/diagnostic-$v
mkdir -m 700 "$out"
platform 128
restore() {
    rc=$?
    trap - EXIT HUP INT TERM
    printf '128\n' > "$queue" || rc=90
    platform 128 || rc=90
    exit "$rc"
}
trap restore EXIT
trap 'exit 130' HUP INT TERM
perf=/opt/afdo_agent/tools/perf
printf '%s  %s\n' 41b9b9a0d41da1b2a600c84ffa482ea05c52af54af094f5c6a2bf52d6aa13138 "$perf" 49fcc90da72ac2eabd7bbdb0a71566ea2284a532f98730ca46496782f30fb69e /opt/afdo_agent/lib/libLLVM.so.22.1 | sha256sum -c
for i in 1 2 3; do
    platform 128
    cool
    printf '0\n' > "$queue"
    platform 0
    p=position-A/$v
    init_round "$p" "$inputs/test.mp4"
    prefix="$out/run-$i"
    LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" record --no-buildid-cache -e major-faults,page-faults -c 1 -d -o "$prefix.data" -- \
        taskset -c 3 env LD_LIBRARY_PATH="$root/$p" "$root/$p/ffmpeg" -hide_banner -nostdin -v error -threads 1 -i "$inputs/test.mp4" -map 0:v:0 -frames:v 1 -f null -
    for soname in "${target_names[@]}"; do
        printf '@@ residency=%d/%s\n' "$i" "$soname"
        "$cache" state "$root/$p/$soname"
    done
    LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" script -i "$prefix.data" --show-mmap-events --show-lost-events -F time,pid,tid,event,ip,addr,dso > "$prefix.script"
    LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" buildid-list -i "$prefix.data" > "$prefix.buildids"
    printf '128\n' > "$queue"
    platform 128
done
