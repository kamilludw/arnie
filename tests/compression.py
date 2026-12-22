"""Native streaming compatibility, progress, completion and memory bounds."""
import gzip
import json
from pathlib import Path
import quopri
import random
import re
import statistics
import subprocess
import time
import sys
import tempfile
import zlib


compiler = Path(sys.argv[1]).resolve()


def invoke(*args, error=None):
    p = subprocess.run([compiler, *args], capture_output=True, text=True, timeout=20)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert not p.returncode and not p.stderr, p
    return p.stdout


source = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE W, START = ioWriter("out")
        WHAT IF THIS IS A DREAM START == NO CHANCE
            TALK TO THE HAND CODEC(W, R, 1, 1) != NO CHANCE
            TALK TO THE HAND CODEC(R, W, -1, 1) != NO CHANCE
            TALK TO THE HAND CODEC(R, W, 1, -1) != NO CHANCE
            STAY HERE ERR = CODEC(MARK(R), MARK(W), MARK(INPUT), MARK(OUTPUT))
            WHAT IF THIS IS A DREAM ERR == NO CHANCE
                TALK TO THE HAND "ok"
            I GUESS NOT
                TALK TO THE HAND ERR == IoError.Encoding
                TALK TO THE HAND ERR == IoError.Argument
            STAY HERE N, BAD = ioOffset(R)
            WHAT IF THIS IS A DREAM BAD == NO CHANCE
                TALK TO THE HAND N
            STAY HERE M, ISSUE = ioOffset(W)
            WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                TALK TO THE HAND M
            TALK TO THE HAND ioClose(W) == NO CHANCE
            TALK TO THE HAND CODEC(R, W, 1, 1) != NO CHANCE
        TALK TO THE HAND ioClose(R) == NO CHANCE
"""
yes = "AFFIRMATIVE"
no = "NEGATIVE"
cap = 67108864


def build(codec, limit=cap, output=cap, sanitize=False):
    path.write_text(source.replace("CODEC", codec).replace("INPUT", str(limit))
                     .replace("OUTPUT", str(output)))
    canonical = invoke("fmt", path, "--stdout")
    path.write_text(canonical)
    assert invoke("fmt", path, "--stdout") == canonical
    if sanitize:
        c = invoke("emit-c", path)
        subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS",
                        "-x", "c", "-", "-lz", "-o", exe], input=c, text=True, check=True)
    elif "--manifest" in sys.argv:
        report = json.loads(invoke("build", path, "-o", exe, "--manifest"))
        assert ("-lz" in report["toolchain"]["flags"]) == (not codec.startswith("ioQuoted"))
    else:
        invoke("build", path, "-o", exe)


def run(data, status="ok", limit=cap, output=cap, sanitized=False, measure=False, consumed=None):
    (root / "in").write_bytes(data)
    cmd = ["/usr/bin/time", "-l", exe] if measure else [exe]
    p = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=15)
    result = (root / "out").read_bytes()
    lines = [yes]*3 + ["1", "2", str(limit), str(output)]
    lines += {"ok": ["ok"], "encoding": [yes, no], "limit": [no, yes]}[status]
    lines += [str(min(limit, len(data)) if consumed is None else consumed), str(len(result)), yes, yes, yes]
    assert not p.returncode and p.stdout.splitlines() == lines, p
    assert len(result) <= output
    if measure:
        rss = int(re.search(r"(\d+)\s+maximum resident set size", p.stderr)[1])
        return result, rss
    if sanitized:
        assert "live=0 live_bytes=0" in p.stderr and "runtime error" not in p.stderr, p
    else:
        assert not p.stderr, p
    return result


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "main.arn"
    exe = root / "program"
    for call, error in [('ioZlib(1, 2, "bad", 4)', "E010"),
                        ('ioUnzlib(1, 2, 3, "bad")', "E010"),
                        ('ioUnzlib(1, 2, 3)', "E021"),
                        ('ioZlib(1, 2, 3, )', "E004: expected identifier"),
                        ('ioGzip("bad", 2, 3, 4)', "E010"),
                        ('ioInflate(1, 2, 3)', "E021"),
                        ('ioGunzip(1, 2, 3, )', "E004: expected identifier")]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _ = " + call + "\n")
        invoke("emit-c", path, error=error)
    pure = """LEARN IT WELL PURE() IoError?
    TAKE IT BACK ioDeflate(1, 2, 3, 4)

IT'S SHOWTIME
    TALK TO THE HAND PURE() == NO CHANCE
