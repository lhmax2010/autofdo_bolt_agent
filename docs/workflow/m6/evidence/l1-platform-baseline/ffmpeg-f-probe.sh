source /opt/afdo_agent/work/m6-l1-20261201-platform/startup-common.sh
out=/tmp/m6-l1-actual-f-20261201-platform
mkdir -m 700 "$out"
platform 128
v=BASE-A
media=$inputs/train.mp4
perf=/opt/afdo_agent/tools/perf
export PATH=$PATH LC_ALL=C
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
for treatment in F normal; do
    cool
    if test "$treatment" = F; then
        printf '0\n' > "$queue"
        platform 0
    else
        printf '128\n' > "$queue"
        platform 128
    fi
    init_round "$v" "$media"
    cat /sys/block/mmcblk0/stat
    LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" record -e major-faults,page-faults -c 1 -d -o "$out/$treatment.data" \
        -- taskset -c 3 env LD_LIBRARY_PATH="$root/$v" "$root/$v/ffmpeg" -hide_banner -nostdin -v error -threads 1 -i "$media" -map 0:v:0 -frames:v 60 -f null -
    cat /sys/block/mmcblk0/stat
    for soname in "${target_names[@]}"; do
        printf '@@ %s %s\n' "$treatment" "$soname"
        "$cache" state "$root/$v/$soname"
    done
    LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" script -i "$out/$treatment.data" --show-mmap-events --show-lost-events -F time,pid,tid,event,ip,addr,dso > "$out/$treatment.script"
done
