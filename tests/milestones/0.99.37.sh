#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
mkdir dir && ln -s dir link && touch empty || exit 2
[ -d link ] && [ -f empty ] && [ ! -s empty ] && [ ! -e missing ] || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL CHECK(PATH: string) string
    STAY HERE R, OPEN = ioReader(PATH)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        WHAT IF THIS IS A DREAM OPEN == IoError.Open
            TAKE IT BACK "Open"
        TAKE IT BACK "other error"
    STAY HERE DATA, ERR = ioReadSome(R, 1)
    STAY HERE CLOSED = ioClose(R)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
            WHAT IF THIS IS A DREAM ERR == IoError.Read && CLOSED == IoError.Read
                TAKE IT BACK "Read"
        TAKE IT BACK "bad read"
    WHAT IF THIS IS A DREAM bytes.length(DATA) == 0 && CLOSED == NO CHANCE
        TAKE IT BACK "empty"
    TAKE IT BACK "unexpected"

IT'S SHOWTIME
    TALK TO THE HAND CHECK("dir")
    TALK TO THE HAND CHECK("link")
    TALK TO THE HAND CHECK("empty")
    TALK TO THE HAND CHECK("missing")
ARN
"$1" fmt --check main.arn >out 2>err || exit 2
[ ! -s out ] && [ ! -s err ] || exit 2
"$1" run main.arn >out 2>err || exit 2
[ ! -s err ] || exit 2
if printf 'Read\nRead\nempty\nOpen\n' | cmp -s - out; then
    echo "RED: directory and symlink opened as readers and failed only on read"
    exit 1
fi
printf 'Open\nOpen\nempty\nOpen\n' | cmp - out || exit 2
