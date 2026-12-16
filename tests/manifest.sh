#!/bin/sh
set -eu
a=$1
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source_file=$PWD/examples/parity.arn
cd "$d"
for flag in --cache --rebuild; do
    "$a" build "$source_file" "$flag" --manifest >out
    test ! -s out && test -d ./--manifest || exit 1
done
mkdir outputs
cd outputs
"$a" build "$source_file" -o --manifest >out
test ! -s out && test -x ./--manifest || exit 1
"$a" build "$source_file" -o -o --manifest >report
test -x ./-o && grep -q '"artifacts"' report || exit 1
"$a" build "$source_file" -o -o --verify-manifest report
