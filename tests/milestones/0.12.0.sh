#!/bin/sh
set -eu
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/tree.arn" <<'ARN'
WHAT'S IN THIS Tree
    nodes: [Node]
    roots: {string: int}

WHAT'S IN THIS Node
    token: Token
    left: int?

WHAT'S IN THIS Token
    text: string

IT'S SHOWTIME
    STAY HERE leaf = Node(token = Token(text = "4"), left = NO CHANCE)
    STAY HERE parent = Node(token = Token(text = "-"), left = 0)
    STAY HERE tree = Tree(nodes = [leaf, parent], roots = {"expr": 1})
    STAY HERE root = tree.roots["expr"]
    WHAT IF THIS IS A DREAM root != NO CHANCE
        TALK TO THE HAND tree.nodes[root].token.text
        STAY HERE child = tree.nodes[root].left
        WHAT IF THIS IS A DREAM child != NO CHANCE
            TALK TO THE HAND tree.nodes[child].token.text
ARN
if ! "$a" check "$tmp/tree.arn" 2>"$tmp/error"; then
    cat "$tmp/error" >&2
    grep -q 'unsupported field type' "$tmp/error" || exit 2
    echo 'RED: indexed tree fields rejected'
    exit 1
fi
"$a" run "$tmp/tree.arn" > "$tmp/result" || exit 2
printf '%s\n' - 4 | diff - "$tmp/result" || exit 2
