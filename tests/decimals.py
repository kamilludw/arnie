"""Fixed-point boundary, sequencing and generated C checks."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "decimal.arn"
    for expr, code in [
        ('int.parseDecimal(1.5, 2)', 'E010'), ('int.parseDecimal("2", 1.0)', 'E010'),
        ('int.parseDecimal("2")', 'E021'), ('int.roundDecimal(1.5, 1, 0)', 'E010'),
        ('int.rescaleExact(1, 2, 3, 4)', 'E021'), ('int.roundDecimal(1, 2, 3) + 1', 'E010'),
    ]:
        invoke(["check"], "IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n", code)

    source = """DO IT LEARN IT WELL MARK(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

LEARN IT WELL CENTS(S: string) int?
    TAKE IT BACK int.parseDecimal(S, 2)

IT'S SHOWTIME
"""
    expected = ["15", "1", "0"]
    vectors = [
        ("int.roundDecimal(MARK(15), MARK(1), MARK(0))", 2),
        ('CENTS(string.concat("-000", "1.20"))', -120),
        ('CENTS("01.2000")', 120), ('CENTS("1.2")', 120), ('CENTS("-0")', 0),
        ('int.parseDecimal("9.223372036854775807", 18)', 2**63-1),
        ('int.parseDecimal("-9.223372036854775808", 18)', -2**63),
        ('int.parseDecimal("9.223372036854775808", 18)', None),
        ('CENTS("-92233720368547758.09")', None), ('CENTS("92233720368547759")', None),
        ('int.parseDecimal("1", -1)', None), ('int.parseDecimal("1", 19)', None),
        ('int.parseDecimal("1.00", 0)', 1), ('int.rescaleExact(12, 1, 3)', 1200),
        ('int.rescaleExact(1200, 3, 1)', 12), ('int.rescaleExact(-1, 18, 0)', None),
        ('int.rescaleExact(10, 0, 18)', None), ('int.roundDecimal(-10, 0, 18)', None),
        ('int.roundDecimal(-9223372036854775808, 18, 0)', -9),
        ('int.roundDecimal(9223372036854775807, 0, 0)', 2**63-1),
        ('int.roundDecimal(0, -9223372036854775808, 1)', None),
        ('int.rescaleExact(1, 0, 9223372036854775807)', None),
        ('int.roundDecimal(149, 2, 0)', 1), ('int.roundDecimal(-151, 2, 0)', -2),
        ('int.roundDecimal(500000000000000000, 18, 0)', 1),
    ]
    for bad in ["", "-", "+2", ".1", "1.", "1..0", " 1", "1 ", "1e3", "１２", "1.001"]:
        vectors.append((f'CENTS("{bad}")', None))
    for i, (expr, value) in enumerate(vectors):
        source += f"""    STAY HERE V{i} = {expr}
    WHAT IF THIS IS A DREAM V{i} != NO CHANCE
        TALK TO THE HAND V{i}
    I GUESS NOT
        TALK TO THE HAND "absent"
"""
        expected.append("absent" if value is None else str(value))
    path.write_text(source)
    fmt = [sys.argv[1], "fmt", path, "--stdout"]
    formatted = subprocess.check_output(fmt, text=True)
    c = invoke(["emit-c"], formatted)
    assert formatted == subprocess.check_output(fmt, text=True)
    assert "checked_sqrt" not in c
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=c, text=True, check=True)
    p = subprocess.run([exe], text=True, check=True, capture_output=True)
    assert not p.stderr and p.stdout.splitlines() == expected, p
    legacy = invoke(["emit-c"], "IT'S SHOWTIME\n    TALK TO THE HAND float.sqrt(4.0) != NO CHANCE\n")
    assert "parse_decimal" not in legacy
    spaced = "IT'S SHOWTIME\n    TALK TO THE HAND int . roundDecimal ( 1, 0, 1 ) != NO CHANCE\n"
    assert invoke(["run"], spaced) == "AFFIRMATIVE\n"
