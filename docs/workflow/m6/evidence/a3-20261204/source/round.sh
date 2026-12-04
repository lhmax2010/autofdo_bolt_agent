#!/bin/bash
source /opt/afdo_agent/work/m6-a3-20261204/startup-common.sh
set -o pipefail
mode=$1
plan=$2
out=$3
[[ "$mode" =~ ^(measure|oracle|warm)$ && "$out" =~ ^/tmp/m6-a3-20261204/[A-Za-z0-9_-]+$ ]]
test "$(id -u)" = 0
test "$(cat "$gov")" = schedutil
mkdir -m 700 "$out"
export XDG_CACHE_HOME="$out" XDG_CONFIG_HOME="$out" XDG_STATE_HOME="$out" TMPDIR="$out"
export GST_REGISTRY="$out/registry.bin"
manifest="$root/timing-deployment.sha256"
sampler=''
cleanup() {
    rc=$?
    trap - EXIT HUP INT TERM
    if test -n "$sampler"; then kill "$sampler" 2>/dev/null || :; wait "$sampler" 2>/dev/null || :; fi
    test "$(cat "$gov")" = schedutil || rc=90
    platform 128 || rc=90
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
gst-inspect-1.0 avdec_h264 > "$out/plugin" 2>&1
policy=/sys/devices/system/cpu/cpufreq/policy0
for f in "$policy"/{scaling_cur_freq,cpuinfo_cur_freq} /sys/class/thermal/thermal_zone*/temp /sys/class/hwmon/hwmon*/in0_lcrit_alarm; do
    if test -r "$f"; then printf '%s\n' "$f"; fi
done > "$out/capabilities"
sample() {
    local path=$1 target=$2 stamp file
    while :; do
        read -r stamp _ </proc/uptime
        local values=()
        while read -r file; do values+=("$(cat "$file" 2>/dev/null || echo unknown)"); done < "$out/capabilities"
        printf '%s %s\n' "$stamp" "${values[*]}" >> "$path"
        if test -s "$target" && awk -v now="$stamp" -v done="$(cat "$target")" 'BEGIN{exit !(now>=done)}'; then return; fi
        sleep 1
    done
}
while read -r index scene arm place; do
    [[ "$arm" =~ ^A-(DEF|OF|OFH|TL|TLM|BPM)$ && "$place" =~ ^[AB]$ && "$index" =~ ^[0-9]+$ ]]
    dest="position-$place/$arm"
    path="$root/$dest"
    prefix="$out/$index.$scene.$arm"
    printf '@@ round=%s scene=%s arm=%s place=%s\n' "$index" "$scene" "$arm" "$place"
    platform 128 > "$prefix.platform"
    test "$(cat "$gov")" = schedutil
    (cd "$root"; grep -F "  $dest/" "$manifest" | sha256sum -c) > "$prefix.sha"
    if test "$scene" = steady; then
        media="$inputs/test.mp4"
        cmd=(gst-launch-1.0 -e filesrc "location=$media" '!' qtdemux '!' h264parse '!' avdec_h264 max-threads=1 '!' video/x-raw,format=I420,width=1280,height=720,framerate=30/1 '!')
        if test "$mode" = oracle; then
            mkfifo "$prefix.i420" "$prefix.count-fifo"
            wc -c < "$prefix.count-fifo" > "$prefix.bytes" &
            count_pid=$!
            (tee "$prefix.count-fifo" < "$prefix.i420" | sha256sum > "$prefix.digest") &
            stream_pid=$!
            if taskset -c 3 env LD_DEBUG=files LD_LIBRARY_PATH="$path" "${cmd[@]}" filesink "location=$prefix.i420" > "$prefix.stdout" 2> "$prefix.stderr"; then
                wait "$stream_pid" "$count_pid"
                rm -- "$prefix.i420" "$prefix.count-fifo"
            else
                kill "$count_pid" "$stream_pid" 2>/dev/null || :
                wait "$count_pid" "$stream_pid" 2>/dev/null || :
                rm -- "$prefix.i420" "$prefix.count-fifo"
                exit 96
            fi
            grep -q 'Got EOS' "$prefix.stdout"
            platform 128 >> "$prefix.platform"
            continue
        fi
        cmd+=(fakesink sync=false)
        {
            for target in "$media" "$path/${target_names[0]}" "$path/${target_names[1]}" "$path/${target_names[2]}"; do
                result=$("$cache" hot "$target" | head -1)
                printf '%s %s\n' "$target" "$result"
                [[ "$result" =~ pages=([0-9]+)\ resident=([0-9]+) ]] && test "${BASH_REMATCH[1]}" = "${BASH_REMATCH[2]}"
            done
        } > "$prefix.hot"
    else
        [[ "$scene" =~ ^(tos1|sintel)$ ]]
        if test "$scene" = tos1; then
            media="$inputs/test.mp4"
            cmd=("$path/ffmpeg" -hide_banner -nostdin -v error -threads 1 -i "$media" -map 0:v:0 -frames:v 1)
        else
            media="$inputs/untrained.mp4"
            cmd=("$path/ffmpeg" -hide_banner -nostdin -v error -threads 1 -i "$media" -map 0:v:0 -frames:v 60 -c:v copy)
        fi
        cmd+=(-f null -)
        init_round "$dest" "$media" > "$prefix.cold"
    fi
    cool > "$prefix.cool"
    if test "$mode" = warm; then
        taskset -c 3 env LD_LIBRARY_PATH="$path" "$cache" run "${cmd[@]}" > "$prefix.stdout" 2> "$prefix.stderr"
        grep -q 'Got EOS' "$prefix.stdout"
        platform 128 >> "$prefix.platform"
        continue
    fi
    export out
    taskset -c 0 bash -c "$(declare -f sample); sample \"\$1\" \"\$2\"" _ "$prefix.telemetry" "$prefix.request" &
    sampler=$!
    count=0
    while test ! -s "$prefix.telemetry"; do
        kill -0 "$sampler"
        sleep .1
        count=$((count+1))
        test "$count" -lt 80
    done
    first=$(head -1 "$prefix.telemetry" | cut -d' ' -f1)
    while ! awk -v first="$first" '{exit !($1>=first+1)}' /proc/uptime; do kill -0 "$sampler"; sleep .1; done
    cat /sys/block/mmcblk0/stat > "$prefix.disk-before"
    read -r begin _ < /proc/uptime
    taskset -c 3 env LD_LIBRARY_PATH="$path" "$cache" run "${cmd[@]}" > "$prefix.stdout" 2> "$prefix.stderr"
    read -r end _ < /proc/uptime
    printf '%s %s\n' "$begin" "$end" > "$prefix.times"
    awk -v end="$end" 'BEGIN{printf "%.2f\n",end+1}' > "$prefix.request"
    wait "$sampler"
    sampler=''
    if test "$scene" = steady; then grep -q 'Got EOS' "$prefix.stdout"; fi
    cat /sys/block/mmcblk0/stat > "$prefix.disk-after"
    for name in "${target_names[@]}"; do
        printf '%s ' "$name"
        "$cache" state "$path/$name"
    done > "$prefix.resident"
    platform 128 >> "$prefix.platform"
done < "$plan"
