#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
mkdir "$d/a" "$d/b space" || exit 2
cat > "$d/a/main.arn" <<'ARN'
LEARN IT WELL twice(x: string) string
    TAKE IT BACK string.concat(x, x)

IT'S SHOWTIME
    STAY HERE x = twice("ab")
    TALK TO THE HAND x
    TALK TO THE HAND bytes.length(bytes.encode(x))
ARN
cp "$d/a/main.arn" "$d/b space/test.arn" || exit 2
"$a" emit-c "$d/a/main.arn" > "$d/ref.c" || exit 2
"$a" emit-ir "$d/a/main.arn" > "$d/a/new.c" 2>"$d/err"
status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie ' "$d/err"; then
    echo 'RED: no C emission from verified IR'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
"$a" emit-ir "$d/b space/test.arn" > "$d/b space/new.c" || exit 2
cmp "$d/a/new.c" "$d/b space/new.c" || exit 2
grep -q 'block0:' "$d/a/new.c" || exit 2
for mode in ref a 'b space'; do
    file="$d/$mode/new.c"
    flags=-O0
    case $mode in
        ref) file="$d/ref.c";;
        a) flags=-O2;;
    esac
    cc -std=c17 "$flags" -DARNIE_ARC_STATS "$file" -o "$d/test" || exit 2
    "$d/test" > "$d/$mode.out" 2>"$d/$mode.err" || exit 2
    cmp "$d/ref.out" "$d/$mode.out" && cmp "$d/ref.err" "$d/$mode.err" || exit 2
done
printf 'abab\n4\n' | cmp - "$d/ref.out" || exit 2
grep -q 'allocations=1 live=0 live_bytes=0' "$d/ref.err" || exit 2
