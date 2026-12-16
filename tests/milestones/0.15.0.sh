#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/input.arn" <<'ARN' || exit 2
IT'S SHOWTIME
    # hi
    REPEAT
        ABORT MISSION
ARN
"$1" check "$tmp/input.arn" || exit 2
"$1" tokens "$tmp/input.arn" > "$tmp/out" 2> "$tmp/err"
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' "$tmp/err"; then
    echo 'RED: tokens rejected a checked nested program with a comment'
    exit 1
fi
[ "$rc" = 0 ] && [ ! -s "$tmp/err" ] || exit 2
diff -u - "$tmp/out" <<'END' || exit 2
KEYWORD 0 13
NL 13 14
SPACE 14 18
COMMENT 18 22
BREAK 22 23
SPACE 23 27
INDENT 27 27
KEYWORD 27 33
NL 33 34
SPACE 34 42
INDENT 42 42
KEYWORD 42 55
NL 55 56
DEDENT 56 56
DEDENT 56 56
EOF 56 56
END