"""
    for codec in ("ioDeflate", "ioZlib", "ioUnzlib"):
        path.write_text(pure.replace("ioDeflate", codec))
        invoke("check", path, error="E018")
    for codec in ("ioQuotedEncode", "ioQuotedDecode"):
        for args, error in [('1, 2, "bad", 4', "E010"), ('1, 2, 3', "E021"),
                            ('1, 2, 3, ', "E004: expected identifier")]:
            path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {codec}({args})\n")
            invoke("emit-c", path, error=error)
        path.write_text(pure.replace("ioDeflate", codec))
        invoke("check", path, error="E018")
        build(codec, limit=1, output=1)
        assert run(b"x", limit=1, output=1) == b"x"
        run(b"xy", "limit", limit=1, output=1)
        build(codec, output=0)
        assert run(b"", output=0) == b""
        run(b"x", "limit", output=0)

    build("ioQuotedEncode", sanitize=True)
    assert run(b"= \t\r\n\xff", sanitized=True) == b"=3D=20=09=0D=0A=FF"
    assert run(b"x"*75 + b"=", sanitized=True) == b"x"*75 + b"=\r\n=3D"
    raw = bytes(range(256))*512
    wire = run(raw, sanitized=True)
    assert max(map(len, wire.split(b"\r\n"))) == 76
    assert quopri.decodestring(wire) == raw

    build("ioQuotedDecode", sanitize=True)
    assert run(wire, sanitized=True) == raw
    assert run(b"a \t=ff \t\r\nb=20 ", sanitized=True) == b"a \t\xff\r\nb "
    assert run(b"x"*76 + b"\r\n", sanitized=True) == b"x"*76 + b"\r\n"
    # Shift every position across a 32 KiB boundary. The reader also pulls
    # each byte separately, including both bytes of a hard CRLF.
    for token, expected in [(b"=Ff", b"\xff"), (b"=\r\n", b""), (b"\r\n", b"\r\n")]:
        for split in range(len(token)+1):
            prefix = b"ab\r\n"*8191 + b"x"*(4-split)
            assert run(prefix + token + b"Z", sanitized=True) == prefix + expected + b"Z"
    for bad in [b"=", b"=F", b"=G1", b"=1g", b"=\r", b"=\n", b"\r", b"\n",
                b"\rX", b"\0", b"\x7f", b"\xff", b"a"*77, b"a"*76+b"="]:
        run(bad, "encoding", sanitized=True)

    build("ioQuotedEncode")
    small, first = run(raw, measure=True)
    large, last = run(raw * 32, measure=True)
    assert small == wire and quopri.decodestring(large) == raw * 32
    assert last <= first + 4*1024*1024
    print("quoted encode peak RSS", first, last)
    build("ioQuotedDecode")
    decoded, first = run(small, measure=True)
    expanded, last = run(large, measure=True)
    assert decoded == raw and expanded == raw * 32
    assert last <= first + 4*1024*1024
    print("quoted decode peak RSS", first, last)

    data = random.Random(52).randbytes(131072)
    for write, read, bits in [("ioGzip", "ioGunzip", 31), ("ioDeflate", "ioInflate", -15),
                              ("ioZlib", "ioUnzlib", 15)]:
        encoder = zlib.compressobj(wbits=bits)
        ref = encoder.compress(data) + encoder.flush()
        build(write)
        for raw in [b"", data]:
            decoder = zlib.decompressobj(bits)
            assert decoder.decompress(run(raw)) == raw and decoder.eof and not decoder.unused_data
        small, before = run(data, measure=True)
        big, peak = run(data * 128, measure=True)
        assert peak <= before + 4*1024*1024, (write, before, peak)
        assert zlib.decompress(big, bits) == data * 128
        build(read)
        assert run(ref) == data
        run(ref[:-1], "encoding")
        run(ref + b"x", "encoding")
        run(b"", "encoding")
        if bits == 15:
            run(bytes([ref[0] ^ 1]) + ref[1:], "encoding", consumed=32768)
            run(ref[:-1] + bytes([ref[-1] ^ 1]), "encoding")
            run(ref + ref, "encoding", consumed=5*32768)
            dictionary = zlib.compressobj(zdict=b"prefix")
            run(dictionary.compress(b"prefix!") + dictionary.flush(), "encoding")
            run(gzip.compress(b"wrong wrapper"), "encoding")
            run(b"\x03\x00", "encoding")
        if bits == 31:
            run(ref + ref, "encoding", consumed=5*32768)
            run(ref[:-8] + bytes([ref[-8] ^ 1]) + ref[-7:], "encoding")
        assert run(small, measure=True)[0] == data
        raw, large = run(big, measure=True)
        assert raw == data * 128
        assert large <= run(small, measure=True)[1] + 4*1024*1024
        build(write, 3, 1, True)
        run(b"abc", "limit", 3, 1, True)
        build(read, len(ref), len(data), True)
        assert run(ref, "ok", len(ref), len(data), True) == data
        run(ref+b"!", "limit", len(ref), len(data), True)
        build(read, cap, 0)
        run(ref, "limit", cap, 0, consumed=32768)
        empty = zlib.compressobj(wbits=bits).flush()
        assert run(empty, "ok", cap, 0) == b""

    if "--measure" in sys.argv:
        for label, raw in [("repeated", b"a" * 2**24), ("random", data * 128)]:
            for encode, decode, bits in [("ioDeflate", "ioInflate", -15),
                                         ("ioZlib", "ioUnzlib", 15)]:
                encoder = zlib.compressobj(wbits=bits)
                packed = encoder.compress(raw) + encoder.flush()
                for codec, payload in [(encode, raw), (decode, packed)]:
                    build(codec)
                    (root / "in").write_bytes(payload)
                    samples = []
                    for _ in range(6):
                        start = time.perf_counter()
                        result = subprocess.run([exe], cwd=root, capture_output=True,
                                                text=True, check=True, timeout=15)
                        samples.append(time.perf_counter() - start)
                        assert not result.stderr and result.stdout.splitlines()[7] == "ok"
                        output = (root / "out").read_bytes()
                        assert (zlib.decompress(output, bits) if codec == encode else output) == raw
                    checked, rss = run(payload, measure=True)
                    assert checked == output
                    print(label, codec, round(16 / statistics.median(samples[1:]), 2), rss)

for name in ("gzip", "zlib", "quoted"):
    example = Path(f"examples/compression/{name}.arn")
    invoke("fmt", example, "--check")
    assert invoke("run", example) == Path(f"tests/output/{name}.txt").read_text()
