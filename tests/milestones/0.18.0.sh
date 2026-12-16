#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/input.arn" <<'ARN' || exit 2
WHAT THE HELL ARE YOU Trouble
    Empty

LEARN IT WELL read() (int, Trouble?)
    TAKE IT BACK 42, NO CHANCE

IT'S SHOWTIME
    STAY HERE value, err = read()
    WHAT IF THIS IS A DREAM err == NO CHANCE
        TALK TO THE HAND value
    TALK TO THE HAND value
ARN
"$1" check "$tmp/input.arn" --json 2>"$tmp/reference"
[ "$?" = 1 ] && grep -q '"code":"E010".*"start":255,"end":260' "$tmp/reference" || exit 2
"$1" typecheck "$tmp/input.arn" >"$tmp/out" 2>"$tmp/err"
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' "$tmp/err"; then
    echo 'RED: missing Arnie typecheck rejection after a partial error check'
    exit 1
fi
[ "$rc" = 1 ] && [ ! -s "$tmp/out" ] && grep -Fxq '{"code":"E010","start":255,"end":260}' "$tmp/err" || exit 2
