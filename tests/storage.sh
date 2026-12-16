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

# Forward calls pass the effect back through every function. Multiple
# calls from the same body must enqueue that caller only once.
python3 - <<'PY' > "$file"
print("IT'S SHOWTIME")
for i in range(4097):
    print(f"    STAY HERE x{i} = {i}")
for i in range(4096):
    print(f"    STAY HERE _ = x{i}")
print("    TALK TO THE HAND x4096")
print("    step0()")
for i in range(513):
    print(f"DO IT LEARN IT WELL step{i}() void")
    if i == 512:
        print("    TALK TO THE HAND 512")
    else:
        for _ in range(6 if i == 511 else 1):
            print(f"    step{i+1}()")
    print("    TAKE IT BACK")
PY
"$a" run "$file" > "$tmp/out"
printf '4096\n512\n512\n512\n512\n512\n512\n' > "$tmp/expected"
cmp "$tmp/expected" "$tmp/out"
