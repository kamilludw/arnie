#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/lib" || exit 2
cat > "$tmp/lib/api.arn" <<'ARN' || exit 2
## Identity.
TURN IT ON LEARN IT WELL echo(n: int) int
    TAKE IT BACK n
ARN
cat > "$tmp/main.arn" <<'ARN' || exit 2
I HAVE DETAILED FILES lib

IT'S SHOWTIME
    STAY HERE x: int = 1
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        STAY HERE y: int = lib.echo(x)
        TALK TO THE HAND y
ARN
"$1" check "$tmp/main.arn" || exit 2
"$1" resolve "$tmp/main.arn" > "$tmp/out" 2> "$tmp/err"
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' "$tmp/err"; then
    echo 'RED: resolve rejected a checked cross-module call with nested bindings'
    exit 1
fi
[ "$rc" = 0 ] && [ ! -s "$tmp/err" ] || exit 2
for row in 'local 0:55 x int' 'local 0:124 y int' 'function 1:38 echo (n:int)int' 'ref 0:137 echo 1:38' 'ref 0:142 x 0:55' 'ref 0:170 y 0:124'; do
    grep -Fxq "$row" "$tmp/out" || exit 2
done
