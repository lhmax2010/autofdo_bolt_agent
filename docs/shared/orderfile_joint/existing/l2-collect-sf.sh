source /opt/afdo_agent/work/m6-l2-20261202/startup-common.sh
out=/tmp/afdo_probe/m6-l2-20261202/collect-sf
mkdir -m 700 "$out"
platform 128
perf=/opt/afdo_agent/tools/perf
export LC_ALL=C
restore() {
    status=$?
    trap - EXIT HUP INT TERM
    if test "$(cat "$queue")" != 128; then
        printf '128\n' > "$queue" || status=90
    fi
    platform 128 || status=90
    exit "$status"
}
trap restore EXIT
trap 'exit 130' HUP INT TERM
printf '%s  %s\n' 41b9b9a0d41da1b2a600c84ffa482ea05c52af54af094f5c6a2bf52d6aa13138 "$perf" 49fcc90da72ac2eabd7bbdb0a71566ea2284a532f98730ca46496782f30fb69e /opt/afdo_agent/lib/libLLVM.so.22.1 | sha256sum -c
v=BASE-A
for i in {1..10}; do
    for method in S F; do
        n="$method-$(printf '%02d' "$i")"
        printf '@@ run=%s\n' "$n"
        platform 128
        cool
        if test "$method" = F; then
            printf '0\n' > "$queue"
            platform 0
            events=(-e major-faults,page-faults -c 1 -d)
            fields=time,pid,tid,event,ip,addr,dso
        else
            events=(--buildid-mmap -e cycles -c 1000003)
            fields=time,pid,tid,event,period,ip,sym,dso
        fi
        init_round "$v" "$inputs/train.mp4"
        cat /sys/block/mmcblk0/stat
        LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" record "${events[@]}" -o "$out/$n.data" \
            -- taskset -c 3 env LD_LIBRARY_PATH="$root/$v" "$root/$v/ffmpeg" -hide_banner -nostdin -v error -threads 1 -i "$inputs/train.mp4" -map 0:v:0 -frames:v 60 -f null -
        cat /sys/block/mmcblk0/stat
        for soname in "${target_names[@]}"; do
            printf '@@ residency=%s/%s\n' "$n" "$soname"
            "$cache" state "$root/$v/$soname"
        done
        LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" script -i "$out/$n.data" --show-mmap-events --show-lost-events -F "$fields" > "$out/$n.script"
        LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" buildid-list -i "$out/$n.data" > "$out/$n.buildids"
        if test "$method" = S && test "$i" = 1; then
            LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" evlist -v -i "$out/$n.data" > "$out/$n.evlist"
        fi
        if test "$method" = F; then printf '128\n' > "$queue"; fi
        platform 128
    done
done
