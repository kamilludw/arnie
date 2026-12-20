"""Compare the previous chunk loop with a bounded native copy."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

source = Path("examples/stream.arn").read_text()
bounded = source[:source.index("    REPEAT")] + """    STAY HERE _, ERR = ioCopy(READER, WRITER, 67108864)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK 4
""" + source[source.index("    STAY HERE SENT"):]
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "copy.arn"
    programs = [root / "loop", root / "copy"]
    for compiler, text, app in zip(sys.argv[1:], [source, bounded], programs):
        path.write_text(text)
        c = subprocess.check_output([compiler, "emit-c", path], text=True)
        if app == programs[1]:
            body = c.split("static IoHandle ioCopy(", 1)[1].split("\n}", 1)[0]
            assert "char buffer[65536];" in body and "malloc" not in body
        subprocess.run(["cc", "-O2", "-std=c17", "-x", "c", "-", "-o", app],
                       input=c, text=True, check=True)
    for size in [1, 64]:
        data = bytes(range(256))*4096*size
        src, dst = root / "in", root / "out"
        src.write_bytes(data)
        samples = {app: [] for app in programs}
        for i in range(10):
            for app in programs[::1 if i % 2 == 0 else -1]:
                dst.unlink(missing_ok=True)
                start = time.perf_counter_ns()
                result = subprocess.run([app, src, dst], check=True, capture_output=True)
                elapsed = (time.perf_counter_ns()-start)/1e6
                assert not result.stdout and not result.stderr and dst.read_bytes() == data
                if i:
                    samples[app].append(elapsed)
        for app, times in samples.items():
            print(size, app.name, statistics.median(times), times)
