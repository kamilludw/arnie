#!/bin/sh
set -u
compiler=${1:?compiler path}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/project" || exit 2
"$compiler" new "$tmp/project" DEMO 2>"$tmp/error" || {
    status=$?
    if [ "$status" = 2 ] && grep -q '^usage: arnie check FILE' "$tmp/error"; then
        echo "RED: arnie rejects new DIR DEMO and creates no project"
        exit 1
    fi
    cat "$tmp/error" >&2
    exit 2
}
cd "$tmp/project" || exit 2
[ "$(cat arnie.mod)" = 'module DEMO' ] || exit 2
"$compiler" fmt main.arn --check || exit 2
"$compiler" build . -o "$tmp/demo" || exit 2
result=$("$tmp/demo") && [ "$result" = 'Hello, world!' ] || exit 2
printf 'mine\n' > main.arn || exit 2
if "$compiler" new . OTHER 2>"$tmp/error"; then exit 2; fi
grep -q 'empty directory' "$tmp/error" &&
    [ "$(cat main.arn)" = mine ] && [ "$(cat arnie.mod)" = 'module DEMO' ] || exit 2
