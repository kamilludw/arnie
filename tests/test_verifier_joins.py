"""Exercise the real verifier and measure map copies without clock thresholds."""
import tempfile
import unittest
from pathlib import Path
import subprocess
GRAPH = """
IT'S SHOWTIME
    STAY HERE text, err = ioArgument(0)
    WHAT IF THIS IS A DREAM err == NO CHANCE
        STAY HERE count = int.parse(text)
        WHAT IF THIS IS A DREAM count != NO CHANCE
            LIQUID METAL code: [Instruction] = [label(0)]
            LIQUID METAL i = 0
            REPEAT i < count
                code = list.append(code, instruction("const", "1", "", " bool"))
                code = list.append(code, edge("branch", i + 1, i + 2))
                code = list.append(code, label(i + 1))
                code = list.append(code, edge("jump", i + 3, i + 3))
                code = list.append(code, label(i + 2))
                code = list.append(code, edge("jump", i + 3, i + 3))
                code = list.append(code, label(i + 3))
                i += 3
            code = list.append(code, edge("jump", 0, 0))
            TALK TO THE HAND verified(code, "", "")
"""

def build(root):
    src = root / "graph.arn"
    src.write_text(Path("src/syntax/verify.arn").read_text() + GRAPH)
    code = subprocess.check_output(["build/arnie", "emit-c", src], text=True)
    line = "size_t count = (size_t)m.length - (skip != 0);"
    assert code.count(line) == 1
    code = "static unsigned long long copied;\n" + code.replace(line, line + " copied += count;")
    code += '__attribute__((destructor)) static void report(void) { fprintf(stderr,"%llu\\n",copied); }\n'
    (root / "graph.c").write_text(code)
    subprocess.run(["cc", "-std=c17", "graph.c", "-o", "graph"], cwd=root, check=True)


class VerifierJoins(unittest.TestCase):
    def test_first_discovery_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build(root)
            copies = []
            for last in (999, 1998, 3999):
                run = subprocess.run([root / "graph", str(last)], check=True, capture_output=True, timeout=30)
                self.assertEqual(run.stdout, b"AFFIRMATIVE\n")
                copies.append(int(run.stderr))
                print(last + 1, "blocks, copied map entries", copies[-1], flush=True)
            for small, large in zip(copies, copies[1:]):
                self.assertLess(large, 3 * small)
            self.assertLess(copies[-1], 20 * 4000)

    def test_joins_and_back_edges(self):
        source = Path("src/syntax/verify.arn").read_text() + """
IT'S SHOWTIME
    STAY HERE entry = label(0)
    STAY HERE owner = instruction("param", "s", "", " string")
    STAY HERE drop = instruction("release", "s", " string", "")
    STAY HERE flag = instruction("const", "1", "", " bool")
    STAY HERE number = instruction("const", "1", "", " int")
    STAY HERE branch = edge("branch", 1, 2)
    STAY HERE join = edge("jump", 2, 2)
    STAY HERE back = edge("jump", 0, 0)
    STAY HERE done = instruction("return", "void", "", "")
    TALK TO THE HAND verified([entry, owner, flag, branch, label(1), join, label(2), drop, done], "", " string")
    TALK TO THE HAND verified([entry, owner, flag, branch, label(1), drop, join, label(2), done], "", " string")
    TALK TO THE HAND verified([entry, flag, branch, label(1), number, join, label(2), done], "", "")
    TALK TO THE HAND verified([entry, owner, back], "", " string")
    TALK TO THE HAND verified([entry, number, back], "", "")
    TALK TO THE HAND verified([entry, flag, edge("branch", 1, 1), label(1), back], "", "")
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "joins.arn")
            path.write_text(source)
            result = subprocess.check_output(["build/arnie", "run", path], timeout=30)
            self.assertEqual(result, b"AFFIRMATIVE\n" + b"NEGATIVE\n" * 4 + b"AFFIRMATIVE\n")
