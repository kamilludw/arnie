#!/bin/sh
set -u
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat > input.arn <<'ARN' || exit 2
WHAT THE HELL ARE YOU Light
    Off
    On

WHAT THE HELL ARE YOU Reply
    Empty
    Pair(bool, int)
    Text(string)
    Flags(bool, bool)

IT'S SHOWTIME
    TALK TO THE HAND Light.On != Light.Off
    TALK TO THE HAND Reply.Flags(AFFIRMATIVE, NEGATIVE) != Reply.Empty
ARN
"$a" check input.arn || exit 2
"$a" layout input.arn > actual 2>err || {
    [ "$?" = 2 ] && grep -q '^usage: arnie check FILE' err || { cat err >&2; exit 2; }
    echo 'RED: layout rejects a checked file with unit and mixed enums as an unknown command'
    exit 1
}
[ ! -s err ] || exit 2
cmp - actual <<'OUT' || exit 2
Light size=1 align=1 tag=1 payload=0 offset=1
Reply size=24 align=8 tag=1 payload=16 offset=8
OUT
"$a" emit-c input.arn > input.c || exit 2
cat >> input.c <<'C' || exit 2
#include <stddef.h>
_Static_assert(sizeof(Enum0)==1 && _Alignof(Enum0)==1, "unit");
_Static_assert(sizeof(Enum1)==24 && _Alignof(Enum1)==8, "mixed");
_Static_assert(sizeof(((Enum1*)0)->tag)==1 && offsetof(Enum1,data)==8, "tag");
_Static_assert(sizeof(((Enum1*)0)->data)==16, "shared payload");
_Static_assert(offsetof(Enum1,data.a1.p1)==16, "aligned integer");
_Static_assert(sizeof(((Enum1*)0)->data.a3)==2, "compact flags");
C
cc -std=c17 input.c -o result && ./result > out || exit 2
printf 'AFFIRMATIVE\nAFFIRMATIVE\n' | cmp - out || exit 2
