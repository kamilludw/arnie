#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >fixture.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE zero: float = 0.0
    TALK TO THE HAND -zero
    TALK TO THE HAND zero == -0.0
    TALK TO THE HAND 0.1 + 0.2
    TALK TO THE HAND float.fromInt(9007199254740993)
    TALK TO THE HAND 9007199254740995.0
    TALK TO THE HAND int.fromFloat(9223372036854775808.0) == NO CHANCE
ARN
"$1" check fixture.arn 2>err
case $? in
    0) ;;
    1) grep -q 'fixture.arn:2:21: E017: expected int, bool, string or bytes' err || { cat err; exit 2; }
       echo 'RED: E017 rejects the float type on a signed zero fixture'
       exit 1 ;;
    *) exit 2 ;;
esac
"$1" fmt fixture.arn --check || exit 2
"$1" run fixture.arn >out || exit 2
printf '%s\n' -0 AFFIRMATIVE 0.30000000000000004 9007199254740992 9007199254740996 AFFIRMATIVE | cmp - out || exit 2
