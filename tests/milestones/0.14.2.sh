#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
for i in 1 2 3 4 5; do
    mkdir "m$i" && echo "I HAVE DETAILED FILES m$i" >>main.arn || exit 2
    printf '## Return a number.\nTURN IT ON LEARN IT WELL value() int\n    TAKE IT BACK %s\n' "$i" >"m$i/v.arn" || exit 2
done
cat >>main.arn <<'ARN' || exit 2

IT'S SHOWTIME
    TALK TO THE HAND m1.value() + m2.value() + m3.value() + m4.value() + m5.value()
ARN
"$a" emit-c main.arn >reference || exit 2
"$a" build main.arn -o app --jobs 2 2>err
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check FILE' err; then
    echo 'RED: build rejects an explicit two-worker limit'
    exit 1
fi
[ "$rc" = 0 ] && [ ! -s err ] && [ "$(./app)" = 15 ] || exit 2
for n in 1 2 4; do
    "$a" emit-c main.arn --jobs "$n" >out && cmp reference out || exit 2
    "$a" build main.arn -o "app$n" --jobs "$n" --stats 2>err &&
        echo "{\"peak_jobs\":$n}" | cmp - err && [ "$(./app$n)" = 15 ] || exit 2
done
"$a" build main.arn -o cold --cache cache --jobs 4 &&
    "$a" build main.arn -o warm --cache cache --jobs 2 &&
    [ "$(./cold)" = 15 ] && [ "$(./warm)" = 15 ] || exit 2
for n in 0 -1 33 2x +3 99999999999999999999999; do
    "$a" build main.arn --jobs "$n" 2>err
    [ "$?" = 2 ] && grep -q 'jobs' err || exit 2
done
for i in 2 3 4; do
    echo '    STAY HERE broken = missing' >>"m$i/v.arn" || exit 2
done
"$a" build main.arn 2>reference
[ "$?" = 1 ] && grep -q 'm2/v.arn' reference || exit 2
for n in 1 2 4; do
    "$a" build main.arn --jobs "$n" 2>err
    [ "$?" = 1 ] && cmp reference err || exit 2
done
