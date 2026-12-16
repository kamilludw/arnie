#!/bin/sh
set -u
a=${1:?compiler required}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
python3 - "$a" <<'PY'
import json
from pathlib import Path
import subprocess
import sys

defs = """WHAT THE HELL ARE YOU Trouble
    Empty

LEARN IT WELL fetch(n: int) (int, int, Trouble?)
    TAKE IT BACK n, n, NO CHANCE

"""
main = "IT'S SHOWTIME\n"
one = "    STAY HERE _, left, first = fetch(1)\n"
two = "    STAY HERE right, _, second = fetch(2)\n"
test = "    WHAT IF THIS IS A DREAM first == NO CHANCE\n"
show = "    TALK TO THE HAND left\n"
loop = "    REPEAT\n"
stop = "        ABORT MISSION\n"
cases = [
    (main + one + two + test + "        TALK TO THE HAND right\n", "E010", "right", "second", "fetch(2)"),
    (main + one + two + show, "E010", "left", "first", "fetch(1)"),
    (main + one + test.replace("==", "!=") + "    " + show, "E010", "left", "first", "fetch(1)"),
    (main + one.replace("STAY HERE", "LIQUID METAL") + "    left += 1\n", "E010", "left", "first", "fetch(1)"),
    (main + one.replace("STAY HERE", "LIQUID METAL") + loop + stop, "E020", "first", "fetch(1)"),
    (main + loop + "    " + one + stop, "E020", "first", "fetch(1)"),
    (main + one.replace("first", "_"), "E020", "_", "fetch(1)"),
    (main + one + test + "    " + loop + "        " + show + "    " + stop,),
    (main + one + two + test + "    " + show + test.replace("first", "second") + "        TALK TO THE HAND right\n",),
    (main + "    STAY HERE _, _, _ = fetch(1)\n",),
    ("LEARN IT WELL forward() Trouble?\n    STAY HERE _, _, err = fetch(1)\n    TAKE IT BACK err\n\n" + main + "    STAY HERE _ = forward()\n",),
]
missing = False
for body, *expected in cases:
    source = (defs + body).replace("\n", "\r\n")
    Path("test.arn").write_bytes(source.encode())
    p = subprocess.run([sys.argv[1], "check", "test.arn", "--json"], capture_output=True)
    if not expected:
        assert p.returncode == 0, (body, p.stderr)
        continue
    def span(token):
        i = source.index(token) if token in ("first", "second") else source.rindex(token)
        return dict(line=source.count("\n", 0, i)+1, column=i-source.rfind("\n", 0, i),
                    start=i, end=i+len(token))
    code, primary, *notes = expected
    d = json.loads(p.stderr)
    assert p.returncode == 1 and d["code"] == code, (body, d)
    assert span(primary).items() <= d.items(), (primary, d)
    wanted = list(map(span, notes))
    if d["related"] != wanted:
        old = wanted[:-1]
        if primary == "_":
            old = [dict(line=4, column=15, start=source.index("fetch"), end=source.index("fetch")+5)]
        assert d["related"] == old, (wanted, d)
        missing = True
if missing:
    sys.exit(3)
PY
case $? in
    0) exit 0 ;;
    3) echo 'RED: checked-result diagnostics omit the producing call'; exit 1 ;;
    *) exit 2 ;;
esac
