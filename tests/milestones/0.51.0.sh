#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT'S IN THIS PROJECT
    NAME: string
    JOBS: int
    DEBUG: bool

IT'S SHOWTIME
    STAY HERE SOURCE = "debug = true\nname = \"demo\"\njobs = 2\n"
    STAY HERE P = string.tomlDecode(SOURCE, PROJECT)
    WHAT IF THIS IS A DREAM P != NO CHANCE
        STAY HERE OUT = string.tomlWrite(P)
        WHAT IF THIS IS A DREAM OUT != NO CHANCE
            TALK TO THE HAND OUT
            STAY HERE COPY = string.tomlDecode(OUT, PROJECT)
            WHAT IF THIS IS A DREAM COPY != NO CHANCE
                TALK TO THE HAND COPY.NAME
                TALK TO THE HAND COPY.JOBS
                TALK TO THE HAND COPY.DEBUG
    STAY HERE BAD = string.concat(SOURCE, "  name = \"other\"")
    STAY HERE ERR = string.tomlIssue(BAD, PROJECT)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERR
    TALK TO THE HAND string.tomlDecode(BAD, PROJECT) == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:8:26: E004: expected a built-in call' err; then
        echo 'RED: string.tomlDecode unavailable for project manifests'
        exit 1
    fi
    exit 2
}
cc -std=c17 -DARNIE_ARC_STATS main.c -o program || exit 2
./program >actual 2>err || exit 2
grep -q 'live=0 live_bytes=0' err || exit 2
cat >expected <<'OUT' || exit 2
name = "demo"
jobs = 2
debug = true

demo
2
AFFIRMATIVE
bytes 38..42: duplicate key
AFFIRMATIVE
OUT
cmp expected actual || exit 2
