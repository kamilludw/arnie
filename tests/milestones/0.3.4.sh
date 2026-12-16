#!/bin/sh
set -u
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
export LC_ALL=C
awk 'BEGIN {
    print "# preview"
    print "IT\047S SHOWTIME"
    for (i=0;i<4000;i++) print "    STAY HERE x" i "=" i "# keep " i
    for (i=0;i<4000;i++) print "    STAY HERE _=x" i
    print "    TALK TO THE HAND x3999"
}' > input.arn || exit 2
cp input.arn original || exit 2
"$a" fmt input.arn --stdout > file || exit 2
cmp input.arn original || exit 2
if ! "$a" fmt - --stdout < input.arn > out.arn 2> err; then
    grep -Fxq -- '-: No such file or directory' err || { cat err >&2; exit 2; }
    echo 'RED: fmt - --stdout opens a literal dash instead of reading stdin'
    exit 1
fi
set -e
test ! -s err
test ! -e ./-
cmp file out.arn
"$a" fmt --stdout - < out.arn > twice
cmp twice out.arn
for f in input.arn out.arn; do
    sed -n 's/^[^#]*#/#/p' "$f" > "$f.comments"
    "$a" run "$f" > result
    printf '3999\n' | cmp - result
done
cmp input.arn.comments out.arn.comments
for bad in 'missing' '"oops' '1 + AFFIRMATIVE'; do
    printf "IT'S SHOWTIME\n  TALK TO THE HAND %s\n" "$bad" > bad
    "$a" fmt - --stdout < bad > out 2> err && exit 1
    test "$?" = 1
    test ! -s out
    grep -q '^<stdin>:2:' err
done
