"""Exercise worker stripes, empty queues, early close and failed launches."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

source = """WHAT THE HELL ARE YOU OUTCOME
    OK(int)

LEARN IT WELL WORK(N: int) OUTCOME
    TAKE IT BACK OUTCOME.OK(N)

IT'S SHOWTIME
    STAY HERE XS: [int] = []
    STAY HERE EMPTY = task.queue(XS, 1024)
    TALK TO THE HAND task.receive(EMPTY) == NO CHANCE
    task.close(EMPTY)
    task.close(EMPTY)
    STAY HERE YS = task.workers([1, 2, 3], 2, WORK)
    TALK TO THE HAND list.length(YS)
    STAY HERE Q = task.queue([7, 8, 9], 1)
    STAY HERE X = task.receive(Q)
    WHAT IF THIS IS A DREAM X != NO CHANCE
        TALK TO THE HAND X
    task.close(Q)
    task.close(Q)
"""
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    path.write_text(source)
    body = subprocess.check_output([sys.argv[1], "emit-c", path], text=True)
    for fail in (False, True):
        c = path.with_suffix(".c")
        exe = path.with_suffix("")
        c.write_text(("""
// Fail all launches, including the queue's producer.
#include <pthread.h>
#define pthread_create(...) 1
#define pthread_join(...) (abort(),0)
""" if fail else "") + body)
        subprocess.run(["cc", "-std=c17", "-pthread", "-fsanitize=address,undefined", c, "-o", exe], check=True)
        for flag in ("yes", "1"):
            p = subprocess.run([exe], capture_output=True, text=True, check=True, timeout=15,
                               env=dict(os.environ, ARNIE_TASK_TRACE=flag))
            assert p.stdout == "AFFIRMATIVE\n3\n7\n", p
            if flag != "1":
                assert not p.stderr, p
        lines = [line.split() for line in p.stderr.splitlines()]
        assert len(lines) == 14, p
        assert ["task", "start", "1", "0", "producer", "empty"] in lines
        assert ["task", "queue", "1", "1024"] + ["0"] * 7 in lines
        for key in ("2", "3"):
            assert ["task", "start", key, "0", "stripe", "inline" if fail else "thread"] in lines
        assert ["task", "start", "4", "0", "producer", "pull" if fail else "thread"] in lines
        summary, = [row for row in lines if row[:3] == ["task", "queue", "4"]]
        assert summary[3] == "1" and summary[5:7] == ["1", "0" if fail else "1"]
        assert summary[4] in (("1",) if fail else ("1", "2"))
        if fail:
            assert summary[7:] == ["0"] * 4
