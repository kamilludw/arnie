#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
export REAL="$1"
cat >"$tmp/double" <<'SH' || exit 2
#!/bin/sh
"$REAL" "$@" || exit $?
case "$1:$2" in
    run:seed-17.arn) exit 37 ;;
esac
SH
chmod +x "$tmp/double" || exit 2
"$1" conformance "$tmp/double" >"$tmp/out" 2>"$tmp/err"
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' "$tmp/err"; then
    echo 'RED: no conformance report for changed program status 37'
    exit 1
fi
[ "$rc" = 1 ] && [ ! -s "$tmp/err" ] || exit 2
python3 - "$tmp/out" <<'PY' || exit 2
import json, sys
failure, = json.load(open(sys.argv[1]))["divergences"]
assert failure["seed"] == 17 and "SHOWTIME" in failure["source"]
assert failure["phase"] == "run"
assert failure["differences"] == {"status": [0, 37]}
PY
