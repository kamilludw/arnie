#!/bin/sh
set -eu
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
f=$tmp/read.arn
cat > "$f" <<'ARN'
TRUST ME Reader
    LEARN IT WELL read(offset: int) int

WHAT'S IN THIS Meter
    value: int

YOU ARE JOHN CONNOR Reader for Meter
    LEARN IT WELL read(n: int) int
        TAKE IT BACK self.value + n

IT'S SHOWTIME
    STAY HERE meter = Meter(value = 40)
    TALK TO THE HAND meter.read(2)
    TALK TO THE HAND Reader.read(meter, 2)
ARN
if ! "$a" check "$f" 2>"$tmp/error"; then
    cat "$tmp/error" >&2
    grep -q ':1:1: E003: expected LEARN IT WELL' "$tmp/error" || exit 2
    echo 'RED: TRUST ME rejected at declaration'
    exit 1
fi
"$a" fmt "$f" --check || exit 2
"$a" run "$f" > "$tmp/result" || exit 2
printf '42\n42\n' | diff - "$tmp/result" || exit 2
"$a" emit-c "$f" > "$tmp/out.c" || exit 2
[ "$(grep -c '= fn0(v[0-9]*,v[0-9]*);' "$tmp/out.c")" = 2 ] || exit 2
sed '/^int main/,$!d' "$tmp/out.c" | grep -Eq 'malloc|calloc|box' && exit 2
reject() {
    sed "$1" "$f" > "$tmp/bad.arn" || exit 2
    if "$a" check "$tmp/bad.arn" 2>"$tmp/error"; then exit 2; fi
    grep -q "$2" "$tmp/error" || { cat "$tmp/error" >&2; exit 2; }
}
reject '2p;2s/read/other/' 'missing method'
reject '8s/LEARN/DO IT LEARN/' 'method signature mismatch'
reject '8s/n: int/n: bool/' 'method signature mismatch'
reject '8s/) int/) bool/' 'method signature mismatch'
reject '8s/read/other/' 'undeclared method'
reject '7,9d' 'methods require an explicit implementation'
reject '7s/for/on/' 'expected for'
reject '9s/TAKE IT BACK/self =/' 'immutable binding'
reject '14s/, 2/, NEGATIVE/' 'argument type'
