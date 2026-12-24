#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL M = {"a": 0}
    LIQUID METAL I = 0
    REPEAT I < 100
        I += 1
        M = map.put(M, "a", I)
    REPEAT V in M
        TALK TO THE HAND V
ARN
"$1" emit-c main.arn >main.c || exit 2
# Count nonempty table copies independently of the growth counter.
sed '/^static Map map_copy(.*{$/a\
    if (m.length) fprintf(stderr, "copy\\n");
' main.c >probe.c || exit 2
grep -Fq 'if (m.length) fprintf' probe.c || exit 2
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '100\n' | cmp - out || exit 2
if [ "$(grep -cx copy err)" = 100 ] && [ "$(wc -l <err | tr -d ' ')" = 100 ]; then
    echo 'RED: 100 existing-key replacements copied the unique map 100 times'
    exit 1
fi
[ ! -s err ] || { cat err >&2; exit 2; }
