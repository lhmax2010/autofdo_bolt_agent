source /opt/afdo_agent/work/m6-l2-20261202/startup-common.sh
out=/tmp/afdo_probe/m6-l2-20261202/collect-et
mkdir -m 700 "$out"
platform 128
for i in {1..10}; do
    variants=(C_E C_U)
    if test $((i % 2)) = 0; then variants=(C_U C_E); fi
    for v in "${variants[@]}"; do
        printf '@@ run=%s-%02d\n' "$v" "$i"
        platform 128
        cool
        init_round "$v" "$inputs/train.mp4"
        name="$out/$v-$(printf '%02d' "$i")"
        if test "$v" = C_U; then
            run_ffmpeg "$v" "$inputs/train.mp4" 60 "AFDO_M6_ENTRY_LOG=$name.entry" "LLVM_PROFILE_FILE=$name.%m-%p.profraw"
        else
            run_ffmpeg "$v" "$inputs/train.mp4" 60 "AFDO_M6_ENTRY_LOG=$name.entry"
        fi
        test -s "$name.entry"
        platform 128
    done
done
