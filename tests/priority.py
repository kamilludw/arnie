"""Compare a native min-heap to a stable sorted list. Measure actual assignments."""
from pathlib import Path
import random
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = """DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

LEARN IT WELL FIRST(Q: [int]) int
    STAY HERE ID = priority.peek(Q)
    WHAT IF THIS IS A DREAM ID == NO CHANCE
        TAKE IT BACK -999
    TAKE IT BACK ID

IT'S SHOWTIME
    LIQUID METAL Q = priority.push(priority.new(TRACE(2)),TRACE(9),TRACE(7))
    STAY HERE OLD = Q
    Q = priority.push(Q, 3, -1)
    Q = priority.push(Q, 4, -2)
    TALK TO THE HAND FIRST(Q)
    TALK TO THE HAND FIRST(OLD)
    TALK TO THE HAND FIRST(priority.pop(Q))
    TALK TO THE HAND FIRST(Q)
    STAY HERE BOTH = Q
    Q = priority.pop(Q)
    TALK TO THE HAND FIRST(BOTH)
    TALK TO THE HAND FIRST(Q)
    TALK TO THE HAND priority.length(priority.new(0))
    TALK TO THE HAND priority.length(priority.new(65536))
    TALK TO THE HAND priority.length(priority.new(65537))
    TALK TO THE HAND priority.length(priority.pop([]))
    TALK TO THE HAND FIRST([2, 0, 3])
    Q = priority.new(4)
    Q = priority.push(Q, 1, 7)
    Q = priority.push(Q, 2, 8)
    STAY HERE SNAPSHOT = Q
    Q = priority.push(Q, 3, 1)
    TALK TO THE HAND FIRST(SNAPSHOT)
    TALK TO THE HAND FIRST(Q)
    TALK TO THE HAND FIRST(priority.pop(SNAPSHOT))
    Q = priority.new(12)
"""
expected = [2, 9, 7, 3, 9, 9, 3, 3, 9, -1, 0, -1, -1, -999, 1, 3, 2]
rng = random.Random(902)
queue = []
low, high = -(2**63), 2**63-1
trace = [None, (high, low), (low, low), (high, high), None, None, None]
trace += [(rng.randrange(-4, 5), rng.randrange(-2, 3)) if rng.random() < .55 else None
          for _ in range(300)] + [None]*13
for item in trace:
    if item is None:
        program += "    Q = priority.pop(Q)\n"
        if queue:
            queue.pop(0)
    else:
        program += f"    Q = priority.push(Q, {item[0]}, {item[1]})\n"
        if len(queue) < 12:
            queue.append(item)
            queue.sort(key=lambda pair: pair[1])
    program += "    TALK TO THE HAND priority.length(Q)\n    TALK TO THE HAND FIRST(Q)\n"
    expected.extend([len(queue), queue[0][0] if queue else -999])

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "priority.arn"
    executable = path.with_suffix("")

    def run(source, *flags):
        path.write_text(source)
        path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
        subprocess.run([compiler, "fmt", path, "--check"], check=True)
        c = subprocess.check_output([compiler, "emit-c", path])
        subprocess.run(["cc", "-std=c17", "-O2", *flags, "-x", "c", "-", "-o", executable],
                       input=c, check=True)
        return subprocess.run([executable], capture_output=True, check=True, text=True)

    result = run(program, "-fsanitize=address,undefined", "-fno-sanitize-recover=all")
    assert result.stdout == "".join(f"{v}\n" for v in expected) and not result.stderr, result
    for call, message in [
        ('new("x")', "E010: expected int"),
        ("push([], 2.5, 3)", "E010: expected int"),
        ("push([], 1, NEGATIVE)", "E010: expected int"),
        ("push([], 1)", "E021: missing built-in argument"),
        ("length(1)", "E010: expected [int]"),
        ("pop([], 1)", "E021: expected"),
        ("peek([])", "E010: check against NO CHANCE"),
    ]:
        path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND priority.{call}\n")
        bad = subprocess.run([compiler, "check", path], capture_output=True)
        assert bad.returncode == 1 and message.encode() in bad.stderr, (call, bad)

    if "--measure" in sys.argv:
        for n in (256, 512, 1024, 2048):
            for shared in (False, True):
                retain = "        STAY HERE OLD = Q\n" if shared else ""
                check = "        TALK TO THE HAND priority.length(OLD)\n" if shared else ""
                result = run(f"""IT'S SHOWTIME
    LIQUID METAL Q = priority.new({n})
    LIQUID METAL I = 0
    REPEAT I < {n}
{retain}        Q = priority.push(Q, I, -I)
{check}        I += 1
    REPEAT I > 0
        STAY HERE ID = priority.peek(Q)
        WHAT IF THIS IS A DREAM ID != NO CHANCE
            TALK TO THE HAND ID
{retain}        Q = priority.pop(Q)
{check}        I -= 1
""", "-DARNIE_LIST_STATS", "-DARNIE_PRIORITY_STATS")
                values = list(range(n)) if shared else []
                for i in reversed(range(n)):
                    values.append(i)
                    if shared:
                        values.append(i+1)
                assert list(map(int, result.stdout.split())) == values
                print(n, "shared" if shared else "unique", result.stderr.strip())
                stats = result.stderr.splitlines()
                assert len(stats) == 2
                comparisons = int(stats[0].split("=")[1])
                copied = int(stats[1].split()[1].split("=")[1])
                assert 0 < comparisons <= 3*n*n.bit_length()
                if shared:
                    assert comparisons == unique
                    assert copied == 8*(4*n+3*n*n)
                else:
                    unique = comparisons
                    assert copied < 128*n
