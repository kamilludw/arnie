#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
python3 - <<'PY' || exit 2
from pathlib import Path
from random import Random

rng = Random(31)
lines = ["IT'S SHOWTIME", "    LIQUID METAL A: {int} = {}", "    LIQUID METAL B = {3, 7, 3}"]
expected = []
def show(expr, items):
    lines.extend([f"    TALK TO THE HAND set.length({expr})", f"    REPEAT I, X in {expr}",
                  '        TALK TO THE HAND "{I} {X}"'])
    expected.append(str(len(items)))
    expected.extend(f"{i} {x}" for i, x in enumerate(items))

a, b = {}, dict.fromkeys([3, 7])
show("A", a)
for i in range(128):
    name, op, x = rng.choice("AB"), rng.choice(["add", "delete"]), rng.randrange(-8, 9)
    if i < 4:
        name, op, x = "B", ("delete", "add", "add", "delete")[i], (3, 3, 7, 1)[i]
    items = a if name == "A" else b
    lines.append(f"    STAY HERE OLD_{i} = {name}")
    lines.append(f"    {name} = set.{op}({name}, {x})")
    show(f"OLD_{i}", items)
    if op == "add":
        items[x] = None
    else:
        items.pop(x, None)
    show(name, items)
    lines.append(f"    TALK TO THE HAND set.contains({name}, {x})")
    expected.append("AFFIRMATIVE" if x in items else "NEGATIVE")
    if i % 16 == 0:
        show("set.union(A, B)", dict.fromkeys([*a, *b]))
        show("set.intersection(A, B)", [x for x in a if x in b])
        show("set.difference(A, B)", [x for x in a if x not in b])
        show("A", a)
        show("B", b)
Path("model.arn").write_text("\n".join(lines)+"\n")
Path("expected").write_text("\n".join(expected)+"\n")
PY
"$1" emit-c model.arn >model.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q 'E017.*expected string map key type' err; then
        echo 'RED: {int} is rejected as an invalid map key declaration'
        exit 1
    fi
    exit 2
}
cc -std=c17 -DARNIE_ARC_STATS model.c -o model || exit 2
./model >out 2>err || exit 2
grep -q ' live=0 live_bytes=0 ' err || exit 2
cmp expected out || exit 2
