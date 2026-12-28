#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE S = "Aé😀"
    REPEAT CP in string.codePoints(S)
        TALK TO THE HAND CP
        ABORT MISSION
    REPEAT CH in string.split(S, "")
        TALK TO THE HAND CH
        ABORT MISSION
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cc -std=c17 -DARNIE_LIST_STATS main.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '65\nA\n' | cmp - out || exit 2
case "$(cat err)" in
    'LIST copied_bytes=0 capacity_changes=4')
        echo 'RED: two first-character loops grew intermediate lists four times'
        exit 1 ;;
    'LIST copied_bytes=0 capacity_changes=0') exit 0 ;;
    *) exit 2 ;;
esac
