#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat > boundary.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE VALUES = [0, 9223372036854775806]
    TALK TO THE HAND VALUES[1] + 1
ARN
"$a" build boundary.arn -o plain || exit 2
printf '9223372036854775807\n' > expected || exit 2
./plain > out && cmp expected out || exit 2
for mode in --release --debug; do
    if "$a" build boundary.arn -o program "$mode" 2>err; then
        test ! -s err && ./program > out && cmp expected out || exit 2
    else
        test "$?" = 2 && grep -q '^usage: arnie ' err || { cat err >&2; exit 2; }
        echo "RED: build rejects $mode on the checked integer boundary"
        exit 1
    fi
done
