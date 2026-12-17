"""Measure allocation sites at phase boundaries in the translated scanner."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class ScannerStorage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.src = Path(tmp.name) / "input.arn"
        cls.exe = Path(tmp.name) / "measure"
        probe = r'''
#define main checker
#include "seed/scanner.c"
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase) printf("%s %zu\n", phase, arc_allocations);
}
int main(int argc, char **argv) {
    checker_observe = observe;
    int status = checker(argc, argv);
    printf("finished %zu\n", arc_allocations);
    return status || arc_live;
}
'''
        subprocess.run(["cc", "-std=c17", "-I.", "-x", "c", "-", "-o", cls.exe],
                       input=probe.encode(), check=True)

    def counts(self, body):
        self.src.write_bytes(b"IT'S SHOWTIME\r\n" + body.encode())
        out = subprocess.check_output([self.exe, "check-arnie", ".", self.src], text=True)
        return {key: int(value) for key, value in (line.split() for line in out.splitlines())}

    def test_static_tags(self):
        body = "    STAY HERE _ = (1 + 2) * 3 >= 5 && !NEGATIVE\r\n"
        short = self.counts(body)
        long = self.counts(body * 512)
        self.assertEqual(long["syntax.parseProject"], short["syntax.parseProject"])

    def test_operators_and_keyword_boundaries(self):
        singles = list("()[]{},.:?_+-*/%!=<>")
        pairs = [op + "=" for op in "+-*/!=<>"] + ["=>", "..", "&&", "||"]
        words = [item["keyword"] for item in json.loads(Path("docs/keywords.json").read_text())]
        words += ["int", "float", "bool", "string", "bytes", "void", "self", "in", "for"]
        for tokens, kind in [(singles + pairs, "OP"), (words, "KEYWORD"),
                             ([word + "X" for word in words if " " not in word], "NAME")]:
            source = " ".join(tokens)
            self.src.write_bytes(source.encode() + b"\r\n")
            actual = subprocess.check_output(["build/arnie", "tokens", self.src], text=True)
            offset = 0
            expected = []
            for token in tokens:
                if offset:
                    expected.append(f"SPACE {offset} {offset+1}")
                    offset += 1
                expected.append(f"{kind} {offset} {offset+len(token)}")
                offset += len(token)
            expected += [f"NL {offset} {offset+2}", f"EOF {offset+2} {offset+2}"]
            self.assertEqual(actual.splitlines(), expected)

    def test_identifier_slices(self):
        n = 256
        bindings = "".join(f"    STAY HERE amount{i} = {i}\r\n" for i in range(n))
        reads = "".join(f"    STAY HERE _ = amount{i}\r\n" for i in range(n))
        count = self.counts(bindings + reads)
        with self.subTest("checking"):
            self.assertLess(count["syntax.projectBodies"] - count["syntax.project"], 9*n)
        with self.subTest("layout"):
            self.assertLess(count["finished"] - count["syntax.projectBodies"], 5*n)
