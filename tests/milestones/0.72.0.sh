#!/bin/sh
set -u
compiler=${1:?compiler path}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
"$compiler" new . DEMO || exit 2
"$compiler" check main.arn || exit 2
cat > main.arn <<'ARN' || exit 2
I HAVE DETAILED FILES LEFT
I HAVE DETAILED FILES RIGHT

IT'S SHOWTIME
    TALK TO THE HAND LEFT.VALUE() + RIGHT.VALUE()
ARN
printf 'require LEFT >=1.0.0 <2.0.0\nrequire RIGHT >=1.0.0 <2.0.0\n' >> arnie.mod || exit 2
for side in LEFT RIGHT; do
    dir=registry/$side/1.0.0
    mkdir -p "$dir" || exit 2
    printf 'module %s\nrequire CORE >=1.0.0 <2.0.0\n' "$side" > "$dir/arnie.mod" || exit 2
    cat > "$dir/lib.arn" <<'ARN' || exit 2
I HAVE DETAILED FILES CORE

## Read a number.
TURN IT ON LEARN IT WELL VALUE() int
    TAKE IT BACK CORE.NUMBER()
ARN
done
right=registry/RIGHT/1.0.0/arnie.mod
printf 'module RIGHT\nrequire CORE >=1.10.0 <1.11.0\n' > "$right" || exit 2
for minor in 10 9 11; do
    dir=registry/CORE/1.$minor.0
    mkdir -p "$dir" || exit 2
    printf 'module CORE\n' > "$dir/arnie.mod" || exit 2
    printf '## A number.\nTURN IT ON LEARN IT WELL NUMBER() int\n    TAKE IT BACK %s\n' "$minor" > "$dir/lib.arn" || exit 2
done
"$compiler" check . 2>error || {
    status=$?
    cat error >&2
    if [ "$status" = 1 ] && grep -q 'invalid module manifest' error; then
        echo 'RED: root manifest rejects a diamond with compatible CORE requirements'
        exit 1
    fi
    exit 2
}
for operand in . main.arn; do
    result=$("$compiler" run "$operand") && [ "$result" = 20 ] || exit 2
done
reject() {
    for operand in . main.arn; do
        if "$compiler" check "$operand" 2>error; then exit 2; else [ "$?" = 1 ] || exit 2; fi
        for phrase do grep -F "$phrase" error >/dev/null || { cat error >&2; exit 2; }; done
    done
}
printf 'module RIGHT\nrequire CORE >=2.0.0 <3.0.0\n' > "$right" || exit 2
reject 'version conflict' 'LEFT' 'CORE >=1.0.0 <2.0.0' 'RIGHT' 'CORE >=2.0.0 <3.0.0'
printf 'module RIGHT\nrequire CORE >=1.0.0 <2.0.0\n' > "$right" || exit 2
for operand in . main.arn; do
    result=$("$compiler" run "$operand") && [ "$result" = 22 ] || exit 2
done
for minor in 9 10 11; do
    printf 'require LEFT >=1.0.0 <2.0.0\n' >> "registry/CORE/1.$minor.0/arnie.mod" || exit 2
done
reject 'dependency cycle' 'LEFT' 'CORE'
printf 'module DEMO\nrequire BAD >=1.0.0 <1.0.0\n' > arnie.mod || exit 2
reject 'invalid requirement'
# The highest LEFT release has no compatible CORE. Retry the lower release.
printf 'module DEMO\nrequire LEFT >=1.0.0 <2.0.0\nrequire RIGHT >=1.0.0 <2.0.0\n' > arnie.mod || exit 2
cp -R registry/LEFT/1.0.0 registry/LEFT/1.1.0 || exit 2
printf 'module LEFT\nrequire CORE >=3.0.0 <4.0.0\n' > registry/LEFT/1.1.0/arnie.mod || exit 2
for minor in 9 10 11; do
    printf 'module CORE\n' > "registry/CORE/1.$minor.0/arnie.mod" || exit 2
done
result=$("$compiler" run main.arn) && [ "$result" = 22 ] || exit 2
if [ "${2:-}" = --manifest ]; then
    "$compiler" build . -o app --manifest > report || exit 2
    grep -F '"registry/LEFT/1.0.0/arnie.mod"' report >/dev/null || exit 2
    grep -F '"registry/CORE/1.11.0/lib.arn"' report >/dev/null || exit 2
    if grep -F 'registry/LEFT/1.1.0' report; then exit 2; fi
fi
if "$compiler" build . -o registry/CORE/1.11.0/arnie.mod 2>error; then exit 2; fi
grep -q 'same file as source' error || exit 2
# A valid requirement may lack an installed release.
printf 'module DEMO\nrequire MISS >=0.0.0 <1.0.0\n' > arnie.mod || exit 2
reject 'version conflict' 'DEMO' 'MISS >=0.0.0 <1.0.0'
for bad in 'x >=0.0.0 <1.0.0' 'X >=00.0.0 <1.0.0' 'X >=1.0.0 <1000000.0.0' 'Y >=1.0.0 <2.0.0 junk'; do
    printf 'module DEMO\nrequire %s\n' "$bad" > arnie.mod || exit 2
    reject 'invalid requirement'
done
