"""Exercise native PNG I/O against independent RGBA8 fixtures and a filter-zero reader."""
from pathlib import Path
import random
import statistics
import struct
import subprocess
import sys
import tempfile
import time
import zlib


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


signature = b"\x89PNG\r\n\x1a\n"
end = chunk(b"IEND", b"")


def header(w=1, h=1, depth=8, color=6, interlace=0):
    return signature + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, color, 0, 0, interlace))


def idat(data):
    return chunk(b"IDAT", data)


def pixel_rows(w, pixels):
    return b"".join(b"\0" + pixels[i:i+4*w] for i in range(0, len(pixels), 4*w))


def validate(data, w, h, pixels):
    assert data.startswith(header(w, h)) and data.endswith(end)
    pos = 33
    stream = zlib.decompressobj()
    raw = bytearray()
    while pos < len(data)-12:
        n, = struct.unpack_from(">I", data, pos)
        part = data[pos+8:pos+8+n]
        assert data[pos:pos+12+n] == idat(part)
        raw.extend(stream.decompress(part))
        pos += 12+n
    assert pos == len(data)-12 and stream.eof and not stream.unused_data
    assert raw == pixel_rows(w, pixels)


def invoke(*args, error=None):
    result = subprocess.run([sys.argv[1], *args], capture_output=True, text=True, timeout=30)
    if error:
        assert result.returncode == 1 and error in result.stderr, result
    else:
        assert result.returncode == 0 and not result.stderr, result
    return result.stdout


source = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE W, START = ioWriter("out")
        WHAT IF THIS IS A DREAM START == NO CHANCE
            STAY HERE IM, ERR = ioPngRead(MARK(R), MARK(90000000))
            WHAT IF THIS IS A DREAM ERR != NO CHANCE
                TALK TO THE HAND ERR == IoError.Encoding
            I GUESS NOT
                STAY HERE E = ioPngWrite(MARK(W), IM, MARK(80000000))
                TALK TO THE HAND E == NO CHANCE
            TALK TO THE HAND ioClose(R) == NO CHANCE
            TALK TO THE HAND ioClose(W) == NO CHANCE
