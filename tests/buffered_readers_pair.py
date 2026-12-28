"""Compare native release readers on the same files and verify decoded values."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: buffered_readers_pair.py BASELINE CANDIDATE")


def measure(kind, wire, read, check, count):
    data.write_bytes(wire)
    source.write_text(f"""IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("{data}")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        LIQUID METAL I = 0
        REPEAT I < {count}
            STAY HERE {read}
            WHAT IF THIS IS A DREAM ERR != NO CHANCE
                ABORT MISSION
            WHAT IF THIS IS A DREAM {check}
                I += 1
            I GUESS NOT
                ABORT MISSION
        STAY HERE N, BAD = ioOffset(R)
        WHAT IF THIS IS A DREAM BAD == NO CHANCE
            TALK TO THE HAND I
            TALK TO THE HAND N
        TALK TO THE HAND ioClose(R) == NO CHANCE
""")
    expected = f"{count}\n{len(wire)}\nAFFIRMATIVE\n".encode()
    binaries = [source.with_suffix(f".{i}") for i in range(2)]
    for compiler, binary in zip(sys.argv[1:], binaries):
        run([compiler, "build", source, "-o", binary, "--release"], b"")
    samples = [[], []]
    for pair in range(10):
        for i in (pair % 2, 1 - pair % 2):
            elapsed = run([binaries[i]], expected)
            if pair:
                samples[i].append(elapsed)
    before, after = map(stats, samples)
    print(kind, len(wire), before, after, "warning", slow(before, after), flush=True)


with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "main.arn"
    data = Path(directory) / "input"
    count = 2048
    text = 'a' * 1024
    measure("line", (text + "\r\n").encode() * count,
            "V, FOUND, ERR = ioReadLine(R, 1024)",
            f'FOUND && V == bytes.encode("{text}")', count)
    measure("csv", ('"' + text + '""b",c\r\n').encode() * count,
            "V, ERR = ioCsvRead(R)", f'V == ["{text}\\"b", "c"]', count)
    measure("json", ('"' + text + '\\u96ea"').encode() * count,
            "V, FOUND, ERR = ioJsonRead(R, 2048)",
            f'FOUND && V == ["s:{text}雪"]', count)
    xml = b"<r>" + (f'<x k="{text}&amp;"/>').encode() * count + b"</r>"
    measure("xml", xml, "V, ERR = ioXmlRead(R)",
            f'(I == 0 && V == ["start", "r"]) || (I == {2*count+1} && V == ["end", "r"]) || '
            f'(I > 0 && I < {2*count+1} && ((I % 2 == 1 && V == ["start", "x", "k", "{text}&"]) || '
            '(I % 2 == 0 && V == ["end", "x"])))', 2*count+2)
