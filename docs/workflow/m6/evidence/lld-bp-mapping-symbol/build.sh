#!/bin/bash
set -eu
D=$(cd "$(dirname "$0")/.." && pwd)
W=$(cd "$D/../.." && pwd)
exec 8<"$W/temp/host-gbs.lock"
flock -x 8
cd "$D"
echo '{"stage":"configure LLD"}' >progress.json
code/box.sh cmake -G Ninja -S /tmp/src/lld -B /tmp/build -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DLLVM_LINK_LLVM_DYLIB=ON -DLLVM_INCLUDE_TESTS=OFF -DLLVM_APPEND_VC_REV=OFF -DLLVM_TABLEGEN_EXE=/usr/bin/llvm-tblgen -DLLVM_USE_LINKER=lld
echo '{"stage":"compile standalone LLD"}' >progress.json
code/box.sh ninja -j4 lld
