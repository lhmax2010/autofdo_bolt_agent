#!/bin/sh
set -eu
library=$1
shift 2
case "$library" in
  avcodec|avformat|avutil)
    if [ "${M6_CAPTURE_LINKS:-0}" = 1 ]; then
      mkdir -p m6-links
      printf '%s\0' "$PWD" "$@" > "m6-links/$library.argv"
      exec "$@" "-Wl,--reproduce=$PWD/m6-links/$library.tar" \
        "-Wl,--why-extract=$PWD/m6-links/$library.why-extract.tsv"
    fi
    ;;
esac
exec "$@"
