#!/bin/sh
set -u
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat > input.arn <<'ARN' || exit 2
WHAT THE HELL ARE YOU Reply
    Empty
    Text(string)
    Pair (int,int,bool) # retained

LEARN IT WELL echo(x: Reply) Reply
    TAKE IT BACK x

DO IT LEARN IT WELL mark(x: int) int
    TALK TO THE HAND x
    TAKE IT BACK x

IT'S SHOWTIME
    LIQUID METAL x: Reply = Reply . Pair (mark(1), mark(2), AFFIRMATIVE)
    TALK TO THE HAND echo(x) == Reply.Pair(1, 2, AFFIRMATIVE)
    TALK TO THE HAND x != Reply.Pair(1, 2, NEGATIVE)
    x = Reply.Empty
    TALK TO THE HAND x == echo(Reply.Empty)
    TALK TO THE HAND x != Reply.Text("")
    TALK TO THE HAND Reply.Text("same") == echo(Reply.Text("same"))
    TALK TO THE HAND Reply.Text("a") == Reply.Text("b")
ARN
if ! "$a" check input.arn 2>err; then
    grep -q '^input.arn:1:1: E003: expected LEARN IT WELL' err || { cat err >&2; exit 2; }
    echo 'RED: the compiler rejects the enum declaration before the equality round trip'
    exit 1
fi
set -e
"$a" fmt input.arn --stdout > out.arn
"$a" fmt out.arn --check
grep -Fq 'Pair(int, int, bool)  # retained' out.arn
grep -Fq 'Reply.Pair(mark(1), mark(2), AFFIRMATIVE)' out.arn
"$a" emit-c out.arn > out.c
cc -std=c17 -O0 out.c -o result
./result > actual
printf '1\n2\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\nNEGATIVE\n' | cmp - actual
"$a" run input.arn > original
cmp original actual
