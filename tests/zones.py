"""Check named zones at discontinuities and at both ends of the pinned range."""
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
    source = """LEARN IT WELL LOCAL(S: string, Z: string) int?
    TAKE IT BACK time . parseLocal (S, Z)

LEARN IT WELL OFFSET(N: int, Z: string) int?
    TAKE IT BACK time.offsetSeconds(N, Z)

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK S

IT'S SHOWTIME
    TALK TO THE HAND LOCAL(MARK("2024-03-10T03:00:00"), MARK("America/New_York")) != NO CHANCE
    TALK TO THE HAND LOCAL(MARK("1969-12-31T23:59:59.999"), MARK(string.concat("U", "TC"))) != NO CHANCE
    TALK TO THE HAND OFFSET(-1, string.concat("Etc/", "UTC")) != NO CHANCE
"""
    expected = ["2024-03-10T03:00:00", "America/New_York", "AFFIRMATIVE",
                "1969-12-31T23:59:59.999", "UTC", "AFFIRMATIVE", "AFFIRMATIVE"]
    ny = "America/New_York"
    cases = [
        (ny, "2024-03-10T01:59:59.999", 1710053999999),
        (ny, "2024-03-10T02:59:59.999", None),
        (ny, "2024-03-10T03:00:00", 1710054000000),
        (ny, "2024-11-03T01:00:00", None),
        (ny, "2024-11-03T01:59:59.999", None),
        (ny, "2024-11-03T02:00:00", 1730617200000),
        ("Australia/Lord_Howe", "2024-10-06T02:15:00", None),
        ("Australia/Lord_Howe", "2024-04-07T01:45:00", None),
        ("Pacific/Apia", "2011-12-30T12:00:00", None),
        ("UTC", "2037-12-31T23:59:59.999", 2145916799999),
        ("GMT", "2038-01-01T00:00:00", None),
        ("UTC", "1970-01-01T00:00:00", 0),
        ("Asia/Kolkata", "1970-01-01T05:29:59.999", None),
        ("UTC", "2023-02-29T00:00:00", None),
        ("UTC", "2024-01-01T00:00:00Z", None),
        ("UTC", "2024-01-01T00:00:00+00:00", None),
        ("UTC", "", None),
        ("utc", "2024-01-01T00:00:00", None),
        (ny, 1730613599999, -14400), (ny, 1730613600000, -18000),
        ("US/Eastern", 1710054000000, -14400),
        ("Asia/Kathmandu", 1710054000000, 20700),
        ("America/Havana", 1798761600000, -14400),
        ("UTC", 0, 0), ("GMT", -1, None), ("GMT", 2145916800000, None),
        ("GMT", 9223372036854775807, None), ("", 0, None), ("UTCx", 0, None),
        (ny, 1710053999999, -18000), (ny, 1710054000000, -14400),
        (ny, "2037-12-31T23:59:59.999", None),
        ("UTC", "0000-01-01T00:00:00", None),
        ("UTC", "10000-01-01T00:00:00", None),
        ("UTC", "1969-12-31T23:59:59Z", None),
        ("UTC", "2100-02-29T00:00:00", None),
    ]
    for zone in ("UTC", "UCT", "Universal", "Zulu", "Etc/UTC", "Etc/UCT",
                 "Etc/Universal", "Etc/Zulu"):
        for ms in (-2**63, -1, 0, 2145916800000, 2**63-1):
            cases.append((zone, ms, 0))
        cases.extend([
            (zone, "0001-01-01T00:00:00", -62135596800000),
            (zone, "1969-12-31T23:59:59.999", -1),
            (zone, "2038-01-01T00:00:00", 2145916800000),
            (zone, "9999-12-31T23:59:59.999", 253402300799999),
        ])
    # These names use the very same transition sequence as UTC.
    for zone in ("Africa/Abidjan", "Atlantic/Reykjavik", "Iceland", "Etc/GMT", "GMT"):
        cases.extend([
            (zone, -1, None), (zone, 0, 0), (zone, 2145916799999, 0),
            (zone, 2145916800000, None),
            (zone, "1969-12-31T23:59:59.999", None),
            (zone, "2038-01-01T00:00:00", None),
        ])
    for zone in ("", "utc", "Etc/utc", "UTC ", r"UTC\0x", "Etc/Universalx"):
        cases.extend([(zone, 0, None), (zone, -1, None), (zone, "1970-01-01T00:00:00", None)])
    for i, (zone, date, result) in enumerate(cases):
        call = (f'LOCAL("{date}", "{zone}")' if isinstance(date, str)
                else f'time . offsetSeconds ({date}, "{zone}")')
        if result is None:
            source += f"    TALK TO THE HAND {call} == NO CHANCE\n"
            expected.append("AFFIRMATIVE")
        else:
            source += f"""    STAY HERE T{i} = {call}
    WHAT IF THIS IS A DREAM T{i} != NO CHANCE
        TALK TO THE HAND T{i}
"""
            expected.append(str(result))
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
    for call, code in [('offsetSeconds(1)', "E021"), ('parseLocal(1, "")', "E010"),
                       ('offsetSeconds(1, 0)', "E010"), ('parseLocal("", )', "E021")]:
        invoke(["check"], f"IT'S SHOWTIME\n    TALK TO THE HAND time.{call} == NO CHANCE\n", code)
    plain = invoke(["emit-c"], """IT'S SHOWTIME
    TALK TO THE HAND time.format(0) != NO CHANCE
""")
    assert "America/New_York" not in plain
