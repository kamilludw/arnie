#!/bin/sh
set -eu
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat > "$d/copy.arn" <<'ARN'
DO IT LEARN IT WELL copy() int
    STAY HERE src, first = ioArgument(0)
    WHAT IF THIS IS A DREAM first != NO CHANCE
        TAKE IT BACK 2
    STAY HERE dest, second = ioArgument(1)
    WHAT IF THIS IS A DREAM second != NO CHANCE
        TAKE IT BACK 2
    STAY HERE data, problem = ioRead(src)
    WHAT IF THIS IS A DREAM problem != NO CHANCE
        STAY HERE _ = ioStderr(bytes.encode("read"))
        TAKE IT BACK 3
    STAY HERE failure = ioWrite(dest, data)
    WHAT IF THIS IS A DREAM failure != NO CHANCE
        STAY HERE _ = ioStderr(bytes.encode("write"))
        TAKE IT BACK 4
    STAY HERE _ = ioStdout(bytes.encode("ok"))
    TAKE IT BACK 0

IT'S SHOWTIME
    ioStatus(copy())
ARN
if ! "$a" check "$d/copy.arn" 2>"$d/log"; then
    cat "$d/log" >&2
    grep -q ':2:.*E019: unknown function' "$d/log" || exit 2
    echo 'RED: ioArgument is unknown in the file copier'
    exit 1
fi
"$a" fmt "$d/copy.arn" --check || exit 2
"$a" build "$d/copy.arn" -o "$d/copy" || exit 2
run() {
    status=$1 out=$2 err=$3
    shift 3
    rc=0
    "$d/copy" "$@" >"$d/out" 2>"$d/err" || rc=$?
    [ "$rc" = "$status" ] || { cat "$d/err" >&2; exit 2; }
    printf %s "$out" | cmp - "$d/out" || exit 2
    printf %s "$err" | cmp - "$d/err" || exit 2
}
src="$d/café 東京"
run 2 '' ''
run 3 '' read "$src" "$d/target"
: > "$src"
run 0 ok '' "$src" "$d/target"
cmp "$src" "$d/target" || exit 2
printf 'a\000\377b' > "$src"
run 4 '' write "$src" "$d"
run 0 ok '' "$src" "$d/target"
cmp "$src" "$d/target" || exit 2
sed '1s/DO IT //' "$d/copy.arn" > "$d/pure.arn"
if "$a" check "$d/pure.arn" 2>"$d/log"; then exit 2; fi
grep -q 'E018: pure function' "$d/log" || exit 2
