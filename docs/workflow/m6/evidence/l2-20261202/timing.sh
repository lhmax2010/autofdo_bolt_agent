#!/bin/bash
source /opt/afdo_agent/work/m6-l2-20261202/startup-common.sh
set -o pipefail
block=$1
[[ "$block" =~ ^[0-9]{3}-[12]$ ]]
paths=/tmp/afdo_probe/m6-l2-20261202/measure
out=$paths/$block
manifest=$root/timing-deployment.sha256
plan=$paths/$block.plan
test -f "$plan"
mkdir -m 700 "$out"
exec >"$out/driver.log" 2>&1
platform 128
saved=$(cat "$gov")
test "$saved" = schedutil
sampler=''
restore() {
    rc=$?
    trap - EXIT HUP INT TERM
    if test -n "$sampler"; then kill "$sampler" 2>/dev/null || :; wait "$sampler" 2>/dev/null || :; fi
    printf '%s\n' "$saved" > "$gov" || rc=90
    test "$(cat "$gov")" = "$saved" || rc=90
    printf 'governor_after=%s\n' "$(cat "$gov")"
    platform 128 || rc=90
    exit "$rc"
}
trap restore EXIT
trap 'exit 130' HUP INT TERM
printf 'performance\n' > "$gov"
test "$(cat "$gov")" = performance
for f in /sys/devices/system/cpu/cpufreq/policy0/{scaling_cur_freq,cpuinfo_cur_freq} /sys/class/thermal/thermal_zone*/temp /sys/class/hwmon/hwmon*/in0_lcrit_alarm; do
    if test -r "$f"; then printf '%s\n' "$f"; fi
done > "$out/capabilities.txt"
cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq > "$out/fixed-frequency.txt"
export HOME="$out" TMPDIR="$out" XDG_CACHE_HOME="$out" XDG_CONFIG_HOME="$out" XDG_STATE_HOME="$out"

sample() {
    local file=$1 request=$2
    while :; do
        local t f
        read -r t _ < /proc/uptime
        local values=()
        while read -r f; do values+=("$(cat "$f" 2>/dev/null || echo unknown)"); done < "$out/capabilities.txt"
        printf '%s %s\n' "$t" "${values[*]}" >> "$file"
        if test -s "$request" && awk -v now="$t" -v target="$(cat "$request")" 'BEGIN{exit !(now>=target)}'; then return; fi
        sleep 1
    done
}

round() {
    local number=$1 role=$2 variant=$3 place=$4
    local dir=position-$place/$variant path="$root/position-$place/$variant"
    local prefix="$out/$number.$role.$variant"
    local media frames start end sampler_checks
    case "$role" in
        tos1) media="$inputs/test.mp4"; frames=1 ;;
        tos60) media="$inputs/test.mp4"; frames=60 ;;
        sintel) media="$inputs/untrained.mp4"; frames=60 ;;
        *) return 4 ;;
    esac
    printf '@@ round=%s scene=%s arm=%s place=%s\n' "$number" "$role" "$variant" "$place"
    platform 128 > "$prefix.platform"
    cool
    printf 'preflight_memory_kb='; awk '$1=="MemAvailable:"{print $2}' /proc/meminfo
    (cd "$root"; grep -F "  $dir/" "$manifest" | sha256sum -c)
    init_round "$dir" "$media"
    taskset -c 0 bash -c "$(declare -f sample); out=\$3; sample \"\$1\" \"\$2\"" _ "$prefix.telemetry" "$prefix.request" "$out" &
    sampler=$!
    sampler_checks=0
    while test ! -s "$prefix.telemetry"; do
        kill -0 "$sampler"
        sleep .1
        sampler_checks=$((sampler_checks+1))
        test "$sampler_checks" -lt 80
    done
    local start_gate
    start_gate=$(head -1 "$prefix.telemetry" | cut -d' ' -f1)
    while ! awk -v first="$start_gate" '{exit !($1>=first+1)}' /proc/uptime; do
        kill -0 "$sampler"; sleep .1
    done
    cat /sys/block/mmcblk0/stat > "$prefix.disk-before"
    read -r start _ < /proc/uptime
    local ffmpeg_args=(-hide_banner -nostdin -v error -threads 1 -i "$media" -map 0:v:0 -frames:v "$frames")
    if test "$role" = sintel; then ffmpeg_args+=(-c:v copy); fi
    ffmpeg_args+=(-f null -)
    set +e
    LD_LIBRARY_PATH=/opt/afdo_agent/lib /opt/afdo_agent/tools/perf stat --no-big-num -x ';' -e task-clock,cycles,instructions -o "$prefix.perf" -- \
        taskset -c 3 env LD_LIBRARY_PATH="$path" "$cache" run "$path/ffmpeg" "${ffmpeg_args[@]}" > "$prefix.stdout" 2> "$prefix.stderr"
    local rc=$?
    set -e
    read -r end _ < /proc/uptime
    printf '%s %s %s\n' "$start" "$end" "$rc" > "$prefix.times"
    awk -v end="$end" 'BEGIN{printf "%.2f\n",end+1}' > "$prefix.request"
    sampler_checks=0
    while kill -0 "$sampler" 2>/dev/null; do
        sleep .1
        sampler_checks=$((sampler_checks+1))
        test "$sampler_checks" -lt 80
    done
    wait "$sampler"; sampler=''
    cat /sys/block/mmcblk0/stat > "$prefix.disk-after"
    local name
    for name in "${target_names[@]}"; do
        printf 'DSO=%s\n' "$name"
        "$cache" state "$path/$name"
    done > "$prefix.resident"
    platform 128 >> "$prefix.platform"
    test "$rc" = 0
}

while read -r number role variant place; do
    round "$number" "$role" "$variant" "$place"
done < "$plan"
