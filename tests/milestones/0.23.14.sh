#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
status=0
"$a" independent-host >"$d/host.c" 2>"$d/err" || status=$?
if [ "$status" = 2 ] && [ ! -s "$d/host.c" ] && grep -q '^usage: arnie ' "$d/err"; then
    echo 'RED: cannot export the independent host to link both translated roots'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
"$a" scanner-ir src/scanner.arn >"$d/s.c" || exit 2
"$a" driver-project-ir src/driver.arn >"$d/d.c" || exit 2
cc -std=c17 -Dmain=arnie_tokens -c "$d/s.c" -o "$d/s.o" || exit 2
cc -std=c17 -include src/native.h -Dmain=arnie_driver -c "$d/d.c" -o "$d/d.o" || exit 2
cc -std=c17 "$d/host.c" "$d/s.o" "$d/d.o" -o "$d/compiler" || exit 2
nm "$d/compiler" >"$d/symbols" || exit 2
grep -Eq ' T _?arnie_tokens$' "$d/symbols" && grep -Eq ' T _?arnie_driver$' "$d/symbols" || exit 2
if grep -Eq ' [tT] _?(collect|bodies|compile|next_line)$' "$d/symbols"; then exit 2; fi
printf "%s\n" "IT'S SHOWTIME" "    TALK TO THE HAND 6 * 7" >"$d/main.arn" || exit 2
"$d/compiler" build "$d/main.arn" -o "$d/out" || exit 2
"$d/out" >"$d/result" || exit 2
printf '42\n' | cmp - "$d/result" || exit 2