"""


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "main.arn"
    exe = root / "test"
    path.write_text(source)
    canonical = invoke("fmt", path, "--stdout")
    path.write_text(canonical)
    assert canonical == invoke("fmt", path, "--stdout")
    c = invoke("emit-c", path)
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-lz", "-o", exe],
                   input=c, text=True, check=True)

    def run(data, valid):
        (root / "in").write_bytes(data)
        p = subprocess.run([exe], cwd=root, text=True, capture_output=True, timeout=20)
        order = ["1", "90000000"] + (["2", "80000000"] if valid else [])
        assert p.returncode == 0 and not p.stderr and p.stdout.split() == order + ["AFFIRMATIVE"]*3, p
        return (root / "out").read_bytes()

    raw = b"\0RGB\0"
    packed = zlib.compress(raw)
    body = idat(packed)
    image = header() + body + end
    encoded = run(image, True)
    validate(encoded, 1, 1, raw[1:])
    # The second pixel on row two predicts upper-left, left, up and up.
    top = bytes([100]*4 + [60, 101, 200, 90])
    delta = bytes([40, 100, 1, 251, 1, 2, 3, 4])
    paeth = header(2, 2)+idat(zlib.compress(b"\0"+top+b"\4"+delta))+end
    validate(run(paeth, True), 2, 2, top+bytes([140, 200, 101, 95, 101, 202, 203, 94]))
    # Two same-color pixels per row. Residuals cover all five PNG filters.
    rows = b"\0abcdabcd\1efgh" + bytes(4) + b"\2" + bytes([1])*8
    rows += b"\3" + bytes([51, 52, 52, 53]) + bytes(4) + b"\4" + bytes(8)
    compressed = zlib.compress(rows)
    split = b"".join(idat(bytes([b])) for b in compressed)
    validate(run(header(2, 5) + split + end, True), 2, 5, b"abcd"*2 + b"efgh"*2 + b"fghi"*6)
    pixels = random.Random(7).randbytes(4*200*200)
    validate(run(header(200, 200)+idat(zlib.compress(pixel_rows(200, pixels)))+end, True),
             200, 200, pixels)
    bad = [image[:n] for n in [0, 7, 19, 33, 43, len(image)-1]]
    bad += [image+b"x", header()+end, signature+body+header()[8:]+end,
            header()+header()[8:]+body+end, header()+chunk(b"tEXt", b"x\0y")+body+end,
            header()+b"\x7f\xff\xff\xffIDAT", header()+body+chunk(b"IEND", b"x")]
    for i in [29, 44, len(image)-13, len(image)-1]:
        bad.append(image[:i] + bytes([image[i]^1]) + image[i+1:])
    for head in [header(0), header(4097), header(1, 0xffffffff), header(depth=16),
                 header(color=2), header(interlace=1)]:
        bad.append(head+body+end)
    for data in [packed[:-1], packed+b"x", packed+packed, packed[:-1]+bytes([packed[-1]^1]),
                 zlib.compress(raw[:-1]), zlib.compress(raw+bytes(1000000)), zlib.compress(b"\5RGB\0")]:
        bad.append(header()+idat(data)+end)
    for data in bad:
        assert not run(data, False)

    for statement, code in [
        ('STAY HERE _, _ = ioPngRead("bad", 1)', "E010"),
        ('STAY HERE _ = ioPngWrite(1, "bad", 1)', "E010"),
        ('STAY HERE _, _ = ioPngRead(1, )', "E004"),
        ('STAY HERE _, _ = ioPngRead(1, 1, )', "E021"),
        ('STAY HERE IM, _ = ioPngRead(1, 1)', "E020"),
        ('STAY HERE IM, ERR = ioPngRead(1, 1)\n    TALK TO THE HAND bytes.length(IM)', "E010"),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _ = ioPngRead(0, 0)
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    invoke("check", path, error="E018")
    (root / "in").write_bytes(image)
    path.write_text(f"""IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE W, START = ioWriter("out")
        WHAT IF THIS IS A DREAM START == NO CHANCE
            STAY HERE _, WRONG = ioPngRead(W, 100)
            WHAT IF THIS IS A DREAM WRONG != NO CHANCE
                TALK TO THE HAND WRONG == IoError.Argument
            STAY HERE _, SHORT = ioPngRead(R, {len(image)-1})
            WHAT IF THIS IS A DREAM SHORT != NO CHANCE
                TALK TO THE HAND SHORT == IoError.Argument
            STAY HERE BAD = ioPngWrite(W, bytes.encode("bad"), 100)
            WHAT IF THIS IS A DREAM BAD != NO CHANCE
                TALK TO THE HAND BAD == IoError.Argument
            TALK TO THE HAND ioClose(R) == NO CHANCE
            STAY HERE _, CLOSED = ioPngRead(R, 100)
            WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
                TALK TO THE HAND CLOSED == IoError.Argument
            STAY HERE A, AGAIN = ioReader("in")
            WHAT IF THIS IS A DREAM AGAIN == NO CHANCE
                STAY HERE IM, ERR = ioPngRead(A, {len(image)})
                WHAT IF THIS IS A DREAM ERR == NO CHANCE
                    STAY HERE B, BEGIN = ioWriter("exact")
                    WHAT IF THIS IS A DREAM BEGIN == NO CHANCE
                        TALK TO THE HAND ioPngWrite(B, IM, {len(encoded)}) == NO CHANCE
                        TALK TO THE HAND ioClose(B) == NO CHANCE
                    STAY HERE SMALL = ioPngWrite(W, IM, 10)
                    WHAT IF THIS IS A DREAM SMALL != NO CHANCE
                        TALK TO THE HAND SMALL == IoError.Argument
                TALK TO THE HAND ioClose(A) == NO CHANCE
            TALK TO THE HAND ioClose(W) == NO CHANCE
""")
    invoke("build", path, "-o", root / "budget")
    assert subprocess.check_output([root / "budget"], cwd=root).split() == [b"AFFIRMATIVE"]*10
    assert (root / "exact").read_bytes() == encoded
    assert (root / "out").stat().st_size <= 10

    if "--measure" in sys.argv:
        path.write_text("""IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE IM, ERR = ioPngRead(R, 90000000)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND bytes.length(IM)
            TALK TO THE HAND bytes.at(IM, bytes.length(IM) - 4)
        TALK TO THE HAND ioClose(R) == NO CHANCE
""")
        decoder = root / "decode"
        invoke("build", path, "-o", decoder)
        for side in [256, 1024, 4096]:
            pixels = b"RGB\0" * side**2
            data = header(side, side) + idat(zlib.compress(pixel_rows(side, pixels))) + end
            validate(run(data, True), side, side, pixels)
            times = []
            for _ in range(5):
                start = time.monotonic()
                output = subprocess.check_output([decoder], cwd=root)
                times.append(time.monotonic()-start)
                assert output == f"{4+len(pixels)}\n82\nAFFIRMATIVE\n".encode()
            elapsed = statistics.median(times)
            p = subprocess.run(["/usr/bin/time", "-l", decoder], cwd=root, capture_output=True,
                               check=True, text=True)
            rss = next(line.split()[0] for line in p.stderr.splitlines() if "maximum resident" in line)
            print(side**2, "pixels", elapsed, "s", side**2/elapsed/1e6, "MP/s", rss, "peak bytes")
