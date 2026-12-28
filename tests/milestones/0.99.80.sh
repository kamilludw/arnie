#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT'S IN THIS ROW
    NAME: string

IT'S SHOWTIME
    STAY HERE N = 7
    STAY HERE ROWS = [ROW(NAME = "north{N}")]
    REPEAT ITEM in ROWS
        TALK TO THE HAND ITEM.NAME
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cc -std=c17 -DARNIE_ARC_STATS main.c -o main || exit 2
./main >out 2>stats || exit 2
printf 'north7\n' | cmp - out || exit 2
case $(cat stats) in
    'ARC allocations=1 live=0 live_bytes=0 retains=1 releases=2') exit 0 ;;
    'ARC allocations=1 live=0 live_bytes=0 retains=2 releases=3')
        echo 'RED: read-only iteration retains the string field again after list construction'
        exit 1 ;;
    *) cat stats >&2; exit 2 ;;
esac
