#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >tokens.arn <<'ARN' || exit 2
WHAT'S IN THIS Token
    text: string

IT'S SHOWTIME
    LIQUID METAL tokens: [Token] = []
    tokens = list.append(tokens, Token(text = "first"))
    STAY HERE old = tokens
    tokens = list.append(tokens, Token(text = "second"))
    TALK TO THE HAND list.length(old)
    REPEAT i, token in tokens
        TALK TO THE HAND "{i} {token.text}"
ARN
"$1" check tokens.arn 2>err
case $? in
    0) ;;
    1) grep -q 'tokens.arn:5:26: E017: expected int, float, bool, string or bytes' err || { cat err; exit 2; }
       echo 'RED: E017 rejects the [Token] annotation before append and iteration'
       exit 1 ;;
    *) exit 2 ;;
esac
"$1" fmt tokens.arn --check || exit 2
"$1" run tokens.arn >out || exit 2
printf '%s\n' 1 '0 first' '1 second' | cmp - out || exit 2
