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

    def test_body_allocations(self):
        probe_source = r'''
#define main checker
#include "seed/scanner.c"
#undef main
static size_t start;
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) start=arc_allocations;
}
int main(int argc, char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%zu\n",arc_allocations-start);
    return status || !start || arc_live;
}
'''
        exe = self.exe.with_name("bodies")
        subprocess.run(["cc", "-std=c17", "-I.", "-x", "c", "-", "-o", exe],
                       input=probe_source.encode(), check=True)
        for expr, cost in (("999999999999999999", 0), ("VALUE", 1)):
            with self.subTest(expr=expr):
                base = "IT'S SHOWTIME\n    STAY HERE VALUE = 42\n    TALK TO THE HAND VALUE\n"
                counts = []
                for n in (1, 257):
                    self.source.write_text(base + f"    STAY HERE _ = {expr}\n" * n)
                    counts.append(int(subprocess.check_output([exe, "check-arnie", ".", self.source])))
                self.assertEqual(counts[1] - counts[0], cost * 256)

    def test_checks_remain(self):
        checked = Path("examples/checked.arn").read_text()
        self.source.write_text(checked)
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"42\n")
        bad = checked.split("    WHAT IF THIS IS A DREAM ERR")[0] + "    TALK TO THE HAND ANSWER\n"
        self.source.write_text(bad)
        result = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stderr)
        self.assertEqual((report["code"], report["start"], report["end"]), ("E010", 176, 182))
        self.assertEqual([(x["start"], x["end"]) for x in report["related"]], [(142, 145), (148, 154)])
        for value in (10**18-1, 2**63-1, 2**63, -2**63, -2**63-1):
            self.source.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND {value}\n")
            result = subprocess.run(["build/arnie", "check", self.source], capture_output=True)
            if -2**63 <= value < 2**63:
                self.assertEqual((result.returncode, result.stderr), (0, b""))
            else:
                self.assertEqual(result.returncode, 1)
                self.assertIn(b"E011", result.stderr)

    def storage(self, mutable=False):
        source = r'''
#define main checker
#include "seed/scanner.c"
#undef main
static size_t count, begin, body, strings;
static void observe(const char *phase, size_t bytes) {
    if (!phase && bytes) ++count;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT")) begin=count-arc_allocations;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) {
        body=count;
        strings=arc_allocations;
    }
}
int main(int argc, char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%zu %zu\n",body-strings-begin,count-body-(arc_allocations-strings));
    return status || !begin || !strings || arc_live;
}
'''
        exe = self.exe.with_name("storage")
        if not exe.exists():
            subprocess.run(["cc", "-std=c17", "-I.", "-x", "c", "-", "-o", exe],
                           input=source.encode(), check=True)
        kind = "LIQUID METAL" if mutable else "STAY HERE"
        body = "".join(f"    {kind} SLOT_{i} = {i}\n    STAY HERE _ = SLOT_{i}\n" for i in range(512))
        self.source.write_text("IT'S SHOWTIME\n" + body)
        return tuple(map(int, subprocess.check_output([exe, "check-arnie", ".", self.source]).split()))

    def test_scalar_publication(self):
        for mutable in (False, True):
            with self.subTest(mutable=mutable):
                _, body = self.storage(mutable)
                self.assertGreater(body, 0)
                self.assertLess(body, 128)

    def test_scalar_facts(self):
        start = "IT'S SHOWTIME\n    STAY HERE FIXED = 42\n    LIQUID METAL COPY = FIXED\n"
        for line, code in (("FIXED += 1", b"E013"), ("TALK TO THE HAND COPY / (FIXED - 42)", b"E012")):
            self.source.write_text(start + "    " + line + "\n    TALK TO THE HAND COPY\n")
            bad = subprocess.run(["build/arnie", "check", self.source], capture_output=True)
            self.assertEqual(bad.returncode, 1, bad)
            self.assertIn(code, bad.stderr)
        self.source.write_text(start + "    COPY += 1\n    TALK TO THE HAND COPY\n")
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"43\n")

    def test_pending_storage(self):
        for mutable in (False, True):
            with self.subTest(mutable=mutable):
                resolution, _ = self.storage(mutable)
                self.assertGreater(resolution, 0)
                self.assertLess(resolution, 256)

    def test_pending_visibility(self):
        start = ("LEARN IT WELL PAIR(LEFT: int, RIGHT: int) (int, int)\n"
                 "    TAKE IT BACK LEFT, RIGHT\n\nIT'S SHOWTIME\n")
        line = "    STAY HERE A, B = PAIR(12, 34)\n"
        use = "    TALK TO THE HAND A\n    TALK TO THE HAND B\n"
        self.source.write_text(start + line + use)
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"12\n34\n")
        for bad, code in ((line.replace("12", "A"), "E007"), (line.replace("34", "B"), "E007"),
                          (line.replace("A, B", "A, A"), "E009")):
            self.source.write_text(start + bad + use)
            result = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
            self.assertEqual(result.returncode, 1)
            message = json.loads(result.stderr)
            self.assertEqual((message["code"], message["line"]), (code, 5))

    def test_keyword_work(self):
        # Count initial-byte reads on constant strings through the first scan.
        # Instrument a private copy, leaving both translations untouched.
        text = Path("seed/scanner.c").read_text()
        signature = "static int64_t at_byte(String *s, int64_t i, int line) {"
        self.assertEqual(text.count(signature), 1)
        instrumented = text.replace(signature, "static size_t initials;\n" + signature +
                                    "\nif (!i && !s->refs) ++initials;")
        wrapper = r'''
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.TARGET_NAMES")) printf("%zu\n",initials);
}
int main(int argc,char **argv) {
    checker_observe = observe;
    return checker(argc,argv) || arc_live;
}
'''
        exe = self.exe.with_name("initials")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=(instrumented + wrapper).encode(), check=True)
        names = [f"{letter}ITEM" for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
        self.source.write_text("IT'S SHOWTIME\n" +
                               "".join(f"    STAY HERE {x} = 1\n" for x in names) +
                               "".join(f"    STAY HERE _ = {x}\n" for x in names))
        initials = int(subprocess.check_output([exe, "check-arnie", ".", self.source]))
        self.assertGreater(initials, 0)
        self.assertLess(initials, 10 * (1 + 4 * len(names)))

        # Expansion rescans nested fragments but uses the same vocabulary.
        self.source.write_text("IT'S SHOWTIME\n    STAY HERE X = 1\n" +
                               '    TALK TO THE HAND "value {X}"\n' * 128)
        before, after = map(int, subprocess.check_output([exe, "check-arnie", ".", self.source]).split())
        self.assertLess(after - before, 128 * 10)

    def test_keyword_vocabulary(self):
        words = [entry["keyword"] for entry in json.loads(Path("docs/keywords.json").read_bytes())]
        words += ["int", "float", "bool", "string", "bytes", "void", "self", "in", "for"]
        for word in words:
            for spelling, kind in [(word, "KEYWORD"), (word.split()[0].split("'")[0] + "_COUNT", "NAME")]:
                self.source.write_bytes(spelling.encode() + b"\r\n")
                tokens = subprocess.check_output(["build/arnie", "tokens", self.source], text=True)
                self.assertEqual(tokens.splitlines()[0], f"{kind} 0 {len(spelling)}")

    @classmethod
    def token_counts(cls, body, header=""):
        # Read each generated token projection in a private observer build.
        # Unlike timings this includes the same work on busy and idle systems.
        if not hasattr(cls, "reader"):
            source = Path("seed/scanner.c").read_text()
            marker = " = ((ASYNTAX_46_TOKEN *)"
            instrumented = "".join(("++reads; " if marker in line else "") + line
                                   for line in source.splitlines(True))
            wrapper = r'''
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase) {printf("%s %zu\n",phase,reads);reads=0;}
}
int main(int argc,char **argv) {
    checker_observe = observe;
    int status = checker(argc,argv);
    observe("body",0);
    return status || arc_live;
}
'''
            exe = cls.exe.with_name("reads")
            subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                           input=("#include <stddef.h>\nstatic size_t reads;\n" +
                                  instrumented + wrapper).encode(), check=True)
            cls.reader = exe
        cls.source.write_text(header + "IT'S SHOWTIME\n" + body)
        output = subprocess.check_output([cls.reader, "check-arnie", ".", cls.source], text=True)
        counts = {}
        for line in output.splitlines():
            phase, value = line.split()
            counts[phase] = counts.get(phase, 0) + int(value)
        return counts

    def test_resolution_reads(self):
        n = 512
        for body, limit in [
            ("".join(f"    STAY HERE X_{i} = {i}\n    STAY HERE _ = X_{i}\n" for i in range(n)), 115),
            ('    STAY HERE X = 1\n' + '    TALK TO THE HAND "case {X}"\n' * n, 110),
        ]:
            with self.subTest(limit=limit):
                reads = self.token_counts(body)["SYNTAX.PROJECT_BODIES"]
                self.assertGreater(reads, n)
                self.assertLess(reads, n * limit)

    def test_parser_reads(self):
        n = 512
        for body, limit in [
            ("".join(f"    STAY HERE X_{i} = {i}\n    STAY HERE _ = X_{i}\n" for i in range(n)), 52),
            ('    STAY HERE X = 1\n' + '    TALK TO THE HAND "case {X}"\n' * n, 54),
        ]:
            with self.subTest(limit=limit):
                counts = self.token_counts(body)
                # A second spelling pass starts only after expansion.
                reads = counts["SYNTAX.TARGET_NAMES"] + counts["SYNTAX.PROJECT"]
                self.assertGreater(reads, n)
                self.assertLess(reads, n * limit)

    def test_parser_diagnostics(self):
        self.source.write_bytes(b"IT'S SHOWTIME\n    TALK TO THE HAND (1 + )\n")
        result = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stdout or result.stderr)
        self.assertEqual([error[key] for key in ("code", "message", "start", "end")],
                         ["E003", "expected expression", 40, 41])
        dump = subprocess.run(["build/arnie", "parse", self.source], capture_output=True)
        self.assertEqual(dump.returncode, 1)
        self.assertEqual(dump.stdout, b"0 INT 36 37 0\n1 entry 0 42 0\n")
        self.assertEqual(dump.stderr, b"expected expression at byte 40\n")

    def test_fragment_storage(self):
        # Compare capacity changes from parse entry until project indexing.
        # Plain strings need no second token buffer. A simple interpolation
        # should only allocate the scanner's fragment, stack and output.
        text = Path("seed/scanner.c").read_text()
        wrapper = r'''
#undef main
static size_t initial;
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PARSE_PROJECT")) initial = list_capacity_changes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT")) printf("%zu\n",list_capacity_changes-initial);
}
int main(int argc,char **argv) {
    checker_observe = observe;
    return checker(argc,argv) || arc_live;
}
'''
        exe = self.exe.with_name("growth")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-DARNIE_LIST_STATS",
                        "-x", "c", "-", "-o", exe], input=(text + wrapper).encode(), check=True)
        def growth(expr):
            self.source.write_text("IT'S SHOWTIME\n    STAY HERE X = 1\n    TALK TO THE HAND X\n" +
                                   f"    TALK TO THE HAND {expr}\n" * 512)
            result = subprocess.run([exe, "check-arnie", ".", self.source],
                                    check=True, capture_output=True)
            return int(result.stdout)
        for literal in ('"text"', r'"escaped \{X\}"'):
            with self.subTest(literal=literal):
                self.assertEqual(growth(literal), growth("1"))
        self.assertLess(growth('"value {X}"'), 512 * 3 + 32)
        # Rebase each simple fragment directly into the output.
        self.assertLess(growth('"value {X + 1}"'), 512 * 3 + 32)

    def test_fragment_spans(self):
        body = ("IT'S SHOWTIME\r\n    STAY HERE X = 3\r\n"
                '    TALK TO THE HAND "first {X} then {"inner {X}"} end {X + 1}"\r\n')
        self.source.write_bytes(body.encode())
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]),
                         b"first 3 then inner 3 end 4\n")
        bad = body.replace("inner {X}", "inner {UNKNOWN}")
        self.source.write_bytes(bad.encode())
        result = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stderr)
        offset = bad.index("UNKNOWN")
        self.assertEqual((error["code"], error["start"], error["end"]), ("E007", offset, offset + 7))

    def test_expression_reads(self):
        n = 512
        for body, limit in [
            ("".join(f"    STAY HERE X_{i} = {i}\n    STAY HERE _ = X_{i}\n" for i in range(n)), 32),
            ('    STAY HERE X = 1\n' +
             '    TALK TO THE HAND "first {X} then {"inner {X}"} end {X + 1}"\n' * n, 200),
        ]:
            with self.subTest(limit=limit):
                reads = self.token_counts(body)["body"]
                self.assertGreater(reads, n)
                self.assertLess(reads, n * limit)

    def test_expression_boundaries(self):
        self.source.write_text("IT'S SHOWTIME\n    STAY HERE X = 6\n" +
                               '    TALK TO THE HAND "{X}" == "6"\n'
                               '    TALK TO THE HAND (X - -2) * 3 - 4 - 1\n'
                               '    TALK TO THE HAND [X - 1, X][1]\n')
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]),
                         b"AFFIRMATIVE\n19\n6\n")
        for expr, name, code in [('"{1 / 0}"', "1 / 0", "E012"),
                                 ('"{[1]}"', "[1]", "E010"),
                                 ('"{9223372036854775808}"', "9223372036854775808", "E011")]:
            body = f"IT'S SHOWTIME\n    TALK TO THE HAND {expr}\n"
            self.source.write_text(body)
            result = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
            self.assertEqual(result.returncode, 1)
            error = json.loads(result.stderr)
            pos = body.index(name)
            self.assertEqual((error["code"], error["start"], error["end"]), (code, pos if code == "E010" else pos + len(name), pos + len(name)))

    def test_token_retention(self):
        # Count live payload capacity, including spare slots, separately from
        # growth requests. Parse and expansion briefly need both lists.
        source = Path("seed/scanner.c").read_text()
        tag = int(source.split("enum { tagASYNTAX_46_TOKEN = ")[1].split()[0])
        counter = """
static size_t current_tokens, peak_tokens, requested_tokens, body_tokens;
static void capacity_event(int type, size_t width, size_t old, size_t next) {
    if (type != TAG) return;
    current_tokens -= old * width;
    current_tokens += next * width;
    requested_tokens += next * width;
    if (current_tokens > peak_tokens) peak_tokens = current_tokens;
}
""".replace("TAG", str(tag))
        hooks = {
            "static void arcList(List a, int retain) {": counter,
            "free(s->items);\n        free(s);": "capacity_event(s->type,s->width,s->capacity,0);",
            "Storage *s = arnie_request": "capacity_event(type,width,0,capacity);",
            "s->capacity = capacity;": "capacity_event(type,width,s->capacity,capacity);",
        }
        for marker, prefix in hooks.items():
            self.assertEqual(source.count(marker), 1)
            source = source.replace(marker, prefix + marker)
        source += r'''
#undef main
static void observe(const char *phase,size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) body_tokens = current_tokens;
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%zu %zu %zu\n",body_tokens,peak_tokens,requested_tokens);
    return status || arc_live || current_tokens;
}
'''
        exe = self.exe.with_name("retained")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        self.source.write_text("IT'S SHOWTIME\n    STAY HERE X = 1\n" +
                               '    TALK TO THE HAND "case {X}"\n' * 512)
        root = Path("src/scanner.arn")
        modules = [arg for f in sorted(root.with_name("SYNTAX").glob("*.arn"))
                   for arg in ("SYNTAX", f)]
        for path, imported in ((self.source, []), (root, modules)):
            with self.subTest(path=path):
                output = subprocess.check_output([exe, "check-arnie", ".", path, *imported])
                body, peak, requested = map(int, output.split())
                self.assertGreater(body, 0)
                self.assertLess(peak, requested)
                self.assertLess(body * 10, peak * 9)

        # Hold scan order fixed, including a root with no interpolations.
        # By the final expansion only a small tail of original buffers should
        # remain. Count capacity at every growth, including transient overlap.
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            self.source.write_text("I HAVE DETAILED FILES LIB\n\nIT'S SHOWTIME\n"
                                   "    TALK TO THE HAND LIB.F0(42)\n")
            paths = []
            for i in range(8):
                mod = base / f"part{i}.arn"
                mod.write_text(f"## Report a value.\nTURN IT ON LEARN IT WELL F{i}(X: int) int\n" +
                               '    STAY HERE _ = "case {X}"\n' * 256 +
                               "    TAKE IT BACK X\n")
                paths.extend(["LIB", mod])
            out = subprocess.check_output([exe, "check-arnie", ".", self.source, *paths])
            body, peak, requested = map(int, out.split())
            self.assertGreater(peak, body)
            self.assertLess(peak, requested)
            self.assertLess(peak, body + body // 10)

    def test_root_profiles(self):
        for unit, action in (("scanner", "emit-c"), ("driver", "driver-c")):
            with self.subTest(unit=unit):
                root = Path("src", unit + ".arn")
                files = [root]
                if unit == "scanner":
                    files.extend(root.with_name("SYNTAX").glob("*.arn"))
                report = subprocess.run(["build/arnie", action, root, "--profile"], capture_output=True)
                self.assertEqual(report.returncode, 0, report.stderr)
                self.assertEqual(report.stdout, Path("seed", unit + ".c").read_bytes())
                metrics = json.loads(report.stderr)
                self.assertEqual(metrics["files"], len(files))
                self.assertEqual(metrics["source_bytes"], sum(p.stat().st_size for p in files))
                self.assertEqual(list(metrics["phases"]), ["collect", "bodies"])
                for phase in metrics["phases"].values():
                    self.assertGreater(phase["allocations"], 0)
                    self.assertGreaterEqual(phase["requested_bytes"], phase["allocations"])
                    self.assertGreater(phase["peak_rss_bytes"], 0)
                    self.assertGreaterEqual(phase["elapsed_ns"], 0)
        self.source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND UNKNOWN\n")
        cmd = ["build/arnie", "emit-c", self.source]
        plain = subprocess.run(cmd, capture_output=True)
        measured = subprocess.run([*cmd, "--profile"], capture_output=True)
        self.assertEqual((plain.returncode, measured.returncode), (1, 1))
        self.assertEqual(plain.stdout + measured.stdout, b"")
        self.assertIn(b"E007", plain.stderr)
        self.assertEqual(plain.stderr, measured.stderr)

    def test_format_comparison(self):
        # Count single-character host reads in an otherwise unchanged compiler.
        text = Path("src/independent.c").read_text()
        marker = "int64_t driverFormat(void) {"
        self.assertEqual(text.count(marker), 1)
        instrumented = text.replace(marker, r'''
static size_t single_reads;
static int read_character(FILE *f) { ++single_reads; return fgetc(f); }
#undef fgetc
#define fgetc(f) read_character(f)
''' + marker)
        instrumented += r'''
#undef main
int main(int argc,char **argv) {
    (void)read_character;
    int status = host_main(argc,argv);
    fprintf(stderr,"reads=%zu\n",single_reads);
    return status;
}
'''
        exe = self.exe.with_name("compare")
        subprocess.run(["cc", *shlex.split(os.getenv("CFLAGS", "")), "-std=c17", "-Isrc",
                        "-Dmain=host_main", "build/arnie-scanner.o", "build/arnie-driver.o",
                        "-x", "c", "-", "-o", exe], input=instrumented.encode(), check=True)
        prefix = b"IT'S SHOWTIME\n    TALK TO THE HAND 42\n"
        for size in (8191, 8192, 8193, 32768):
            with self.subTest(size=size):
                canonical = prefix + b"    # " + b"x" * (size - len(prefix) - 7) + b"\n"
                self.assertEqual(len(canonical), size)
                for version in (canonical, canonical[:-1], canonical[:-1] + b"  \n", canonical + b"\n"):
                    self.source.write_bytes(version)
                    result = subprocess.run([exe, "fmt", self.source, "--check"], capture_output=True)
                    self.assertEqual(result.returncode, int(version != canonical), result.stderr)
                    self.assertEqual(self.source.read_bytes(), version)
                    if version != canonical:
                        self.assertIn(b"needs formatting", result.stderr)
                    self.assertIn(b"reads=0\n", result.stderr)

    def test_formatter_output_stream(self):
        # The driver exclusively owns its temporary file while rendering.
        # Count per-character locking calls through the actual host header.
        probe = r'''
#define _DARWIN_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
static size_t locked;
static int locked_byte(int c, FILE *f) { ++locked; return fputc(c,f); }
#undef fputc
#define fputc(c,f) locked_byte(c,f)
#define main host_main
#include "src/independent.c"
#undef main
int main(int argc,char **argv) {
    (void)locked_byte;
    int status=host_main(argc,argv);
    fprintf(stderr,"locked=%zu\n",locked);
    return status;
}
'''
        exe = self.exe.with_name("write")
        subprocess.run(["cc", *shlex.split(os.getenv("CFLAGS", "")), "-std=c17", "-I.",
                        "build/arnie-scanner.o", "build/arnie-driver.o", "-x", "c", "-", "-o", exe],
                       input=probe.encode(), check=True)
        start = b"IT'S SHOWTIME\n"
        line = '    TALK TO THE HAND "Zoë {1 + 2}"\n'.encode()
        canonical = start + line * 512
        original = canonical.replace(b"1 + 2", b"1+2")
        self.source.write_bytes(original)
        result = subprocess.run([exe, "fmt", self.source, "--stdout"], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, canonical)
        self.assertEqual(self.source.read_bytes(), original)
        self.assertIn(b"locked=0\n", result.stderr)

    def test_layout_visits(self):
        # Keep the same forward nominal declarations. Only the body grows.
        header = ("WHAT'S IN THIS BOX\n    ITEM: CELL\n\n"
                  "WHAT'S IN THIS CELL\n    VALUE: int\n\n")
        counts = []
        for n in (4, 516):
            body = "".join(f"    STAY HERE T_{i} = {i}\n    STAY HERE _ = T_{i}\n" for i in range(n))
            counts.append(self.token_counts(body, header)["SYNTAX.PROJECT_BODIES"])
        delta = counts[1] - counts[0]
        self.assertGreater(delta, 0)
        self.assertLess(delta, 512 * 75)

    def test_layout_references(self):
        source = ("WHAT'S IN THIS BOX\n    ITEM: CELL\n\n"
                  "WHAT'S IN THIS CELL\n    VALUE: int\n\n"
                  "IT'S SHOWTIME\n    STAY HERE RESULT: int? = 42\n"
                  "    WHAT IF THIS IS A DREAM RESULT != NO CHANCE\n"
                  "        TALK TO THE HAND BOX(ITEM = CELL(VALUE = RESULT)).ITEM.VALUE\n")
        self.source.write_text(source)
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"42\n")
        for example in ("interfaces", "checked"):
            path = Path("examples", example + ".arn")
            output = subprocess.check_output(["build/arnie", "run", path])
            self.assertEqual(output, Path("tests/output", example + ".txt").read_bytes())

    def test_signature_visits(self):
        header = "LEARN IT WELL MAKE() int\n    TAKE IT BACK 42\n\n"
        n = 512
        body = "".join(f"    STAY HERE ID_{i} = {i}\n    STAY HERE _ = ID_{i}\n" for i in range(n))
        reads = self.token_counts(body + "    TALK TO THE HAND MAKE()\n", header)
        self.assertGreater(reads["SYNTAX.PROJECT_BODIES"], n)
        self.assertLess(reads["SYNTAX.PROJECT_BODIES"], 32 * n)

    def test_header_boundaries(self):
        # A preceding body with arithmetic must not hide the next one's first
        # operator or move the diagnostic into a neighbouring function.
        header = ("LEARN IT WELL BEFORE(V: int) int\n    TAKE IT BACK V + 1\n\n"
                  "LEARN IT WELL AFTER(V: int) int\n    STAY HERE ZERO = 0\n"
                  "    WHAT IF THIS IS A DREAM V > 0\n        TAKE IT BACK V / ZERO\n"
                  "    TAKE IT BACK 42\n\nIT'S SHOWTIME\n    TALK TO THE HAND AFTER(BEFORE(0))\n")
        self.source.write_text(header)
        result = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stderr)
        point = header.index("/ ZERO") + len("/ ZERO")
        self.assertEqual((error["code"], error["start"], error["end"]), ("E012", point, point))
        self.source.write_text(header.replace("ZERO = 0", "ZERO = 1"))
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"1\n")

    def test_local_payloads(self):
        # Count capacity bytes for map values during resolution, ignoring
        # keys and hash slots. Include shared and measured collision paths.
        signature = "static Map map_copy(Map m, size_t skip, size_t capacity, size_t width, int type) {"
        source = Path("seed/scanner.c").read_text()
        self.assertEqual(source.count(signature), 1)
        source = source.replace(signature, "static size_t payload;\n" + signature +
                                "\npayload += capacity * width;")
        source += r'''
#undef main
static size_t initial;
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT")) initial = payload;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) printf("%zu\n",payload-initial);
}
int main(int argc,char **argv) {
    checker_observe=observe;
    return checker(argc,argv) || arc_live;
}
'''
        exe = self.exe.with_name("payload")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        for action in ("check-arnie", "check-stats"):
            with self.subTest(action=action):
                measured = []
                for n in (512, 1024):
                    body = "".join(f"    STAY HERE VAR_{i} = {i}\n    STAY HERE _ = VAR_{i}\n"
                                   for i in range(n))
                    self.source.write_text("IT'S SHOWTIME\n" + body)
                    out = subprocess.check_output([exe, action, ".", self.source])
                    measured.append(int(out.splitlines()[0]))
                self.assertGreater(measured[1], measured[0])
                self.assertLess(measured[1] - measured[0], 512 * 40)

    def test_retained_spelling(self):
        # Measure peak live strings only during resolution. The decoded use
        # should die after lookup. Explicit stats also retain a bucket key.
        source = Path("seed/scanner.c").read_text()
        marker = "++arc_live;"
        self.assertEqual(source.count(marker), 1)
        source = "static int indexing; static unsigned long peak;\n" + source.replace(
            marker, marker + "\nif (indexing && arc_live > peak) peak = arc_live;")
        source += r'''
#undef main
static void observe(const char *phase,size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT")) indexing = 1;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) {
        indexing = 0;
        printf("%lu\n",peak);
    }
}
int main(int argc,char **argv) {
    checker_observe=observe;
    return checker(argc,argv) || arc_live;
}
'''
        exe = self.exe.with_name("spellings")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        n = 512
        body = "".join(f"    STAY HERE LONG_LOCAL_{i} = {i}\n" for i in range(n))
        uses = "".join(f"    STAY HERE _ = LONG_LOCAL_{i}\n" for i in range(n))
        self.source.write_text("IT'S SHOWTIME\n" + body + uses)
        for action, expected in (("check-arnie", n), ("check-stats", 2 * n)):
            with self.subTest(action=action):
                out = subprocess.check_output([exe, action, ".", self.source])
                peak = int(out.splitlines()[0])
                self.assertGreaterEqual(peak, expected)
                self.assertLess(peak, expected + 128)

    def test_matched_reads(self):
        n = 512
        source = "".join(f"    STAY HERE V_{i} = {i}\n    STAY HERE _ = V_{i}\n" for i in range(n))
        reads = self.token_counts(source)["SYNTAX.PROJECT"]
        self.assertGreater(reads, n)
        self.assertLess(reads, n * 30)

    def test_matched_dumps(self):
        valid = b"IT'S SHOWTIME\n    STAY HERE X = -1\n    TALK TO THE HAND X\n"
        self.source.write_bytes(valid)
        head = b"0 NAME 28 29 0\n1 target 28 29 0\n"
        self.assertEqual(subprocess.check_output(["build/arnie", "parse", self.source]),
                         head + b"2 INT 33 34 2\n3 unary- 32 34 2\n4 bind 18 34 0\n"
                                b"5 NAME 56 57 5\n6 print 39 57 5\n7 entry 0 58 0\n8 module 0 58 0\n")
        self.source.write_bytes(valid.replace(b" -1", b"").replace(b"HAND X", b"HAND 2"))
        bad = subprocess.run(["build/arnie", "parse", self.source], capture_output=True, timeout=10)
        self.assertEqual((bad.returncode, bad.stderr), (1, b"expected expression at byte 31\n"))
        self.assertEqual(bad.stdout, head + b"2 INT 53 54 2\n3 print 36 54 2\n4 entry 0 55 0\n")
        checked = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
        self.assertEqual(checked.returncode, 1)
        error = json.loads(checked.stderr)
        self.assertEqual((error["code"], error["start"], error["end"]), ("E004", 31, 31))

    def test_cursor_storage(self):
        # Track ownership of the token list itself. A parser position change
        # should not acquire another owner of every file's input buffer.
        text = Path("seed/scanner.c").read_text()
        token_type = int(text.split("enum { tagASYNTAX_46_TOKEN = ")[1].split()[0])
        marker = "static void arcList(List a, int retain) {"
        self.assertEqual(text.count(marker), 1)
        instrumented = text.replace(marker, "static size_t token_retains;\n" + marker +
                                    f"\nif (retain && a.store && a.store->type == {token_type}) ++token_retains;")
        wrapper = r'''
#undef main
static size_t begin;
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PARSE_PROJECT")) begin = token_retains;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT")) printf("%zu\n",token_retains-begin);
}
int main(int argc,char **argv) {
    checker_observe=observe;
    return checker(argc,argv) || arc_live;
}
'''
        exe = self.exe.with_name("cursor")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=(instrumented + wrapper).encode(), check=True)
        for statement in ("    STAY HERE _ = 1\n", "    TALK TO THE HAND (1 + 2) * 3\n"):
            with self.subTest(statement=statement):
                totals = []
                for n in (1, 512):
                    self.source.write_text("IT'S SHOWTIME\n" + statement * n)
                    out = subprocess.check_output([exe, "check-arnie", ".", self.source])
                    totals.append(int(out))
                self.assertGreater(totals[0], 0)
                self.assertEqual(totals[0], totals[1])

    def test_cursor_copies(self):
        text = Path("seed/scanner.c").read_text()
        cursor = "ASYNTAX_46_PARSE_95_CURSOR"
        marker = f"static void arc{cursor}({cursor} x,int mode){{"
        self.assertEqual(text.count(marker), 1)
        instrumented = text.replace(marker, "static size_t copies;\n" + marker +
                                    "if(mode) ++copies;")
        wrapper = r'''
#undef main
int main(int argc, char **argv) {
    int status = checker(argc,argv);
    printf("%zu\n", copies);
    return status || arc_live;
}
'''
        exe = self.exe.with_name("cursor-copies")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=(instrumented + wrapper).encode(), check=True)
        n = 512
        self.source.write_text("IT'S SHOWTIME\n" +
                               "".join(f"    STAY HERE V{i} = {i}\n    STAY HERE _ = V{i}\n" for i in range(n)))
        copies = int(subprocess.check_output([exe, "check-arnie", ".", self.source]))
        self.assertGreater(copies, n)
        self.assertLess(copies, 76 * n)

    def test_guide_diagnostics(self):
        guide = Path("docs/guide.md").read_text()
        replacement = guide.split("change line 11 to print `")[1].split("`")[0]

        def example(name):
            return Path("examples", name + ".arn").read_text()

        lines = example("proofs").splitlines(keepends=True)
        cases = [
            (example("provenance").replace("HAND LEFT", "HAND " + replacement),
             "E010", 297, 302, [(207, 213), (216, 224)]),
            (example("diagnostics").replace(", 2)", ", NEGATIVE)"),
             "E010", 120, 128, [(30, 35)]),
            (example("bindings").replace("INTEGER", "int"), "E004", 28, 31, []),
            (example("forward").split("WHAT'S IN THIS BOX")[0], "E017", 39, 39, []),
            ("".join(lines[:12] + lines[13:]), "E010", 345, 350, [(305, 310)]),
            (example("proofs").replace("ERR ==", "ERR !="),
             "E010", 236, 241, [(143, 146), (149, 155)]),
        ]
        for source, code, start, end, related in cases:
            with self.subTest(code=code, start=start):
                self.source.write_text(source)
                result = subprocess.run(["build/arnie", "check", self.source, "--json"],
                                        capture_output=True)
                self.assertEqual(result.returncode, 1)
                error = json.loads(result.stderr)
                self.assertEqual((error["code"], error["start"], error["end"]),
                                 (code, start, end))
                self.assertEqual([(r["start"], r["end"]) for r in error["related"]], related)

    def test_read_probes(self):
        # Count logical lookups, independent of the runtime hash and collisions.
        marker = "static int map_get(Map m, String *key, void *out) {"
        source = Path("seed/scanner.c").read_text()
        self.assertEqual(source.count(marker), 1)
        source = source.replace(marker, "static size_t queries;\n" + marker + " ++queries;")
        source += r'''
#undef main
static size_t initial;
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT")) initial = queries;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) printf("%zu\n",queries-initial);
}
int main(int argc,char **argv) {
    checker_observe=observe;
    return checker(argc,argv) || arc_live;
}
'''
        exe = self.exe.with_name("queries")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        n = 512
        declarations = "".join(f"    STAY HERE VAR_{i} = {i}\n" for i in range(n))
        reads = "".join(f"    STAY HERE _ = VAR_{i}\n" for i in reversed(range(n)))
        self.source.write_text("IT'S SHOWTIME\n" + declarations + reads + reads)
        for action in ("check-arnie", "check-stats"):
            with self.subTest(action=action):
                out = subprocess.check_output([exe, action, ".", self.source])
                queries = int(out.splitlines()[0])
                self.assertGreaterEqual(queries, n)
                self.assertLess(queries, 7 * n)

    def test_resolution_peak(self):
        # Charge all live token buffers and map arrays, including spare slots
        # and the transient overlap when a table grows.
        source = Path("seed/scanner.c").read_text()
        token = int(source.split("enum { tagASYNTAX_46_TOKEN = ")[1].split()[0])
        source = f"#define TOKEN_ID {token}\n" + r'''
#include <stddef.h>
static size_t maps, tokens, peak, at_entry;
static int resolving;
static void sample(void) {
    if (resolving && maps + tokens > peak) peak = maps + tokens;
}
''' + source
        events = {
            "Storage *s = arnie_request": "if(type==TOKEN_ID) tokens+=capacity*width; sample();",
            "s->capacity = capacity;":
                "if(s->type==TOKEN_ID) tokens+=(capacity-s->capacity)*s->width; sample();",
            "free(s->items);\n        free(s);":
                "if(s->type==TOKEN_ID) tokens-=s->capacity*s->width;",
            "size_t prefix = skip":
                "maps+=sizeof *s+capacity*(width+sizeof *s->keys+2*sizeof *s->slots); sample();",
            "free(s->keys);":
                "maps-=sizeof *s+s->capacity*(s->width+sizeof *s->keys+2*sizeof *s->slots);",
        }
        for marker, event in events.items():
            self.assertEqual(source.count(marker), 1)
            source = source.replace(marker, event + "\n" + marker)
        source += r'''
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (!phase) return;
    resolving = !strcmp(phase,"SYNTAX.PROJECT");
    if (resolving) { at_entry=tokens; sample(); }
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%zu %zu\n",at_entry,peak);
    return status || arc_live || maps || tokens;
}
'''
        exe = self.exe.with_name("overlap")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        n = 1024
        declarations = [f"    STAY HERE VAR_{i} = {i}\n" for i in range(n)]
        reads = [f"    TALK TO THE HAND VAR_{i}\n" for i in range(n)]
        for interleaved in (False, True):
            body = "".join(a + b for a, b in zip(declarations, reads)) if interleaved else (
                "".join(declarations) + "".join(reads) * 2)
            self.source.write_text("IT'S SHOWTIME\n" + body)
            for action in ("check-arnie", "check-stats"):
                with self.subTest(action=action, interleaved=interleaved):
                    out = subprocess.check_output([exe, action, ".", self.source])
                    entry, peak = map(int, out.splitlines()[-1].split())
                    self.assertGreater(entry, n * 24)
                    self.assertGreater(peak, entry + n * 32)
                    self.assertLess(peak, entry + n * 60)

    def test_read_scope_identity(self):
        header = ("IT'S SHOWTIME\n    STAY HERE A = 1\n    STAY HERE B = 2\n"
                  "    STAY HERE C = 3\n    TALK TO THE HAND C\n")
        child = ("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                 "        STAY HERE D = 4\n        TALK TO THE HAND D\n")
        for missing in (None, "A", "B"):
            with self.subTest(missing=missing):
                body = header + child
                if missing != "A":
                    body += "        TALK TO THE HAND A\n"
                body += child
                if missing != "B":
                    body += "    TALK TO THE HAND B\n"
                self.source.write_text(body)
                result = subprocess.run(["build/arnie", "check", self.source, "--json"],
                                        capture_output=True)
                self.assertEqual(result.returncode, int(missing is not None))
                if missing:
                    point = body.index(missing + " =")
                    error = json.loads(result.stderr)
                    self.assertEqual((error["code"], error["start"], error["end"]),
                                     ("E014", point, point + 1))

    def test_probe_ownership(self):
        marker = "static void arcMap(Map m, int retain) {"
        source = Path("seed/scanner.c").read_text()
        self.assertEqual(source.count(marker), 1)
        source = source.replace(marker, "static size_t owners;\n" + marker +
                                " if (retain) ++owners;")
        source += r'''
#undef main
static size_t initial;
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT")) initial = owners;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) printf("%zu\n",owners-initial);
}
int main(int argc,char **argv) {
    checker_observe=observe;
    return checker(argc,argv) || arc_live;
}
'''
        exe = self.exe.with_name("probe-ownership")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        for nested in (False, True):
            with self.subTest(nested=nested):
                prefix = "IT'S SHOWTIME\n    STAY HERE V = 1\n"
                if nested:
                    prefix += ("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                               "        STAY HERE W = V\n        TALK TO THE HAND W\n")
                read = ("        " if nested else "    ") + "TALK TO THE HAND V\n"
                counts = []
                for n in (1, 512):
                    self.source.write_text(prefix + read * n)
                    out = subprocess.check_output([exe, "check-arnie", ".", self.source])
                    counts.append(int(out))
                self.assertGreater(counts[0], 0)
                # At most one owner for a saved parent frame, none for the active map.
                self.assertLessEqual(counts[1] - counts[0], 511 if nested else 0)

    def test_fragment_reallocations(self):
        # Count growth of token buffers while expanding interpolation, including
        # any small temporary expression lists. Ignore unrelated runtime lists.
        source = Path("seed/scanner.c").read_text()
        token = int(source.split("enum { tagASYNTAX_46_TOKEN = ")[1].split()[0])
        marker = "s->capacity = capacity;"
        self.assertEqual(source.count(marker), 1)
        source = "static int expanding, growth;\n" + source.replace(
            marker, marker + f" if (expanding && type == {token}) ++growth;")
        source += r'''
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase) expanding = !strcmp(phase,"SYNTAX.PARSE_PROJECT");
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%d\n",growth);
    return status || arc_live;
}
'''
        exe = self.exe.with_name("fragment-growth")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        for expression, limit in (('"value {X}"', 0), ('"value {X + 1}"', 1),
                                  ('"first {X} then {"inner {X}"} end {X + 1}"', 5)):
            with self.subTest(expression=expression):
                body = "IT'S SHOWTIME\n    STAY HERE X = 1\n"
                self.source.write_text(body + f"    TALK TO THE HAND {expression}\n" * 512)
                count = int(subprocess.check_output([exe, "check-arnie", ".", self.source]))
                self.assertGreater(count, 0)
                self.assertLess(count, 512 * limit + 32)

    def test_unexpanded_reads(self):
        n = 512
        for line, limit in (("    STAY HERE _ = 1", 9),
                            ('    TALK TO THE HAND "plain"', 6),
                            (r'    TALK TO THE HAND "escaped \{X\}"', 6)):
            with self.subTest(line=line):
                reads = self.token_counts((line + "\n") * n)["SYNTAX.PROJECT"]
                self.assertGreater(reads, n)
                self.assertLess(reads, n * limit)
        self.source.write_text("IT'S SHOWTIME\n    STAY HERE X = 42\n" +
                               r'    TALK TO THE HAND "\{X\} {X}"' + "\n")
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]),
                         b"{X} 42\n")

    def test_source_validation(self):
        # Count decoding of source buffers during scanning and expansion only.
        text = Path("seed/scanner.c").read_text()
        marker = "static OptString decode(String *s) {"
        self.assertEqual(text.count(marker), 1)
        text = text.replace(marker, "static int validating=1, checks;\n" + marker +
                            " if (validating) ++checks;")
        text += r'''
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase) validating = !strcmp(phase,"SYNTAX.PARSE_PROJECT");
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%d\n",checks);
    return status || arc_live;
}
'''
        exe = self.exe.with_name("validation")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=text.encode(), check=True)
        for label in ("plain", "café 🌍"):
            with self.subTest(label=label):
                self.source.write_text("IT'S SHOWTIME\n    STAY HERE X = 1\n" +
                                       ('    TALK TO THE HAND "' + label + ' {X} {"{X + 1}"}"\n') * 128)
                count = int(subprocess.check_output([exe, "check-arnie", ".", self.source]))
                self.assertEqual(count, int(not label.isascii()))
        for bad in (b"\xff", b"\xc0\xaf", b"\xe2", b"\0"):
            self.source.write_bytes(b"IT'S SHOWTIME\r\n" +
                                    b'    TALK TO THE HAND "value {"nested ' + bad + b'"}"\r\n')
            result = subprocess.run(["build/arnie", "check", self.source, "--json"],
                                    capture_output=True)
            self.assertEqual(result.returncode, 1)
            error = json.loads(result.stderr)
            self.assertEqual((error["code"], error["start"], error["end"]), ("E001", 15, 15))
            self.assertEqual(error["message"], "oversized line or NUL byte" if bad == b"\0"
                             else "invalid UTF-8")

    def test_statement_decoding(self):
        marker = "static OptString decode(String *s) {"
        text = Path("seed/scanner.c").read_text()
        self.assertEqual(text.count(marker), 1)
        text = text.replace(marker, "static int in_body, decodes;\n" + marker +
                            " if (in_body) ++decodes;")
        text += r'''
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) in_body=1;
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%d\n",decodes);
    return status || !in_body || arc_live;
}
'''
        exe = self.exe.with_name("statement-decodes")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=text.encode(), check=True)
        prefix = "IT'S SHOWTIME\n    LIQUID METAL N = 3\n    N = 7\n    TALK TO THE HAND N\n"
        for operand, cost in (("N", 1), ("7", 0), ('"label"', 0)):
            with self.subTest(operand=operand):
                counts = []
                for n in (1, 257):
                    self.source.write_text(prefix + f"    TALK TO THE HAND {operand}\n" * n)
                    out = subprocess.check_output([exe, "check-arnie", ".", self.source])
                    counts.append(int(out))
                self.assertEqual(counts[1] - counts[0], cost * 256)
        self.source.write_text(prefix)
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"7\n")

    def test_literal_reads(self):
        # A matched literal already has a kind. Preserve exact limits when
        # checking integer lengths and parsing a leading negative sign.
        n = 256
        for literal, limit in (("123", 7), ("-123", 11), ("0.125", 6)):
            with self.subTest(literal=literal):
                line = f"    TALK TO THE HAND {literal}\n"
                reads = self.token_counts(line * n)["body"]
                self.assertGreater(reads, n)
                self.assertLess(reads, (limit + 1) * n)
        for value in ("-9223372036854775809", "9223372036854775808", "9" * 310 + ".0"):
            body = f"IT'S SHOWTIME\n    TALK TO THE HAND {value}\n"
            self.source.write_text(body)
            result = subprocess.run(["build/arnie", "check", self.source, "--json"],
                                    capture_output=True)
            self.assertEqual(result.returncode, 1)
            error = json.loads(result.stderr)
            point = body.index(value) + len(value)
            self.assertEqual((error["code"], error["start"], error["end"]), ("E011", point, point))

    def test_body_unit_ownership(self):
        text = Path("seed/scanner.c").read_text()
        unit = "ASYNTAX_46_UNIT"
        context = "ASYNTAX_46_CHECK_95_CONTEXT"
        counters = {unit: "unit_acquires", context: "context_acquires"}
        text = "static int checking, unit_acquires, context_acquires;\n" + text
        for tag, count in counters.items():
            marker = f"static void arc{tag}({tag} x,int mode){{"
            self.assertEqual(text.count(marker), 1)
            text = text.replace(marker, marker + f"if(checking && mode) ++{count};")
        text += r'''
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) checking=1;
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%d %d\n",unit_acquires,context_acquires);
    return status || !checking || arc_live;
}
'''
        exe = self.exe.with_name("body-owners")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=text.encode(), check=True)
        n = 512
        for line, budget in (("    STAY HERE _ = N", 3), ("    TALK TO THE HAND N", 2)):
            with self.subTest(line=line):
                self.source.write_text("IT'S SHOWTIME\n    STAY HERE N = 1\n" +
                                       (line + "\n") * n)
                out = subprocess.check_output([exe, "check-arnie", ".", self.source])
                units, contexts = map(int, out.split())
                self.assertGreater(units, 0)
                self.assertLess(units, n * budget)
                self.assertLess(contexts, 8)

    def test_statement_head_reads(self):
        n = 512
        pairs = "".join(f"    STAY HERE N_{i} = {i}\n    STAY HERE _ = N_{i}\n"
                        for i in range(n))
        prints = "    STAY HERE N = 1\n" + "    TALK TO THE HAND N\n" * n
        for body, budget in ((pairs, 17), (prints, 6)):
            with self.subTest(budget=budget):
                reads = self.token_counts(body)["body"]
                self.assertGreater(reads, n)
                self.assertLess(reads, budget * n)
        header = ("LEARN IT WELL BOTH(N: int) (int, int)\n"
                  "    TAKE IT BACK N, N + 1\n\nIT'S SHOWTIME\n")
        self.source.write_text(header + "    STAY HERE A: int, B = BOTH(20)\n"
                               "    LIQUID METAL C: int = A\n    C += B\n"
                               "    TALK TO THE HAND C\n")
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"41\n")

    def test_block_metadata(self):
        # The arithmetic marker is installed before the body and remains
        # unchanged through a block, including annotated initializers.
        marker = "static int map_get(Map m, String *key, void *out) {"
        source = Path("seed/scanner.c").read_text()
        self.assertEqual(source.count(marker), 1)
        source = source.replace(marker, "static int checking, markers;\n" + marker +
                                ' if (checking && key->length==11 && '
                                '!memcmp(key->bytes,"@arithmetic",11)) ++markers;')
        source += r'''
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) checking=1;
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%d\n",markers);
    return status || !checking || arc_live;
}
'''
        exe = self.exe.with_name("arithmetic-markers")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        for suffix in ("", ": int"):
            with self.subTest(suffix=suffix):
                body = "".join(f"    STAY HERE N_{i}{suffix} = {i}\n    STAY HERE _ = N_{i}\n"
                               for i in range(256))
                self.source.write_text("IT'S SHOWTIME\n" + body)
                count = int(subprocess.check_output([exe, "check-arnie", ".", self.source]))
                self.assertEqual(count, 1)
        body = ("IT'S SHOWTIME\n    STAY HERE ZERO: int = 0\n"
                "    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                "        STAY HERE ALSO = ZERO\n        TALK TO THE HAND 1 / ALSO\n")
        self.source.write_text(body)
        result = subprocess.run(["build/arnie", "check", self.source, "--json"],
                                capture_output=True)
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stderr)
        self.assertEqual((error["code"], error["start"], error["end"]),
                         ("E012", len(body) - 1, len(body) - 1))

    def test_guide_divisor(self):
        guide = Path("docs/guide.md").read_text().split("## Check a divisor")[1].split("\n## ")[0]
        before, after = guide.split("In a copy, change ")[1].split("`")[1:4:2]
        source = Path("examples/quotient.arn").read_text()
        self.assertEqual(source.count(before), 1)
        edited = source.replace(before, after)
        self.source.write_text(edited)
        result = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stderr)
        self.assertEqual((error["code"], error["start"], error["end"]), ("E012", 110, 110))

    def test_replay_examples(self):
        # Keep the historical discovery inventory and its goldens paired.
        names = {p.stem for p in Path("tools/fixtures/examples").glob("*.arn")}
        self.assertEqual(names, {p.stem for p in Path("tests/output").glob("*.txt")})
        self.assertEqual(len(names), 109)

    def test_map_owners_example(self):
        expected = Path("tests/output/MAP_OWNERS/map_owners.txt").read_bytes()
        for mode, folder in (("uppercase", "examples/MAP_OWNERS"), ("legacy", "tests/fixtures/legacy")):
            with self.subTest(mode=mode):
                path = Path(folder, "map_owners.arn")
                self.assertTrue(path.is_file(), path)
                app = ["build/arnie", "--names=" + mode]
                subprocess.run([*app, "fmt", path, "--check"], check=True)
                self.assertEqual(subprocess.check_output([*app, "run", path]), expected)

    def test_regular_input_requests(self):
        # A regular input with a stable size can allocate its final payload
        # once. The observer sees every successful request, including resizes.
        wrapper = r"""
static void element_arc(int t,void *p,int m) { (void)t; (void)p; (void)m; abort(); }
#undef main
static size_t calls, total;
static void observe(const char *phase, size_t bytes) {
    if (!phase) { ++calls; total+=bytes; }
}
int main(int argc,char **argv) {
    (void)argc;
    checker_observe=observe;
    String path={.bytes=argv[1],.length=strlen(argv[1])};
    IoResult result=ioRead(&path);
    if (result.r1.Apresent || !result.r0->refs) return 1;
    printf("%zu %zu %zu\n",calls,total-sizeof(String)-1,result.r0->length);
    arc(result.r0,0);
    return arc_live || arc_allocations!=1;
}
"""
        for root in ("scanner", "driver"):
            source = Path("seed", root + ".c").read_text()
            source = source[:source.index("\n", source.index("static void ioStatus("))]
            exe = self.exe.with_name("regular-input")
            subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                           input=(source + wrapper).encode(), check=True)
            for n in (0, 128, 8192, 8193, 200000):
                with self.subTest(root=root, n=n):
                    self.source.write_bytes(b"a" * n)
                    data = subprocess.check_output([exe, self.source])
                    self.assertEqual(tuple(map(int, data.split())), (1, n, n))
            # A pipe reports no reliable size. Read beyond two growth steps.
            data = subprocess.check_output([exe, "/dev/stdin"], input=b"x" * 32769)
            requests, total, size = map(int, data.split())
            self.assertGreater(requests, 1)
            self.assertGreaterEqual(total, size)
            self.assertEqual(size, 32769)

    def test_input_storage(self):
        # Count real allocator requests and compare them with the observer.
        # The final string may resize its own buffer, but a separate copy
        # would require another fresh allocation while the input is live.
        for root in ("scanner", "driver"):
            source = Path("seed", root + ".c").read_text()
            source = source[:source.index("\n", source.index("static void ioStatus("))]
            source = r"""
#include <stdlib.h>
static size_t fresh, requested, observed;
static void *allocate(void *p, size_t n) {
    fresh += p == NULL;
    requested += n;
    return realloc(p,n);
}
#define malloc(n) allocate(NULL,n)
#define realloc(p,n) allocate(p,n)
""" + source + r"""
static void element_arc(int t,void *p,int m) { (void)t; (void)p; (void)m; abort(); }
#undef main
static void observe(const char *phase, size_t bytes) {
    if (!phase) observed+=bytes;
}
int main(int argc, char **argv) {
    (void)argc;
    checker_observe=observe;
    String path={.bytes=argv[1],.length=strlen(argv[1])};
    IoResult result=ioRead(&path);
    String *data=result.r0;
    size_t n=strtoul(argv[2],NULL,10);
    if (result.r1.Apresent || data->length!=n || data->bytes[n]) return 1;
    for (size_t i=0;i<n;i++) if ((unsigned char)data->bytes[i]!=(unsigned char)i) return 2;
    if (observed!=requested || observed<sizeof(String)+n+1) return 3;
    if (arc_allocations!=1 || arc_bytes!=sizeof(String)+n+1) return 4;
    arc(data,0);
    printf("%zu\n",fresh);
    return arc_live || arc_head || arc_bytes;
}
"""
            exe = self.exe.with_name("input")
            subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-DARNIE_ARC_STATS",
                            "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                            "-x", "c", "-", "-o", exe], input=source.encode(), check=True)
            for n in (0, 8191, 8192, 8193, 200000):
                with self.subTest(root=root, n=n):
                    self.source.write_bytes((bytes(range(256)) * (n // 256 + 1))[:n])
                    self.assertEqual(int(subprocess.check_output([exe, self.source, str(n)])), 1)

    def test_decoded_returns(self):
        # The successful decode and optional projection each acquire one
        # reference. Returning the projection through another call needs no more.
        self.source.write_text("""LEARN IT WELL INNER(DATA: bytes) string
    STAY HERE TEXT = string.decode(bytes.slice(DATA, 1, bytes.length(DATA)))
    WHAT IF THIS IS A DREAM TEXT != NO CHANCE
        TAKE IT BACK TEXT
    TAKE IT BACK "invalid"

LEARN IT WELL LABEL(DATA: bytes) string
    TAKE IT BACK INNER(DATA)

IT'S SHOWTIME
    TALK TO THE HAND LABEL(bytes.encode("_BLUE"))
""")
        for action in ("emit-c", "emit-ir"):
            with self.subTest(action=action):
                code = subprocess.check_output(["build/arnie", action, self.source])
                exe = self.exe.with_name("decoded")
                subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS",
                                "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                                "-x", "c", "-", "-o", exe], input=code, check=True)
                out = subprocess.run([exe], capture_output=True, check=True)
                self.assertEqual(out.stdout, b"BLUE\n")
                self.assertRegex(out.stderr, rb"^ARC allocations=1 live=0 live_bytes=0 retains=[12] releases=[23]\n$")

    def test_temporary_ownership(self):
        # One additional owner for the snapshot. A freshly returned map
        # already owns its reference when it enters a binding or assignment.
        self.source.write_text("""IT'S SHOWTIME
    LIQUID METAL M: {string: string} = {}
    STAY HERE LABEL = string.concat("HE", "LLO")
    M = map.put(M, LABEL, LABEL)
    STAY HERE SNAPSHOT = M
    M = map.put(M, LABEL, string.concat("BY", "E"))
    REPEAT VALUE in SNAPSHOT
        TALK TO THE HAND VALUE
    REPEAT VALUE in M
        TALK TO THE HAND VALUE
""")
        for action in ("emit-c", "emit-ir"):
            with self.subTest(action=action):
                code = subprocess.check_output(["build/arnie", action, self.source]).decode()
                marker = "static void arcMap(Map m, int retain) {"
                self.assertEqual(code.count(marker), 1)
                code = "static int acquired;\n" + code.replace(marker, marker + " acquired+=retain;")
                code += """
#undef main
int main(void) {
    int status=program();
    printf("%d\\n",acquired);
    return status || arc_live;
}
"""
                exe = self.exe.with_name("map-owners")
                subprocess.run(["cc", "-std=c17", "-Dmain=program", "-DARNIE_ARC_STATS",
                                "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                                "-x", "c", "-", "-o", exe], input=code.encode(), check=True)
                out = subprocess.run([exe], capture_output=True, check=True)
                self.assertIn(b" live=0 live_bytes=0 ", out.stderr)
                old, new, retains = out.stdout.splitlines()
                self.assertEqual((old, new), (b"HELLO", b"BYE"))
                # One snapshot and two loop owners.
                self.assertEqual(int(retains), 3)

    def test_map_distribution(self):
        # Count actual bucket visits, including lookup, insertion and growth.
        # B0 and AQ collide in each position under the historical multiplier.
        source = Path("seed/scanner.c").read_text()
        source += r'''
#undef main
static size_t start;
static void observe(const char *phase,size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT")) start=probes;
    if (phase && !strcmp(phase,"SYNTAX.PROJECT_BODIES")) printf("%zu\n",probes-start);
}
int main(int argc,char **argv) {
    checker_observe=observe;
    return checker(argc,argv) || arc_live;
}
'''
        exe = self.exe.with_name("distribution")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-DARNIE_MAP_STATS",
                        "-x", "c", "-", "-o", exe], input=source.encode(), check=True)
        for prefix, n in (("V", 4000), ("SENSOR_READING_", 4000), ("PAIR_", 512)):
            with self.subTest(prefix=prefix):
                if prefix == "PAIR_":
                    names = [prefix + "".join("B0" if i & (1 << j) else "AQ" for j in range(9))
                             for i in range(n)]
                else:
                    names = [f"{prefix}{i:04d}" for i in range(n)]
                self.source.write_text("IT'S SHOWTIME\n" +
                                       "".join(f"    STAY HERE {v} = 1\n" for v in names) +
                                       "".join(f"    STAY HERE _ = {v}\n" for v in names))
                out = subprocess.run([exe, "check-arnie", ".", self.source], check=True,
                                     capture_output=True)
                self.assertGreater(int(out.stdout), n)
                self.assertLess(int(out.stdout), n * 16)

    def test_map_value_order(self):
        subprocess.run(["make", "-s", "build/independent"], check=True)
        self.source.write_text("""IT'S SHOWTIME
    LIQUID METAL M = {"B0": "first", "AQ": "second", "": "empty", "é": "accent"}
    STAY HERE OLD = M
    M = map.put(M, "AQ", "updated")
    M = map.delete(M, "B0")
    M = map.put(M, "B0", "last")
    REPEAT K, V in OLD
        TALK TO THE HAND "{K}={V}"
    REPEAT K, V in M
        TALK TO THE HAND "{K}={V}"
    TALK TO THE HAND M["missing"] == NO CHANCE
""")
        expected = ("B0=first\nAQ=second\n=empty\né=accent\nAQ=updated\n=empty\n"
                    "é=accent\nB0=last\nAFFIRMATIVE\n").encode()
        outputs = []
        for compiler in ("build/seed", "build/arnie", "build/independent"):
            with self.subTest(compiler=compiler):
                code = subprocess.check_output([compiler, "emit-c", self.source])
                outputs.append(code)
                self.assertEqual(code, outputs[0])
                self.assertEqual(subprocess.check_output([compiler, "run", self.source]), expected)
        for action in ("emit-c", "emit-ir"):
            code = subprocess.check_output(["build/arnie", action, self.source])
            exe = self.exe.with_name("map-order")
            subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                            "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                           input=code, check=True)
            out = subprocess.run([exe], capture_output=True, check=True)
            self.assertEqual(out.stdout, expected)
            self.assertIn(b" live=0 live_bytes=0 ", out.stderr)

    def test_map_append_searches(self):
        # Count searches separately from collisions. Growth must still reindex
        # the dense prefix, including the keys from every earlier capacity.
        self.source.write_text("""IT'S SHOWTIME
    LIQUID METAL ITEMS: {string: int} = {}
    LIQUID METAL I = 0
    REPEAT I < 512
        ITEMS = map.put(ITEMS, "ITEM_{I}", I)
        I += 1
    TALK TO THE HAND map.length(ITEMS)
""")
        for action in ("emit-c", "emit-ir"):
            with self.subTest(action=action):
                code = subprocess.check_output(["build/arnie", action, self.source]).decode()
                marker = "static size_t map_bucket(Table *s, String *key) {"
                self.assertEqual(code.count(marker), 1)
                code = "static int searches;\n" + code.replace(marker, marker + " ++searches;")
                code += """
#undef main
int main(void) {
    int result=program();
    printf("%d\\n", searches);
    return result || arc_live;
}
"""
                exe = self.exe.with_name("map-append")
                subprocess.run(["cc", "-std=c17", "-Dmain=program", "-x", "c", "-", "-o", exe],
                               input=code.encode(), check=True)
                length, searches = map(int, subprocess.check_output([exe]).splitlines())
                self.assertEqual(length, 512)
                self.assertGreaterEqual(searches, 512 + 508)
                self.assertLess(searches, 512 + 508 + 10)

    def test_member_label_decodes(self):
        # Field labels and names after a dot have no unqualified binding.
        source = Path("seed/scanner.c").read_text()
        marker = "static OptString decode(String *s) {"
        self.assertEqual(source.count(marker), 1)
        source = ("static int resolving, decodes;\n" +
                  source.replace(marker, marker + " decodes += resolving;"))
        source += r'''
#undef main
static void observe(const char *phase,size_t bytes) {
    (void)bytes;
    if (phase) resolving=!strcmp(phase,"SYNTAX.PROJECT");
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int result=checker(argc,argv);
    printf("%d\n",decodes);
    return result || arc_live;
}
'''
        exe = self.exe.with_name("labels")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        header = ("WHAT'S IN THIS POINT\n    VALUE: int\n\nIT'S SHOWTIME\n"
                  "    STAY HERE P = POINT(VALUE = 1)\n    TALK TO THE HAND P.VALUE\n")
        for expression in ("P.VALUE", "POINT(VALUE = 42)"):
            with self.subTest(expression=expression):
                counts = []
                for n in (1, 512):
                    self.source.write_text(header + f"    STAY HERE _ = {expression}\n" * n)
                    counts.append(int(subprocess.check_output([exe, "check-arnie", ".", self.source])))
                self.assertEqual(counts[1] - counts[0], 511)

    def test_map_preamble(self):
        # The handwritten bootstrap embeds all maps as one C17 literal.
        fragment = subprocess.check_output(["awk", "-f", "src/embed.awk", "src/maps.h"])
        subprocess.run(["cc", "-std=c17", "-Werror=overlength-strings", "-fsyntax-only",
                        "-x", "c", "-"], check=True,
                       input=b"const char maps[] =\n" + fragment + b";\n")

    def test_spelling_reads(self):
        # Each spelling iteration already has the current token. Reuse that
        # kind as the previous kind, including across import and JOIN paths.
        for line, count in [("    STAY HERE _ = 1\n", 5),
                            ('    TALK TO THE HAND "value {1}"\n', 3)]:
            with self.subTest(line=line):
                n = 512
                reads = self.token_counts(line * n)["SYNTAX.PARSE_PROJECT"]
                self.assertGreaterEqual(reads, n * count)
                self.assertLess(reads, n * count + 16)

    def test_token_layout(self):
        # Measure the generated native record, including alignment padding.
        code = Path("seed/scanner.c").read_bytes() + b"""
#undef main
int main(void) {
    printf("%zu\\n", sizeof(ASYNTAX_46_TOKEN));
    return 0;
}
"""
        exe = self.exe.with_name("token-width")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=code, check=True)
        self.assertLessEqual(int(subprocess.check_output([exe])), 16)

    def test_full_token_ranges(self):
        # Construct the same records as the scanner without needing a file
        # several gigabytes long. Include synthetic zero-width tokens.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            syntax = root / "SYNTAX"
            syntax.mkdir()
            for file in Path("src/SYNTAX").glob("*.arn"):
                (syntax / file.name).write_bytes(file.read_bytes())
            source = root / "main.arn"
            body = ["I HAVE DETAILED FILES SYNTAX", "", "IT'S SHOWTIME"]
            expected = []
            for i, (kind, start, end) in enumerate([
                    ("NL", 0, 0), ("NAME", 2147483646, 2147483647),
                    ("STRING", 1, 2147483648), (":", 4294967295, 4294967296),
                    ("TALK TO THE HAND", 1 << 40, (1 << 40) + 16),
                    ("PART", 0, (1 << 63) - 1), ("EOF", (1 << 63) - 1, (1 << 63) - 1)]):
                body.append(f'    STAY HERE T{i} = SYNTAX.MAKE_TOKEN("{kind}", {start}, {end})')
                for operation in ("TOKEN_LABEL", "TOKEN_START", "TOKEN_END"):
                    body.append(f"    TALK TO THE HAND SYNTAX.{operation}(T{i})")
                expected.extend((kind, str(start), str(end)))
            source.write_text("\n".join(body) + "\n")
            self.assertEqual(subprocess.check_output(["build/arnie", "run", source], text=True),
                             "\n".join(expected) + "\n")

    def test_scanner_token_edges(self):
        # Pass a synthetic stream through the scanner's private projection
        # and expansion helpers. No real source buffer needs these offsets.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            syntax = root / "SYNTAX"
            syntax.mkdir()
            for file in Path("src/SYNTAX").glob("*.arn"):
                (syntax / file.name).write_bytes(file.read_bytes())
            source = root / "main.arn"
            scanner = Path("src/scanner.arn").read_text().rsplit("\nIT'S SHOWTIME\n", 1)[0]
            source.write_text(scanner + """
IT'S SHOWTIME
    STAY HERE LIMIT = 9223372036854775807
    STAY HERE DATA = bytes.encode("")
    STAY HERE KINDS, OFFSETS = VOCABULARY()
    STAY HERE INPUT = [SCANNED_TOKEN("NAME", 2147483647, 4294967295), SCANNED_TOKEN(":", 2147483648, 2147483649), SCANNED_TOKEN("EOF", LIMIT, LIMIT)]
    STAY HERE RESULT, STATUS = REFERENCES(DATA, INPUT, AFFIRMATIVE, 0, AFFIRMATIVE, DATA, "edge", 2, KINDS, OFFSETS)
    TALK TO THE HAND STATUS
    REPEAT ITEM in RESULT
        STAY HERE KIND_TEXT, LO, HI = TOKEN_PARTS(ITEM)
        TALK TO THE HAND "{KIND_TEXT} {LO} {HI}"
""")
            expected = ("0\nNAME 2147483647 4294967295\n: 2147483648 2147483649\n"
                        "EOF 9223372036854775807 9223372036854775807\n")
            self.assertEqual(subprocess.check_output(["build/arnie", "run", source], text=True), expected)

    def test_stream_cleanup_scope(self):
        # A callee may close its own readers or writers, never a caller's
        # still-live handle. Pure calls have no stream cleanup to perform.
        self.source.write_text("""LEARN IT WELL NEXT(N: int) int
    TAKE IT BACK N + 1

DO IT LEARN IT WELL OPEN_INPUT(PATH: string) int
    STAY HERE HANDLE, FAILURE = ioReader(PATH)
    WHAT IF THIS IS A DREAM FAILURE != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK HANDLE

DO IT LEARN IT WELL OPEN_OUTPUT(PATH: string, DEPTH: int) int
    STAY HERE HANDLE, FAILURE = ioWriter(PATH)
    WHAT IF THIS IS A DREAM FAILURE != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM DEPTH > 0
        TAKE IT BACK OPEN_OUTPUT(PATH, DEPTH - 1)
    TAKE IT BACK HANDLE

IT'S SHOWTIME
    STAY HERE PATH, FIRST = ioArgument(0)
    WHAT IF THIS IS A DREAM FIRST == NO CHANCE
        STAY HERE LIVE, SECOND = ioWriter(PATH)
        WHAT IF THIS IS A DREAM SECOND == NO CHANCE
            LIQUID METAL I = 0
            REPEAT I < 512
                I = NEXT(I)
            TALK TO THE HAND I
            STAY HERE STALE = OPEN_INPUT(PATH)
            TALK TO THE HAND STALE > 0 && ioClose(STALE) != NO CHANCE
            STAY HERE OLD = OPEN_OUTPUT(PATH, 2)
            TALK TO THE HAND OLD > 0 && ioClose(OLD) != NO CHANCE
            TALK TO THE HAND ioWriteChunk(LIVE, bytes.encode("done")) == NO CHANCE
""")
        for action in ("emit-c", "emit-ir"):
            with self.subTest(action=action):
                code = subprocess.check_output(["build/arnie", action, self.source]).decode()
                marker = "static void ioCleanup(int64_t mark) {"
                self.assertEqual(code.count(marker), 1)
                code = "static int cleanups;\n" + code.replace(marker, marker + " ++cleanups;")
                code += """
#undef main
int main(int argc,char **argv) {
    int status=program(argc,argv);
    printf("%d\\n",cleanups);
    return status || streams || arc_live;
}
"""
                exe = self.exe.with_name("cleanup")
                path = self.source.with_suffix(".out")
                subprocess.run(["cc", "-std=c17", "-Dmain=program", "-fsanitize=address,undefined",
                                "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                               input=code.encode(), check=True)
                out = subprocess.check_output([exe, path])
                self.assertEqual(path.read_bytes(), b"done")
                self.assertEqual(out.splitlines()[:-1], [b"512"] + [b"AFFIRMATIVE"] * 3)
                self.assertEqual(int(out.splitlines()[-1]), 5)

    def test_scanner_stream_cleanup(self):
        code = Path("seed/scanner.c").read_text()
        marker = "static void ioCleanup(int64_t mark) {"
        self.assertEqual(code.count(marker), 1)
        code = "static int cleanups;\n" + code.replace(marker, marker + " ++cleanups;")
        code += """
#undef main
int main(int argc,char **argv) {
    int status=checker(argc,argv);
    printf("%d\\n",cleanups);
    return status || streams || arc_live;
}
"""
        exe = self.exe.with_name("stream-probe")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=code.encode(), check=True)
        self.source.write_text("IT'S SHOWTIME\n" + '    TALK TO THE HAND "value {1}"\n' * 128)
        self.assertEqual(int(subprocess.check_output([exe, "check-arnie", ".", self.source])), 0)

    def test_stream_cleanup_dispatch(self):
        self.source.write_text("""TRUST ME SOURCE
    DO IT LEARN IT WELL START() int

WHAT'S IN THIS FILE_SOURCE
    PATH: string

YOU ARE JOHN CONNOR SOURCE for FILE_SOURCE
    DO IT LEARN IT WELL START() int
        STAY HERE HANDLE, FAILURE = ioReader(self.PATH)
        WHAT IF THIS IS A DREAM FAILURE == NO CHANCE
            TAKE IT BACK HANDLE
        TAKE IT BACK -1

DO IT LEARN IT WELL FORWARD(INPUT: SOURCE) int
    TAKE IT BACK INPUT.START()

IT'S SHOWTIME
    STAY HERE PATH, FIRST = ioArgument(0)
    WHAT IF THIS IS A DREAM FIRST == NO CHANCE
        STAY HERE STALE = FORWARD(FILE_SOURCE(PATH = PATH))
        TALK TO THE HAND STALE > 0 && ioClose(STALE) != NO CHANCE
""")
        self.assertIn(b"dispatch", subprocess.check_output(["build/arnie", "ir", self.source]))
        for action in ("emit-c", "emit-ir"):
            with self.subTest(action=action):
                code = subprocess.check_output(["build/arnie", action, self.source])
                exe = self.exe.with_name("dispatch")
                subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", exe], input=code, check=True)
                self.assertEqual(subprocess.check_output([exe, self.source]), b"AFFIRMATIVE\n")
                self.assertEqual(code.count(b"int64_t mark = ioSerial;"), 1)
                self.assertEqual(code.count(b"ioCleanup(mark);"), 2)

    def test_spelling_comparisons(self):
        # Count string comparisons within the physical and expanded spelling
        # passes. A declaration-context check is needed only on invalid names.
        code = Path("seed/scanner.c").read_text()
        marker = "static int same(String *a, String *b) {"
        self.assertEqual(code.count(marker), 1)
        code = "static int spelling, comparisons;\n" + code.replace(
            marker, marker + " comparisons+=spelling;")
        code += r'''
#undef main
static void observe(const char *phase,size_t bytes) {
    (void)bytes;
    if (phase) spelling=!strcmp(phase,"SYNTAX.TARGET_NAMES");
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%d\n",comparisons);
    return status || arc_live;
}
'''
        exe = self.exe.with_name("spelling")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=code.encode(), check=True)
        for statement, limit in [("    STAY HERE _ = 1", 44),
                                 ('    TALK TO THE HAND "case {1}"', 215),
                                 ('    TALK TO THE HAND "first {1} then {"inner {1}"}"', 420)]:
            with self.subTest(statement=statement):
                self.source.write_text("IT'S SHOWTIME\n" + (statement + "\n") * 512)
                count = int(subprocess.check_output([exe, "check-arnie", ".", self.source]))
                self.assertGreater(count, 512)
                self.assertLess(count, limit * 512)

    def test_resolution_line_heads(self):
        # The heading index and resolver both read ordinary statement heads.
        # Entering the line walk should not fetch the same head a third time.
        for line, tokens in [("    STAY HERE _ = 1", 5), ("    TALK TO THE HAND 1", 3),
                             ('    TALK TO THE HAND "case {1}"', 10)]:
            with self.subTest(line=line):
                n = 512
                reads = self.token_counts((line + "\n") * n)["SYNTAX.PROJECT_BODIES"]
                self.assertGreaterEqual(reads, n)
                self.assertLess(reads, 2 * tokens * n + 32)

    def test_prevalidated_declarations(self):
        # Count byte reads on short dynamic spellings during resolution.
        # The initial spelling pass already excludes library exceptions
        # immediately after a binding keyword.
        marker = "static int64_t at_byte(String *s, int64_t i, int line) {"
        code = Path("seed/scanner.c").read_text()
        self.assertEqual(code.count(marker), 1)
        code = "static int active, reads;\n" + code.replace(
            marker, marker + " if (active && s->refs && s->length<=63) ++reads;")
        code += r"""
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase) active=!strcmp(phase,"SYNTAX.PROJECT");
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int result=checker(argc,argv);
    printf("%d\n",reads);
    return result || arc_live;
}
"""
        exe = self.exe.with_name("spelling-visits")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=code.encode(), check=True)
        for head in ("STAY HERE", "LIQUID METAL"):
            with self.subTest(head=head):
                body = "".join(f"    {head} LONG_NAME_{i} = 1\n    STAY HERE _ = LONG_NAME_{i}\n"
                               for i in range(512))
                self.source.write_text("IT'S SHOWTIME\n" + body)
                self.assertLess(int(subprocess.check_output([exe, "check-arnie", ".", self.source])), 32)
        for program in ("LEARN IT WELL READ(IoError: int) int\n    TAKE IT BACK IoError\n\n"
                        "IT'S SHOWTIME\n    TALK TO THE HAND READ(1)\n",
                        "IT'S SHOWTIME\n    STAY HERE IoError = 1\n"):
            self.source.write_text(program)
            result = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
            self.assertEqual(result.returncode, 1)
            diag = json.loads(result.stderr)
            start = program.index("IoError")
            self.assertEqual((diag["code"], diag["start"], diag["end"]), ("E004", start, start + 7))

    def test_resolution_neighbors(self):
        # A first binding needs neither a preceding separator lookup nor a
        # following type lookup when we are not printing a declaration list.
        n = 512
        for keyword in ("STAY HERE", "LIQUID METAL"):
            with self.subTest(keyword=keyword):
                bindings = "".join(f"    {keyword} K_{i} = {i}\n" for i in range(n))
                reads = "".join(f"    STAY HERE _ = K_{i}\n" for i in reversed(range(n)))
                visits = self.token_counts(bindings + reads)["SYNTAX.PROJECT_BODIES"]
                self.assertGreaterEqual(visits, 2 * n)
                self.assertLess(visits, 24 * n + 32)

    def test_resolution_subjects(self):
        # The declaration and body passes each visit all ten tokens. Allow
        # one additional lookahead to distinguish references from labels.
        n = 512
        for template in ("X_{i}", "SENSOR_GROUP_READING_{i}"):
            with self.subTest(template=template):
                names = [template.format(i=i) for i in range(n)]
                body = "".join(f"    STAY HERE {name} = 42\n" for name in names)
                body += "".join(f"    STAY HERE _ = {name}\n" for name in names)
                counts = self.token_counts(body)
                self.assertGreaterEqual(counts["SYNTAX.PROJECT_BODIES"], n)
                self.assertLess(counts["SYNTAX.PROJECT_BODIES"], 21 * n + 32)

    def test_reference_lookahead(self):
        # A reference can consume the terminator or field separator it
        # already inspected. Keep both index and resolver visits visible.
        n = 512
        bindings = "".join(f"    STAY HERE X_{i} = {i}\n" for i in range(n))
        reads = "".join(f"    STAY HERE _ = X_{i}\n" for i in range(n))
        fields = ("    STAY HERE P = POINT(VALUE = 1)\n" +
                  "    STAY HERE _ = P.VALUE\n" * n)
        record = "WHAT'S IN THIS POINT\n    VALUE: int\n\n"
        for body, header, tokens in ((bindings + reads, "", 10), (fields, record, 7)):
            with self.subTest(tokens=tokens):
                count = self.token_counts(body, header)["SYNTAX.PROJECT_BODIES"]
                self.assertGreaterEqual(count, n * tokens)
                self.assertLess(count, 2 * n * tokens + 160)

    def test_closed_scope_storage(self):
        # A child reads its second local before its first and refers to
        # an ancestor. Only that ancestor's read must survive the DEDENT.
        source = Path("seed/scanner.c").read_text()
        source = "#include <stddef.h>\nstatic size_t active, start, strings, tables, peak;\n" + source
        events = {
            "++arc_live;": "if(active && arc_live >= start + strings) strings=arc_live-start+1;",
            "size_t prefix = skip":
                "tables+=sizeof *s+capacity*(width+sizeof *s->keys+2*sizeof *s->slots); "
                "if(active && tables>peak) peak=tables;",
            "free(s->keys);":
                "tables-=sizeof *s+s->capacity*(s->width+sizeof *s->keys+2*sizeof *s->slots);",
        }
        for marker, event in events.items():
            self.assertEqual(source.count(marker), 1)
            source = source.replace(marker, event + "\n" + marker)
        source += r'''
#undef main
static void observe(const char *phase, size_t bytes) {
    if (!phase) return;
    active = !strcmp(phase,"SYNTAX.PROJECT");
    if (active) start = arc_live;
}
int main(int argc,char **argv) {
    checker_observe = observe;
    int status = checker(argc,argv);
    printf("%zu %zu\n",strings,peak);
    return status || arc_live || tables;
}
'''
        exe = self.exe.with_name("closed")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        for same in (False, True):
            body = "IT'S SHOWTIME\n    STAY HERE A = 1\n"
            for i in range(256):
                name = "INNER" if same else f"INNER_{i}"
                body += ("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                         "        STAY HERE FIRST = 2\n"
                         f"        STAY HERE {name} = 3\n"
                         f"        STAY HERE _ = {name}\n"
                         "        STAY HERE _ = FIRST\n"
                         "        STAY HERE _ = A\n")
            self.source.write_text(body)
            for action in ("check-arnie", "check-stats"):
                with self.subTest(same=same, action=action):
                    out = subprocess.check_output([exe, action, ".", self.source])
                    strings, tables = map(int, out.splitlines()[-1].split())
                    self.assertGreaterEqual(strings, 3)
                    self.assertGreater(tables, 0)
                    self.assertLess(strings, 40)
                    self.assertLess(tables, 4096)

    def test_nested_read_propagation(self):
        # A read from the innermost scope crosses two nonempty frames.
        # The same name in a later sibling must acquire its own read.
        header = "IT'S SHOWTIME\n    STAY HERE OUTER = 1\n"
        child = ("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                 "        STAY HERE EARLY = 2\n        STAY HERE LATE = 3\n"
                 "        WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                 "            STAY HERE DEEP = 4\n"
                 "            STAY HERE _ = OUTER + LATE + EARLY + DEEP\n")
        for omit in (False, True):
            second = child.replace(" + LATE", "") if omit else child
            body = header + child + second
            self.source.write_text(body)
            r = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
            self.assertEqual(r.returncode, int(omit), r)
            if omit:
                error = json.loads(r.stderr)
                start = body.rindex("LATE =")
                self.assertEqual((error["code"], error["start"], error["end"]),
                                 ("E014", start, start + 4))

    def test_host_signature_storage(self):
        source = Path("seed/scanner.c").read_text()
        marker = "static Map map_put(Map m, String *key, void *item, size_t width, int type) {"
        self.assertEqual(source.count(marker), 1)
        source = source.replace(marker, "static size_t writes;\n" + marker +
                                ' if (key->length>=6 && !memcmp(key->bytes,"@host.",6)) ++writes;')
        source += r'''
#undef main
int main(int argc,char **argv) {
    int status = checker(argc,argv);
    printf("%zu\n",writes);
    return status || arc_live;
}
'''
        exe = self.exe.with_name("host-index")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        for line, uses_host in [("TALK TO THE HAND 42", False),
                                ('TALK TO THE HAND "ioStatus"', False),
                                ("ioStatus(0)", True)]:
            with self.subTest(line=line):
                self.source.write_text("IT'S SHOWTIME\n    " + line + "\n")
                count = int(subprocess.check_output([exe, "check-arnie", ".", self.source]))
                self.assertEqual(count > 0, uses_host, count)
        self.source.write_text('IT\'S SHOWTIME\n    ioStatus("X")\n')
        result = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        diagnostic = json.loads(result.stderr)
        self.assertEqual((diagnostic["code"], diagnostic["start"], diagnostic["end"],
                          diagnostic["expected"], diagnostic["received"]),
                         ("E010", 27, 30, "int", "string"))

    def test_public_io_in_import(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp, "main.arn")
            root.write_text("I HAVE DETAILED FILES LIB\n\nIT'S SHOWTIME\n    LIB.PRINT()\n")
            module = Path(temp, "LIB", "output.arn")
            module.parent.mkdir()
            module.write_text("## Print to stdout.\nTURN IT ON DO IT LEARN IT WELL PRINT() void\n"
                              '    STAY HERE _ = ioStdout(bytes.encode("hello\\n"))\n'
                              "    TAKE IT BACK\n")
            subprocess.run(["build/arnie", "check", root], check=True)
            self.assertEqual(subprocess.check_output(["build/arnie", "run", root]), b"hello\n")

    def test_reference_punctuation(self):
        # The reference pass already sees the equals after a field label
        # and the delimiters around each expanded interpolation.
        n = 512
        header = "WHAT'S IN THIS POINT\n    VALUE: int\n\n"
        constructors = "    STAY HERE _ = POINT(VALUE = 42)\n" * n
        nested = ('    STAY HERE X = 1\n' +
                  '    TALK TO THE HAND "first {X} then {"inner {X}"} end {X + 1}"\n' * n)
        for prefix, body, limit in ((header, constructors, 22), ("", nested, 54)):
            with self.subTest(limit=limit):
                count = self.token_counts(body, prefix)["SYNTAX.PROJECT_BODIES"]
                self.assertGreater(count, n)
                self.assertLess(count, limit * n + 128)

    def test_scope_order_storage(self):
        # Charge every list allocation during resolution, including spare
        # capacity. Independently observe string retention for sparse reads.
        source = Path("seed/scanner.c").read_text()
        source = "#include <stddef.h>\nstatic size_t active, initial, strings, lists, peak;\n" + source
        events = {
            "++arc_live;": "if(active && arc_live>=initial+strings) strings=arc_live-initial+1;",
            "Storage *s = arnie_request": "lists+=capacity*width;",
            "s->capacity = capacity;": "lists+=(capacity-s->capacity)*s->width;",
            "free(s->items);\n        free(s);": "lists-=s->capacity*s->width;",
        }
        for marker, event in events.items():
            self.assertEqual(source.count(marker), 1)
            source = source.replace(marker, event + " if(active && lists>peak) peak=lists;\n" + marker)
        source += r'''
#undef main
static size_t entry;
static void observe(const char *phase,size_t bytes) {
    if (!phase) return;
    active = !strcmp(phase,"SYNTAX.PROJECT");
    if (active) {initial=arc_live; entry=peak=lists;}
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int result=checker(argc,argv);
    printf("%zu %zu\n",peak-entry,strings);
    return result || arc_live || lists;
}
'''
        exe = self.exe.with_name("scope-order")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        n = 4000
        names = [f"ITEM_{i}" for i in range(n)]
        declarations = "".join(f"    STAY HERE {name} = 1\n" for name in names)
        for order, limit in ((names, 10), (names[::-1], 18), (names[::2] + names[1::2], 18)):
            with self.subTest(first=order[:2]):
                body = declarations + "".join(f"    STAY HERE _ = {name}\n" for name in order)
                self.source.write_text("IT'S SHOWTIME\n" + body)
                storage, strings = map(int, subprocess.check_output([exe, "check-arnie", ".", self.source]).split())
                self.assertGreater(storage, n)
                self.assertLess(storage, limit * n)
                self.assertGreaterEqual(strings, n)
                self.assertLess(strings, n + 16)

    def test_append_after_sparse_read(self):
        # The first out-of-order use precedes more declarations, a nested
        # scope and a restored parent. B0 and AQ share a statistics bucket.
        body = """IT'S SHOWTIME
    STAY HERE B0 = 1
    STAY HERE AQ = 2
    STAY HERE _ = AQ
    STAY HERE EARLY = 3
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        STAY HERE CHILD = 4
        TALK TO THE HAND EARLY + CHILD + B0
    STAY HERE LATE = 5
    TALK TO THE HAND AQ + LATE
"""
        self.source.write_text(body)
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"8\n7\n")
        for name in ("EARLY", "LATE", "B0"):
            with self.subTest(name=name):
                bad = body.replace("EARLY + ", "") if name == "EARLY" else body.replace(" + " + name, "")
                self.source.write_text(bad)
                site = body.index(name + " =")
                r = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
                self.assertEqual(r.returncode, 1)
                err = json.loads(r.stderr)
                self.assertEqual((err["code"], err["start"], err["end"]),
                                 ("E014", site, site + len(name)))
                messages = []
                for flags in ([], ["--stats"]):
                    run = subprocess.run(["build/arnie", "check", self.source, *flags], capture_output=True)
                    self.assertEqual((run.returncode, run.stdout), (1, b""))
                    messages.append(run.stderr)
                self.assertEqual(*messages)

    def test_map_index_capacity(self):
        # Charge the key pointers, int values, table header and actual
        # zero-filled index allocation through the production observer.
        source = Path("seed/scanner.c").read_bytes() + b"""
#undef main
static size_t requested;
static void observe(const char *phase,size_t bytes) {
    if (!phase) requested += bytes;
}
int main(void) {
    checker_observe = observe;
    size_t capacity = 4096;
    Map m = map_copy((Map){0},0,capacity,sizeof(int64_t),0);
    size_t payload = capacity * (sizeof(String *) + sizeof(int64_t));
    printf("%zu\\n",requested - sizeof(Table) - payload);
    arcMap(m,0);
    return arc_live != 0;
}
"""
        exe = self.exe.with_name("map-index")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source, check=True)
        self.assertEqual(int(subprocess.check_output([exe])), 2 * 4096 * 4)

    def test_large_map_positions(self):
        # Exercise both sides of the width transition without allocating
        # a multi-gigabyte key table. The final dense index equals capacity.
        runtime = Path("src/maps.h").read_bytes()
        table = runtime[runtime.index(b"typedef struct {"):runtime.index(b"} Table;") + 8]
        lookup = runtime[runtime.index(b"static size_t map_slot("):runtime.index(b"static size_t map_bucket(")]
        code = (b"#include <stdint.h>\n#include <stddef.h>\ntypedef struct String String;\n" +
                table + b"\n" + lookup + b"""
int main(void) {
    uint32_t small[2] = {0};
    Table t = {.capacity=UINT32_MAX,.slots=small};
    map_slot(&t,1,UINT32_MAX);
    if (map_slot(&t,1,0)!=UINT32_MAX || map_slot(&t,0,0)) return 1;
#if SIZE_MAX > UINT32_MAX
    size_t wide[2] = {0};
    t.capacity = (size_t)UINT32_MAX + 1;
    t.slots = (void *)wide;
    map_slot(&t,1,t.capacity);
    if (map_slot(&t,1,0)!=t.capacity || map_slot(&t,0,0)) return 2;
#endif
    return 0;
}
""")
        exe = self.exe.with_name("large-map")
        subprocess.run(["cc", *shlex.split(os.getenv("CFLAGS", "")),
                        "-std=c17", "-x", "c", "-", "-o", exe],
                       input=code, check=True)
        subprocess.run([exe], check=True)

    def test_single_sparse_read(self):
        # A single gap in a frame should not allocate a parallel index
        # of all its keys. Count actual list storage requests during resolution.
        source = Path("seed/scanner.c").read_text()
        marker = "Storage *s = arnie_request"
        self.assertEqual(source.count(marker), 1)
        source = ("static int tracking, stores;\n" +
                  source.replace(marker, "stores += tracking; " + marker))
        source += r'''
#undef main
static void observe(const char *phase,size_t bytes) {
    if (phase) tracking = !strcmp(phase,"SYNTAX.PROJECT");
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int result=checker(argc,argv);
    printf("%d\n",stores);
    return result || arc_live;
}
'''
        exe = self.exe.with_name("single-gap")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=source.encode(), check=True)
        counts = []
        for first, second in (("A", "B"), ("B", "A")):
            child = ("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                     "        STAY HERE A = 1\n        STAY HERE B = 2\n"
                     f"        STAY HERE _ = {first}\n        STAY HERE _ = {second}\n"
                     "        STAY HERE _ = OUTER\n")
            self.source.write_text("IT'S SHOWTIME\n    STAY HERE OUTER = 1\n" + child * 256)
            counts.append(int(subprocess.check_output([exe, "check-arnie", ".", self.source])))
        self.assertGreaterEqual(counts[0], 256)
        self.assertEqual(*counts)

    def test_shared_string_comparisons(self):
        # Equal-length aliases already identify the same byte sequence.
        # Distinct buffers still need a length-aware binary comparison.
        for root in ("scanner", "driver"):
            with self.subTest(root=root):
                source = Path("seed", root + ".c").read_text()
                marker = "static int same(String *a, String *b) {"
                self.assertEqual(source.count(marker), 1)
                start = source.index(marker)
                end = source.index("\n}", start) + 2
                code = r"""
#include <stddef.h>
#include <stdio.h>
#include <string.h>
typedef struct { size_t refs; const char *bytes; size_t length; } String;
static int comparisons;
static int compare(const void *a, const void *b, size_t n) {
    comparisons++;
    return memcmp(a,b,n);
}
#define memcmp compare
""" + source[start:end] + r"""
int main(void) {
    char first[]="A\0B", second[]="A\0B";
    String a={0,first,3}, alias={2,first,3}, prefix={1,first,1}, copy={0,second,3};
    if (!same(&a,&alias) || !same(&alias,&alias) || same(&a,&prefix)) return 1;
    printf("%d\n",comparisons);
    if (!same(&a,&copy)) return 2;
    second[2]='C';
    return same(&a,&copy);
}
"""
                exe = self.exe.with_name("shared-compare")
                subprocess.run(["cc", *shlex.split(os.getenv("CFLAGS", "")),
                                "-std=c17", "-x", "c", "-", "-o", exe], input=code.encode(), check=True)
                self.assertEqual(int(subprocess.check_output([exe])), 0)

    def test_string_preamble(self):
        fragment = subprocess.check_output(["awk", "-f", "src/embed.awk", "src/strings.h"])
        subprocess.run(["cc", "-std=c17", "-Werror=overlength-strings", "-fsyntax-only",
                        "-x", "c", "-"], check=True,
                       input=b"const char strings[] =\n" + fragment + b";\n")

    def test_immortal_string_ownership(self):
        # Count entries into the out-of-line reference count update,
        # independently of the existing dynamic ARC counters.
        for root in ("scanner", "driver"):
            with self.subTest(root=root):
                source = Path("seed", root + ".c").read_text()
                start = source.index("typedef struct String String;")
                end = source.index("typedef struct { const char *bytes; size_t length; } Part;")
                source = "#include <stdint.h>\n#include <stdio.h>\n#include <stdlib.h>\n" + source[start:end]
                updates = [line for line in source.splitlines()
                           if line.startswith("static void ") and line.endswith("(String *s, int retain) {")]
                self.assertEqual(len(updates), 1)
                source = source.replace(updates[0], "static int updates;\n" + updates[0] + " ++updates;")
                source += r"""
#undef main
int main(void) {
    String constant = {.bytes="shared",.length=6};
    String owned = {.refs=2,.bytes="shared",.length=6};
    arc(&constant,1);
    arc(&constant,0);
    if (constant.refs || arc_retains || arc_releases) return 1;
    printf("%d\n",updates);
    arc(&owned,1);
    if (owned.refs!=3) return 2;
    arc(&owned,0);
    return owned.refs!=2 || arc_retains!=1 || arc_releases!=1;
}
"""
                exe = self.exe.with_name("immutable")
                flags = ["-std=c17", "-Dmain=checker", "-DARNIE_ARC_STATS",
                         "-Wno-unused-function", "-Wno-unused-variable"]
                subprocess.run(["cc", *shlex.split(os.getenv("CFLAGS", "")),
                                *flags, "-x", "c", "-", "-o", exe], input=source.encode(), check=True)
                self.assertEqual(int(subprocess.check_output([exe])), 0)

    def test_string_leading_bytes(self):
        # Equal lengths alone cannot justify a full comparison when the
        # very first byte differs. Cover binary strings and non-ASCII text.
        source = Path("seed/scanner.c").read_text()
        marker = "static int same(String *a, String *b) {"
        start = source.index(marker)
        end = source.index("\n}", start) + 2
        code = r"""
#include <stddef.h>
#include <stdio.h>
#include <string.h>
typedef struct { size_t refs; const char *bytes; size_t length; } String;
static int comparisons;
static int compare(const void *a, const void *b, size_t n) {
    comparisons++;
    return memcmp(a,b,n);
}
#define memcmp compare
""" + source[start:end] + r"""
int main(void) {
    String a={0,"a\0x",3}, b={0,"b\0x",3}, nul={1,"\0\0x",3};
    String c={1,"\303\244",2}, d={0,"\303\251",2}, e={0,"\302\244",2};
    if (same(&a,&b) || same(&a,&nul) || same(&c,&e)) return 1;
    printf("%d\n",comparisons);
    if (same(&c,&d)) return 2;
    a.length=b.length=0;
    return !same(&a,&b);
}
"""
        exe = self.exe.with_name("leading")
        subprocess.run(["cc", *shlex.split(os.getenv("CFLAGS", "")),
                        "-std=c17", "-x", "c", "-", "-o", exe], input=code.encode(), check=True)
        self.assertEqual(int(subprocess.check_output([exe])), 0)

    def test_base_runtime_identity(self):
        with self.subTest(section="base"):
            def base(path):
                return Path(path).read_bytes().split(b"// IR: arc\n", 1)[0]
            self.assertEqual(base("tools/legacy/src/strings.h"), base("src/strings.h"))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory, "common.arn")
            source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 2 + 3\n")
            def emit(*flags):
                return subprocess.check_output(["build/arnie", *flags, "emit-c", source])
            self.assertEqual(emit("--names=legacy"), emit())

    @classmethod
    def scanner_reads(cls, program):
        if not hasattr(cls, "scan_observer"):
            source = Path("seed/scanner.c").read_text()
            mark = "static int64_t at_byte(String *s, int64_t i, int line) {"
            assert source.count(mark) == 1
            source = source.replace(mark, "static size_t literals, reads, repeats;\n" + mark + r"""
                static int64_t last = -1;
                if (!s->refs) ++literals;
                else {
                    ++reads;
                    if (i == last) ++repeats;
                    last = i;
                }
            """)
            wrapper = r"""
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase && !strcmp(phase,"SYNTAX.TARGET_NAMES"))
        printf("%zu %zu %zu\n",literals,reads,repeats);
}
int main(int argc, char **argv) {
    checker_observe = observe;
    return checker(argc,argv) || arc_live;
}
"""
            cls.scan_observer = cls.exe.with_name("scan-count")
            subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", cls.scan_observer],
                           input=(source + wrapper).encode(), check=True)
        cls.source.write_text(program)
        result = subprocess.check_output([cls.scan_observer, "check-arnie", ".", cls.source])
        return tuple(map(int, result.split()))

    def test_delimiter_reads(self):
        # Parentheses and arithmetic operators only change punctuation work.
        # The same keywords in both programs consume the same literal bytes.
        def counts(value):
            return self.scanner_reads("IT'S SHOWTIME\n" + f"    TALK TO THE HAND {value}\n" * 128)
        plain, grouped = counts("1"), counts("((1 + 2) * (3 - 2))")
        self.assertGreater(grouped[1], plain[1])
        self.assertGreater(plain[0], 0)
        self.assertEqual(grouped[0], plain[0])

    def test_keyword_initial_reuse(self):
        # S selects one fixed spelling. The current byte and offset table
        # already establish the initial on both sides of this comparison.
        def counts(n):
            return self.scanner_reads("IT'S SHOWTIME\n" + "    STAY HERE _ = 1\n" * n)
        once, many = counts(1), counts(129)
        self.assertGreater(many[1], once[1])
        self.assertLessEqual(many[0] - once[0], 128 * len("TAY HERE"))
        self.assertLessEqual(many[2] - once[2], 128 * 16)

    def test_continuation_lookahead(self):
        # Padding before a comment belongs to validation and one scan.
        def reads(width):
            text = "    TALK TO THE HAND 42\r\n" + " " * width + "# note\r\n"
            return self.scanner_reads("IT'S SHOWTIME\r\n" + text * 128)[1]
        delta = reads(36) - reads(4)
        self.assertGreater(delta, 0)
        self.assertLessEqual(delta, 2 * 32 * 128)

    def test_continuation_spaces(self):
        for newline in (b"\n", b"\r\n"):
            with self.subTest(newline=newline):
                data = newline.join([b"IT'S SHOWTIME", b"    TALK TO THE HAND bytes",
                                     b"        .length(bytes.encode(\"ok\"))", b"    # done", b"  "])
                self.source.write_bytes(data)
                output = subprocess.check_output(["build/arnie", "tokens", self.source])
                spans = [(kind, data[int(start):int(end)]) for line in output.splitlines()
                         for kind, start, end in [line.split()]]
                self.assertEqual([span for kind, span in spans if kind == b"SPACE"],
                                 [b"    ", b" ", b"        ", b"    ", b"  "])
                self.assertIn((b"BREAK", newline), spans)
                self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"2\n")

    def test_large_list_reservation(self):
        # Exercise ordinary int lists, including a shared append and
        # repeated growth. Large buffers should leave at most half spare.
        for root in ("scanner", "driver"):
            with self.subTest(root=root):
                runtime = Path("seed", root + ".c").read_bytes().split(b"static int64_t fn0(", 1)[0]
                source = runtime + b"""
#undef main
int main(void) {
    List a={0};
    size_t worst=0;
    for (int64_t i=0; i<120000; ++i) {
        List next=list_append(a,&i,sizeof i,tagAint);
        arcList(a,0);
        a=next;
        if (i>=65536 && a.store->capacity>(size_t)a.length*3/2)
            ++worst;
    }
    int64_t x=-1;
    arcList(a,1);
    List b=list_append(a,&x,sizeof x,tagAint);
    arcList(a,0);
    if (a.store==b.store || a.length!=120000 || b.length!=120001) return 1;
    for (int64_t i=0; i<a.length; ++i)
        if (((int64_t *)a.store->items)[i]!=i || ((int64_t *)b.store->items)[i]!=i) return 1;
    if (((int64_t *)b.store->items)[a.length]!=x) return 1;
    printf("%zu %zu %zu\\n",worst,b.store->capacity,list_capacity_changes);
    arcList(a,0);
    arcList(b,0);
    return arc_live!=0;
}
"""
                exe = self.exe.with_name("large-list")
                subprocess.run(["cc", *shlex.split(os.getenv("CFLAGS", "")), "-std=c17",
                                "-Wno-unused-function", "-Wno-unused-variable", "-Wno-unused-parameter",
                                "-Dmain=embedded", "-DARNIE_LIST_STATS", "-x", "c", "-", "-o", exe],
                               input=source, check=True)
                excess, shared, growth = map(int, subprocess.check_output([exe]).split())
                self.assertLess(growth, 32)
                self.assertEqual(excess, 0)
                self.assertLessEqual(shared, 120001 * 3 // 2)

    def test_live_binding_layout(self):
        # All names in a frame share one lexical depth. Measure the actual
        # record size, including native alignment, independently of capacity.
        code = Path("seed/scanner.c").read_bytes() + b"""
#undef main
int main(void) {
    printf("%zu\\n",sizeof(ASYNTAX_46_LOCAL_95_BINDING));
    return 0;
}
"""
        exe = self.exe.with_name("local-width")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=code, check=True)
        self.assertLessEqual(int(subprocess.check_output([exe])), 16)

    def test_binding_frame_restore(self):
        # Parameters and loop targets are registered before their suite's
        # INDENT. Empty intermediate suites must not pop the outer frame.
        program = """DO IT LEARN IT WELL SHOW(A: int, B: int) void
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        REPEAT I, V in [A, B]
            STAY HERE COPY = I + V
            TALK TO THE HAND COPY
    STAY HERE I = B
    TALK TO THE HAND I + A
    TAKE IT BACK

IT'S SHOWTIME
    SHOW(2, 4)
"""
        self.source.write_text(program)
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.source]), b"2\n5\n6\n")
        for name, code in [("A", "E009"), ("V", "E007")]:
            with self.subTest(name=name):
                rhs = "B" if name == "A" else "V"
                bad = program.replace("STAY HERE I = B", f"STAY HERE {name} = {rhs}")
                bad = bad.replace("I + A", name + " + A")
                self.source.write_text(bad)
                p = subprocess.run(["build/arnie", "check", self.source, "--json"], capture_output=True)
                self.assertEqual(p.returncode, 1)
                self.assertEqual(json.loads(p.stderr)["code"], code)

    def test_heading_comparisons(self):
        # Count real comparisons between the project and body boundaries.
        # Symbols and literals do not need the full declaration keyword scan.
        code = Path("seed/scanner.c").read_text()
        marker = "static int same(String *a, String *b) {"
        self.assertEqual(code.count(marker), 1)
        code = "static int resolving, comparisons;\n" + code.replace(
            marker, marker + " comparisons+=resolving;")
        code += r'''
#undef main
static void observe(const char *phase,size_t bytes) {
    (void)bytes;
    if (phase) resolving=!strcmp(phase,"SYNTAX.PROJECT");
}
int main(int argc,char **argv) {
    checker_observe=observe;
    int status=checker(argc,argv);
    printf("%d\n",comparisons);
    return status || arc_live;
}
'''
        exe = self.exe.with_name("heading-comparisons")
        subprocess.run(["cc", "-std=c17", "-Dmain=checker", "-x", "c", "-", "-o", exe],
                       input=code.encode(), check=True)
        n = 512
        bindings = "".join(f"    STAY HERE X_{i} = {i}\n    STAY HERE _ = X_{i}\n" for i in range(n))
        nested = "    STAY HERE X = 1\n" + '    TALK TO THE HAND "first {X} then {"inner {X}"} end {X + 1}"\n' * n
        for body, limit in ((bindings, 190), (nested, 440)):
            with self.subTest(limit=limit):
                self.source.write_text("IT'S SHOWTIME\n" + body)
                comparisons = int(subprocess.check_output([exe, "check-arnie", ".", self.source]))
                self.assertGreater(comparisons, n)
                self.assertLess(comparisons, limit * n)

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
