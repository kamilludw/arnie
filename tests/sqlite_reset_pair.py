"""Compare preparing every insert with resetting the same statement."""
from pathlib import Path
import subprocess
import sys
import tempfile
from textwrap import indent

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import rss, run, slow, stats

count = 20000
expected = f"{count * (count + 1) // 2}\n".encode()


def workload(reuse):
    prepare = """STAY HERE S, PREP = ioSqlPrepare(DB, "INSERT INTO t VALUES(?)")
WHAT IF THIS IS A DREAM PREP != NO CHANCE
    TAKE IT BACK -1"""
    close = """WHAT IF THIS IS A DREAM ioClose(S) != NO CHANCE
    TAKE IT BACK -1"""
    return f"""DO IT LEARN IT WELL TOTAL() int
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM ioSqlExec(DB, "CREATE TABLE t(n)") != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM ioSqlExec(DB, "BEGIN") != NO CHANCE
        TAKE IT BACK -1
{indent(prepare, '    ') if reuse else ''}
    LIQUID METAL N = 1
    REPEAT N <= {count}
{'' if reuse else indent(prepare, '        ')}
        WHAT IF THIS IS A DREAM ioSqlBindInt(S, 1, N) != NO CHANCE
            TAKE IT BACK -1
        STAY HERE _, STEP = ioSqlStep(S)
        WHAT IF THIS IS A DREAM STEP != NO CHANCE
            TAKE IT BACK -1
{indent(close.replace('ioClose', 'ioSqlReset') if reuse else close, '        ')}
        N += 1
{indent(close, '    ') if reuse else ''}
    WHAT IF THIS IS A DREAM ioSqlExec(DB, "COMMIT") != NO CHANCE
        TAKE IT BACK -1
    STAY HERE Q, QUERY = ioSqlPrepare(DB, "SELECT sum(n) FROM t HAVING count(*) = {count}")
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -1
    STAY HERE ROW, READ = ioSqlStep(Q)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM ROW != 1
        TAKE IT BACK -1
    STAY HERE SUM, GET = ioSqlInt(Q, 0)
    WHAT IF THIS IS A DREAM GET != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK SUM

IT'S SHOWTIME
    TALK TO THE HAND TOTAL()
"""


probe = r"""#include <sqlite3.h>
#include <stdio.h>
#include <string.h>
static int inserts;
static int countPrepare(sqlite3 *db,const char *sql,int n,sqlite3_stmt **q,const char **tail) {
    if (!strncmp(sql,"INSERT",6)) inserts++;
    if (!strncmp(sql,"SELECT",6)) printf("%d\n",inserts);
    return sqlite3_prepare_v2(db,sql,n,q,tail);
}
#define sqlite3_prepare_v2 countPrepare
"""


def measure(folder):
    programs = [folder / "prepare", folder / "reuse"]
    for i, (compiler, exe) in enumerate(zip(sys.argv[1:], programs)):
        source = exe.with_suffix(".arn")
        source.write_text(workload(i))
        run([compiler, "build", source, "-o", exe, "--release"], b"")
        code = subprocess.check_output([compiler, "emit-c", source])
        run([compiler, "emit-c", source], code)
        instrumented = code.replace(b"#include <sqlite3.h>", probe.encode(), 1)
        counted = folder / "counted"
        subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-lsqlite3", "-o", counted],
                       input=instrumented, check=True)
        prepares = 1 if i else count
        run([counted], f"{prepares}\n".encode() + expected)
        run([exe], expected)
        print(compiler, "insert preparations", prepares, "C", len(code),
              "executable", exe.stat().st_size, "RSS", rss([exe]))
    samples = [[], []]
    for pair in range(9):
        for i in (pair % 2, 1 - pair % 2):
            samples[i].append(run([programs[i]], expected))
    before, after = map(stats, samples)
    print(before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: sqlite_reset_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as tmp:
    measure(Path(tmp))
