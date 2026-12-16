"""Exercise agreement, divergent streams, diagnostics and setup errors."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def compare(status, *args):
    p = subprocess.run([compiler, "conformance", *args], capture_output=True)
    assert p.returncode == status, p
    if status == 2:
        assert p.stderr and not p.stdout, p
        return
    assert not p.stderr, p
    return json.loads(p.stdout)


assert compare(0) == {"cases": 11, "divergences": []}
with tempfile.TemporaryDirectory() as d:
    double = Path(d) / "double"
    compare(2, double)
    double.write_text("""#!/bin/sh
case "$1:$2" in
    typecheck:guard.arn|typecheck:pure.arn|typecheck:match.arn) exit 0 ;;
    run:optional.arn) printf marker ;;
    run:call.arn) printf extra; printf warning >&2 ;;
    fmt:seed-31.arn) printf extra ;;
    typecheck:bad-type.arn) echo '{"code":"E999","start":0,"end":0}' >&2; exit 1 ;;
esac
exec "$REAL" "$@"
""")
    double.chmod(0o700)
    os.environ["REAL"] = str(compiler)
    broken = Path(d) / "broken"
    for failure in ["exit 2", "kill -TERM $$"]:
        broken.write_text("#!/bin/sh\n" + failure + "\n")
        broken.chmod(0o700)
        compare(2, broken)
        both = subprocess.run([sys.executable, "src/conformance.py", broken], capture_output=True)
        assert both.returncode == 2 and both.stderr and not both.stdout, both
    result = compare(1, double)
    assert result == compare(1, double)
    assert result["cases"] == 11
    changes = {(x["case"], x["phase"]): x["differences"] for x in result["divergences"]}
    for name, code in [("guard", "E010"), ("pure", "E018"), ("match", "E024")]:
        delta = changes.pop((name, "check"))
        assert delta["diagnostic"][0]["code"] == code and delta["status"] == [1, 0], delta
    assert changes.pop(("optional", "run")) == {"stdout": ["42\n", "marker42\n"]}
    formatted = "IT'S SHOWTIME\n    TALK TO THE HAND (60 + 31) * 2\n"
    assert changes == {
        ("call", "run"): {"stdout": ["42\n", "extra42\n"], "stderr": ["", "warning"]},
        ("bad-type", "check"): {"diagnostic": [{"code": "E010", "start": 37, "end": 45},
                                               {"code": "E999", "start": 0, "end": 0}]},
        ("seed-31", "fmt"): {"stdout": [formatted, "extra" + formatted]},
    }, changes
