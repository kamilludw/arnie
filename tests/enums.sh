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

sh tests/milestones/0.4.1.sh "$PWD/build/arnie"
for n in 256 257 65536 65537; do
    case $n in
        256) width=1 ;;
        257|65536) width=2 ;;
        *) width=4 ;;
    esac
    awk -v n="$n" 'BEGIN {
        print "WHAT THE HELL ARE YOU State"
        for (i=1;i<=n;i++) print "    V" i
        print "IT\047S SHOWTIME"
        print "    TALK TO THE HAND State.V1 != State.V" n
    }' > "$tmp/state.arn"
    "$a" layout "$tmp/state.arn" > "$tmp/layout"
    echo "State size=$width align=$width tag=$width payload=0 offset=$width" | cmp - "$tmp/layout"
done
"$a" layout examples/hello.arn > "$tmp/layout"
test ! -s "$tmp/layout"
if "$a" layout "$tmp/print.arn" > "$tmp/layout" 2>"$tmp/err"; then exit 1; fi
test ! -s "$tmp/layout"
grep -Fq 'cannot print an enum' "$tmp/err"

# Source limits prevent size_t overflow, so exercise both checked additions directly.
cat > "$tmp/bound.c" <<'C'
#define main compiler_main
#include "src/arnie.c"
#undef main
int main(int argc, char **argv) {
    (void)argv;
    path = "layout";
    Span at = {.line=1};
    if (argc==2) layout_end(SIZE_MAX,8,0,at);
    if (argc==3) layout_end(SIZE_MAX-7,8,8,at);
    return layout_end(SIZE_MAX-7,8,7,at) != SIZE_MAX;
}
C
cc -I. -std=c17 "$tmp/bound.c" -o "$tmp/bound"
"$tmp/bound"
for args in 'pad' 'add size'; do
    if "$tmp/bound" $args 2>"$tmp/err"; then exit 1; fi
    grep -Fq 'E008: enum layout overflow' "$tmp/err"
done
