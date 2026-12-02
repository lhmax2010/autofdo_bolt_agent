set -eu
umask 077
root=/opt/afdo_agent/work/m6-l1-20261201-platform
inputs=/tmp/m6-l1-inputs-20261201-platform
cache=$root/m6-cache
fault=/sys/kernel/debug/fault_around_bytes
queue=/sys/block/mmcblk0/queue/read_ahead_kb
gov=/sys/devices/system/cpu/cpufreq/policy0/scaling_governor
target_names=(libavcodec.so.62 libavformat.so.62 libavutil.so.60)
export LC_ALL=C
platform() {
    local expect=$1
    test "$(cat /proc/sys/kernel/random/boot_id)" = c7de1b8b-e456-4140-8b80-9ad9b72103cf
    local fl ra
    fl=$(cat "$fault")
    ra=$(cat "$queue")
    printf 'PLATFORM fault_around_bytes=%s read_ahead_kb=%s\n' "$fl" "$ra"
    test "$fl" = 4096 && test "$ra" = "$expect"
}
cool() {
    local temp elapsed=0
    while :; do
        temp=$(cat /sys/class/thermal/thermal_zone0/temp)
        printf 'COOL time=%s temp_mc=%s\n' "$(cat /proc/uptime)" "$temp"
        if test "$temp" -le 58000; then return; fi
        test "$elapsed" -lt 600 || return 97
        sleep 10
        elapsed=$((elapsed+10))
    done
}
init_round() {
    local v=$1 media=$2 soname f libc
    local files=(/lib/ld-linux.so.3 "$root/$v/ffmpeg" "$media")
    for f in "$root/$v/libavfilter.so.11" "$root/$v/libswresample.so.6" "$root/$v/libswscale.so.9" "$root/$v/libm6entry.so"; do
        if test -f "$f"; then files+=("$f"); fi
    done
    for libc in libc libm libgcc_s libpthread; do
        for f in /lib/"$libc".so.[0-9] /usr/lib/"$libc".so.[0-9]; do
            if test -f "$f"; then files+=("$f"); break; fi
        done
    done
    for f in "${files[@]}"; do
        local resident
        resident=$("$cache" hot "$f" | head -1)
        printf 'HOT %s %s\n' "$f" "$resident"
        [[ "$resident" =~ pages=([0-9]+)\ resident=([0-9]+) ]] && test "${BASH_REMATCH[1]}" = "${BASH_REMATCH[2]}"
    done
    for soname in "${target_names[@]}"; do
        f="$root/$v/$soname"
        if grep -s -F " $f" /proc/[0-9]*/maps; then
            printf 'unexpected existing mapping: %s\n' "$f" >&2
            return 95
        fi
        local state
        state=$("$cache" cold "$f" | head -1)
        printf 'COLD %s %s\n' "$f" "$state"
        [[ "$state" == *' resident=0 '* ]] || return 96
    done
}
run_ffmpeg() {
    local v=$1 media=$2 frames=$3
    shift 3
    taskset -c 3 env LD_LIBRARY_PATH="$root/$v" "$@" "$root/$v/ffmpeg" -hide_banner -nostdin -v error -threads 1 -i "$media" -map 0:v:0 -frames:v "$frames" -f null -
}
