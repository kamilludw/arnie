#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL HANDLE(ID: int, NAME: string) string
    TAKE IT BACK "{ID}:{NAME}"

LEARN IT WELL WRAP(TAG: string, NEXT: (int, string) => string, ID: int, NAME: string) string
    TAKE IT BACK "{TAG}({NEXT(ID, NAME)})"

LEARN IT WELL INNER(ID: int, NAME: string) string
    TAKE IT BACK WRAP("inner", HANDLE, ID, NAME)

IT'S SHOWTIME
    STAY HERE RULES = ["/:string/:string", "/x/:string", "/x/:int", "/x/7"]
    TALK TO THE HAND string.join(string.route("/x/%37?q", RULES), "|")
    TALK TO THE HAND string.join(string.route("/x/8", RULES), "|")
    STAY HERE HIT = string.route("/42/a%2Fb", ["/:int/:string"])
    WHAT IF THIS IS A DREAM list.length(HIT) == 3
        STAY HERE N = int.parse(HIT[1])
        WHAT IF THIS IS A DREAM N != NO CHANCE
            TALK TO THE HAND WRAP("outer", INNER, N, HIT[2])
    TALK TO THE HAND list.length(string.route("/", ["/", "/"]))
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:12:41: E004: expected a built-in call' err; then
        echo 'RED: string.route rejected before matching escaped path and composing handlers'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
cc -std=c17 main.c -o main || exit 2
./main >actual || exit 2
cat >expected <<'OUT' || exit 2
/x/7
/x/:int|8
outer(inner(42:a/b))
0
OUT
diff -u expected actual || exit 2
