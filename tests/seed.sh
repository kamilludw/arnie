#!/bin/sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cp -R seed "$d/"
python3 tools/seed.py verify "$d/seed"
printf '\n' >> "$d/seed/driver.c"
if python3 tools/seed.py verify "$d/seed" 2>"$d/log"; then exit 1; fi
grep -q 'checksum mismatch: driver.c' "$d/log"
build/bootstrap --build-info >"$d/info"
grep -qx 'driver=c scanner=c checker=c emitter=c' "$d/info"
