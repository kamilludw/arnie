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
bad 'incompatible comparison' 'TALK TO THE HAND b == b'
bad 'expected int' 'TALK TO THE HAND b + b'
bad 'unknown record' 'STAY HERE _ = Missing(x = 2)'
bad 'E005' 'STAY HERE _ = Box(x = 2'
bad 'E004' 'TALK TO THE HAND b.'
reject 'duplicate field' '    x: bool'
reject 'duplicate record' "WHAT'S IN THIS Box"
reject 'PascalCase' "WHAT'S IN THIS lower"
reject 'E002' "WHAT'S IN THIS Empty"
for type in Box float 'int?' '[int]' void; do
    reject 'unsupported field type' "    next: $type"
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
echo "WHAT'S IN THIS Extra" >> "$file"
if "$a" check "$file" 2>"$tmp/error"; then exit 1; fi
grep -q 'too many records' "$tmp/error"
head -n 65 "$file" > "$tmp/fields.arn"
echo '    extra: int' >> "$tmp/fields.arn"
if "$a" check "$tmp/fields.arn" 2>"$tmp/error"; then exit 1; fi
grep -q 'too many fields' "$tmp/error"
