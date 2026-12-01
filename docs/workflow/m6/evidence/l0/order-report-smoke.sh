#!/bin/bash
set -euo pipefail
root=$1
d=$2
buildroot="$root/temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0"
published="$root/temp/profgen-release-20261114c/extracted"
tool="$d/tool/usr/bin"
ev="$d/evidence"
ld=("$buildroot/lib64/ld-linux-x86-64.so.2" --library-path "$published/usr/lib64:$buildroot/lib64:$buildroot/usr/lib64")
lld=("${ld[@]}" "$tool/ld.lld")
nm=("${ld[@]}" "$tool/llvm-nm")
mc=("${ld[@]}" "$tool/llvm-mc")
prof=("${ld[@]}" "$published/usr/bin/llvm-profdata")
cd "$d/test"
"${lld[@]}" --version > "$ev/lld-version.txt"
"${prof[@]}" --version > "$ev/profdata-version.txt"
sha256sum "$tool/lld" "$tool/llvm-nm" "$tool/llvm-mc" "$published/usr/bin/llvm-profdata" "$published/usr/lib64/libLLVM.so.22.1" > "$ev/tools.sha256"
python3 -B - "$root/src/llvm/lld/test/ELF/bp-section-orderer.s" <<'PY'
import re,sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
parts=re.split(r'^[#;]--- ([^\n]+)\n',s,flags=re.M)
for name, content in zip(parts[1::2],parts[2::2]):
    if name in ('a.s','a.txt','a.proftext'):
        Path(name).write_text(content)
assert all(Path(p).is_file() for p in ('a.s','a.txt','a.proftext'))
PY
cp -- "$root/src/llvm/lld/test/ELF/cgprofile-print.s" cg.s
cat >> cg.s <<'ASM'
.cg_profile A, B, 5
.cg_profile B, C, 50
.cg_profile C, D, 40
.cg_profile D, B, 10
ASM
"${mc[@]}" -filetype=obj -triple=aarch64 a.s -o a.o
"${prof[@]}" merge a.proftext -o a.profdata
"${prof[@]}" show --temporal-profile-traces a.profdata > "$ev/temporal-show.txt"
"${prof[@]}" order a.profdata -o "$ev/temporal-order.txt"
"${lld[@]}" -o BASE.elf a.o > "$ev/base-link.txt" 2>&1
"${lld[@]}" -o L-OF.elf a.o --symbol-ordering-file=a.txt --print-symbol-order=L-OF.order > "$ev/of-link.txt" 2>&1
"${lld[@]}" -o L-BP.elf a.o --irpgo-profile=a.profdata --bp-startup-sort=function --verbose-bp-section-orderer --print-symbol-order=L-BP.order > "$ev/bp-link.txt" 2>&1
for label in BASE L-OF L-BP; do
  "${nm[@]}" -jn "$label.elf" > "$ev/$label.final.txt"
done
"${mc[@]}" -filetype=obj -triple=x86_64-pc-linux cg.s -o cg.o
printf '%s\n' D C B A > override.txt
"${lld[@]}" -e A cg.o --call-graph-profile-sort=hfsort --symbol-ordering-file=override.txt --print-symbol-order="$ev/hfsort.order" -o cg-hf.elf > "$ev/hfsort-link.txt" 2>&1
"${nm[@]}" -jn cg-hf.elf > "$ev/hfsort.final.txt"
"${lld[@]}" -e A cg.o --symbol-ordering-file=override.txt --print-symbol-order=cg-default.order -o cg-default.elf > "$ev/cg-default-link.txt" 2>&1
"${nm[@]}" -jn cg-default.elf > "$ev/cg-default.final.txt"
for file in L-OF.order L-BP.order cg-default.order; do
  if [[ -f "$file" ]]; then printf '%s present\n' "$file"; else printf '%s absent\n' "$file"; fi
done > "$ev/print-output.txt"
cat > thumb.s <<'ASM'
.syntax unified
.thumb
.macro function name
.section .text.\name,"ax",%progbits
.globl \name
.type \name,%function
.thumb_func
\name:
  bx lr
.size \name, .-\name
.endm
function _start
function D
function C
function B
function L1
function A
ASM
printf '%s\n' A L1 B C > thumb.txt
"${mc[@]}" -filetype=obj -triple=thumbv7-linux-gnueabihf thumb.s -o thumb.o
"${lld[@]}" -o THUMB-BASE.elf thumb.o > "$ev/thumb-base-link.txt" 2>&1
"${lld[@]}" -o THUMB-OF.elf thumb.o --symbol-ordering-file=thumb.txt --print-symbol-order=THUMB-OF.order > "$ev/thumb-of-link.txt" 2>&1
"${lld[@]}" -o THUMB-BP.elf thumb.o --irpgo-profile=a.profdata --bp-startup-sort=function --verbose-bp-section-orderer --print-symbol-order=THUMB-BP.order > "$ev/thumb-bp-link.txt" 2>&1
for label in THUMB-BASE THUMB-OF THUMB-BP; do
  "${nm[@]}" -jn "$label.elf" > "$ev/$label.final.txt"
done
for file in THUMB-OF.order THUMB-BP.order; do
  if [[ -f "$file" ]]; then printf '%s present\n' "$file"; else printf '%s absent\n' "$file"; fi
done >> "$ev/print-output.txt"
"${prof[@]}" merge --temporal-profile-trace-reservoir-size=1 --temporal-profile-max-trace-length=2 a.proftext -o truncated.profdata
"${prof[@]}" show --temporal-profile-traces truncated.profdata > "$ev/temporal-truncated.txt"
printf '%s\n' missing_symbol > absent.txt
"${lld[@]}" -o warn.elf thumb.o --symbol-ordering-file=absent.txt > "$ev/thumb-warn.txt" 2>&1
"${lld[@]}" -o suppressed.elf thumb.o --symbol-ordering-file=absent.txt --no-warn-symbol-ordering > "$ev/thumb-suppressed.txt" 2>&1
