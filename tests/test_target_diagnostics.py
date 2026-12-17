"""Both experimental compilers diagnose the original bytes before emission."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

SHOW = "IT'S SHOWTIME\n    "
END = "\n\n" + SHOW + "TALK TO THE HAND 42\n"
HINT = "Use uppercase ASCII groups separated by single underscores."
DISCARD = "Use _ only to discard a value. Bind a name to read or change it."


class NameDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tree.cleanup)
        root = Path(tree.name)
        cls.path = root / "mixed path.arn"
        cls.compilers = []
        for tool in ("target", "target_c"):
            app = root / tool
            subprocess.run(["python3", "-B", f"tools/{tool}.py", "-o", app], check=True, timeout=180)
            cls.compilers.append((app, ["--json"] if tool == "target_c" else []))

    def reject(self, template, word):
        text = ("# café\n" + template).replace("\n", "\r\n").encode()
        start = text.index(b"@")
        original = text.replace(b"@", word.encode())
        self.path.write_bytes(original)
        for app, flags in self.compilers:
            with self.subTest(app=app.name, template=template, word=word):
                result = subprocess.run([app, "check", self.path, *flags], capture_output=True, timeout=15)
                self.assertEqual(self.path.read_bytes(), original)
                self.assertEqual((result.returncode, result.stdout), (1, b""))
                d = json.loads(result.stderr)
                self.assertEqual((d["code"], d["start"], d["end"]), ("E004", start, start + len(word)))
                self.assertEqual((d["line"], d["column"]),
                                 (text[:start].count(b"\n")+1, start-text.rfind(b"\n", 0, start)))
                self.assertEqual(d["suggestion"], DISCARD if word == "_" else HINT)
                emitted = subprocess.run([app, "emit-c", self.path], capture_output=True, timeout=15)
                self.assertEqual((emitted.returncode, emitted.stdout), (1, b""))
                self.assertIn(b"E004", emitted.stderr)
                self.assertEqual(self.path.read_bytes(), original)

    def test_declarations(self):
        for header in ("I HAVE DETAILED FILES MISSING.@", "JUDGMENT DAY IS INEVITABLE @ = 1",
                       "WHAT'S IN THIS @\n    F: int", "WHAT'S IN THIS ITEM\n    @: int",
                       "WHAT THE HELL ARE YOU @\n    A", "WHAT THE HELL ARE YOU KIND\n    @",
                       "TRUST ME @\n    LEARN IT WELL READ() int", "TRUST ME A\n    LEARN IT WELL @() int",
                       "LEARN IT WELL @(N: int) int\n    TAKE IT BACK N",
                       "LEARN IT WELL READ(@: int) int\n    TAKE IT BACK 1",
                       "WHAT THE HELL ARE YOU KIND\n    A(int)\n\nLEARN IT WELL READ(N: KIND) int\n"
                       "    HOW DO I LOOK N\n        A(@)\n            TAKE IT BACK 1"):
            for word in ("userId", "REPEAT"):
                self.reject(header + END, word)
        for code in ("STAY HERE @ = 1", "LIQUID METAL @ = 1", "STAY HERE A, @ = 1",
                     "REPEAT @ in [1]\n        TALK TO THE HAND 1"):
            for word in ("userId", "REPEAT"):
                self.reject(SHOW + code + "\n", word)

    def test_references(self):
        for expr in ("@", "@()", '"é {@}"', '"é {list.length([@])}"'):
            for word in ("userId", "2FAST", "_", "REPEAT", "A"*64):
                self.reject(SHOW + "TALK TO THE HAND " + expr + "\n", word)
        self.reject(SHOW + "LIQUID METAL @ = 1\n", "_")
        for word in ("userId", "REPEAT"):
            self.reject("WHAT'S IN THIS ITEM\n    F: int\n\n" + SHOW +
                        "STAY HERE X = ITEM(F = 1)\n    TALK TO THE HAND X.@\n", word)

    def test_prefixes_and_discards(self):
        self.path.write_text('LEARN IT WELL REPEAT_COUNT(_: int) int\n    TAKE IT BACK 42\n\n' + SHOW +
                             'STAY HERE AFFIRMATIVE_1 = REPEAT_COUNT(0)\n    STAY HERE _ = AFFIRMATIVE_1\n'
                             '    TALK TO THE HAND "userId {AFFIRMATIVE_1}"\n')
        for app, flags in self.compilers:
            subprocess.run([app, "check", self.path, *flags], check=True, timeout=15)

    def test_complete_reserved_phrases(self):
        for word in ("GO ON", "STAY HERE", "IT'S SHOWTIME", "in", "for"):
            for code in ("STAY HERE @ = 1", "TALK TO THE HAND @", 'TALK TO THE HAND "x {@}"'):
                self.reject(SHOW + code + "\n", word)
            self.reject("WHAT'S IN THIS ITEM\n    @: int" + END, word)
        for code in ("WHAT'S IN THIS ITEM\n    @: int", "WHAT THE HELL ARE YOU ITEM\n    @",
                     "LEARN IT WELL READ(@: int) int\n    TAKE IT BACK 1"):
            self.reject(code + END, "IoError")
        self.reject(SHOW + "REPEAT @ in [1]\n        TALK TO THE HAND 1\n", "_")

    def test_keyword_inventory(self):
        for entry in json.loads(Path("docs/keywords.json").read_text()):
            word = entry["keyword"]
            self.reject(SHOW + "STAY HERE @ = 1\n", word)
            self.reject(SHOW + "REPEAT @ in [1]\n        TALK TO THE HAND 1\n", word)
            if word not in ("AFFIRMATIVE", "NEGATIVE", "NO CHANCE", "GIVE ME THE GODDAMN PAGE"):
                self.reject(SHOW + 'TALK TO THE HAND "before {@}"\n', word)

    def test_loop_discard_positions(self):
        for pair in ("@, ITEM", "INDEX, @", "@, _"):
            self.reject(SHOW + "REPEAT " + pair + " in [1]\n        TALK TO THE HAND ITEM\n", "_")

    def test_match_and_multiple_result_discards(self):
        self.path.write_text("""WHAT THE HELL ARE YOU KIND
    ITEM(int, int)

LEARN IT WELL SELECT(VALUE: KIND) int
    HOW DO I LOOK VALUE
        ITEM(_, LAST)
            TAKE IT BACK LAST

LEARN IT WELL PAIR() (int, int)
    TAKE IT BACK 1, 42

IT'S SHOWTIME
    STAY HERE _, NUMBER = PAIR()
    TALK TO THE HAND SELECT(KIND.ITEM(0, NUMBER))
""")
        for app, flags in self.compilers:
            subprocess.run([app, "check", self.path, *flags], check=True, timeout=15)
