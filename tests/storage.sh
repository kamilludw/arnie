#!/bin/sh
set -eu
a=./build/arnie
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
file="$tmp/storage.arn"
python3 - <<'PY' > "$file"
print("WHAT'S IN THIS Wide")
for i in range(129):
    print(f"    x{i}: int")
params = ', '.join(f'p{i}: int' for i in range(129))
fields = ', '.join(f'x{i} = p{i}' for i in reversed(range(129)))
print(f"LEARN IT WELL make({params}) Wide\n    TAKE IT BACK Wide({fields})")
print("IT'S SHOWTIME")
print("    STAY HERE wide = make(" + ', '.join(map(str, range(129))) + ")")
print("    TALK TO THE HAND wide.x128 - wide.x1")
PY
"$a" fmt "$file"
"$a" fmt "$file" --check
test "$("$a" run "$file")" = 127
sed 's/p128: int/p0: int/' "$file" > "$tmp/bad.arn"
if "$a" check "$tmp/bad.arn" 2>"$tmp/error"; then exit 1; fi
grep -q 'E009: duplicate parameter' "$tmp/error"

python3 - <<'PY' > "$file"
print("IT'S SHOWTIME")
for i in range(524289):
    print(f"    STAY HERE x{i} = 0")
PY
if "$a" check "$file" 2>"$tmp/error"; then exit 1; fi
grep -q 'E008: declaration storage exhausted' "$tmp/error"
