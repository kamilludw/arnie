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


assert compare(0) == {"cases": 7, "divergences": []}
with tempfile.TemporaryDirectory() as d:
    double = Path(d) / "double"
    compare(2, double)
    double.write_text("""#!/bin/sh
case "$1:$2" in
    run:call.arn) printf extra; printf warning >&2 ;;
    fmt:seed-31.arn) printf extra ;;
    typecheck:bad-type.arn) echo '{"code":"E999","start":0,"end":0}' >&2; exit 1 ;;
esac
exec "$REAL" "$@"
""")
    double.chmod(0o700)
    os.environ["REAL"] = str(compiler)
    result = compare(1, double)
    assert result == compare(1, double)
    assert result["cases"] == 7
    changes = {(x["case"], x["phase"]): x["differences"] for x in result["divergences"]}
    assert changes == {
        ("call", "run"): {"stdout": ["42\n", "extra42\n"], "stderr": ["", "warning"]},
        ("bad-type", "check"): {"diagnostic": [{"code": "E010", "start": 37, "end": 45},
                                               {"code": "E999", "start": 0, "end": 0}]},
        ("seed-31", "fmt"): {"stdout": [changes["seed-31", "fmt"]["stdout"][0],
                                       "extra" + changes["seed-31", "fmt"]["stdout"][0]]},
    }, changes
