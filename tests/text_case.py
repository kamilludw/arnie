"""Unicode 17 default casing, explicit guards and ARC on both native paths."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(*args, error=None):
    p = subprocess.run([sys.argv[1], args[0], path, *args[1:]], capture_output=True)
    if error:
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


program = """LEARN IT WELL DOWN(S: string) string
    TAKE IT BACK string . lower (S)

DO IT LEARN IT WELL MARK(S: string, I: int) string
    TALK TO THE HAND I
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("data")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE TEXT = string.decode(DATA)
        WHAT IF THIS IS A DREAM TEXT != NO CHANCE
            STAY HERE COPY: string = TEXT
            TALK TO THE HAND string.concat(DOWN(MARK(TEXT, 1)), string.upper(MARK(TEXT, 2)))
            TALK TO THE HAND COPY
            TALK TO THE HAND string.lower(TEXT)
            TALK TO THE HAND string.upper(TEXT)
"""


def execute(data):
    path.with_name("data").write_bytes(data)
    p = subprocess.run([exe], cwd=tmp, capture_output=True, check=True, timeout=20)
    assert b" live=0 live_bytes=0 " in p.stderr and p.stderr.count(b"\n") == 1, p.stderr
    return p.stdout


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "case.arn"
    path.write_text(program)
    invoke("check")
    pretty = invoke("fmt", "--stdout")
    path.write_bytes(pretty)
    invoke("fmt", "--check")
    assert invoke("fmt", "--stdout") == pretty
    generated = invoke("emit-c")
    assert generated == invoke("emit-c") and b"UNICODE LICENSE V3" in generated
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O1", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=generated, check=True)
    for text, lower, upper in [
        ("", "", ""),
        ("A\0zÉe\u0301🙂", "a\0zée\u0301🙂", "A\0ZÉE\u0301🙂"),
        ("Straße ﬃ ΐ", "straße ﬃ ΐ", "STRASSE FFI Ι\u0308\u0301"),
        ("Iİıi", "ii\u0307ıi", "IİII"),
        ("Σ ΑΣ ΣΣ ΣΣΣ ΟΣΑ", "σ ας σς σσς οσα", "Σ ΑΣ ΣΣ ΣΣΣ ΟΣΑ"),
        ("A'Σ\u0301B AΣ' AΣ\0B", "a'σ\u0301b aς' aς\0b", "A'Σ\u0301B AΣ' AΣ\0B"),
        # U+0345 is both Cased and Case_Ignorable. Skip it in both directions.
        ("\u0345Σ AΣ\u0345", "\u0345σ aς\u0345", "ΙΣ AΣΙ"),
    ]:
        expected = f"1\n2\n{lower}{upper}\n{text}\n{lower}\n{upper}\n".encode()
        assert execute(text.encode()) == expected, text
    assert execute(b"\xff") == b""

    # Hash the UnicodeData mappings overridden by unconditional SpecialCasing.
    # NUL after every scalar isolates context and preserves expansion boundaries.
    data = "".join(chr(i) + "\0" for i in range(0x110000) if not 0xd800 <= i <= 0xdfff).encode()
    output = execute(data)
    converted, tail = output.split(b"\n" + data + b"\n")
    # Each half has one LF, the scalar U+000A. The second LF separates results.
    first, rest, upper = tail.split(b"\n", 2)
    lower = first + b"\n" + rest
    upper = upper[:-1]
    assert converted == b"1\n2\n" + lower + upper
    assert hashlib.sha256(lower).hexdigest() == "4a07ddd00e0fb3e0fe71709bb3f73e77e691fb7e881a7e9781ef02f557dc0e6d"
    assert hashlib.sha256(upper).hexdigest() == "218f041c677d82abb013e50f7ac1672ad580f483db8cb6ac60388ef15a8c32e8"

    for name in ("lower", "upper"):
        for arg, error in [('1', b'E010: expected string'), ('bytes.encode("")', b'E010'),
                           ('string.decode(bytes.encode(""))', b'E010: check against NO CHANCE'),
                           ('', b'E021'), ('"a", "b"', b'E021'), ('"a" +', b'E004')]:
            path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = string.{name}({arg})\n")
            invoke("check", error=error)
        path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND bytes.{name}(\"a\")\n")
        invoke("check", error=b"E019")
    path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND string.length(\"a\")\n")
    assert b"UNICODE LICENSE V3" not in invoke("emit-c")
    path.write_text("""IT'S SHOWTIME
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        STAY HERE X = string.lower("A")
        TALK TO THE HAND X
    TALK TO THE HAND X
""")
    invoke("check", error=b"E007: unknown local")
