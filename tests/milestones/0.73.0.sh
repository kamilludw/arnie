#!/bin/sh
set -u
compiler=${1:?compiler path}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
"$compiler" new . DEMO || exit 2
printf 'require MATHS >=1.0.0 <2.0.0\n' >> arnie.mod || exit 2
cat >main.arn <<'ARN' || exit 2
I HAVE DETAILED FILES MATHS

IT'S SHOWTIME
    TALK TO THE HAND MATHS.MINOR()
ARN
release() {
    dir=registry/MATHS/1.$1.0
    mkdir -p "$dir" || exit 2
    printf 'module MATHS\n' >"$dir/arnie.mod" || exit 2
    printf '## Return the minor version.\nTURN IT ON LEARN IT WELL MINOR() int\n    TAKE IT BACK %s\n' "$1" >"$dir/lib.arn" || exit 2
}
release 9
"$compiler" check . || exit 2
"$compiler" lock . 2>error || {
    status=$?
    cat error >&2
    if [ "$status" = 2 ] && grep -q '^usage: arnie check' error; then
        echo 'RED: a valid offline registry project has no lock command'
        exit 1
    fi
    exit 2
}
grep -Eq '^MATHS 1\.9\.0 [0-9a-f]{64}$' arnie.lock || exit 2
cp arnie.lock saved || exit 2
rm arnie.lock || exit 2
"$compiler" lock main.arn && cmp saved arnie.lock || exit 2
release 10
for operand in . main.arn; do
    "$compiler" lock "$operand" && cmp saved arnie.lock || exit 2
    "$compiler" build "$operand" -o app && [ "$(./app)" = 9 ] || exit 2
    cmp saved arnie.lock || exit 2
done
reject() {
    for operand in . main.arn; do
        if "$compiler" check "$operand" 2>error; then exit 2; else [ "$?" = 1 ] || exit 2; fi
        grep -F "$1" error >/dev/null || { cat error >&2; exit 2; }
        cmp saved arnie.lock || exit 2
    done
}
old=registry/MATHS/1.9.0
mv "$old" away || exit 2
reject 'missing locked release'
mv away "$old" || exit 2
printf '\n' >>"$old/lib.arn" || exit 2
reject 'digest mismatch'
release 9
for operand in . main.arn; do
    cp saved arnie.lock || exit 2
    "$compiler" upgrade "$operand" || exit 2
    grep -Eq '^MATHS 1\.10\.0 [0-9a-f]{64}$' arnie.lock || exit 2
    result=$("$compiler" run "$operand") && [ "$result" = 10 ] || exit 2
done
cp arnie.lock saved || exit 2
if "$compiler" build . -o arnie.lock 2>error; then exit 2; fi
grep -q 'same file as source' error && cmp saved arnie.lock || exit 2
release 11
printf 'broken\n' >"$dir/lib.arn" || exit 2
if "$compiler" upgrade . 2>error; then exit 2; else [ "$?" = 1 ] || exit 2; fi
cmp saved arnie.lock || exit 2
printf 'extra\n' >>arnie.lock || exit 2
cp arnie.lock saved || exit 2
reject 'invalid lockfile'
