#!/bin/sh
# Run inside the build root, using the tools from its frozen package set.
set -efu

mode=$1
shift

undefined() {
    case "$1" in -*) nm_path=./$1 ;; *) nm_path=$1 ;; esac
    result=$(LC_ALL=C llvm-nm --format=posix --undefined-only "$nm_path") || return
    printf '%s\n' "$result" | awk '$1 ~ /^llvm\./ && $2 == "U" {print $1}'
}

math_flag() {
    symbol_name=${1#llvm.}
    base=${symbol_name%.*}
    case "$base" in log10|log|log2|exp|exp2|pow|sin|cos) ;; *) return 1 ;; esac
    case "$symbol_name" in
        *.f64) printf '%s\n' "-fno-builtin-$base" ;;
        *.f32) printf '%s\n' "-fno-builtin-${base}f" ;;
        *) return 1 ;;
    esac
}

diagnose() {
    obj=$1 symbol=$2
    # The call-graph relocation table records pairs of caller and callee.
    data=$(LC_ALL=C readelf -Wr -- "$obj") || return
    callers=$(printf '%s\n' "$data" | awk -v name="$symbol" '
        /^Relocation section/ {callgraph=($3 ~ /\.rel(a)?\.llvm\.call-graph-profile/); n=0}
        callgraph && $1 ~ /^[[:xdigit:]]+$/ && $3 ~ /^R_/ {
            if (n % 2 == 0) caller=$5
            else if ($5 == name) print caller
            n++
        }' | sort -u)
    flag=$(math_flag "$symbol") || flag=none
    if [ -z "$callers" ]; then
        callers=$(printf '%s\n' "$data" | awk -v name="$symbol" '
            /^Relocation section/ {section=$3}
            $5 == name && section ~ /\.rel(a)?\.text\./ {
                sub(/^.*\.rel(a)?\.text\./,"",section)
                sub(/[^[:alnum:]_.$-].*$/,"",section)
                print section
            }' | sort -u)
        flag=none
    fi
    printf 'profile-link-guard: %s: U %s; caller=%s; suggested=%s\n' \
        "$obj" "$symbol" "${callers:-unresolved}" "$flag" >&2
    test -n "$callers" && test "$flag" != none
}

scan() {
    misses=$(undefined "$1") || exit 1
    for name in $misses; do diagnose "$1" "$name" || :; done
    test -z "$misses"
}

case "$mode" in
    check)
        for input do scan "$input" || exit 1; done
        ;;
    compile)
        policy=$1
        shift
        test "$#" -gt 0
        "$@"
        output=
        previous=
        for argument do
            if [ "$previous" = -o ]; then output=$argument; fi
            previous=$argument
        done
        case "$output" in *.o) ;; *) exit 0 ;; esac
        missing=$(undefined "$output") || exit 1
        test -n "$missing" || exit 0
        repair_flags=
        for name in $missing; do
            diagnose "$output" "$name" || exit 1
            [ "$policy" = repair ] || exit 1
            flag=$(math_flag "$name")
            repair_flags="$repair_flags $flag"
        done
        # The only words expanded here are fixed flags returned by math_flag.
        "$@" $repair_flags
        scan "$output" || exit 1
        for name in $missing; do
            printf 'WF_PROFILE_REPAIR %s %s %s\n' "$output" "$name" "$(math_flag "$name")"
        done
        ;;
    link)
        next=
        for argument do
            if [ "$next" = -o ]; then next=; continue; fi
            case "$argument" in
                -o) next=-o ;;
                *.o|*.a) scan "$argument" || exit 1 ;;
                @*.objs)
                    # FFmpeg emits a whitespace-delimited list of object paths.
                    for input in $(cat -- "${argument#@}"); do scan "$input" || exit 1; done ;;
            esac
        done
        exec "$@"
        ;;
    *) exit 2 ;;
esac
