"""Exercise each checked math call in isolation on one native driver."""
import ctypes
from itertools import product
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


# Python 3.9 has no math.cbrt. Call the platform libm entry directly.
cbrt = ctypes.CDLL(None).cbrt
cbrt.argtypes = [ctypes.c_double]
cbrt.restype = ctypes.c_double
driver = sys.argv[1]
specials = (math.inf, -math.inf, math.nan)
axes = (-1.0, -0.0, 0.0, 1.0)
edges = (*axes, -1.0000000000000002, 1.0000000000000002, -0.5, 0.5, *specials)
cases = {
    "atan2": [*product(axes, axes), (-2.0, 3.0), (3.0, -2.0)],
    "pow": [(-2.0, 3.0), (-2.0, -2.0), (-2.0, 0.5), (4.0, 0.5),
            (-0.0, 3.0), (-0.0, 2.0), (0.0, 0.0), (-0.0, -1.0), (0.0, -2.0),
            (2.0, 1024.0), (2.0, -1074.0), (-2.0, -1075.0), (1.5, 1.25)],
    "asin": [(x,) for x in edges],
    "acos": [(x,) for x in edges],
    "atan": [(x,) for x in (*edges, 1e300)],
    "tan": [(x,) for x in (*edges, math.pi / 2, 1e300)],
    "cbrt": [(x,) for x in (*edges, -8.0, -27.0, 1e300)],
}
for name in ("atan2", "pow"):
    for x in specials:
        cases[name].extend([(x, 0.0), (1.0, x)])


def literal(x):
    if math.isnan(x):
        return "0.0 / 0.0"
    if math.isinf(x):
        return "-1.0 / 0.0" if x < 0 else "1.0 / 0.0"
    return format(x, ".1f") if x >= 1e16 else repr(x)


def reference(name, args):
    if all(map(math.isfinite, args)):
        try:
            return cbrt(*args) if name == 'cbrt' else getattr(math, name)(*args)
        except (ValueError, OverflowError):
            pass
    return None


class FloatMath(unittest.TestCase):
    def test_calls(self):
        for name, vectors in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                self.exercise(Path(directory) / "main.arn", name, vectors)

    def exercise(self, path, name, vectors):
        def invoke(command, *args, error=None):
            p = subprocess.run([driver, command, path, *args], capture_output=True, text=True)
            if error:
                self.assertTrue(p.returncode == 1 and error in p.stderr and not p.stdout, p)
            else:
                self.assertTrue(p.returncode == 0 and not p.stderr, p)
            return p.stdout

        # No explicit optional or other math call can enable the runtime here.
        count = len(vectors[0])
        values = ["0.5", "2.0"][:count]
        call = f"float . {name} ({', '.join(values)})"
        path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND {call} != NO CHANCE\n")
        self.assertEqual(invoke("run"), "AFFIRMATIVE\n")

        for expression, code in [(f"float.{name}()", "E021"), (call[:-1], "E021"),
                                 (call.replace("0.5", "UNKNOWN"), "E007"),
                                 (call + " + 1.0", "E010"),
                                 (f"float.{name}({', '.join(values)}, 1.0)", "E021")]:
            path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {expression}\n")
            invoke("check", error=code)
        for value in values:
            path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {call.replace(value, '2')}\n")
            invoke("check", error="E010")

        args = ["X", "Y"][:count]
        marked = ", ".join(f"MARK({v})" for v in values)
        source = f"""LEARN IT WELL APPLY({', '.join(x + ': float' for x in args)}) float?
    TAKE IT BACK float.{name}({', '.join(args)})

DO IT LEARN IT WELL MARK(X: float) float
    TALK TO THE HAND X
    TAKE IT BACK X

IT'S SHOWTIME
    TALK TO THE HAND float.{name}({marked}) != NO CHANCE
"""
        for i, vector in enumerate(vectors):
            source += f"""    STAY HERE A{i} = APPLY({', '.join(map(literal, vector))})
    WHAT IF THIS IS A DREAM A{i} != NO CHANCE
        TALK TO THE HAND A{i}
    I GUESS NOT
        TALK TO THE HAND "absent"
"""
        path.write_text(source)
        path.write_text(invoke("fmt", "--stdout"))
        invoke("fmt", "--check")
        self.assertEqual(invoke("fmt", "--stdout"), path.read_text())
        c = invoke("emit-c")
        exe = path.with_suffix("")
        subprocess.run(["cc", "-std=c17", "-O2", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                       input=c, text=True, check=True)
        p = subprocess.run([exe], text=True, capture_output=True, check=True)
        self.assertFalse(p.stderr)
        rows = p.stdout.splitlines()
        self.assertEqual(rows[:count + 1], ["0.5", "2"][:count] + ["AFFIRMATIVE"])
        self.assertEqual(len(rows), count + 1 + len(vectors))
        for vector, got in zip(vectors, rows[count + 1:]):
            want = reference(name, vector)
            if want is None:
                self.assertEqual(got, "absent", vector)
            elif want == 0:
                self.assertEqual(got, format(want, "g"), vector)
            else:
                self.assertTrue(math.isclose(float(got), want, rel_tol=2e-15), (vector, got, want))


unittest.main(argv=sys.argv[:1])
