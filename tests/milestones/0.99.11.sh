#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
mkdir ERRORS || exit 2
cat >ERRORS/code.arn <<'ARN' || exit 2
## Return a numeric error code.
TURN IT ON LEARN IT WELL CODE(E: IoError) int
    HOW DO I LOOK E
        Argument
            TAKE IT BACK 1
        Encoding
            TAKE IT BACK 2
        Path
            TAKE IT BACK 3
        Open
            TAKE IT BACK 4
        Read
            TAKE IT BACK 5
        Write
            TAKE IT BACK 6
        Timeout
            TAKE IT BACK 7
ARN
cat >plain.arn <<'ARN' || exit 2
I HAVE DETAILED FILES ERRORS

IT'S SHOWTIME
    TALK TO THE HAND ERRORS.CODE(IoError.Write)
ARN
cat >timed.arn <<'ARN' || exit 2
I HAVE DETAILED FILES ERRORS

IT'S SHOWTIME
    STAY HERE _, _, _, ERR = ioRunTimed(["/bin/true"], [], 0, 0)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERRORS.CODE(ERR)
ARN
printf '7\n' >expected || exit 2
"$1" run timed.arn >out 2>err && [ ! -s err ] && cmp expected out || { cat err >&2; exit 2; }
status=0
"$1" run plain.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
        grep -Fxq './ERRORS/code.arn:16:9: E024: unknown variant in match' err; then
    echo 'RED: the shared Timeout arm fails only in the plain program'
    exit 1
fi
printf '6\n' >expected || exit 2
[ "$status" = 0 ] && [ ! -s err ] && cmp expected out || { cat err >&2; exit 2; }
