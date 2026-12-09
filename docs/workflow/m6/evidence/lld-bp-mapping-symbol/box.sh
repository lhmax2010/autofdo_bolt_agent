#!/bin/bash
set -eu
D=$(cd "$(dirname "$0")/.." && pwd)
W=$(cd "$D/../.." && pwd)
R=$W/temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0
exec bwrap --unshare-user --unshare-net --ro-bind "$R" / --dev /dev --proc /proc --tmpfs /tmp --ro-bind "$W/src/llvm" /tmp/src --ro-bind "$D/src/lld" /tmp/src/lld --ro-bind "$D/exports.cmake" /usr/lib64/cmake/llvm/LLVMExports.cmake --bind "$D/build" /tmp/build --chdir /tmp/build --setenv PATH /usr/bin:/bin -- "$@"
