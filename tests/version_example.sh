#!/bin/sh
set -eu
compiler=$1
main=examples/versions/main.arn
"$compiler" fmt "$main" --check
"$compiler" fmt "$main" --stdout | cmp - "$main"
"$compiler" run examples/versions | cmp - tests/output/versions.txt
