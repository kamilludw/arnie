#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >sample.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL m = {"a": 1, "i": 2, "q": 3}
    STAY HERE old = m
    m = map.delete(m, "i")
    TALK TO THE HAND m["i"] == NO CHANCE
    m = map.delete(m, "i")
    m = map.put(m, "i", 4)
    REPEAT key, value in m
        TALK TO THE HAND "{key} {value}"
    REPEAT v in old
        TALK TO THE HAND v
ARN
"$a" check sample.arn 2>err || {
    grep -q 'sample.arn:4:9: E007: unknown local' err || { cat err; exit 2; }
    echo 'RED: map.delete is rejected as an unknown local'
    exit 1
}
"$a" run sample.arn >out || exit 2
printf '%s\n' AFFIRMATIVE 'a 1' 'q 3' 'i 4' 1 2 3 | cmp - out || exit 2
