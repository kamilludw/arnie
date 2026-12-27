#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
python3 - <<'PY' || exit 2
from pathlib import Path
import struct
import zlib

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

header = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
pixel = zlib.compress(bytes([0, 37, 159, 201]))
assert zlib.decompress(pixel) == b"\x00\x25\x9f\xc9"
Path("rgb.png").write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                            + chunk(b"IDAT", pixel) + chunk(b"IEND", b""))
PY
cat >probe.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("rgb.png")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE IMAGE, ERR = ioPngRead(R, 128)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND bytes.length(IMAGE)
            TALK TO THE HAND bytes.at(IMAGE, 4)
            TALK TO THE HAND bytes.at(IMAGE, 5)
            TALK TO THE HAND bytes.at(IMAGE, 6)
            TALK TO THE HAND bytes.at(IMAGE, 7)
        I GUESS NOT
            TALK TO THE HAND ERR == IoError.Encoding
        TALK TO THE HAND ioClose(R) == NO CHANCE
ARN
"$1" run probe.arn >out 2>err || exit 2
[ ! -s err ] || exit 2
if printf '%s\n' AFFIRMATIVE AFFIRMATIVE | cmp -s - out; then
    echo 'RED: ioPngRead returns Encoding for a valid RGB8 pixel'
    exit 1
fi
printf '%s\n' 8 37 159 201 255 AFFIRMATIVE | cmp - out || exit 2
