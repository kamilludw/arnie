#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE ROW, ERR = ioXmlRead(R)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            REPEAT VALUE in ROW
                TALK TO THE HAND VALUE
        STAY HERE BODY, BAD = ioXmlRead(R)
        WHAT IF THIS IS A DREAM BAD == NO CHANCE
            REPEAT ITEM in BODY
                TALK TO THE HAND ITEM
        TALK TO THE HAND ioClose(R) == NO CHANCE
ARN
printf '%s' '<p:x>a&amp;b</p:x>' >in || exit 2
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:4:30: E004: expected SCREAMING_SNAKE_CASE, try IO_XML_READ' err; then
        echo 'RED: ioXmlRead unavailable for split escaped text'
        exit 1
    fi
    exit 2
}
# Force a refill for every byte, including inside &amp;.
sed 's/streams = s;/streams = s; static char byte[1]; if (!writing \&\& setvbuf(file,byte,_IOFBF,1)) abort();/' main.c >split.c || exit 2
grep -q setvbuf split.c || exit 2
cc -std=c17 -DARNIE_ARC_STATS split.c -o program || exit 2
./program >actual 2>err || exit 2
grep -q 'live=0 live_bytes=0' err || exit 2
printf 'start\np:x\ntext\na&b\nAFFIRMATIVE\n' >expected || exit 2
cmp expected actual || exit 2
