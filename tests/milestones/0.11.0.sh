#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >symbols.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL symbols: {string: int} = {}
    symbols = map.put(symbols, "start", 0)
    STAY HERE address = symbols["start"]
    WHAT IF THIS IS A DREAM address != NO CHANCE
        TALK TO THE HAND address
    TALK TO THE HAND symbols["missing"] == NO CHANCE
ARN
"$1" check symbols.arn 2>err
case $? in
    0) ;;
    1) grep -Fq 'symbols.arn:2:27: E017: expected int, float, bool, string or bytes' err || { cat err; exit 2; }
       echo 'RED: E017 rejects the string-keyed symbol map before lookup'
       exit 1 ;;
    *) exit 2 ;;
esac
"$1" fmt symbols.arn --check || exit 2
"$1" run symbols.arn >out || exit 2
printf '0\nAFFIRMATIVE\n' | cmp - out || exit 2
