#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
printf "IT'S SHOWTIME\n    TALK TO THE HAND 9223372036854775807\n" >"$tmp/max.arn" || exit 2
"$1" run "$tmp/max.arn" >"$tmp/out" || exit 2
printf '9223372036854775807\n' | cmp - "$tmp/out" || exit 2
status=0
"$1" conformance --frozen "$1" >"$tmp/out" 2>"$tmp/err" || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie ' "$tmp/err" && [ ! -s "$tmp/out" ]; then
    echo 'RED: compiler rejects conformance against fixed expectations'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$tmp/err" ] || { cat "$tmp/err" >&2; exit 2; }
cat >"$tmp/double" <<'EOF' || exit 2
#!/bin/sh
case "$1:$2" in
    check:syntax.arn) echo '{"version":2,"errors":[]}'; exit 0 ;;
    check:type.arn) echo '{"version":2,"code":"E010","start":37,"end":44}' >&2; exit 1 ;;
    run:max.arn) echo -1; exit 0 ;;
    run:zero.arn) echo wrong >&2; exit 0 ;;
    fmt:format.arn) echo changed; exit 0 ;;
esac
exec "$REAL" "$@"
EOF
chmod +x "$tmp/double" || exit 2
status=0
REAL="$1" "$1" conformance --frozen "$tmp/double" >"$tmp/diff" 2>"$tmp/err" || status=$?
[ "$status" = 1 ] && [ ! -s "$tmp/err" ] || exit 2
python3 - "$tmp" <<'PY' || exit 2
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
report = {"suite": 1, "cases": 10, "divergences": []}
assert json.loads((root / "out").read_bytes()) == report
report["divergences"] = [
    {"case": "syntax", "phase": "check", "differences": {
        "status": [1, 0], "diagnostic": [["E003", 36, 36], None]}},
    {"case": "type", "phase": "check", "differences": {
        "diagnostic": [["E010", 37, 45], ["E010", 37, 44]]}},
    {"case": "max", "phase": "run", "differences": {"stdout": ["9223372036854775807\n", "-1\n"]}},
    {"case": "zero", "phase": "run", "differences": {
        "status": [1, 0], "stderr": ["line 2: division by zero\n", "wrong\n"]}},
    {"case": "format", "phase": "fmt", "differences": {
        "stdout": ["IT'S SHOWTIME\n    TALK TO THE HAND 2 + 3 * 4\n", "changed\n"]}},
]
actual = json.loads((root / "diff").read_bytes())
assert actual == report, actual
PY
printf '#!/bin/sh\nexit 2\n' >"$tmp/broken" || exit 2
chmod +x "$tmp/broken" || exit 2
for bad in missing broken; do
    status=0
    "$1" conformance --frozen "$tmp/$bad" >"$tmp/out" 2>"$tmp/err" || status=$?
    [ "$status" = 2 ] && [ ! -s "$tmp/out" ] && [ -s "$tmp/err" ] || exit 2
done
