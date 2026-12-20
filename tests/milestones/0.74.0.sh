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
"$compiler" lock . && "$compiler" emit-c . >reference || exit 2
release 10
"$compiler" vendor main.arn 2>error || {
    status=$?
    cat error >&2
    if [ "$status" = 2 ] && grep -q '^usage: arnie check' error; then
        echo 'RED: a checked locked project has no vendor command'
        exit 1
    fi
    exit 2
}
[ ! -e arnie.vendor/MATHS/1.10.0 ] || exit 2
mv registry away || exit 2
release=arnie.vendor/MATHS/1.9.0
cmp "$release/lib.arn" away/MATHS/1.9.0/lib.arn || exit 2
offline() {
    sandbox-exec -p '(version 1)(allow default)(deny network*)' "$compiler" "$@" || exit 2
}
for operand in . main.arn; do
    offline emit-c "$operand" >output && cmp reference output || exit 2
    mkdir cache || exit 2
    offline build "$operand" -o app --cache cache
    [ "$(./app)" = 9 ] || exit 2
    rm -r cache || exit 2
done
mv away registry || exit 2
reject() {
    expected=$1
    shift
    if "$compiler" "$@" 2>error; then exit 2; else [ "$?" = 1 ] || exit 2; fi
    grep -F "$expected" error >/dev/null || { cat error >&2; exit 2; }
}
for operand in . main.arn; do
    for input in arnie.mod arnie.lock "$release/arnie.mod" "$release/lib.arn"; do
        cp "$input" original && ln "$input" alias || exit 2
        if "$compiler" build "$operand" -o alias 2>error; then exit 2; fi
        grep -q 'same file as source' error && cmp "$input" original && rm alias || exit 2
    done
    mv arnie.mod manifest || exit 2
    reject 'vendor requires arnie.mod' check "$operand"
    mv manifest arnie.mod || exit 2
    mv arnie.lock saved || exit 2
    reject 'vendor requires arnie.lock' check "$operand"
    mv arnie.mod manifest || exit 2
    reject 'vendor requires arnie.mod' build "$operand" -o "$release/lib.arn"
    mv saved arnie.lock && mv manifest arnie.mod || exit 2
    reject 'vendor' upgrade "$operand"
    printf '\n' >>"$release/lib.arn" || exit 2
    reject 'digest mismatch' check "$operand"
    cp registry/MATHS/1.9.0/lib.arn "$release/lib.arn" || exit 2
    mv "$release" saved || exit 2
    ln -s "$PWD/registry/MATHS/1.9.0" "$release" || exit 2
    reject 'vendor' check "$operand"
    rm "$release" || exit 2
    reject 'vendor' check "$operand"
    mv saved "$release" || exit 2
done
rm -r arnie.vendor || exit 2
"$compiler" vendor . && cmp "$release/lib.arn" registry/MATHS/1.9.0/lib.arn || exit 2
