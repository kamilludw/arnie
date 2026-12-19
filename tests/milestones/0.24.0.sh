#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/main.arn" <<'ARN' || exit 2
WHAT'S IN THIS USER
    USER_ID: int

LEARN IT WELL READ_ID(ACCOUNT: USER) int
    TAKE IT BACK ACCOUNT.USER_ID

IT'S SHOWTIME
    STAY HERE CURRENT_USER = USER(USER_ID = 42)
    TALK TO THE HAND READ_ID(CURRENT_USER)
ARN
printf '42\n' >"$d/expected" || exit 2
rc=0
"$1" run "$d/main.arn" >"$d/out" 2>"$d/err" || rc=$?
if [ "$rc" = 1 ] && grep -Fxq "$d/main.arn:2:5: E004: expected a lowerCamelCase name" "$d/err"; then
    echo 'RED: the C checker rejects USER_ID at the field declaration'
    exit 1
fi
cat "$d/err" >&2
[ "$rc" = 0 ] && cmp "$d/expected" "$d/out" || exit 2
