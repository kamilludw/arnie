#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT'S IN THIS ROW
    XS: [int]

LEARN IT WELL READ(P: [ROW], I: int) int
    TAKE IT BACK P[0].XS[I % list.length(P[0].XS)]

IT'S SHOWTIME
    STAY HERE P = [ROW(XS = [11, 22])]
    HE HAD TO SPLIT
        STAY HERE A = READ(P, 0)
        STAY HERE B = READ(P, 3)
    TALK TO THE HAND A
    TALK TO THE HAND B
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c || exit 2
# Built-in ARC stats force inline execution. Mark real pthreads and count
# increments for live list storage, excluding the parent's setup.
awk '
BEGIN { print "static _Thread_local int worker;" }
{ print }
/^static void \*threadCall\(void \*data\) {/ { print "worker = 1;"; threads++ }
/^static void arcList\(List a, int retain\) {/ { list = 1 }
list && /if \(s->refs\+\+ == SIZE_MAX\) abort\(\);/ {
    print "if (worker) puts(\"retain\");"
    list = 0
    probes++
}
END { if (threads != 1 || probes != 1) exit 2 }
' main.c >probe.c || exit 2
cc -std=c17 -pthread probe.c -o app || exit 2
ARNIE_TASK_TRACE=1 ./app >out 2>trace || exit 2
[ "$(grep -c ' call thread$' trace)" = 2 ] || exit 2
sed '/^retain$/d' out >values || exit 2
printf '11\n22\n' | cmp - values || exit 2
case "$(grep -c '^retain$' out)" in
    0) exit 0 ;;
    4) echo 'RED: two parallel length and index reads retained the shared list field four times'
       exit 1 ;;
    *) exit 2 ;;
esac
