#!/bin/sh
set -eu
compiler=${1:?}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE CREATE = ioSqlExec(DB, "CREATE TABLE notes(id INTEGER) STRICT")
        WHAT IF THIS IS A DREAM CREATE == NO CHANCE
            STAY HERE ADD = ioSqlExec(DB, "ALTER TABLE notes ADD COLUMN body TEXT")
            WHAT IF THIS IS A DREAM ADD != NO CHANCE
                TALK TO THE HAND ADD == IoError.Argument
            WHAT IF THIS IS A DREAM ADD == NO CHANCE
                TALK TO THE HAND "added"
        TALK TO THE HAND ioClose(DB) == NO CHANCE
ARN
"$compiler" run main.arn >out 2>err || { cat err >&2; exit 2; }
[ ! -s err ] || exit 2
if printf 'AFFIRMATIVE\nAFFIRMATIVE\n' | cmp -s - out; then
    echo 'RED: ioSqlExec rejected ALTER TABLE ADD COLUMN on a STRICT table with IoError.Argument'
    exit 1
fi
printf 'added\nAFFIRMATIVE\n' | cmp - out || exit 2
