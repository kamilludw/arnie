#!/bin/sh
set -eu
a=./build/arnie
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
file="$tmp/test.arn"
cat > "$file" <<'ARN'
LEARN IT WELL swap(n: int, a: Pair, b: Pair) Pair
    WHAT IF THIS IS A DREAM n == 0
        TAKE IT BACK a
    TAKE IT BACK swap(n - 1, b, a)

IT'S SHOWTIME
    LIQUID METAL p = Pair (y=mark(2),x=mark(1))
    STAY HERE q = p
    p = Pair(x = -9223372036854775808, y = 4)
    TALK TO THE HAND q . x
    TALK TO THE HAND (q).y
    TALK TO THE HAND swap(100001, q, p).x
    TALK TO THE HAND Pair(x = p.y, y = 3).x

WHAT'S IN THIS Pair
    x:int
    y:int

DO IT LEARN IT WELL mark(n: int) int
    TALK TO THE HAND n
    TAKE IT BACK n
ARN
"$a" fmt "$file"
grep -Fq 'Pair(y = mark(2), x = mark(1))' "$file"
grep -Fq 'HAND q.x' "$file"
"$a" fmt "$file" --check
"$a" emit-c "$file" > "$tmp/test.c"
cc -std=c17 -O0 "$tmp/test.c" -o "$tmp/result"
test "$("$tmp/result")" = '2
1
1
2
-9223372036854775808
4'

reject() {
    printf "%s\n" "WHAT'S IN THIS Box" "    x: int" "$2" > "$file"
    if "$a" check "$file" 2>"$tmp/error"; then cat "$file"; exit 1; fi
    grep -Fq "$1" "$tmp/error" || { cat "$file" "$tmp/error"; exit 1; }
}
bad() {
    reject "$1" "IT'S SHOWTIME
    LIQUID METAL b = Box(x = 1)
    $2"
}
bad 'duplicate field' 'STAY HERE _ = Box(x = 1, x = 2)'
bad 'unknown field' 'STAY HERE _ = Box(y = 1)'
bad 'missing field' 'STAY HERE _ = Box()'
bad 'named fields' 'STAY HERE _ = Box(1)'
bad 'field type mismatch' 'STAY HERE _ = Box(x = NEGATIVE)'
bad 'unknown field' 'TALK TO THE HAND b.z'
bad 'requires a record' 'TALK TO THE HAND b.x.x'
bad 'immutable' 'b.x = 2'
bad 'methods' 'TALK TO THE HAND b.x()'
bad 'cannot print' 'TALK TO THE HAND b'
bad 'incompatible comparison' 'TALK TO THE HAND b < b'
bad 'incompatible comparison' 'TALK TO THE HAND b == [b]'
printf "%s\n" "WHAT'S IN THIS Box" "    x: int" "IT'S SHOWTIME" "    STAY HERE b = Box(x = 1)" "    TALK TO THE HAND b == b" > "$file"
"$a" run "$file" | grep -qx AFFIRMATIVE
bad 'expected int' 'TALK TO THE HAND b + b'
bad 'unknown record' 'STAY HERE _ = Missing(x = 2)'
bad 'E005' 'STAY HERE _ = Box(x = 2'
bad 'E004' 'TALK TO THE HAND b.'
reject 'duplicate field' '    x: bool'
reject 'duplicate record' "WHAT'S IN THIS Box"
reject 'PascalCase' "WHAT'S IN THIS lower"
reject 'E002' "WHAT'S IN THIS Empty"
for type in Box 'Box?' '[Box]' '{string: Box}'; do
    reject 'cyclic record' "    next: $type"
done
for type in 'float??' 'int??' '[int?]' void; do
    reject 'E017' "    next: $type"
done
reject 'initializer does not match type' "WHAT'S IN THIS Other
    x: int

IT'S SHOWTIME
    STAY HERE b: Box = Other(x = 2)"

# Short acronym types and ordinary grouped output both format canonically.
cat > "$file" <<'ARN'
WHAT'S IN THIS ID
    n: int

IT'S SHOWTIME
    TALK TO THE HAND (ID(n = 1).n + 2)
ARN
"$a" fmt "$file" --check

