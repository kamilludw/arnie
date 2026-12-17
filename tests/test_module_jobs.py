"""Check parallel emission against the serial command and observe real worker lifetimes."""
from pathlib import Path
import subprocess
import tempfile
import unittest


COMPILER = Path("build/arnie").resolve()


class ModuleJobs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        imports, values = [], []
        for i in range(5):
            mod = self.root / f"m{i}"
            mod.mkdir()
            imports.append(f"I HAVE DETAILED FILES m{i}\n")
            values.append(f"m{i}.number()")
            (mod / "lib.arn").write_text("## Return a number.\n"
                f"TURN IT ON LEARN IT WELL number() int\n    TAKE IT BACK {i}\n")
        (self.root / "main.arn").write_text("".join(imports) +
            "\nIT'S SHOWTIME\n    TALK TO THE HAND " + " + ".join(values) + "\n")

    def invoke(self, action, *flags, binary=COMPILER, status=0):
        p = subprocess.run([binary, action, 'main.arn', *flags], cwd=self.root,
                           capture_output=True, timeout=30)
        self.assertEqual(p.returncode, status, p.stderr)
        if status:
            self.assertFalse(p.stdout)
        return p.stdout, p.stderr

    def test_peak_and_cache(self):
        def build(n, expected, flag="--cache", answer=b"10\n"):
            self.assertEqual(self.invoke("build", "-o", "app", flag, "cache", "--jobs", str(n),
                                         "--stats"), (b"", ('{"peak_jobs":%d}\n' % expected).encode()))
            self.assertEqual(subprocess.check_output([self.root / "app"]), answer)
        build(32, 6)
        build(4, 0)
        build(1, 1)
        for i in [1, 4]:
            src = self.root / f"m{i}/lib.arn"
            src.write_text(src.read_text().replace(f"BACK {i}", "BACK 8"))
        build(4, 2, answer=b"21\n")
        build(3, 3, "--rebuild", b"21\n")
        build(2, 0, answer=b"21\n")

    def test_serial_diagnostic_and_no_publication(self):
        for i in [3, 1]:
            src = self.root / f"m{i}/lib.arn"
            src.write_text(src.read_text().replace(f"BACK {i}", "BACK NEGATIVE"))
        _, reference = self.invoke("build", status=1)
        self.assertIn(b"m1/lib.arn", reference)
        for n in ("1", "2", "4", "32"):
            self.assertEqual(self.invoke("emit-c", "--jobs", n, status=1), (b"", reference))
            self.assertEqual(self.invoke("build", "--cache", "cache", "--jobs", n,
                                         "--stats", status=1), (b"", reference))
        self.assertFalse(list((self.root / "cache").glob("*.body")))
        self.assertFalse((self.root / "a.out").exists())

    def test_flags(self):
        reference = self.invoke("emit-c")
        for n in ("01", "2", "4", "32"):
            self.assertEqual(self.invoke("emit-c", "--jobs", n), reference)
        for action in ("emit-c", "build"):
            for n in ("", "0", "-1", "33", "1x", "+2", "9" * 40):
                self.assertEqual(self.invoke(action, "--jobs", n, status=2)[1],
                                 b"--jobs expects 1 through 32\n")
            for flags in [("--stats",), ("--jobs", "2", "--jobs", "3"),
                          ("--jobs", "2", "--cache", "cache"), ("--jobs",)]:
                self.invoke(action, *flags, status=2)
        self.invoke("emit-c", "--jobs", "2", "--stats", status=2)

    def test_actual_outstanding_jobs(self):
        host = subprocess.check_output([COMPILER, "independent-host"], text=True)
        # Observe the public POSIX calls in a disposable independent link.
        anchor = "int arnie_driver(int, char **);"
        self.assertEqual(host.count(anchor), 1)
        host = host.replace(anchor, r'''
static pid_t observed(pid_t pid, char kind) {
    if (pid > 0) {
        FILE *f = fopen("events","a");
        if (!f || fprintf(f,"%c %ld\n",kind,(long)pid)<0 || fclose(f)) _exit(2);
    }
    return pid;
}
#define fork() observed(fork(), '+')
#define waitpid(p,s,o) observed(waitpid(p,s,o), '-')
''' + anchor)
        (self.root / "host.c").write_text(host)
        for unit, name in [("scanner", "tokens"), ("driver", "driver")]:
            extra = ["-include", "src/native.h"] if unit == "driver" else []
            subprocess.run(["cc", "-std=c17", *extra, "-Dmain=arnie_" + name, "-c",
                            f"seed/{unit}.c", "-o", self.root / f"{unit}.o"], check=True)
        subprocess.run(["cc", "-std=c17", "host.c", "scanner.o", "driver.o", "-o", "probe"],
                       cwd=self.root, check=True)
        for n in [2, 4, 32]:
            events = self.root / "events"
            events.write_text("")
            self.assertEqual(self.invoke("emit-c", "--jobs", str(n), binary="./probe"),
                             self.invoke("emit-c"))
            active, peak = set(), 0
            for event in events.read_text().splitlines():
                kind, pid = event.split()
                if kind == "+":
                    active.add(pid)
                    peak = max(peak, len(active))
                else:
                    active.remove(pid)
            self.assertFalse(active)
            self.assertEqual(peak, min(n, 6))
