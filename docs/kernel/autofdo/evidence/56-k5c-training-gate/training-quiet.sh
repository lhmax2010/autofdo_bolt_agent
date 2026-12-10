#!/bin/bash
set -euo pipefail
export LC_ALL=C
d=$1
[[ $d =~ ^/opt/afdo_agent/k1f-1/boots/k4cr47-k5c-session-0[23]-retry$ ]]
[[ $(id -u) == 0 && $(uname -r) == 6.12.87-arm-rpi4-v7l-kgcov ]]
[[ $(cat /proc/sys/kernel/random/boot_id) == "$(cat "$d/direct/boot-id")" ]]
out=$d/quiet-gate.tsv
[[ ! -e $out ]]
uptime_seconds() { read -r now _ < /proc/uptime; printf '%s\n' "${now%.*}"; }
start=$(uptime_seconds)
end=$((start+1800))
cpu=$(head -1 /proc/stat)
streak=0
method=timeout
while (( $(uptime_seconds) < end )); do
    remaining=$((end-$(uptime_seconds)))
    (( remaining >= 4 )) || { sleep "$((remaining > 0 ? remaining : 0))"; break; }
    sleep 5
    latest=$(head -1 /proc/stat)
    read -r stamp _ </proc/uptime
    result=$(awk -v old="$cpu" -v new="$latest" 'BEGIN {
        split(old,a); split(new,b); for(i=2;i<=9;i++) total+=b[i]-a[i];
        if(total<=0) exit 1;
        busy=100*(total-b[5]+a[5]-b[6]+a[6])/total;
        printf "%.9f %d\n",busy,(busy<2.91)
    }')
    read -r percent below <<< "$result"
    printf '%s\t%s\t%s\t%s\n' "$stamp" "$percent" "$below" "$(cat /sys/class/thermal/thermal_zone0/temp)" >> "$out"
    ps -eo pid,pcpu,comm --sort=-pcpu | head -6 >> "$d/quiet-top5.txt" || :
    if ((below)); then ((streak+=1)); else streak=0; fi
    if ((streak>=6)); then method=consecutive; break; fi
    cpu=$latest
done
read -r stamp _ </proc/uptime
awk -v finish="$stamp" '$1 > finish-600 && $1<=finish' "$out" > "$d/quiet-last600.tsv"
summary=$(sort -nk2 "$d/quiet-last600.tsv" | awk '{a[NR]=$2; good+=$3} END {
    if(!NR)exit 1;
    med=(a[int((NR+1)/2)]+a[int((NR+2)/2)])/2;
    printf "samples=%d below=%d median=%.9f max=%.9f median_pass=%d",NR,good,med,a[NR],(med<=2.91)
}')
if [[ $method == timeout && $summary == *'median_pass=1' ]]; then method=median; fi
printf 'method=%s end_uptime=%s %s\n' "$method" "$stamp" "$summary" | tee "$d/quiet-decision.txt"
if [[ $method == timeout ]]; then echo QUIET_GATE_TIMEOUT >&2; exit 76; fi
date -u +%FT%TZ > "$d/QUIET_OK"
grep -E '^(MemTotal|MemFree|MemAvailable|Slab|KernelStack|PageTables):' /proc/meminfo > "$d/meminfo.quiet"
echo QUIET_OK
