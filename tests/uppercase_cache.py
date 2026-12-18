"""Use a source valid under both grammars to isolate compiler identity."""
from pathlib import Path
import subprocess
import tempfile


def check_pair(test, legacy, upper, *, manifests=True, peer=None):
    source = Path("examples/hello.arn")
    original = source.read_bytes()

    def call(tool, *args, status=0):
        p = subprocess.run([*tool, *args], capture_output=True, timeout=30)
        test.assertEqual(p.returncode, status, (tool, args, p.stderr[:300]))
        test.assertFalse(p.stdout if status else p.stderr)
        return p.stderr if status else p.stdout

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        exe = root / "hello"
        report = root / "manifest"
        for n, (first, second) in enumerate(((legacy, upper), (upper, legacy))):
            cache = root / f"cache {n}"
            query = ("explain", source, "--cache", cache)
            build = ("build", source, "-o", exe, "--cache", cache)
            verify = ("build", source, "-o", exe, "--verify-manifest", report)
            flags = ["--manifest"] if manifests else []
            with test.subTest(first=first):
                raw = call(first, *build, *flags)
                test.assertEqual(call(first, *query), b"hit root\n")
                with test.subTest(check="cold"):
                    test.assertEqual(call(second, *query), b"miss root\n")
                if manifests:
                    report.write_bytes(raw)
                    call(first, *verify)
                    with test.subTest(check="verify"):
                        test.assertEqual(call(second, *verify, status=1), b"manifest mismatch: toolchain\n")
                    test.assertEqual(report.read_bytes(), raw)
                else:
                    call(first, *verify, status=2)
                call(second, *build)
                test.assertEqual(call(first, *query), b"hit root\n")
                test.assertEqual(call(second, *query), b"hit root\n")
                test.assertEqual(len(list(cache.glob("*.body"))), 2)
                test.assertEqual(call([exe]), b"Hello, world!\n")
                if peer:
                    test.assertEqual(call(peer, *query), b"hit root\n")
                    report.write_bytes(call(upper, *build, "--manifest"))
                    call(peer, *verify)
                    report.write_bytes(call(peer, *build, "--manifest"))
                    call(upper, *verify)
        test.assertEqual(source.read_bytes(), original)
