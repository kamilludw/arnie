#!/bin/sh
set -eu
a=./build/arnie
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
reject() {
    printf "WHAT THE HELL ARE YOU A\n    X\n    Y(int)\n%b\nIT'S SHOWTIME\n    STAY HERE _ = %s\n" "$2" "$3" > "$tmp/test.arn"
    if "$a" check "$tmp/test.arn" 2>"$tmp/err"; then exit 1; fi
    grep -Fq "$1" "$tmp/err" || { cat "$tmp/err"; exit 1; }
}
reject 'duplicate variant' '    X' A.X
reject 'duplicate type' "WHAT'S IN THIS A\n    value: int" A.X
reject 'expected a PascalCase' '    bad' A.X
reject 'expected scalar' '    Z(A)' A.X
reject 'expected scalar' '    Z()' A.X
reject 'unknown variant' '' A.Z
reject 'unit variant' '' 'A.X()'
for value in A.Y 'A.Y()' 'A.Y(1, 2)'; do reject 'variant arity' '' "$value"; done
reject 'payload type mismatch' '' 'A.Y("1")'
reject 'incompatible comparison' 'WHAT THE HELL ARE YOU B\n    X' 'A.X == B.X'
reject 'incompatible comparison' '' 'A.X < A.X'
reject 'field access requires a record' '' 'A.X.x'
cat > "$tmp/print.arn" <<'ARN'
WHAT THE HELL ARE YOU A
    X

IT'S SHOWTIME
    TALK TO THE HAND A.X
ARN
if "$a" check "$tmp/print.arn" 2>"$tmp/err"; then exit 1; fi
grep -Fq 'cannot print an enum' "$tmp/err"
cat > "$tmp/loop.arn" <<'ARN'
WHAT THE HELL ARE YOU State
    Ready(bool)

IT'S SHOWTIME
    REPEAT (State.Ready(NEGATIVE) == State.Ready(AFFIRMATIVE))
        ABORT MISSION
ARN
"$a" fmt "$tmp/loop.arn" --check
reject 'reserved name' '    AFFIRMATIVE(int)' A.X
reject 'reserved name' '    NEGATIVE' A.X
# Formatting a noncanonical header must produce canonical variants immediately.
sed 's/WHAT THE/WHAT  THE/' examples/enums.arn > "$tmp/spaced.arn"
"$a" fmt - --stdout < "$tmp/spaced.arn" > "$tmp/first.arn"
"$a" fmt "$tmp/first.arn" --stdout > "$tmp/second.arn"
diff -u "$tmp/first.arn" "$tmp/second.arn"
cmp examples/enums.arn "$tmp/first.arn"
