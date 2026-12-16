#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
python3 - "$tmp" <<'PY' || exit 2
from pathlib import Path
import sys
root = Path(sys.argv[1])
with (root/'locals.arn').open('w') as f:
    print("IT'S SHOWTIME", file=f)
    for i in range(4097):
        print(f"    STAY HERE x{i} = {i}", file=f)
    for i in range(4097):
        print(f"    STAY HERE _ = x{i}", file=f)
with (root/'functions.arn').open('w') as f:
    for i in range(513):
        print(f"LEARN IT WELL f{i}() int\n    TAKE IT BACK {i}", file=f)
    print("IT'S SHOWTIME\n    TALK TO THE HAND f0() + f512()", file=f)
PY
red=0
for case in locals functions; do
    if "$1" check "$tmp/$case.arn" 2>"$tmp/error"; then
        test ! -s "$tmp/error" || exit 2
    else
        test "$?" = 1 || exit 2
        cat "$tmp/error" >&2
        case "$case" in
            locals) grep -Fq 'E008: too many active locals' "$tmp/error" || exit 2 ;;
            functions) grep -Fq 'E008: too many functions' "$tmp/error" || exit 2 ;;
        esac
        red=1
    fi
done
if test "$red" = 1; then
    echo 'RED: declaration ceilings reject valid programs'
    exit 1
fi
"$1" run "$tmp/functions.arn" >"$tmp/out" || exit 2
test "$(cat "$tmp/out")" = 512 || exit 2
