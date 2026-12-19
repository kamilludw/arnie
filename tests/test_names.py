"""The C bootstrap and mixed checker share the naming transition."""
import subprocess
import tempfile
import unittest
from pathlib import Path


class Names(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name, "main.arn")

    def compile_source(self, source, expected=b"", command="check", mode="--strict-names", error=None):
        self.file.write_text(source)
        for binary in ("build/bootstrap", "build/arnie"):
            args = [binary] + ([mode] if mode else []) + [command, self.file]
            result = subprocess.run(args, capture_output=True)
            self.assertEqual(result.returncode, int(bool(error)), result.stderr)
            self.assertEqual(result.stdout, expected)
            if error:
                self.assertIn(error, result.stderr)

    def test_names(self):
        for name in ["_NAME", "NAME_", "SOME__NAME", "2FAST", "userId", "UserId",
                     "REPEAT", "AFFIRMATIVE", "NEGATIVE", "A" * 64]:
            with self.subTest(name=name):
                self.compile_source(f"IT'S SHOWTIME\n    STAY HERE {name} = 1\n", error=b"E004")
        for name in ["A" * 63, "REPEAT_2", "HTTP_2"]:
            self.compile_source(f"IT'S SHOWTIME\n    STAY HERE {name} = 1\n    TALK TO THE HAND {name}\n")
        old = "IT'S SHOWTIME\n    STAY HERE oldId = 2\n    TALK TO THE HAND oldId\n"
        self.compile_source(old, mode="--legacy-names")
        self.compile_source(old.replace("oldId", "ID"), mode="--legacy-names", error=b"E004")
        self.compile_source(old, error=b"OLD_ID")

    def test_resolution(self):
        lib = self.file.parent / "MY_LIB"
        lib.mkdir()
        (lib / "a.arn").write_text("""## Number
TURN IT ON WHAT'S IN THIS MY_BOX
    VALUE: int

## Increment
TURN IT ON LEARN IT WELL ADD_ONE(X: int) int
    TAKE IT BACK X + 1
""")
        self.compile_source("""I HAVE DETAILED FILES MY_LIB
WHAT THE HELL ARE YOU MY_ENUM
    A_VALUE(int)

TRUST ME CAN_READ
    LEARN IT WELL READ_IT() int

YOU ARE JOHN CONNOR CAN_READ for MY_ENUM
    LEARN IT WELL READ_IT() int
        HOW DO I LOOK self
            A_VALUE(N)
                TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE B = MY_LIB.MY_BOX(VALUE = MY_LIB.ADD_ONE(40))
    LIQUID METAL TOTAL = 0
    REPEAT X in [MY_ENUM.A_VALUE(B.VALUE)]
        TOTAL += X.READ_IT()
    STAY HERE _ = TOTAL
    TALK TO THE HAND "{TOTAL}"
""", b"41\n", "run")

    def test_conflict(self):
        self.compile_source("""WHAT'S IN THIS BOX
    X: int
LEARN IT WELL BOX() int
    TAKE IT BACK 0
IT'S SHOWTIME
    TALK TO THE HAND 0
""", error=b"E009")

    def test_format(self):
        source = Path("tests/milestones/0.24.0.sh").read_text().split("exit 2\nWHAT'S")[1].split("\nARN\n")[0]
        self.compile_source("WHAT'S" + source + "\n", command="fmt")
        self.assertEqual(self.file.read_text(), "WHAT'S" + source + "\n")

    def test_preview(self):
        self.file.write_text("""IT'S SHOWTIME
    STAY HERE userId = 2
    STAY HERE userID = 3
    TALK TO THE HAND "{userId} {userID}"
""")
        args = ["python3", "tools/migrate_names.py", self.file]
        result = subprocess.run(args, capture_output=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        for token in [b"USER_ID", b"main.arn:2:", b"main.arn:3:"]:
            self.assertIn(token, result.stderr)
        old = """I HAVE DETAILED FILES lib
IT'S SHOWTIME
    STAY HERE userId = lib.getId(42)
    TALK TO THE HAND "userId {userId}"  # userId
"""
        self.file.write_text(old)
        lib = self.file.parent / "lib"
        lib.mkdir()
        (lib / "id.arn").write_text("## Identity\nTURN IT ON LEARN IT WELL getId(x: int) int\n    TAKE IT BACK x\n")
        dest = self.file.parent / "new"
        preview = subprocess.check_output(args + ["--output", dest])
        self.assertIn(b'"userId {USER_ID}"  # userId', preview)
        self.assertEqual(old, self.file.read_text())
        self.assertIn("GET_ID", (dest / "LIB/id.arn").read_text())
        self.assertEqual(subprocess.check_output(args[:-1] + [dest / "main.arn"]), b"")
        self.assertEqual(subprocess.check_output(["build/arnie", "--strict-names", "run", dest / "main.arn"]), b"userId 42\n")

    def test_io(self):
        self.compile_source("""IT'S SHOWTIME
    STAY HERE VALUE, ERR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND VALUE
""")

    def test_keyword_tail(self):
        source = """LEARN IT WELL HAND(N: int) int
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND HAND(42)
"""
        self.compile_source(source, command="fmt")
        self.assertEqual(self.file.read_text(), source)

    def test_cache_modes(self):
        self.file.write_text("IT'S SHOWTIME\n    STAY HERE old = 1\n    TALK TO THE HAND old\n")
        args = ["build", self.file, "-o", self.file.parent / "bin", "--cache", self.file.parent / "cache"]
        subprocess.run(["build/arnie", "--legacy-names", *args], check=True)
        result = subprocess.run(["build/arnie", "--strict-names", *args], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"E004", result.stderr)

    def test_disjoint_scopes(self):
        self.file.write_text("""LEARN IT WELL first(userId: int) int
    TAKE IT BACK userId

LEARN IT WELL second(userID: int) int
    TAKE IT BACK userID

IT'S SHOWTIME
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        STAY HERE userId = first(42)
        TALK TO THE HAND userId
    I GUESS NOT
        STAY HERE userID = second(0)
        TALK TO THE HAND userID
""")
        dest = self.file.parent / "new"
        subprocess.run(["python3", "tools/migrate_names.py", self.file, "--output", dest], check=True)
        self.assertEqual(subprocess.check_output(["build/arnie", "--strict-names", "run", dest / "main.arn"]), b"42\n")

    def test_multiple_collisions(self):
        self.file.write_text("""WHAT'S IN THIS Data
    userId: int
    userID: int

LEARN IT WELL choose(oldId: int, oldID: int) int
    TAKE IT BACK oldId + oldID

IT'S SHOWTIME
    TALK TO THE HAND choose(1, 2)
""")
        result = subprocess.run(["python3", "tools/migrate_names.py", self.file], capture_output=True)
        self.assertEqual(result.returncode, 1)
        for token in [b"USER_ID", b"OLD_ID", b"main.arn:2:", b"main.arn:3:", b"main.arn:5:"]:
            self.assertIn(token, result.stderr)

    def test_default(self):
        source = "IT'S SHOWTIME\n    STAY HERE oldId = 42\n    TALK TO THE HAND oldId\n"
        for command in ["check", "run", "fmt", "emit-c"]:
            self.compile_source(source, mode=None, command=command, error=b"E004")
            self.assertEqual(self.file.read_text(), source)
        self.compile_source(source.replace("oldId", "OLD_ID"), b"42\n", "run", mode=None)

    def test_current_sources(self):
        for file in Path("examples").glob("*.arn"):
            with self.subTest(file=file):
                subprocess.run(["build/arnie", "--strict-names", "fmt", file, "--check"], check=True)
                self.assertEqual(subprocess.check_output(["python3", "tools/migrate_names.py", file]), b"")

    def test_benchmark_inputs(self):
        from tools import bench
        for source in [bench.names(3, uppercase=True), bench.kernel(3, uppercase=True)[0]]:
            self.compile_source(source)
        self.assertEqual(bench.kernel(3, uppercase=True)[1], bench.kernel(3)[1])

    def test_independent_import(self):
        self.assertEqual(subprocess.check_output(["build/independent", "run", "examples/modules.arn"]), b"42\n")

    def test_pinned_corpus(self):
        self.assertEqual(subprocess.check_output(["build/arnie", "conformance"]),
                         b'{"cases": 11, "divergences": []}\n')

    def test_same_generation_benchmark(self):
        from tools import bench
        self.assertTrue(bench.accepts_uppercase(Path("build/arnie"), self.file))
        self.assertTrue(bench.accepts_uppercase(Path("build/bootstrap"), self.file))
