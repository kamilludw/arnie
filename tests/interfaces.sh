#!/bin/sh
set -eu
a=$PWD/build/arnie
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
f=$tmp/test.arn
cat > "$f" <<'ARN'
LEARN IT WELL greet(item: Named) string
    TAKE IT BACK item.label()

TRUST ME Named
    LEARN IT WELL label() string

WHAT'S IN THIS User
    text: string

WHAT'S IN THIS Group
    user: User

YOU ARE JOHN CONNOR Named for User
    LEARN IT WELL label() string
        TAKE IT BACK self.text

YOU ARE JOHN CONNOR Named for Group
    LEARN IT WELL label() string
        TAKE IT BACK "{self.user.label()}!"

DO IT LEARN IT WELL makeUser() User
    TALK TO THE HAND 1
    TAKE IT BACK User(text = string.concat("a", "b"))

IT'S SHOWTIME
    TALK TO THE HAND greet(makeUser())
    TALK TO THE HAND greet(Group(user = makeUser()))
    TALK TO THE HAND Named.label(makeUser())
ARN
"$a" fmt "$f"
"$a" fmt "$f" --check
"$a" emit-c "$f" > "$tmp/check.c"
cc -std=c17 -fsanitize=address,undefined -DARNIE_ARC_STATS "$tmp/check.c" -o "$tmp/check"
"$tmp/check" > "$tmp/out" 2>"$tmp/log"
printf '1\nab\n1\nab!\n1\nab\n' | diff - "$tmp/out"
grep 'live_objects=0 live_bytes=0' "$tmp/log"
sed 's/    LEARN IT WELL label/    DO IT LEARN IT WELL label/g' "$f" > "$tmp/bad.arn"
if "$a" check "$tmp/bad.arn" 2>"$tmp/log"; then exit 1; fi
grep -q E018 "$tmp/log"
