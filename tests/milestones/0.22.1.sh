#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
for dir in first "second build"; do
    p=$d/$dir
    mkdir "$p" && cp -R examples/maths examples/modules.arn "$p/" || exit 2
    "$a" emit-c "$p/modules.arn" > "$p/generated.c" || exit 2
    status=0
    "$a" build "$p/modules.arn" -o "$p/app" --manifest > "$p/report" 2>"$p/log" || status=$?
    if [ "$status" = 2 ] && grep -q '^usage: arnie ' "$p/log"; then
        echo 'RED: build rejects --manifest for a valid module graph'
        exit 1
    fi
    [ "$status" = 0 ] && [ ! -s "$p/log" ] || exit 2
    "$p/app" > "$p/out" && grep -qx 42 "$p/out" || exit 2
    "$a" build "$p/modules.arn" -o "$p/app" --verify-manifest "$p/report" || exit 2
    (cd "$p" && printf "IT'S SHOWTIME\n    TALK TO THE HAND missing\n" > bad.arn &&
        { "$a" build bad.arn --manifest > bad.out 2>diagnostic; [ "$?" = 1 ]; } &&
        [ ! -s bad.out ] && grep -q E007 diagnostic) || exit 2
done
for name in generated.c out diagnostic; do
    cmp "$d/first/$name" "$p/$name" || exit 2
done
python3 - "$d" <<'PY' || exit 2
import hashlib, json, pathlib, sys
reports = []
for p in sorted(pathlib.Path(sys.argv[1]).iterdir()):
    def digest(name):
        return hashlib.sha256((p / name).read_bytes()).hexdigest()
    raw = (p / "report").read_text()
    assert sys.argv[1] not in raw
    r = json.loads(raw)
    assert r["target"] and r["toolchain"]["cc"] and r["toolchain"]["arnie"]
    assert r["inputs"] == {f: digest(f) for f in ("modules.arn", "maths/add.arn", "maths/double.arn")}
    assert r["artifacts"].pop("executable") == digest("app")
    assert r["artifacts"]["c"] == digest("generated.c")
    reports.append(r)
assert reports[0] == reports[1]
r = json.loads(raw)
r["inputs"]["maths/add.arn"] = "0" * 64
(p / "stale").write_text(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n")
PY
status=0
"$a" build "$p/modules.arn" -o "$p/app" --verify-manifest "$p/stale" 2>"$p/error" || status=$?
[ "$status" = 1 ] && grep -qx 'manifest mismatch: inputs' "$p/error" || exit 2
