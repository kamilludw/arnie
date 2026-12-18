#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
make build/arnie
python3 -B showcase/prepare.py
cd showcase
for f in *.arn */*.arn; do
    ../build/arnie fmt "$f" --check
done
../build/arnie check demo.arn
../build/arnie run smoke.arn
../build/arnie build demo.arn -o ../build/demo
node test.mjs
../build/arnie emit-c demo.arn > ../build/showcase.c
cc -std=c17 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all ../build/showcase.c -o ../build/checked
ARNIE_DEMO=../build/checked node test.mjs
if [ "${1-}" = --bench ]; then
    node benchmark.mjs > ../build/library-results.json
    echo "Saved build/library-results.json"
fi
