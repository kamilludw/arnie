#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE F = string.parseCookie("id=a; id=b")
    TALK TO THE HAND string.join(F, "|")
    STAY HERE S = string.parseSetCookie("id=x; Expires=Wed, 09 Jun 2021 10:18:14 GMT; Secure; HttpOnly; SameSite=Lax")
    TALK TO THE HAND string.join(S, "|")
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:26: E004: expected a built-in call' err; then
    echo 'RED: string.parseCookie is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
cmp - out <<'EXPECTED' || exit 2
id|a|id|b
id|x|Expires|Wed, 09 Jun 2021 10:18:14 GMT|Secure||HttpOnly||SameSite|Lax
EXPECTED
