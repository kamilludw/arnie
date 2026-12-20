#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE ROW, ERR = ioCsvRead(R)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND list.length(ROW)
            REPEAT VALUE in ROW
                TALK TO THE HAND VALUE
            STAY HERE W, START = ioWriter("out")
            WHAT IF THIS IS A DREAM START == NO CHANCE
                TALK TO THE HAND ioCsvWrite(W, ROW) == NO CHANCE
                TALK TO THE HAND ioClose(W) == NO CHANCE
        STAY HERE _, BAD = ioCsvRead(R)
        WHAT IF THIS IS A DREAM BAD != NO CHANCE
            TALK TO THE HAND BAD == IoError.Encoding
            STAY HERE WHY, ISSUE = ioCsvIssue(R)
            WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                TALK TO THE HAND WHY
        TALK TO THE HAND ioClose(R) == NO CHANCE
ARN
printf '"a\nb",,"x""y",\r\nok,"broken"z\r\n' >in || exit 2
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:4:30: E004: expected SCREAMING_SNAKE_CASE, try IO_CSV_READ' err; then
        echo 'RED: ioCsvRead unavailable for split quoted records'
        exit 1
    fi
    exit 2
}
# Force a refill for every byte, including between doubled quotes and CR/LF.
sed 's/streams = s;/streams = s; static char byte[1]; if (!writing \&\& setvbuf(file,byte,_IOFBF,1)) abort();/' main.c >split.c || exit 2
grep -q setvbuf split.c || exit 2
cc -std=c17 -DARNIE_ARC_STATS split.c -o program || exit 2
./program >actual 2>err || exit 2
grep -q 'live=0 live_bytes=0' err || exit 2
printf '4\na\nb\n\nx"y\n\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\nline 3, field 2: unexpected byte after quote\nAFFIRMATIVE\n' >expected || exit 2
cmp expected actual || exit 2
printf '"a\nb","","x""y",""\r\n' >encoded || exit 2
cmp encoded out || exit 2
