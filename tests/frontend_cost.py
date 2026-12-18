"""Observe driver storage separately from name resolution in the linked roots."""
from pathlib import Path
import json
import os
import shlex
import subprocess
import tempfile
import unittest

probe = r'''
#define main under_test
#include "src/independent.c"
#undef main
extern void (*arnie_driver_observe)(const char *,size_t);
static size_t driver_requests, scanner_requests, start_count, resolution;
static void driver_event(const char *phase,size_t bytes) {
    if (!phase && bytes) driver_requests++;
}
static void scanner_event(const char *phase,size_t bytes) {
    if (!phase && bytes) scanner_requests++;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT")) start_count = scanner_requests;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) resolution = scanner_requests-start_count;
}
int main(int argc,char **argv) {
    arnie_driver_observe = driver_event;
    arnie_tokens_observe = scanner_event;
    int status=under_test(argc,argv);
    printf("%zu %zu\n",driver_requests,resolution);
    return status;
}
'''


class FrontendCost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.exe = Path(tmp.name, "cost")
        cls.source = Path(tmp.name, "case.arn")
        subprocess.run(["cc", *shlex.split(os.getenv("CFLAGS", "")), "-std=c17", "-I.",
                        "build/arnie-scanner.o", "build/arnie-driver.o", "-x", "c", "-", "-o", cls.exe],
                       input=probe.encode(), check=True)

    def costs(self, n):
        body = "".join(f"    STAY HERE KEY_{i} = {i}\n    STAY HERE _ = KEY_{i}\n" for i in range(n))
        self.source.write_text("IT'S SHOWTIME\n" + body)
        return tuple(map(int, subprocess.check_output([self.exe, "fmt", self.source, "--check"]).split()))

    def test_format(self):
        self.assertEqual(self.costs(4)[0], self.costs(512)[0])

    def test_resolution(self):
        delta = self.costs(512)[1] - self.costs(4)[1]
        self.assertGreater(delta, 0)
        self.assertLess(delta, 512 * 8)

    def test_probe_storage(self):
        # One declaration and one use per binding. Count resolution
        # requests including map/list stores, excluding body checking.
        for n in (512, 1024):
            body = "".join(f"    STAY HERE VALUE_{i} = {i}\n    STAY HERE _ = VALUE_{i}\n" for i in range(n))
            self.source.write_text("IT'S SHOWTIME\n" + body)
            requests, total = map(int, subprocess.check_output([self.exe, "check", self.source]).split())
            self.assertGreaterEqual(total, 2 * n)
            self.assertLess(total, 5 * n, requests)

    def test_collisions(self):
        # B0 and AQ share the polynomial hash at multiplier 33.
        body = ("IT'S SHOWTIME\n    STAY HERE B0 = 1\n"
                "    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                "        STAY HERE AQ = 2\n        TALK TO THE HAND B0\n"
                "        TALK TO THE HAND AQ\n    TALK TO THE HAND B0\n")
        self.source.write_text(body)
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"1\n2\n1\n")
        stats = subprocess.check_output(["build/arnie", "check", self.source, "--stats"])
        self.assertEqual(json.loads(stats)["name_probes"], 5)
        for bad, code in ((body.replace("AQ =", "B0 ="), b"E009"),
                          (body + "    TALK TO THE HAND AQ\n", b"E007"),
                          (body.replace("STAY HERE AQ", "STAY HERE A_Q"), b"E007"),
                          ("LEARN IT WELL GET() int\n    TAKE IT BACK 1\n\n" +
                           body.replace("B0", "GET"), b"E009")):
            self.source.write_text(bad)
            errors = []
            for options in ([], ["--stats"]):
                result = subprocess.run(["build/arnie", "check", self.source, *options], capture_output=True)
                self.assertEqual((result.returncode, result.stdout), (1, b""), result)
                self.assertIn(code, result.stderr)
                errors.append(result.stderr)
            self.assertEqual(*errors)

    def test_siblings(self):
        for read in (True, False):
            body = "    WHAT IF THIS IS A DREAM AFFIRMATIVE\n        STAY HERE NAME = 42\n"
            use = '        TALK TO THE HAND "value {NAME}"\n'
            self.source.write_text("IT'S SHOWTIME\n" + body + use + body + (use if read else ""))
            result = subprocess.run(["build/arnie", "check", self.source], capture_output=True)
            self.assertEqual(result.returncode, 0 if read else 1, result)
            if not read:
                self.assertIn(b":6:", result.stderr)
                self.assertIn(b"E014", result.stderr)


if __name__ == "__main__":
    unittest.main()
