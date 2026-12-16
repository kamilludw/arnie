#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
mkdir "$d/with spaces" && cd "$d/with spaces" || exit 2
cat > 'my program.arn' <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE word, err = ioArgument(0)
    WHAT IF THIS IS A DREAM err == NO CHANCE
        TALK TO THE HAND word
ARN
"$a" build 'my program.arn' -o 'my program' || exit 2
word='two words * $HOME'
printf '%s\n' "$word" > expected || exit 2
'./my program' "$word" > direct && cmp expected direct || exit 2
status=0
"$a" run 'my program.arn' -- "$word" > actual 2> log || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie ' log; then
    echo 'RED: run rejects -- and the program argument'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s log ] && cmp expected actual || exit 2
