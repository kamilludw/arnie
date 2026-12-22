#!/bin/sh
set -u
compiler=${1:?compiler path}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
mkdir old new || exit 2
cat >old/main.arn <<'ARN' || exit 2
## Outcome.
TURN IT ON WHAT THE HELL ARE YOU STATE
    READY

## Return the value.
TURN IT ON LEARN IT WELL GET(N: int) int
    TAKE IT BACK N
ARN
echo 'module OLD' >old/arnie.mod || exit 2
echo 'module NEW' >new/arnie.mod || exit 2
sed -e '/^    READY/a\
    WAITING
' -e '/^    TAKE/i\
    TALK TO THE HAND N
' -e 's/ON LEARN/ON DO IT LEARN/' -e 's/int/string/g' old/main.arn >new/main.arn || exit 2
"$compiler" describe old >before && grep -q '"effect":false' before || exit 2
"$compiler" describe new >after && grep -q '"effect":true' after || exit 2
"$compiler" compat old new >out 2>err
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' err; then
    echo 'RED: compat cannot distinguish a changed public API from an additive release'
    exit 1
fi
[ "$rc" = 1 ] && [ ! -s err ] || exit 2
cat >expected <<'OUT' || exit 2
breaking module OLD -> NEW
breaking GET effect pure -> DO IT
breaking GET signature (int) -> int => (string) -> string
breaking STATE.WAITING case added
OUT
cmp expected out || exit 2
cp old/arnie.mod new/arnie.mod && cp old/main.arn new/main.arn || exit 2
cat >>new/main.arn <<'ARN' || exit 2

## Return a label.
TURN IT ON DO IT LEARN IT WELL LABEL(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK S
ARN
"$compiler" compat old new >out 2>err && [ ! -s err ] || exit 2
echo 'additive LABEL function added' >expected && cmp expected out || exit 2
"$compiler" compat new new >out 2>err && [ ! -s out ] && [ ! -s err ] || exit 2
