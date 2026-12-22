#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
mkdir -p old/lib || exit 2
cat >old/lib/id.arn <<'ARN' || exit 2
## Keep getId
TURN IT ON LEARN IT WELL getId(rawId: int) int
    TAKE IT BACK rawId
ARN
cat >old/main.arn <<'ARN' || exit 2
I HAVE DETAILED FILES lib
IT'S SHOWTIME
    STAY HERE userId = lib.getId(42)
    TALK TO THE HAND "userId {userId}"  # userId
ARN
cp -R old original || exit 2
"$1" --legacy-names check old/main.arn || exit 2
status=0
"$1" migrate old/main.arn >preview 2>err || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie check ' err && ! grep -q 'migrate' err; then
    echo 'RED: arnie has no migrate preview command'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
grep -Fq '+    TALK TO THE HAND "userId {USER_ID}"  # userId' preview || exit 2
diff -r old original || exit 2
"$1" migrate old/main.arn --output new >exported || exit 2
cmp preview exported || exit 2
diff -r old original || exit 2
grep -Fxq '## Keep getId' new/LIB/id.arn || exit 2
"$1" --strict-names run new/main.arn >out || exit 2
[ "$(cat out)" = 'userId 42' ] || exit 2
"$1" migrate new/main.arn --output again >preview || exit 2
[ ! -s preview ] && diff -r new again || exit 2
if "$1" migrate old/main.arn --output new >out 2>err; then exit 2; fi
diff -r new again || exit 2
cat >ambiguous.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE userId = 1
    STAY HERE userID = 2
    TALK TO THE HAND userId + userID
ARN
status=0
"$1" migrate ambiguous.arn --output refused >out 2>err || status=$?
[ "$status" = 1 ] && [ ! -e refused ] && [ ! -s out ] || exit 2
grep -q 'unsafe rename to USER_ID' err || exit 2
grep -q 'ambiguous.arn:2:' err && grep -q 'ambiguous.arn:3:' err || exit 2
