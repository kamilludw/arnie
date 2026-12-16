#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" && mkdir maths || exit 2
cat >main.arn <<'ARN' || exit 2
I HAVE DETAILED FILES maths

IT'S SHOWTIME
    TALK TO THE HAND maths.answer()
ARN
cat >maths/value.arn <<'ARN' || exit 2
LEARN IT WELL value() int
    TAKE IT BACK 42

## Return a value.
TURN IT ON LEARN IT WELL answer() int
    TAKE IT BACK value()
ARN
"$a" build main.arn -o clean && [ "$(./clean)" = 42 ] || exit 2
"$a" explain main.arn --cache objects >out 2>err
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check FILE' err; then
    echo 'RED: no explain command for incremental module builds'
    exit 1
fi
[ "$rc" = 0 ] && [ ! -s err ] && printf 'miss root\nmiss maths\n' | cmp - out || exit 2
check() {
    "$a" build main.arn -o clean &&
    "$a" build main.arn -o cached --cache objects &&
    [ "$(./clean)" = "$1" ] && [ "$(./cached)" = "$1" ] || exit 2
}
check 42
"$a" explain main.arn --cache objects >out && printf 'hit root\nhit maths\n' | cmp - out || exit 2
sed 's/42/73/' maths/value.arn >new && mv new maths/value.arn || exit 2
"$a" explain main.arn --cache objects >out && printf 'hit root\nmiss maths\n' | cmp - out || exit 2
check 73
sed 's/answer() int/answer() bool/;s/BACK value()/BACK AFFIRMATIVE/' maths/value.arn >new && mv new maths/value.arn || exit 2
"$a" explain main.arn --cache objects >out && printf 'miss root\nmiss maths\n' | cmp - out || exit 2
check AFFIRMATIVE
for f in objects/*.body; do
    [ -f "$f" ] && printf partial >"$f" || exit 2
done
"$a" explain main.arn --cache objects >out && printf 'miss root\nmiss maths\n' | cmp - out || exit 2
check AFFIRMATIVE
"$a" build main.arn -o rebuilt --rebuild objects && [ "$(./rebuilt)" = AFFIRMATIVE ] || exit 2
