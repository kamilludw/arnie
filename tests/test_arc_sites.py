"""Hold real allocation results across normal cleanup in instrumented C."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class Ownership(unittest.TestCase):
    def test_nested_results(self):
        for expression, inner, operation, output in [
            ('string.concat("é", string.fromInt(19))', "string.fromInt(19)", "from_int", "é19"),
            ('bytes.concat(bytes.fromInt(65), bytes.fromInt(66))', "bytes.fromInt(65)", "octet", "2"),
        ]:
            with self.subTest(expression=expression), tempfile.TemporaryDirectory() as tmp:
                printed = expression if operation == "from_int" else f"bytes.length({expression})"
                src = Path(tmp) / "arc.arn"
                data = f"IT'S SHOWTIME\r\n    TALK TO THE HAND {printed}\r\n".encode()
                src.write_bytes(data)
                generated = subprocess.check_output(["build/arnie", "emit-c", src])
                for name, call in [("concat", expression), (operation, inner)]:
                    pattern = rb"String \*(v[0-9]+) = " + name.encode() + rb"\(.*?\);"
                    held, count = re.subn(pattern, rb"\g<0> arc(\1,1);", generated, count=1)
                    self.assertEqual(count, 1, name)
                    exe = Path(tmp) / "held"
                    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-x", "c", "-", "-o", exe],
                                   input=held, check=True)
                    result = subprocess.run([exe], capture_output=True)
                    self.assertEqual(result.stdout, (output + "\n").encode())
                    self.assertEqual(result.returncode, 1)
                    start = data.index(call.encode())
                    end = start + len(call.encode())
                    col = start - data.rindex(b"\n", 0, start)
                    total = 2 if operation == "from_int" else 3
                    self.assertRegex(result.stderr.decode(),
                                     rf"^ARC leak 2:{col} \[{start},{end}\) refs=1 bytes=([1-9]\d*)\n"
                                     rf"ARC allocations={total} live=1 live_bytes=\1 retains=1 releases={total}\n\Z")
