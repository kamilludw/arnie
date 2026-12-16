#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >fixture.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE source = "# café 東京 🦋"
    STAY HERE data = bytes.encode(source)
    STAY HERE text = string.decode(data)
    WHAT IF THIS IS A DREAM text != NO CHANCE
        TALK TO THE HAND text
        TALK TO THE HAND string.length(text)
        TALK TO THE HAND bytes.length(data)
ARN
"$1" check fixture.arn 2>err
case $? in
    0) ;;
    1) grep -q 'fixture.arn:3:27: E004: reserved name' err || { cat err; exit 2; }
       echo 'RED: E004 rejects bytes.encode on multilingual source'
       exit 1 ;;
    *) exit 2 ;;
esac
"$1" fmt fixture.arn --check || exit 2
"$1" run fixture.arn >out || exit 2
printf '# café 東京 🦋\n11\n19\n' | cmp - out || exit 2
