#!/bin/sh
set -eu
a=./build/arnie
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
file="$tmp/case.arn"
reject() {
    printf "IT'S SHOWTIME\n    %s\n" "$2" > "$file"
    if "$a" check "$file" --json 2>"$tmp/err"; then
        echo "Unexpected success: $2" >&2
        exit 1
    fi
    grep -q "$1" "$tmp/err" || { cat "$tmp/err"; exit 1; }
}

"$a" check examples/hello.arn --json | grep -F '"errors":[]'
"$a" build examples/hello.arn -o "$tmp/hello world"
test "$("$tmp/hello world")" = 'Hello, world!'
"$a" emit-c examples/countdown.arn > "$tmp/count.c"
cc -std=c17 "$tmp/count.c" -o "$tmp/count"
test "$("$tmp/count")" = "3
2
1
It's showtime!"

cat > "$file" <<'ARN'
IT'S SHOWTIME
    # A copy must survive reassignment.
    LIQUID METAL n: int = 0
    STAY HERE before = n
    TALK TO THE HAND NEGATIVE && 10 / n == 0
    TALK TO THE HAND AFFIRMATIVE || 10 / n == 0
    REPEAT
        n += 1
        WHAT IF THIS IS A DREAM n == 1
            GO ON
        ABORT MISSION
    TALK TO THE HAND before + n * 3
    TALK TO THE HAND (n + 1) * 3
    TALK TO THE HAND -5 / 2
    TALK TO THE HAND -9223372036854775808
    TALK TO THE HAND "Café #1" # preserve UTF-8
    TALK TO THE HAND "ok" == "ok"
ARN
test "$("$a" run "$file")" = 'NEGATIVE
AFFIRMATIVE
6
9
-2
-9223372036854775808
Café #1
AFFIRMATIVE'
reject E002 '  TALK TO THE HAND 1'
reject E003 'TALK TO THE HAND 1 extra'
reject E004 'STAY HERE int = 4'
reject E005 'TALK TO THE HAND (1'
reject E006 'TALK TO THE HAND "oops'
reject E007 'TALK TO THE HAND missing'
reject E009 'STAY HERE x = 1
    REPEAT
        STAY HERE x = 2'
reject E010 'WHAT IF THIS IS A DREAM 1
        TALK TO THE HAND 2'
reject E011 'TALK TO THE HAND 9223372036854775807 + 1'
reject E011 'TALK TO THE HAND -9223372036854775808 / -1'
reject E012 'TALK TO THE HAND 3 % 0'
reject E013 'STAY HERE x = 1
    x = 2'
reject E014 'STAY HERE unused = 1'
reject E015 'REPEAT
        GO ON
        ABORT MISSION'
reject E016 'GO ON'
printf "IT'S SHOWTIME\n    # \377\n" > "$file"
if "$a" check "$file" 2>"$tmp/err"; then exit 1; fi
grep -q E001 "$tmp/err"
for op in '+ 1' '/ (n - n)'; do
    printf "IT'S SHOWTIME\n    LIQUID METAL n = 9223372036854775807\n    TALK TO THE HAND n %s\n" "$op" > "$file"
    if "$a" run "$file" 2>"$tmp/err"; then exit 1; fi
    grep -E 'line 3: (integer overflow|division by zero)' "$tmp/err"
done
echo 'Arnie bootstrap checks passed'
for test in tests/milestones/*.sh; do
    [ -f "$test" ] || continue
    # The naming control in 0.99.39 requires the default policy. Keep
    # ARNIE_NAMES=compat for every other historical replay.
    if [ "$test" = tests/milestones/0.99.39.sh ]; then
        (unset ARNIE_NAMES && sh "$test" "$PWD/build/arnie")
    else
        sh "$test" "$PWD/build/arnie"
    fi
done
