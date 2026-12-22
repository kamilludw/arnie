#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("pixel.png")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE IM, ERR = ioPngRead(R, 100)
        STAY HERE DONE = ioClose(R)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND bytes.at(IM, 4)
        TALK TO THE HAND DONE == NO CHANCE
ARN
python3 - <<'PY' || exit 2
import struct, zlib
def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
with open("pixel.png", "wb") as f:
    f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0RGB\0")) + chunk(b"IEND", b""))
PY
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:4:29: E004: expected SCREAMING_SNAKE_CASE, try IO_PNG_READ' err; then
    echo 'RED: ioPngRead is missing for a transparent RGBA pixel'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '82\nAFFIRMATIVE\n' | cmp - out || exit 2
