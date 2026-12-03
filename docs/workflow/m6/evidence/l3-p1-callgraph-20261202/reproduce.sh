#!/usr/bin/env bash
set -euo pipefail

inputs=$(cd "$(dirname "$0")" && pwd)
output=${1:?Usage: bash reproduce.sh OUTPUT_DIRECTORY}
: "${LLVM_BIN:?Set LLVM_BIN to the LLVM 22.1.8 tools directory}"
: "${ARM_SYSROOT:?Set ARM_SYSROOT to the armv7l Tizen build sysroot}"
mkdir -p -- "$output"
cd -- "$output"

run() {
    local name=$1
    shift
    if [[ -n "${TOOL_LOADER:-}" ]]; then
        "$TOOL_LOADER" --library-path "${TOOL_LIBRARY_PATH:?Set the LLVM shared library search path}" "$LLVM_BIN/$name" "$@"
    else
        "$LLVM_BIN/$name" "$@"
    fi
}

run clang --version
run ld.lld --version
run llvm-profdata merge -o repro.profdata "$inputs/repro.proftext"
for variant in arm-default arm-noicp arm-nolog10 aarch64-default; do
    target=armv7l-tizen-linux-gnueabi
    options=(-mthumb)
    case "$variant" in
        arm-noicp) options+=(-mllvm -disable-icp) ;;
        arm-nolog10) options+=(-fno-builtin-log10) ;;
        aarch64-default) target=aarch64-tizen-linux-gnu; options=() ;;
    esac
    run clang --target="$target" -O3 -fpic -fno-math-errno -fno-signed-zeros \
        -fprofile-use=repro.profdata "${options[@]}" -Rpass=pgo-icall-prom \
        -c "$inputs/repro.c" -o "$variant.o"
    run llvm-nm -u "$variant.o" > "$variant.nm"
    if [[ "$target" == arm* ]]; then
        run ld.lld -shared --no-undefined -o "$variant.so" "$variant.o" "$ARM_SYSROOT/lib/libm.so.6"
        rc=0
        run ld.lld -o "$variant.elf" -e 0 --no-as-needed --no-allow-shlib-undefined \
            -rpath-link "$ARM_SYSROOT/lib" "$variant.so" "$ARM_SYSROOT/lib/libm.so.6" \
            "$ARM_SYSROOT/lib/libc.so.6" 2> "$variant.stderr" || rc=$?
        printf "%s %s\n" "$variant" "$rc"
        cat "$variant.stderr"
        case "$variant" in
            arm-default|arm-noicp)
                test "$rc" -eq 1
                grep -q "undefined reference: llvm.log10.f64" "$variant.stderr" ;;
            arm-nolog10) test "$rc" -eq 0 ;;
        esac
    fi
done
grep -q "llvm.log10.f64" arm-default.nm
grep -q "llvm.log10.f64" arm-noicp.nm
if grep -q "llvm.log10.f64" arm-nolog10.nm aarch64-default.nm; then
    exit 1
fi
