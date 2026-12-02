source /opt/afdo_agent/work/m6-l2-20261202/startup-common.sh
out=/tmp/afdo_probe/m6-l2-20261202/model-held-out
mkdir -m 700 "$out"
platform 128
perf=/opt/afdo_agent/tools/perf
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
for scene in tos1 tos60 sintel; do
    for run in 01 02 03; do
        for arm in DEF OF; do
            v=position-A/U-$arm
            name=$arm-$scene-$run
            media=$inputs/test.mp4
            frames=1
            case "$scene" in
                tos60) frames=60 ;;
                sintel) frames=60; media=$inputs/untrained.mp4 ;;
            esac
            args=(-hide_banner -nostdin -v error -threads 1 -i "$media" -map 0:v:0 -frames:v "$frames")
            if test "$scene" = sintel; then args+=(-c:v copy); fi
            printf '@@ run=%s\n' "$name"
            cool
            platform 128
            printf '0\n' > "$queue"
            platform 0
            init_round "$v" "$media"
            LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" record -e major-faults,page-faults -c 1 -d -o "$out/$name.data" \
                -- taskset -c 3 env LD_LIBRARY_PATH="$root/$v" "$root/$v/ffmpeg" "${args[@]}" -f null -
            for dso in "${target_names[@]}"; do
                printf '@@ residency=%s/%s\n' "$name" "$dso"
                "$cache" state "$root/$v/$dso"
            done
            LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" script -i "$out/$name.data" --show-mmap-events --show-lost-events -F time,pid,tid,event,ip,addr,dso > "$out/$name.script"
            LD_LIBRARY_PATH=/opt/afdo_agent/lib "$perf" buildid-list -i "$out/$name.data" > "$out/$name.buildids"
            printf '128\n' > "$queue"
            platform 128
        done
    done
done
