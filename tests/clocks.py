"""Check Gregorian boundaries, millisecond timers and clock effects."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(args, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *args, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    source = """DO IT LEARN IT WELL WALL() int?
    TAKE IT BACK time.wall()

DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE START = time.monotonic()
    STAY HERE NOW = WALL()
    STAY HERE END = time.monotonic()
    WHAT IF THIS IS A DREAM NOW != NO CHANCE
        TALK TO THE HAND time.format(NOW) != NO CHANCE
    WHAT IF THIS IS A DREAM START != NO CHANCE
        WHAT IF THIS IS A DREAM END != NO CHANCE
            TALK TO THE HAND time.elapsed(START, END) != NO CHANCE
    STAY HERE AGE = time . elapsed (MARK(5), MARK(9))
    WHAT IF THIS IS A DREAM AGE != NO CHANCE
        TALK TO THE HAND AGE >= 5
"""
    expected = ["AFFIRMATIVE", "AFFIRMATIVE", "5", "9", "NEGATIVE"]
    for i, (date, stamp, utc) in enumerate([
        ("0001-01-01T00:00:00Z", -62135596800000, "0001-01-01T00:00:00.000Z"),
        ("1969-12-31T23:59:59.999Z", -1, "1969-12-31T23:59:59.999Z"),
        ("1969-12-31T18:30:00-05:30", 0, "1970-01-01T00:00:00.000Z"),
        ("2000-02-29T01:00:00.123+01:00", 951782400123, "2000-02-29T00:00:00.123Z"),
        ("9999-12-31T23:59:59.999Z", 253402300799999, "9999-12-31T23:59:59.999Z"),
    ]):
        source += f"""    STAY HERE T{i} = time.parse("{date}")
    WHAT IF THIS IS A DREAM T{i} != NO CHANCE
        TALK TO THE HAND T{i}
        STAY HERE U{i} = time.format(T{i})
        WHAT IF THIS IS A DREAM U{i} != NO CHANCE
            TALK TO THE HAND U{i}
"""
        expected.extend([str(stamp), utc])
    for date in ["", "0000-01-01", "2100-02-29", "2024-04-31", "2024-00-10",
                 "2024-03-01T12:30:60Z", "2024-01-01T12:00:00+24:00",
                 "0001-01-01T00:00:00+00:01", "9999-12-31T23:59:59-00:01",
                 "1970-01-01T00:00:00Zx", "1970-01-01T00:00:00.12xZ"]:
        if len(date) == 10:
            date += "T00:00:00Z"
        source += f'    TALK TO THE HAND time.parse("{date}") == NO CHANCE\n'
        expected.append("AFFIRMATIVE")
    for call in ["format(-9223372036854775808)", "format(253402300800000)",
                 "elapsed(8, 7)", "elapsed(-9223372036854775808, 0)"]:
        source += f"    TALK TO THE HAND time.{call} == NO CHANCE\n"
        expected.append("AFFIRMATIVE")
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O1", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and p.stdout.splitlines() == expected, p
    assert "live=0 live_bytes=0 " in p.stderr, p
    for call, code in [('elapsed(1)', "E021"), ('format("")', "E010"),
                       ('wall(1)', "E021"), ('parse(0)', "E010"), ('today()', "E004")]:
        invoke(["check"], f"IT'S SHOWTIME\n    TALK TO THE HAND time.{call} == NO CHANCE\n", code)
    for clock in ["wall", "monotonic"]:
        invoke(["check"], f"""LEARN IT WELL READ() int?
    TAKE IT BACK time.{clock}()

IT'S SHOWTIME
    TALK TO THE HAND READ() == NO CHANCE
""", "E018")

    # Dots close to the line start and suffixes of other names are not clocks.
    invoke(["check"], "IT'S SHOWTIME\n    .\n", "E003")
    plain = invoke(["emit-c"], """IT'S SHOWTIME
    TALK TO THE HAND ". .. ... runtime.wall other_time . parse"
""")
    assert "static OptInt clock_ms(" not in plain, "unrelated suffix emitted clock helpers"
    spaced = invoke(["emit-c"], """IT'S SHOWTIME
    TALK TO THE HAND time   .  wall() != NO CHANCE
""")
    assert "static OptInt clock_ms(" in spaced
