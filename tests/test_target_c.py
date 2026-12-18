"""The optional handwritten compiler must work without either generated seed."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from uppercase_cache import check_pair


class UppercaseFallback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.app = Path("build/bootstrap")
        tool = Path("tools/target_c.py")
        if tool.exists():
            # Only copy the handwritten compiler, embedding inputs and overlay.
            checkout = cls.root / "checkout"
            for path in (tool, Path("Makefile"), Path("VERSION"), Path("src/arnie.c"),
                         Path("src/embed.awk"), Path("docs/keywords.json"), Path("tools/target/exact.h"),
                         *Path("src").glob("*.h"), *Path("tools/target").glob("fallback*")):
                dest = checkout / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dest)
            cls.app = cls.root / "handwritten"
            subprocess.run(["python3", "-B", tool, "-o", cls.app], cwd=checkout, check=True, timeout=90)

    def invoke(self, *args, status=0):
        p = subprocess.run([self.app, *args], capture_output=True, timeout=90)
        self.assertEqual(p.returncode, status, (args, p.stderr[:300]))
        self.assertFalse(p.stdout[:200] if status else p.stderr[:200])
        return p.stderr if status else p.stdout

    def test_bootstrap_cache(self):
        check_pair(self, ["build/bootstrap"], [self.app], manifests=False)

    def test_c_only(self):
        self.assertEqual(self.invoke("--build-info"), b"driver=c scanner=c checker=c emitter=c\n")
        for path in ("tools/target/read_id.arn", "tools/target/selfround.arn",
                     "tools/target/modules", "tools/target/reviewed.arn"):
            with self.subTest(path=path):
                self.assertEqual(self.invoke("check", path), b"")
                self.assertEqual(self.invoke("run", path), b"42\n")
                self.invoke("fmt", path if Path(path).is_file() else path + "/dispatchmodule.arn", "--check")
        self.assertTrue((self.root / "handwritten").exists())

    def test_user_names_and_spans(self):
        path = self.root / "odd path.arn"
        for name in ["userId", "UserId", "_NAME", "NAME_", "TWO__WORDS", "2FAST",
                     "X"*64, "REPEAT", "AFFIRMATIVE", "IoError"]:
            with self.subTest(name=name):
                data = f"# café\r\nIT'S SHOWTIME\r\n    STAY HERE {name} = 1\r\n    TALK TO THE HAND 1\r\n".encode()
                path.write_bytes(data)
                d = json.loads(self.invoke("check", path, "--json", status=1))
                start = data.index(name.encode())
                self.assertEqual((d["code"], d["start"], d["end"]), ("E004", start, start+len(name)))
                self.assertEqual(path.read_bytes(), data)

    def test_kind_and_access(self):
        path = self.root / "kind.arn"
        source = """IT'S SHOWTIME
    STAY HERE HTTP_2 = FETCH(21)
    TALK TO THE HAND "{HTTP_2}"

LEARN IT WELL FETCH(N: int) int
    TAKE IT BACK N * 2
"""
        path.write_text(source)
        self.assertEqual(self.invoke("run", path), b"42\n")
        for call, code in [("UNKNOWN(21)", "E019"), ("FETCH()", "E021"),
                           ('FETCH("x")', "E010"), ("driverMark(21)", "E019")]:
            path.write_text(source.replace("FETCH(21)", call))
            self.assertEqual(json.loads(self.invoke("check", path, "--json", status=1))["code"], code)
        path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND driverMark(21)\n")
        self.invoke("check-driver", path)
        self.assertIn(b"driverMark(", self.invoke("driver-c", path))
        self.assertIn(b"E019", self.invoke("emit-c", path, status=1))

    def test_exact_modules(self):
        path = self.root / "module.arn"
        path.write_text("I HAVE DETAILED FILES LIB_2.BOXES\nIT'S SHOWTIME\n"
                        "    TALK TO THE HAND BOXES.READ(BOXES.ITEM(ID = 42))\n")
        parent = self.root / "LIB_2"
        directory = parent / "boxes"
        directory.mkdir(parents=True)
        (directory / "data.arn").write_text("""## Item.
TURN IT ON WHAT'S IN THIS ITEM
    ID: int

## Read.
TURN IT ON LEARN IT WELL READ(VALUE: ITEM) int
    TAKE IT BACK VALUE.ID
""")
        self.assertIn(b"E007", self.invoke("check", path, status=1))
        directory.rename(parent / "tmp")
        (parent / "tmp").rename(parent / "BOXES")
        self.assertEqual(self.invoke("run", path), b"42\n")

    def test_recover_staged_roots(self):
        stage = self.root / "stage"
        subprocess.run(["python3", "-B", "tools/target.py", "--self-host", "--choices",
                        "tools/target/scanner-names.json", "-o", stage], check=True, timeout=180)
        for name, check, emit in [("scanner", "check", "emit-c"), ("driver", "check-driver", "driver-c")]:
            src = stage / (name + ".arn")
            with self.subTest(root=name):
                self.invoke(check, src)
                code = self.invoke(emit, src)
                self.assertIn(b"int main(", code)
                self.assertEqual(code, self.invoke(emit, src))
        self.assertIn(b"E019", self.invoke("check", stage / "driver.arn", status=1))

    def test_seedless_round_trip(self):
        stage = self.root / "original"
        subprocess.run(["python3", "-B", "tools/target.py", "--self-host", "--choices",
                        "tools/target/scanner-names.json", "-o", stage], check=True, timeout=180)
        sources = self.root / "uppercase only"
        saved = {p.relative_to(stage): p.read_bytes() for p in stage.rglob("*.arn")}
        for name, data in saved.items():
            path = sources / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        checkout = self.root / "checkout"
        for name in ("src/independent.c", "src/conformance.py", "src/manifest.py", "src/parity.py",
                     "tools/target/inventory.patch"):
            if Path(name).exists():
                shutil.copyfile(name, checkout / name)
        self.assertFalse((checkout / "seed").exists())
        self.assertFalse((checkout / "build").exists())
        self.assertFalse(list(checkout.rglob("*.arn")))
        recovered = self.root / "recovered"
        cmd = ["python3", "-B", "tools/target_c.py", "--recover", sources, "-o", recovered]
        subprocess.run(cmd, cwd=checkout, check=True, timeout=180)
        self.assertIn(b"driver=arnie scanner=arnie checker=arnie emitter=arnie",
                      subprocess.check_output([recovered, "--build-info"]))
        for stem, emit in [("scanner", "emit-c"), ("driver", "driver-c")]:
            c = subprocess.check_output([recovered, emit, sources / (stem + ".arn")], timeout=90)
            self.assertEqual(c, (stage / (stem + ".c")).read_bytes())
        self.assertEqual(subprocess.check_output([recovered, "run", "tools/target/modules"]), b"42\n")
        check_pair(self, ["build/arnie"], [recovered], peer=[stage / "arnie"])
        public = subprocess.run([recovered, "check", sources / "driver.arn", "--json"], capture_output=True)
        self.assertEqual((public.returncode, json.loads(public.stderr)["code"]), (1, "E019"))
        self.assertEqual(saved, {p.relative_to(sources): p.read_bytes() for p in sources.rglob("*") if p.is_file()})
        self.assertFalse((checkout / "build").exists())
        failed = subprocess.run(cmd, cwd=checkout, capture_output=True)
        self.assertEqual(failed.returncode, 2)
        self.assertIn(b"exist", failed.stderr)
