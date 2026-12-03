#!/bin/bash
source /opt/afdo_agent/work/m6-l3-resume-20261202/startup-common.sh
set -o pipefail
mode=$1; arm=$2; label=$3
[[ "$mode" =~ ^(oracle|measure)$ ]]
[[ "$arm" =~ ^A-(OF|DEF)$ ]]
[[ "$label" =~ ^[A-Za-z0-9_-]+$ ]]
out="/tmp/afdo_probe/m6-l3-resume-20261202/$label"
mkdir -m 700 "$out"
platform 128 > "$out/platform"
path="$root/position-A/$arm"
(cd "$root"; grep -F "  position-A/$arm/" timing-deployment.sha256 | sha256sum -c)
export HOME="$out" TMPDIR="$out" XDG_CACHE_HOME="$out" XDG_CONFIG_HOME="$out" XDG_STATE_HOME="$out"
export GST_REGISTRY="$out/registry.bin"
# Prepare the plugin registry outside the measurement window.
gst-inspect-1.0 avdec_h264 > "$out/plugin" 2>&1
media="$inputs/test.mp4"
core=(gst-launch-1.0 -e filesrc "location=$media" '!' qtdemux '!' h264parse '!' avdec_h264 max-threads=1 '!' video/x-raw,format=I420,width=1280,height=720,framerate=30/1 '!')
if test "$mode" = oracle; then
    mkfifo "$out/i420" "$out/count-fifo"
    wc -c < "$out/count-fifo" > "$out/bytes" &
    count_pid=$!
    (tee "$out/count-fifo" < "$out/i420" | sha256sum > "$out/digest") &
    stream_pid=$!
    trap 'kill "$count_pid" "$stream_pid" 2>/dev/null || :; rm -f "$out/i420" "$out/count-fifo"' EXIT
    taskset -c 3 env LD_DEBUG=files LD_LIBRARY_PATH="$path" "${core[@]}" filesink "location=$out/i420" > "$out/stdout" 2> "$out/stderr"
    wait "$stream_pid" "$count_pid"
    grep -q 'Got EOS' "$out/stdout"
    rm -f "$out/i420" "$out/count-fifo"
    trap - EXIT
    platform 128 >> "$out/platform"
    exit 0
fi
cool > "$out/cooldown"
previous=$(cat "$gov")
test "$previous" = schedutil
sampler=''
restore() {
    rc=$?
    trap - EXIT HUP INT TERM
    if test -n "$sampler"; then kill "$sampler" 2>/dev/null || :; wait "$sampler" 2>/dev/null || :; fi
    printf '%s\n' "$previous" > "$gov" || rc=90
    test "$(cat "$gov")" = "$previous" || rc=90
    platform 128 >> "$out/platform" || rc=90
    exit "$rc"
}
trap restore EXIT
trap 'exit 130' HUP INT TERM
printf 'performance\n' > "$gov"
test "$(cat "$gov")" = performance
for f in /sys/devices/system/cpu/cpufreq/policy0/{scaling_cur_freq,cpuinfo_cur_freq} /sys/class/thermal/thermal_zone*/temp /sys/class/hwmon/hwmon*/in0_lcrit_alarm; do
    if test -r "$f"; then printf '%s\n' "$f"; fi
done > "$out/capabilities"
cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq > "$out/fixed-frequency"
sample() {
    while :; do
        local stamp file values=()
        read -r stamp _ </proc/uptime
        while read -r file; do values+=("$(cat "$file" 2>/dev/null || echo unknown)"); done < "$out/capabilities"
        printf '%s %s\n' "$stamp" "${values[*]}" >> "$out/telemetry"
        if test -s "$out/exit-at" && awk -v now="$stamp" -v target="$(cat "$out/exit-at")" 'BEGIN{exit !(now>=target)}'; then return; fi
        sleep 1
    done
}
taskset -c 0 bash -c "$(declare -f sample); out=\$1; sample" _ "$out" &
sampler=$!
count=0
while test ! -s "$out/telemetry"; do
    kill -0 "$sampler"
    sleep .1
    count=$((count+1))
    test "$count" -lt 80
done
first=$(head -1 "$out/telemetry" | cut -d' ' -f1)
while ! awk -v first="$first" '{exit !($1>=first+1)}' /proc/uptime; do
    kill -0 "$sampler"; sleep .1
done
read -r begin _ < /proc/uptime
LD_LIBRARY_PATH=/opt/afdo_agent/lib /opt/afdo_agent/tools/perf stat --no-big-num -x ';' -e task-clock,cycles,instructions -o "$out/perf" -- \
    taskset -c 3 env LD_LIBRARY_PATH="$path" "$cache" run "${core[@]}" fakesink sync=false > "$out/stdout" 2> "$out/stderr"
read -r end _ < /proc/uptime
printf '%s %s\n' "$begin" "$end" > "$out/times"
awk -v end="$end" 'BEGIN{printf "%.2f\n",end+1}' > "$out/exit-at"
wait "$sampler"
sampler=''
grep -q 'Got EOS' "$out/stdout"
