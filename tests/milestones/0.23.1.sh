#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
for unit in scanner driver; do
    mode=emit-c
    [ "$unit" != driver ] || mode=driver-c
    src=src/$unit.arn
    "$a" "$mode" "$src" > "$d/ref" || exit 2
    status=0
    "$a" "$mode" "$src" --profile > "$d/c" 2>"$d/log" || status=$?
    if [ "$status" = 2 ] && grep -q '^usage: arnie ' "$d/log"; then
        echo 'RED: compiler rejects --profile during self-build translation'
        exit 1
    fi
    [ "$status" = 0 ] && [ -s "$d/ref" ] && cmp "$d/ref" "$d/c" || exit 2
    python3 - "$d/log" "$src" <<'PY' || exit 2
import json, sys
from pathlib import Path
report = json.loads(Path(sys.argv[1]).read_text())
files = [Path(sys.argv[2])]
if files[0].stem == "scanner":
    files.extend(Path("src/syntax").glob("*.arn"))
assert report["source_bytes"] == sum(p.stat().st_size for p in files)
assert report["files"] == len(files)
assert list(report["phases"]) == ["collect", "bodies"]
for phase in report["phases"].values():
    assert phase["elapsed_ns"] >= 0 and phase["peak_rss_bytes"] > 0
    assert phase["allocations"] > 0 and phase["requested_bytes"] >= phase["allocations"]
PY
done
for body in 'TALK TO THE HAND missing' 'STAY HERE x: int = NEGATIVE'; do
    printf "IT'S SHOWTIME\n    %s\n" "$body" > "$d/bad.arn" || exit 2
    for flag in '' --profile; do
        status=0
        "$a" emit-c "$d/bad.arn" $flag > "$d/out" 2>"$d/log$flag" || status=$?
        [ "$status" = 1 ] && [ ! -s "$d/out" ] && [ -s "$d/log$flag" ] || exit 2
    done
    cmp "$d/log" "$d/log--profile" || exit 2
done
