#!/bin/sh
set -eu
compiler=$1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir LIB
cat >LIB/api.arn <<'ARN'
## Source of numbers.
TURN IT ON TRUST ME READER
    DO IT LEARN IT WELL READ() int

## Missing data.
TURN IT ON WHAT THE HELL ARE YOU PROBLEM
    MISSING

## Public constant.
TURN IT ON LEARN IT WELL TWO() int
    TAKE IT BACK 2

COME OVER AND FIND OUT "imported"
    NO FEAR NEGATIVE
ARN
cat >main.arn <<'ARN'
I HAVE DETAILED FILES LIB

COME OVER AND FIND OUT "root"
    NO FEAR LIB.TWO() == 2
ARN
"$compiler" doc main.arn >page
grep -Fq '<h2>LIB.READER</h2>' page
grep -Fq 'READ · Effectful' page
grep -Fq '<h2>LIB.TWO</h2>' page
if grep -q 'imported' page; then exit 1; fi
