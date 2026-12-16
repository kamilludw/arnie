#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/trip.arn" <<'ARN' || exit 2
WHAT'S IN THIS Ticket
    number: int
    valid: bool
    label: string

LEARN IT WELL copy(ticket: Ticket) Ticket
    STAY HERE local: Ticket = ticket
    TAKE IT BACK local

IT'S SHOWTIME
    STAY HERE result = copy(Ticket(label = "train", number = 42, valid = AFFIRMATIVE))
    TALK TO THE HAND result.number
    TALK TO THE HAND result.valid
    TALK TO THE HAND result.label
ARN
printf '42\nAFFIRMATIVE\ntrain\n' > "$tmp/expected" || exit 2
if "$1" run "$tmp/trip.arn" > "$tmp/out" 2> "$tmp/error"; then
    cmp "$tmp/out" "$tmp/expected" || exit 2
else
    cat "$tmp/error" >&2
    grep -Fq 'trip.arn:1:1: E003: expected LEARN IT WELL' "$tmp/error" || exit 2
    echo 'RED: record declarations are rejected before the function round trip'
    exit 1
fi
