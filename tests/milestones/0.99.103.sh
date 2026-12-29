#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL QUEUED(LIMIT: int) int
    STAY HERE S, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        trap("listen")
    STAY HERE PORT, QUERY = ioTcpPort(S)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        trap("port")
    LIQUID METAL STARTED = 0
    REPEAT STARTED < LIMIT
        STAY HERE _, CONNECT = ioTcpConnect(PORT, 250)
        WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
            WHAT IF THIS IS A DREAM CONNECT == IoError.Timeout || CONNECT == IoError.Open
                ABORT MISSION
            trap("connect")
        STARTED += 1
    LIQUID METAL COUNT = 0
    REPEAT COUNT < LIMIT
        STAY HERE _, ACCEPT = ioTcpAccept(S, 250)
        WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
            WHAT IF THIS IS A DREAM ACCEPT == IoError.Timeout
                TAKE IT BACK COUNT
            trap("accept")
        COUNT += 1
    TAKE IT BACK COUNT

IT'S SHOWTIME
    TALK TO THE HAND QUEUED(4)
    TALK TO THE HAND QUEUED(32)
ARN
"$1" fmt main.arn --check || exit 2
"$1" run main.arn >out 2>err || exit 2
[ ! -s err ] || exit 2
printf '4\n32\n' | cmp -s - out && exit 0
if printf '4\n16\n' | cmp -s - out; then
    echo 'RED: loopback listener handled only 16 of 32 connections queued before accept'
    exit 1
fi
cat out >&2
exit 2
