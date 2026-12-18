#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
make build/arnie
python3 -B showcase/prepare.py
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
PYTHONPATH=tools python3 -B -c 'from pathlib import Path; import sys, dual; dual.build(Path(sys.argv[1]), Path("tools/target/scanner-names.json").resolve(), rehearsal=True)' "$tmp/upper"
mv "$tmp/upper" build/upper
cd showcase
for f in *.arn */*.arn; do
    ../build/upper fmt "$f" --check
done
../build/upper check demo.arn
../build/upper run smoke.arn
../build/upper build demo.arn -o ../build/demo
node test.mjs
if [ "${1-}" = --bench ]; then
    node benchmark.mjs > ../build/library-results.json
    echo "Saved build/library-results.json"
fi
