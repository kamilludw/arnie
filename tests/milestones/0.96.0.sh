#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
"$1" run examples/distribution/hello.arn >"$tmp/out" || exit 2
printf 'Ready to run\n' | cmp - "$tmp/out" || exit 2
status=0
"$1" provenance . >"$tmp/report" 2>"$tmp/err" || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie ' "$tmp/err" && [ ! -s "$tmp/report" ]; then
    echo 'RED: compiler rejects release provenance for a clean rebuild'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$tmp/err" ] || { cat "$tmp/err" >&2; exit 2; }
python3 - "$tmp" <<'PY' || exit 2
from hashlib import sha256
import json
from pathlib import Path
import sys

tmp = Path(sys.argv[1])
data = json.loads((tmp / "report").read_bytes())
assert data["schema"] == 1 and data["target"] == "arm64-apple-macos15.0"
assert data["version"] == Path("VERSION").read_text().strip()
assert data["toolchain"]["cc"] and "-O2" in data["toolchain"]["flags"]
paths = [Path(name) for name in ("Makefile", "VERSION", "tools/migrate_names.py")]
paths += [p for p in Path("src").rglob("*") if p.suffix in (".h", ".c", ".arn", ".py", ".awk")]
assert data["inputs"] == {str(p): sha256(p.read_bytes()).hexdigest() for p in paths}
assert set(data["artifacts"]) == {"build/arnie", "build/bootstrap", "build/driver.c", "build/scanner.c"}
assert all(len(d) == 64 and int(d, 16) for d in data["artifacts"].values())
data["artifacts"]["build/arnie"] = "0" * 64
(tmp / "wrong").write_text(json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n")
PY
"$1" provenance . --verify "$tmp/report" >"$tmp/out" 2>"$tmp/err" || exit 2
[ ! -s "$tmp/out" ] && [ ! -s "$tmp/err" ] || exit 2
status=0
"$1" provenance . --verify "$tmp/wrong" >"$tmp/out" 2>"$tmp/err" || status=$?
[ "$status" = 1 ] && [ ! -s "$tmp/out" ] && grep -qx 'provenance mismatch: artifacts' "$tmp/err" || exit 2
