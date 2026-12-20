#!/bin/sh
set -eu
compiler=$1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
"$compiler" new . APP
printf 'require LIB >=0.0.0 <1.0.0\n' >>arnie.mod
mkdir -p registry/LIB/0.0.0 registry/LIB/0.0.1
printf 'module LIB\nrequire APP >=0.0.0 <1.0.0\n' >registry/LIB/0.0.1/arnie.mod
printf 'module LIB\n' >registry/LIB/0.0.0/arnie.mod
"$compiler" check .
rm -r registry/LIB/0.0.0
if "$compiler" check main.arn 2>err; then exit 1; fi
grep -F 'dependency cycle from LIB to APP' err
rm -r registry
if "$compiler" check . 2>err; then exit 1; fi
grep -F 'version conflict: APP requires LIB >=0.0.0 <1.0.0 but no release matches' err
