#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
python3 - <<'PY' || exit 2
from pathlib import Path
for i in range(129):
    children = range(2*i+1, min(2*i+3, 129))
    directory = Path(f"M{i}" if i else ".")
    directory.mkdir(exist_ok=True)
    imports = "".join(f"I HAVE DETAILED FILES M{k}\n" for k in children)
    total = "1" + "".join(f" + M{k}.COUNT()" for k in children)
    head = ("## Count this subtree.\nTURN IT ON LEARN IT WELL COUNT() int\n    TAKE IT BACK "
            if i else "IT'S SHOWTIME\n    TALK TO THE HAND ")
    (directory / "main.arn").write_text(imports + head + total + "\n")
PY
status=0
"$1" build main.arn -o app --cache cache >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'E008: module graph exceeds 128 modules' err; then
    echo 'RED: native build rejects module 129'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] && [ ! -s out ] || exit 2
./app >out && printf '129\n' | cmp - out || exit 2
