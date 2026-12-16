#!/bin/sh
set -u
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat > dispatch.arn <<'ARN' || exit 2
WHAT THE HELL ARE YOU Signal
    Idle
    Ready(int)
    Done

DO IT LEARN IT WELL readSignal() Signal
    TALK TO THE HAND "read"
    TAKE IT BACK Signal.Ready(42)

IT'S SHOWTIME
    HOW DO I LOOK readSignal()
        Done
            TALK TO THE HAND "done"
        Ready(value)
            TALK TO THE HAND value
        Idle
            TALK TO THE HAND "idle"
ARN
"$a" run dispatch.arn > actual || exit 2
printf 'read\n42\n' | cmp - actual || exit 2
"$a" emit-c dispatch.arn > dispatch.c || exit 2
if grep -q '^if (v[0-9]*\.tag ==' dispatch.c; then
    echo 'RED: subject ran once but match lowered to separate tag tests'
    exit 1
fi
sed -n '/^int main(/,$p' dispatch.c > main.c || exit 2
[ "$(grep -c '^switch (' main.c)" = 1 ] || exit 2
[ "$(grep -c '^case ' main.c)" = 3 ] || exit 2
"$a" check dispatch.arn --stats > stats || exit 2
grep -q '"match_dispatches":1,"match_branches":3' stats || exit 2
