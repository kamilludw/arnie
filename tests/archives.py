"""Canonical archives, independent fixtures, guard checks and corrupt inputs."""
import io
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zipfile

compiler = Path(sys.argv[1]).resolve()


def reference(kind, mode=0o755):
    buf = io.BytesIO()
    entries = [("a", b"\x00ab"), ("b", b"")]
    if kind == "Tar":
        with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as t:
            for name, data in entries:
                item = tarfile.TarInfo(name)
                item.mode, item.size = mode, len(data)
                t.addfile(item, io.BytesIO(data))
    else:
        with zipfile.ZipFile(buf, "w") as z:
            for name, data in entries:
                item = zipfile.ZipInfo(name)
                item.create_system = 3
                item.external_attr = (0o100000 | mode) << 16
                z.writestr(item, data)
    return buf.getvalue()


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    path = d / "main.arn"
    for body, code in [
        ("STAY HERE _, _ = ioTar([], [], [], 1)", "E021"),
        ("STAY HERE _, _ = ioZip([], [1], [], 1, 0)", "E010"),
        ("STAY HERE _, _, _, _ = ioUntar(1, 2, 3)", "E010"),
        ('STAY HERE N, _, _, E = ioUnzip(bytes.encode(""), 1, 1)\n    TALK TO THE HAND list.length(N)', "E010"),
        ('STAY HERE D, _ = ioTar([], [], [], 0, 0)', "E020"),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + body + "\n")
        p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
        assert p.returncode == 1 and code in p.stderr, p
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _ = ioTar([], [], [], 0, 0)
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
    assert p.returncode == 1 and "E018" in p.stderr, p
    for kind in ["Tar", "Zip"]:
        read = "ioUn" + kind.lower()
        source = f"""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE EMPTY, OK = io{kind}([], [], [], 0, 0)
    WHAT IF THIS IS A DREAM OK == NO CHANCE
        STAY HERE _, _, _, DONE = {read}(EMPTY, 0, 0)
        WHAT IF THIS IS A DREAM DONE == NO CHANCE
            TALK TO THE HAND AFFIRMATIVE
    STAY HERE RAW, ERR = ioRead("in")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE N, D, M, E = {read}(RAW, MARK(2), MARK(3))
        WHAT IF THIS IS A DREAM E == NO CHANCE
            TALK TO THE HAND list.length(N)
            TALK TO THE HAND N[1]
            TALK TO THE HAND M[0]
            STAY HERE OUT, FAIL = io{kind}(N, D, M, 2, 3)
            WHAT IF THIS IS A DREAM FAIL == NO CHANCE
                TALK TO THE HAND ioWrite("out", OUT) == NO CHANCE
        I GUESS NOT
            TALK TO THE HAND E == IoError.Encoding
"""
        for i, args in enumerate(['["../x"], [RAW], [420], 1, 20000', '["x"], [RAW], [512], 1, 20000',
                                  '["x"], [], [], 1, 0', '[], [], [], -1, 0', '["x"], [RAW], [0], 0, 20000',
                                  '["x"], [RAW], [0], 1, 1']):
            source += f"""        STAY HERE _, F{i} = io{kind}({args})
        WHAT IF THIS IS A DREAM F{i} != NO CHANCE
            TALK TO THE HAND F{i} == IoError.Argument
"""
        for i, args in enumerate(["1, 3", "2, 2", "2, -1"]):
            source += f"""        STAY HERE _, _, _, R{i} = {read}(RAW, {args})
        WHAT IF THIS IS A DREAM R{i} != NO CHANCE
            TALK TO THE HAND R{i} == IoError.Argument
"""
        path.write_text(source)
        def invoke(*args):
            return subprocess.check_output([compiler, *args], text=True, timeout=15)
        assert invoke("fmt", path, "--stdout") == source
        c = d / "test.c"
        c.write_text(invoke("emit-c", path))
        exe = d / "test"
        subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", c, "-lz", "-o", exe], check=True)
        raw = reference(kind)
        payload = 512 if kind == "Tar" else 31
        for data in [raw, raw[:payload+2], raw[:1200] if kind == "Tar" else raw[:-1],
                     raw + b"x", reference(kind, 0o4755),
                     raw[:payload+1] + b"Z" + raw[payload+2:]]:
            # USTAR has no payload checksum. Corrupt the header instead.
            if kind == "Tar" and len(data) == len(raw) and data[payload+1] == 90:
                data = b"x" + raw[1:]
            (d / "in").write_bytes(data)
            p = subprocess.run([exe], cwd=d, capture_output=True, text=True, timeout=10)
            assert not p.returncode and "live=0 live_bytes=0" in p.stderr, p
            yes = "AFFIRMATIVE\n"
            expected = yes + "2\n3\n"
            if data == raw:
                assert p.stdout == expected + "2\nb\n493\n" + yes * 10, p
                assert (d / "out").read_bytes() == (raw[:2560] if kind == "Tar" else raw)
            else:
                assert p.stdout.startswith(expected + yes * 7), p

example = Path("examples/archives/bundle.arn")
assert invoke("fmt", example, "--check") == ""
assert invoke("run", example) == Path("tests/output/bundle.txt").read_text()
