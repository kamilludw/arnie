"""Native streaming XML contracts and generated runtime checks."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(*args, error=None):
    p = subprocess.run([sys.argv[1], *args], text=True, capture_output=True, timeout=15)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "test.arn"
    for statement, code in [
        ('STAY HERE _, _ = ioXmlRead("bad")', 'E010'),
        ('STAY HERE _, _ = ioXmlIssue(1, )', 'E021'),
        ('STAY HERE ROW, _ = ioXmlRead(1)', 'E020'),
        ('STAY HERE ROW, ERR = ioXmlRead(1)\n    TALK TO THE HAND ROW[0]', 'E010'),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _ = ioXmlRead(0)
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    invoke("check", path, error="E018")
    path.write_text("""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _, BAD = ioXmlRead(MARK(0))
        WHAT IF THIS IS A DREAM BAD != NO CHANCE
            TALK TO THE HAND BAD == IoError.Argument
        REPEAT
            STAY HERE TOKENS, ERR = ioXmlRead(R)
            WHAT IF THIS IS A DREAM ERR != NO CHANCE
                TALK TO THE HAND ERR == IoError.Encoding
                STAY HERE WHY, ISSUE = ioXmlIssue(R)
                WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                    TALK TO THE HAND WHY
                ABORT MISSION
            WHAT IF THIS IS A DREAM list.length(TOKENS) == 0
                TALK TO THE HAND list.length(TOKENS)
                ABORT MISSION
            REPEAT ITEM in TOKENS
                TALK TO THE HAND ITEM
        TALK TO THE HAND ioClose(R) == NO CHANCE
""")
    canonical = invoke("fmt", path, "--stdout")
    path.write_text(canonical)
    assert invoke("fmt", path, "--stdout") == canonical
    c = invoke("emit-c", path)
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c",
                    "-", "-o", root / "prog"], input=c, text=True, check=True)

    def run(data, *values, problem=None):
        (root / "in").write_bytes(data)
        p = subprocess.run(["./prog"], cwd=root, capture_output=True, text=True, timeout=10)
        expected = ["0", "AFFIRMATIVE", *map(str, values)]
        expected += ["AFFIRMATIVE", problem] if problem else ["0"]
        assert p.returncode == 0 and p.stdout.splitlines() == expected + ["AFFIRMATIVE"], p
        assert "live=0 live_bytes=0" in p.stderr, p

    run(b""" <p:a x:y='&quot;' b="&apos;&amp;"><b/>hi&#x21;&#33;&lt;&gt;</p:a>\n""",
        "start", "p:a", "x:y", '"', "b", "'&", "start", "b", "end", "b",
        "text", "hi!!<>", "end", "p:a")
    prefix = ("start", "a")
    run(b"<a></b>", *prefix, problem="byte 5: mismatch")
    run(b"<a x='1' x='2'/>", problem="byte 9: duplicate attribute")
    run(b"<a>&external;</a>", *prefix, problem="byte 3: entity")
    run(b"<a>&#0;</a>", *prefix, problem="byte 3: entity")
    run(b"<a>ok\xff</a>", *prefix, problem="byte 5: invalid UTF-8")
    run(b"<a>", *prefix, problem="byte 3: unclosed element")
    run(b"<a/", problem="byte 3: empty tag")
    run(b"<a x='ok'/", problem="byte 10: empty tag")
    run(b"<a:b:c/>", problem="byte 4: name")
    run(b"<a>"*65, *(prefix*64), problem="byte 192: depth")
    run(b"<a>"*64+b"</a>"*64, *(prefix*64), *(("end", "a")*64))
    run(b"<a>"+b"x"*65536+b"</a>", *prefix, "text", "x"*65536, "end", "a")
    run(b"<a>"+b"x"*65537, *prefix, problem="byte 65539: size")

    run(b"", problem="byte 0: missing root")
    run(b"<a/><a/>", *prefix, "end", "a", problem="byte 4: multiple roots")
    run(b"<a>]]></a>", *prefix, problem="byte 3: character")
    run(b"<a>&#xD800;</a>", *prefix, problem="byte 3: entity")
    run(b"<a>&#1114112;</a>", *prefix, problem="byte 3: entity")
    run(b"<a>\xf0\x9f</a>", *prefix, problem="byte 3: invalid UTF-8")
    run("<a k='>\t'>😀&#x1F600;</a>".encode(), *prefix, "k", "> ", "text", "😀😀", "end", "a")
    run(b"<a b='<'/>", problem="byte 6: character")
    run(b"<a b='1'c='2'/>", problem="byte 8: attribute")
    run(b"<a b='x'/>", *prefix, "b", "x", "end", "a")
    run(b"<a " + b" "*65531 + b"/>", *prefix, "end", "a")
    run(b"<a " + b" "*65532 + b"/>", problem="byte 65536: size")
    name = "x"*255
    run(f"<{name}/>".encode(), "start", name, "end", name)
    run(f"<{name}x/>".encode(), problem="byte 256: name")
    attrs = "".join(f" x{i}='v'" for i in range(64))
    run(f"<a{attrs}/>".encode(), *prefix, *(v for i in range(64) for v in (f"x{i}", "v")), "end", "a")
    run(f"<a{attrs} z='v'/>".encode(), problem=f"byte {len(attrs)+3}: attributes")

    # A resource load would block opening this FIFO or consume its sentinel.
    import os
    os.mkfifo(root / "secret")
    fd = os.open(root / "secret", os.O_RDWR | os.O_NONBLOCK)
    try:
        os.write(fd, b"untouched")
        run(b'<!DOCTYPE a [<!ENTITY e SYSTEM "secret">]><a>&e;</a>', problem="byte 1: markup")
        assert os.read(fd, 9) == b"untouched"
    finally:
        os.close(fd)

if "--measure" in sys.argv:
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        source = root / "count.arn"
        source.write_text("""IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        LIQUID METAL TOTAL = 0
        REPEAT
            STAY HERE TOKEN, ERR = ioXmlRead(R)
            WHAT IF THIS IS A DREAM ERR != NO CHANCE
                TALK TO THE HAND "error"
                ABORT MISSION
            WHAT IF THIS IS A DREAM list.length(TOKEN) == 0
                ABORT MISSION
            TOTAL += 1
        WHAT IF THIS IS A DREAM ioClose(R) == NO CHANCE
            TALK TO THE HAND TOTAL
""")
        subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS", "-x", "c",
                        "-", "-o", root / "count"], input=invoke("emit-c", source),
                       text=True, check=True)
        for count in (1, 10000, 1000000):
            (root / "in").write_bytes(b"<root>" + b"<x/>"*count + b"</root>")
            p = subprocess.Popen(["./count"], cwd=root, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE)
            _, status, usage = os.wait4(p.pid, 0)
            p.returncode = os.waitstatus_to_exitcode(status)
            out, err = p.communicate()
            assert p.returncode == 0 and int(out) == 2*count+2, (out, err)
            assert b"live=0 live_bytes=0" in err, err
            print(count, usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024))