# Check storage boundaries before indexing either table.
{
    echo "WHAT'S IN THIS Limit"
    i=1
    while [ "$i" -le 64 ]; do echo "    f$i: int"; i=$((i+1)); done
    i=2
    while [ "$i" -le 512 ]; do
        echo "WHAT'S IN THIS R$i"
        echo '    n: int'
        i=$((i+1))
    done
    echo "IT'S SHOWTIME"
    echo '    TALK TO THE HAND R512(n = 1).n'
} > "$file"
"$a" check "$file"
printf "WHAT'S IN THIS Extra\n    n: int\n" >> "$file"
"$a" check "$file"
head -n 65 "$file" > "$tmp/fields.arn"
echo '    extra: int' >> "$tmp/fields.arn"
echo "IT'S SHOWTIME" >> "$tmp/fields.arn"
echo '    TALK TO THE HAND 1' >> "$tmp/fields.arn"
"$a" check "$tmp/fields.arn"

reject 'cyclic record' "    child: Other?
WHAT'S IN THIS Other
    parent: [Box]"
reject 'field type mismatch' "WHAT'S IN THIS Outer
    child: Box?
IT'S SHOWTIME
    STAY HERE _ = Outer(child = 1)"
reject 'check against NO CHANCE' "WHAT'S IN THIS Outer
    child: Box?
IT'S SHOWTIME
    TALK TO THE HAND Outer(child = NO CHANCE).child.x"

cat > "$file" <<'ARN'
WHAT'S IN THIS Tree
    nodes: [Node]
    names: {string: Node}
    root: Node?

WHAT'S IN THIS Node
    text: string?

LEARN IT WELL buildTree() Tree
    LIQUID METAL nodes: [Node] = []
    REPEAT list.length(nodes) < 4096
        nodes = list.append(nodes, Node(text = string.fromInt(list.length(nodes))))
    STAY HERE last = nodes[4095]
    TAKE IT BACK Tree(root = last, nodes = nodes, names = {"last": last})

IT'S SHOWTIME
    LIQUID METAL tree = buildTree()
    STAY HERE copy = tree
    tree = Tree(nodes = [], names = {}, root = NO CHANCE)
    STAY HERE last = copy.names["last"]
    WHAT IF THIS IS A DREAM last != NO CHANCE
        TALK TO THE HAND last.text != NO CHANCE
    STAY HERE node = copy.root
    WHAT IF THIS IS A DREAM node != NO CHANCE
        STAY HERE s = node.text
        WHAT IF THIS IS A DREAM s != NO CHANCE
            TALK TO THE HAND s
    TALK TO THE HAND copy.nodes[0].text != NO CHANCE
    TALK TO THE HAND list.length(tree.nodes)
ARN
"$a" fmt "$file"
"$a" fmt "$file" --check
"$a" emit-c "$file" > "$tmp/tree.c"
cc -std=c17 -DARNIE_ARC_STATS -fsanitize=address,undefined -fno-sanitize-recover=all "$tmp/tree.c" -o "$tmp/tree"
"$tmp/tree" > "$tmp/out" 2> "$tmp/err"
printf '%s\n' AFFIRMATIVE 4095 AFFIRMATIVE 0 | cmp - "$tmp/out"
grep -Eq '^ARC allocations=[1-9][0-9]* live=0 live_bytes=0 ' "$tmp/err"
cat > "$file" <<'ARN'
WHAT'S IN THIS Literal
    decimal: float?
    token: Token

WHAT THE HELL ARE YOU Token
    Word(string)

LEARN IT WELL literal() Literal
    TAKE IT BACK Literal(decimal = 1.5, token = Token.Word(string.concat("a", "b")))

IT'S SHOWTIME
    STAY HERE value = literal()
    STAY HERE decimal = value.decimal
    WHAT IF THIS IS A DREAM decimal != NO CHANCE
        TALK TO THE HAND decimal == 1.5
    TALK TO THE HAND value.token == Token.Word("ab")
ARN
"$a" run "$file" > "$tmp/out"
printf '%s\n' AFFIRMATIVE AFFIRMATIVE | cmp - "$tmp/out"

# Acyclic declarations can still exceed size_t when expanded by value.
{
    echo "WHAT'S IN THIS Level0"
    echo '    value: int'
    i=1
    while [ "$i" -le 64 ]; do
        echo "WHAT'S IN THIS Level$i"
        echo "    left: Level$((i-1))"
        echo "    right: Level$((i-1))"
        i=$((i+1))
    done
    echo "IT'S SHOWTIME"
    echo '    TALK TO THE HAND 1'
} > "$file"
if "$a" check "$file" 2>"$tmp/error"; then echo 'accepted overflowing record layout'; exit 1; fi
grep -Fq 'E008: record layout overflow' "$tmp/error"
