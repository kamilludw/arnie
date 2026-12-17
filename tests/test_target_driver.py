"""Translate staged uppercase roots with the private ABI explicitly requested."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class TargetDriver(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.target = cls.root / "target"
        subprocess.run(["python3", "-B", "tools/target.py", "-o", cls.target],
                       timeout=180, check=True)

    def invoke(self, *args, status=0):
        p = subprocess.run(args, capture_output=True, timeout=120)
        self.assertEqual(p.returncode, status, (args, p.stderr[:350]))
        self.assertFalse(p.stdout[:200] if status else p.stderr[:200])
        return p.stderr if status else p.stdout

    def public_error(self, source):
        for action in ("check", "emit-c"):
            d = json.loads(self.invoke(self.target, action, source, status=1))
            start = source.read_bytes().index(b"driverMark")
            self.assertEqual((d["code"], d["file"], d["start"], d["end"]),
                             ("E019", str(source), start, start + 10))

    def test_explicit_only(self):
        path = self.root / "unrelated file.arn"
        original = "# Å\r\nIT'S SHOWTIME\r\n    TALK TO THE HAND driverMark(42)\r\n".encode()
        path.write_bytes(original)
        self.public_error(path)
        self.assertEqual(self.invoke(self.target, "check-driver", path), b"")
        self.assertIn(b"driverMark(", self.invoke(self.target, "driver-c", path))
        self.public_error(path)
        self.assertEqual(path.read_bytes(), original)
        self.invoke(self.target, "check", path, "--driver", status=2)

    def test_host_validation(self):
        path = self.root / "bad.arn"
        for expr, code in [("driverMark()", "E021"), ('driverMark("x")', "E010"),
                           ("DRIVER_MARK(1)", "E019"), ("driverBogus(1)", "E004"),
                           ("driverMark(legacyName)", "E004")]:
            with self.subTest(expr=expr):
                data = f"# café\r\nIT'S SHOWTIME\r\n    TALK TO THE HAND {expr}\r\n".encode()
                path.write_bytes(data)
                check, emit = [self.invoke(self.target, op, path, status=1)
                               for op in ("check-driver", "driver-c")]
                self.assertEqual(check, emit)
                d = json.loads(check)
                self.assertEqual((d["code"], d["file"]), (code, str(path)))
                if code == "E004":
                    name = b"legacyName" if b"legacyName" in data else b"driverBogus"
                    self.assertEqual(data[d["start"]:d["end"]], name)
                self.assertEqual(path.read_bytes(), data)

    def test_link_staged_compiler(self):
        def snapshot():
            return {p: hashlib.sha256(p.read_bytes()).digest() for folder in ("src", "seed")
                    for p in Path(folder).rglob("*") if p.is_file()}
        before = snapshot()
        objects = []
        for name, flags in [("scanner", ["--choices", "tools/scanner-names.json"]),
                            ("driver", ["--driver"])]:
            plan = json.loads(self.invoke("python3", "-B", "tools/naming.py", "preview",
                                          f"src/{name}.arn", *flags))
            self.assertFalse(plan["issues"])
            for rel, text in plan["files"].items():
                path = self.root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode())
            source = self.root / (name + ".arn")
            private = name == "driver"
            if private:
                self.public_error(source)
            check = "check-driver" if private else "check"
            emit = "driver-c" if private else "emit-c"
            self.assertEqual(self.invoke(self.target, check, source), b"")
            c = source.with_suffix(".c")
            c.write_bytes(self.invoke(self.target, emit, source))
            self.assertEqual(self.invoke(self.target, emit, source), c.read_bytes())
            for rel, text in plan["files"].items():
                self.assertEqual((self.root / rel).read_bytes(), text.encode())
            opts = ["-include", "src/native.h", "-Dmain=arnie_driver"] if private else ["-Dmain=arnie_tokens"]
            objects.append(c.with_suffix(".o"))
            self.invoke("cc", "-std=c17", *opts, "-c", c, "-o", objects[-1])
        linked = self.root / "linked"
        self.invoke("cc", "-std=c17", "src/independent.c", *objects, "-o", linked)
        self.assertEqual(self.invoke(linked, "run", "examples/modules.arn"), b"42\n")
        self.assertEqual(self.invoke(linked, "tokens", "examples/naming.arn"),
                         self.invoke("build/arnie", "tokens", "examples/naming.arn"))
        for action, stem in (("scanner-ir", "scanner"), ("driver-project-ir", "driver")):
            self.assertEqual(self.invoke(linked, action, f"src/{stem}.arn"),
                             Path(f"seed/{stem}.c").read_bytes())
        self.assertEqual(before, snapshot())
