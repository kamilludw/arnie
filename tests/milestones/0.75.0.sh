#!/bin/sh
set -u
compiler=${1:?compiler path}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >api.arn <<'ARN' || exit 2
## A lookup error.
TURN IT ON WHAT THE HELL ARE YOU PROBLEM
    MISSING(string)

LEARN IT WELL SECRET() int
    TAKE IT BACK 1

## Get a number < 2 & report it.
TURN IT ON DO IT LEARN IT WELL GET() (int, PROBLEM?)
    TALK TO THE HAND "private output"
    TAKE IT BACK SECRET(), NO CHANCE

## Return two.
TURN IT ON LEARN IT WELL TWO() int
    TAKE IT BACK 2

COME OVER AND FIND OUT "lookup"
    STAY HERE N, ERR = GET()
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        NO FEAR N == 1
    I GUESS NOT
        NO FEAR NEGATIVE
    NO FEAR TWO() == 2
ARN
"$compiler" describe api.arn >symbols && grep -q '"error":"PROBLEM"' symbols || exit 2
"$compiler" test api.arn >pass || exit 2
"$compiler" doc api.arn >first 2>err || {
    status=$?
    if [ "$status" = 2 ] && grep -q '^usage: arnie check' err; then
        echo 'RED: doc cannot render a checked API with a passing example'
        exit 1
    fi
    cat err >&2
    exit 2
}
"$compiler" doc api.arn >second && cmp first second || exit 2
for piece in 'Get a number &lt; 2 &amp; report it.' 'GET() (int, PROBLEM?)' 'Effectful' 'Pure' 'Errors: PROBLEM.MISSING' 'MISSING(string)' 'NO FEAR TWO() == 2'; do
    grep -Fq "$piece" first || exit 2
done
if grep -Eq 'SECRET|private output' first; then exit 2; fi
reject() {
    "$compiler" doc bad.arn >out 2>err
    [ "$?" = 1 ] && [ ! -s out ] && grep -Fq "$1" err || exit 2
}
sed 's/TWO() == 2/TWO() == 3/' api.arn >bad.arn || exit 2
reject 'expected AFFIRMATIVE'
sed '/^## Return two/d' api.arn >bad.arn || exit 2
reject 'preceding ## documentation'
sed '/^COME OVER/,$d' api.arn >library.arn || exit 2
"$compiler" doc library.arn >out && grep -q 'GET()' out || exit 2
