#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
mkdir -p tree/z || exit 2
touch tree/.hidden tree/z/file || exit 2
ln -s .. tree/z/cycle || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL VISIT(PATH: string, KIND: string) int
    TALK TO THE HAND PATH
    TALK TO THE HAND KIND
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE COUNT, ERR = ioWalk("tree", 2, 4, VISIT)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND COUNT
    I GUESS NOT
        ioStatus(1)
ARN
"$1" run main.arn >out 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -qx 'main.arn:7:28: E004: expected SCREAMING_SNAKE_CASE, try IO_WALK' err; then
        echo 'RED: ioWalk rejected before visiting hidden files and nested links'
        exit 1
    fi
    exit 2
}
test ! -s err || exit 2
printf '.hidden\nfile\nz\ndirectory\nz/cycle\nlink\nz/file\nfile\n4\n' | cmp - out || exit 2
