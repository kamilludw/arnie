#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/a.arn" <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL x = string.concat("a", "b")
    x = x
    STAY HERE _ = x
    STAY HERE _ = !(2 < 3)
    TALK TO THE HAND x
    LIQUID METAL n = 9223372036854775807
    n += 0
    STAY HERE _ = n + 1
    TALK TO THE HAND 0
ARN
"$1" fmt "$d/a.arn" --check || exit 2
"$1" ir "$d/a.arn" >"$d/raw" || exit 2
"$1" run "$d/a.arn" >"$d/out" 2>"$d/err"
[ "$?" = 1 ] && [ "$(cat "$d/out")" = ab ] && grep -qx 'line 9: integer overflow' "$d/err" || exit 2
"$1" ir-opt "$d/a.arn" >"$d/opt" 2>"$d/err"
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' "$d/err"; then
    echo 'RED: no optimized IR for discarded comparisons and checked overflow'
    exit 1
fi
[ "$rc" = 0 ] && [ ! -s "$d/err" ] || exit 2
python3 - "$d" <<'PY' || exit 2
from pathlib import Path
import sys

# Independent stack executor for this single block and one heap object.
def execute(mode, value):
    rows = (Path(sys.argv[1]) / mode).read_text().splitlines()
    assert rows[:2] == ["function entry () -> void", "block 0"]
    stack, slots, output = [], {}, []
    retains = releases = 0
    for row in rows[2:]:
        op, arg, *types = row.split()
        if op == "const":
            stack.append(value if arg == "9223372036854775807" else
                         int(arg) if types == ["int"] else arg.strip('"'))
        elif op == "call" and arg == "string.concat":
            b = stack.pop()
            stack.append(stack.pop() + b)
        elif op in ("bind", "store"):
            slots[arg] = stack.pop()
        elif op in ("load", "retain"):
            retains += op == "retain"
            stack.append(slots[arg])
        elif op in ("release-old", "release", "end"):
            releases += op != "end"
            del slots[arg]
        elif op in ("print", "discard"):
            x = stack.pop()
            releases += arg == "string"
            if op == "print":
                output.append(x)
        elif op == "binary" and arg in ("+", "<"):
            b, a = stack.pop(), stack.pop()
            if arg == "+" and a + b >= 2**63:
                output.append("overflow")
                break
            stack.append(a + b if arg == "+" else a < b)
        elif op == "unary" and arg == "!":
            stack.append(not stack.pop())
        elif op == "return":
            assert not slots and not stack
        else:
            raise AssertionError(row)
    return output, retains, releases, len(rows) - 2

for mode, refs, size in [("raw", 3, 31), ("opt", 1, 21)]:
    assert execute(mode, 2**63-1) == (["ab", "overflow"], refs, refs, size)
    assert execute(mode, 2**63-2) == (["ab", 0], refs, refs+1, size)
PY
