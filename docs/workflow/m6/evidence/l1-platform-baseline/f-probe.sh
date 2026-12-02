set -eu
cd /opt/afdo_agent/work/m6-l1-20261201-platform
sha256sum -c owned.sha256
queue=/sys/block/mmcblk0/queue/read_ahead_kb
fault=/sys/kernel/debug/fault_around_bytes
tmp=/tmp/m6-l1-20261201-platform
test "$(cat "$fault")" = 4096
test "$(cat "$queue")" = 128
test "$(cat /proc/sys/kernel/random/boot_id)" = c7de1b8b-e456-4140-8b80-9ad9b72103cf
restore() {
    status=$?
    trap - EXIT HUP INT TERM
    if test "$(cat "$queue")" != 128; then
        printf '128\n' > "$queue" || status=90
    fi
    printf 'EXIT_STATUS=%s fault=%s read_ahead=%s\n' "$status" "$(cat "$fault")" "$(cat "$queue")"
    test "$(cat "$fault")" = 4096 && test "$(cat "$queue")" = 128 || status=90
    exit "$status"
}
trap restore EXIT
trap 'exit 130' HUP INT TERM
test "$(stat -f -c %T /tmp)" = tmpfs
mkdir -m 700 "$tmp"
export LD_LIBRARY_PATH=/opt/afdo_agent/lib
perf=/opt/afdo_agent/tools/perf
printf '%s  %s\n' 41b9b9a0d41da1b2a600c84ffa482ea05c52af54af094f5c6a2bf52d6aa13138 "$perf" 49fcc90da72ac2eabd7bbdb0a71566ea2284a532f98730ca46496782f30fb69e /opt/afdo_agent/lib/libLLVM.so.22.1 | sha256sum -c
for mode in F normal; do
    if test "$mode" = F; then
        printf '0\n' > "$queue"
        test "$(cat "$queue")" = 0
    else
        printf '128\n' > "$queue"
        test "$(cat "$queue")" = 128
    fi
    printf '@@ %s: fault=%s read_ahead=%s\n' "$mode" "$(cat "$fault")" "$(cat "$queue")"
    cold=$(./m6-cache cold libavcodec-demo.so)
    printf '%s\n' "$cold"
    case "$cold" in *' resident=0 '*) ;; *) exit 91 ;; esac
    cat /sys/block/mmcblk0/stat
    set +e
    "$perf" record -e major-faults,page-faults -c 1 -d -o "$tmp/$mode.data" -- ./m6-cache touch libavcodec-demo.so 128 512 768
    rc=$?
    set -e
    printf 'perf_record_exit=%s\n' "$rc"
    cat /sys/block/mmcblk0/stat
    if test "$rc" = 0; then
        set +e
        "$perf" script -i "$tmp/$mode.data" --show-mmap-events --show-lost-events -F time,pid,tid,event,ip,addr,dso
        rc=$?
        set -e
        printf 'perf_script_exit=%s\n' "$rc"
    fi
done
