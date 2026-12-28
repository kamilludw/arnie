#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL M = {1: 10, 2: 20, 3: 30}
    M = map.delete(M, 2)
    REPEAT V in M
        TALK TO THE HAND V
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
sed '/^static Map map_copy(.*{$/a\
    if (m.length) fprintf(stderr,"copy %zu\\n",(size_t)m.length - (skip != 0));
' main.c >probe.c || exit 2
grep -Fq 'if (m.length) fprintf' probe.c || exit 2
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '10\n30\n' | cmp - out || exit 2
if [ "$(cat err)" = 'copy 2' ]; then
    echo 'RED: deleting a middle key rebuilt both survivors of a private map'
    exit 1
fi
[ ! -s err ] || exit 2
