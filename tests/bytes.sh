#!/bin/sh
set -eu
a=$PWD/build/arnie
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
cat >input.arn <<'ARN'
WHAT'S IN THIS Blob
    data: bytes

WHAT THE HELL ARE YOU Token
    Raw(bytes)

DO IT LEARN IT WELL mark(n: int) int
    TALK TO THE HAND n
    TAKE IT BACK n

LEARN IT WELL bad(b: bytes) bool
    TAKE IT BACK string.decode(b) == NO CHANCE

LEARN IT WELL round(n: int) bool
    STAY HERE parsed = int.parse(string.fromInt(n))
    TAKE IT BACK parsed != NO CHANCE && parsed == n

IT'S SHOWTIME
    STAY HERE zero = bytes.fromInt(0)
    STAY HERE data = Blob(data = bytes.concat(zero, bytes.encode("é🦋")))
    STAY HERE text = string.decode(data.data)
    WHAT IF THIS IS A DREAM text != NO CHANCE
        TALK TO THE HAND string.concat("{text}", "x")
        TALK TO THE HAND string.length(text)
        TALK TO THE HAND bytes.encode(text) == data.data
        TALK TO THE HAND text != ""
    TALK TO THE HAND Token.Raw(data.data) != Token.Raw(zero)
    TALK TO THE HAND bytes.at(data.data, 0)
    TALK TO THE HAND bytes.at(bytes.fromInt(255), 0)
    TALK TO THE HAND bytes.slice(data.data, mark(1), mark(3)) == bytes.encode("é")
    TALK TO THE HAND bytes.slice(data.data, 7, 7) == bytes.encode("")
    TALK TO THE HAND string.length("")
    TALK TO THE HAND string.decode(bytes.encode("")) != NO CHANCE
    TALK TO THE HAND bad(bytes.slice(data.data, 2, 3))
    TALK TO THE HAND bad(bytes.slice(data.data, 3, 6))
    TALK TO THE HAND round(-9223372036854775808)
    TALK TO THE HAND round(9223372036854775807)
    TALK TO THE HAND round(0)
ARN
printf '\000é🦋x\n3\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\n0\n255\n1\n3\nAFFIRMATIVE\nAFFIRMATIVE\n0\n' >gold
for n in 1 2 3 4 5 6; do echo AFFIRMATIVE >>gold; done
for s in '' '-' '+2' ' 1' '2x' '9223372036854775808' '-9223372036854775809'; do
    printf '    TALK TO THE HAND int.parse("%s") == NO CHANCE\n' "$s" >>input.arn
    echo AFFIRMATIVE >>gold
done
for seq in '192 128' '224 159 191' '237 160 128' '244 144 128 128' '255' '194 65'; do
    b='bytes.encode("")'
    for n in $seq; do b="bytes.concat($b, bytes.fromInt($n))"; done
    echo "    TALK TO THE HAND bad($b)" >>input.arn
    echo AFFIRMATIVE >>gold
done
"$a" fmt input.arn --stdout >formatted.arn
"$a" fmt formatted.arn --check
"$a" emit-c formatted.arn >program.c
cc -std=c17 -DARNIE_ARC_STATS -fsanitize=address,undefined -fno-sanitize-recover=all program.c -o program
./program >out 2>err
cmp gold out
grep -Eq '^ARC allocations=[1-9][0-9]* live=0 live_bytes=0 ' err
for pair in '010|bytes.encode(1)' '010|bytes.at("", 0)' '010|string.length(string.decode(bytes.encode("")))' '021|bytes.slice(bytes.encode(""), 1)' '004|bytes.what()' '010|bytes.encode("")'; do
    printf "IT'S SHOWTIME\n    TALK TO THE HAND %s\n" "${pair#*|}" >bad.arn
    if "$a" check bad.arn 2>err; then exit 1; fi
    grep -q "E${pair%|*}:" err
done
for op in 'at(b, -1)' 'at(b, 1)' 'slice(b, -1, 0)' 'slice(b, 1, 0)' 'slice(b, 0, 9223372036854775807)' 'fromInt(256)' 'fromInt(-1)'; do
    printf "IT'S SHOWTIME\n    STAY HERE b = bytes.encode(\"x\")\n    STAY HERE _ = b\n    STAY HERE _ = bytes.%s\n" "$op" >bad.arn
    status=0
    "$a" run bad.arn 2>err || status=$?
    test "$status" = 1
    grep -qx 'line 4: byte range out of bounds' err
done
