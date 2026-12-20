#!/bin/sh
set -eu
compiler=$1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
reject() {
    message=$1
    shift
    if "$compiler" "$@" >"$tmp/out" 2>"$tmp/err"; then
        echo "unexpected success: $*" >&2
        exit 1
    fi
    grep -F "$message" "$tmp/err" || { cat "$tmp/err" >&2; exit 1; }
}

mkdir project
cd project
printf 'module DEMO\n' > arnie.mod
cat > main.arn <<'ARN'
I HAVE DETAILED FILES LIB.MATHS

IT'S SHOWTIME
    TALK TO THE HAND MATHS.TWICE(21)
ARN
mkdir -p LIB/MATHS
cat > LIB/MATHS/double.arn <<'ARN'
## Double an integer.
TURN IT ON LEARN IT WELL TWICE(N: int) int
    TAKE IT BACK N + N
ARN
manifest=LIB/MATHS/arnie.mod
printf 'module DEMO.LIB.MATHS\n' > "$manifest"
[ "$("$compiler" run .)" = 42 ]
if [ "${2:-}" = --manifest ]; then
    "$compiler" build . -o ../binary --manifest > ../build.json
    grep -q '"arnie.mod":' ../build.json
    grep -q '"LIB/MATHS/arnie.mod":' ../build.json
fi
printf 'module OTHER.LIB.MATHS\n' > "$manifest"
reject 'module identity mismatch' check .
reject 'module identity mismatch' build main.arn -o ../bad
rm "$manifest"
reject 'missing module manifest' check .
printf 'module DEMO.LIB.MATHS\n' > "$manifest"
reject 'same file as source' build . -o "$manifest"
printf 'module DEMO\nextra\n' > arnie.mod
reject 'invalid module manifest' check .
printf 'module DEMO\n' > arnie.mod
mv main.arn entry.arn
reject 'main.arn' check .
reject 'main.arn' check entry.arn
cd ..
mkdir empty
touch empty/.keep
reject 'empty directory' new empty
test ! -e empty/main.arn
rm empty/.keep
ln -s ../missing empty/main.arn
reject 'empty directory' new empty
test ! -e missing
rm empty/main.arn
name=$(printf 'A%062d' 0)
reject 'module name' new empty "${name}0"
reject 'module name' new empty lower
"$compiler" new empty "$name"
"$compiler" check empty
mkdir default
(cd default && "$compiler" new && "$compiler" check .)
cd default
touch extra.arn
reject 'main.arn' check .
reject 'main.arn' check main.arn
rm extra.arn
mv main.arn ../saved.arn
ln -s ../saved.arn main.arn
reject 'regular module source' check main.arn
