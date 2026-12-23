#!/bin/sh
set -eu
compiler=${1:?}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
mkdir OUTER INNER || exit 2
cat >main.arn <<'ARN' || exit 2
I HAVE DETAILED FILES OUTER

IT'S SHOWTIME
    TALK TO THE HAND OUTER.ANSWER()
ARN
cat >expected <<'ARN' || exit 2
I HAVE DETAILED FILES INNER

## Compute the answer.
TURN IT ON LEARN IT WELL ANSWER() int
    TAKE IT BACK INNER.DOUBLE(21)
ARN
cp expected OUTER/lib.arn || exit 2
cat >INNER/lib.arn <<'ARN' || exit 2
## Double the input.
TURN IT ON LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N + N
ARN
[ "$("$compiler" run main.arn)" = 42 ] || exit 2

format() {
    status=0
    (cd "$1" || exit 2
     "$compiler" fmt "$2" ${3:+"$3"}) >out 2>err || status=$?
}

red=0
valid() {
    for mode in --stdout --check; do
        format "$1" "$2" "$mode"
        cmp expected OUTER/lib.arn || exit 2
        if [ "$status" = 1 ] && grep -Fq 'E007: cannot open imported module' err; then
            red=1
        else
            [ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
            if [ "$mode" = --stdout ]; then
                cmp expected out || exit 2
            else
                [ ! -s out ] || exit 2
            fi
        fi
    done
}
valid . OUTER/lib.arn
valid OUTER lib.arn

mv INNER absent || exit 2
sed 's/    TAKE/  TAKE/' expected >original || exit 2
cp original OUTER/lib.arn || exit 2
missing() {
    for mode in --stdout --check ''; do
        format "$1" "$2" "$mode"
        [ "$status" = 1 ] && [ ! -s out ] || exit 2
        grep -Fq 'E007: cannot open imported module' err || exit 2
        cmp original OUTER/lib.arn || exit 2
    done
}
missing . OUTER/lib.arn
missing OUTER lib.arn

if [ "$red" = 1 ]; then
    echo 'RED: fmt cannot find sibling INNER while validating OUTER in a runnable project'
    exit 1
fi
